"""REST API routes."""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from . import schemas
from .config import settings
from .database import get_db
from .models import Alert, AlertStatus, DetectionRule, Event, LogFile, MitreTechnique, Severity, User, utcnow
from .parsers import FORMATS, ParseError
from .security import create_access_token, get_current_user, hash_password, require_admin, verify_password
from .services import ingest_log
from .simulator import SAMPLES
from .triage import TRANSITIONS, InvalidTransition, check_transition

api = APIRouter(prefix="/api")


# ---------------------------------------------------------------- auth (FR-1)
@api.post("/auth/login", response_model=schemas.Token, tags=["auth"])
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.username == form.username))
    if user is None or not user.is_active or not verify_password(form.password, user.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Incorrect username or password",
                            headers={"WWW-Authenticate": "Bearer"})
    token, expires_in = create_access_token(user)
    return schemas.Token(access_token=token, expires_in=expires_in, username=user.username, role=user.role)


@api.get("/auth/me", response_model=schemas.UserOut, tags=["auth"])
def me(user: User = Depends(get_current_user)):
    return user


# ---------------------------------------------------------------- users (admin only)
@api.get("/users", response_model=list[schemas.UserOut], tags=["users"])
def list_users(_: User = Depends(require_admin), db: Session = Depends(get_db)):
    return list(db.scalars(select(User).order_by(User.id)))


@api.post("/users", response_model=schemas.UserOut, status_code=201, tags=["users"])
def create_user(body: schemas.UserCreate, _: User = Depends(require_admin), db: Session = Depends(get_db)):
    if db.scalar(select(User).where(User.username == body.username)):
        raise HTTPException(status.HTTP_409_CONFLICT, "Username already exists")
    user = User(username=body.username, password_hash=hash_password(body.password), role=body.role)
    db.add(user)
    db.commit()
    return user


@api.patch("/users/{user_id}", response_model=schemas.UserOut, tags=["users"])
def update_user(user_id: int, body: schemas.UserUpdate, admin: User = Depends(require_admin),
                db: Session = Depends(get_db)):
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    if user.id == admin.id and (body.is_active is False or (body.role and body.role != admin.role)):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "You cannot deactivate or demote yourself")
    if body.is_active is not None:
        user.is_active = body.is_active
    if body.role is not None:
        user.role = body.role
    db.commit()
    return user


# ---------------------------------------------------------------- log files (FR-2, FR-3, FR-4)
def _log_file_out(log_file: LogFile) -> schemas.LogFileOut:
    fields = {name: getattr(log_file, name) for name in schemas.LogFileOut.model_fields if name != "uploaded_by"}
    return schemas.LogFileOut(**fields, uploaded_by=log_file.uploaded_by.username if log_file.uploaded_by else None)


@api.post("/logs/upload", response_model=schemas.UploadResult, status_code=201, tags=["logs"])
async def upload_log(file: UploadFile = File(...), log_format: str | None = Form(default=None),
                     year: int | None = Form(default=None, ge=1970, le=2100),
                     user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if log_format is not None and log_format not in FORMATS:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, f"log_format must be one of {', '.join(FORMATS)}")
    content = await file.read(settings.max_upload_bytes + 1)
    if len(content) > settings.max_upload_bytes:
        raise HTTPException(status.HTTP_413_CONTENT_TOO_LARGE,
                            f"File is larger than {settings.max_upload_bytes // (1024 * 1024)} MB")
    if not content.strip():
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "File is empty")
    try:
        log_file, rejected, seconds = ingest_log(db, user, file.filename or "upload.log", content, log_format, year)
    except ParseError as exc:
        db.rollback()
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(exc))
    return schemas.UploadResult(log_file=_log_file_out(log_file), rejected_sample=rejected, seconds=seconds)


@api.post("/simulator/{kind}", response_model=schemas.UploadResult, status_code=201, tags=["logs"])
def run_simulator(kind: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if kind not in SAMPLES:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"kind must be one of {', '.join(SAMPLES)}")
    filename, generate = SAMPLES[kind]
    text = generate()
    log_file, rejected, seconds = ingest_log(db, user, filename, text.encode(), year=utcnow().year)
    return schemas.UploadResult(log_file=_log_file_out(log_file), rejected_sample=rejected, seconds=seconds)


@api.get("/logs", response_model=list[schemas.LogFileOut], tags=["logs"])
def list_logs(_: User = Depends(get_current_user), db: Session = Depends(get_db)):
    files = db.scalars(select(LogFile).options(selectinload(LogFile.uploaded_by)).order_by(LogFile.id.desc()))
    return [_log_file_out(f) for f in files]


@api.delete("/logs/{log_id}", status_code=204, tags=["logs"])
def delete_log(log_id: int, _: User = Depends(require_admin), db: Session = Depends(get_db)):
    log_file = db.get(LogFile, log_id)
    if log_file is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Log file not found")
    for alert in db.scalars(select(Alert).where(Alert.log_file_id == log_id)):
        db.delete(alert)
    db.delete(log_file)
    db.commit()


# ---------------------------------------------------------------- events
@api.get("/events", response_model=schemas.Page, tags=["events"])
def list_events(log_file_id: int | None = None, event_type: str | None = None, source_ip: str | None = None,
                q: str | None = Query(default=None, max_length=200), limit: int = Query(default=50, ge=1, le=500),
                offset: int = Query(default=0, ge=0), _: User = Depends(get_current_user),
                db: Session = Depends(get_db)):
    query = select(Event)
    if log_file_id is not None:
        query = query.where(Event.log_file_id == log_file_id)
    if event_type:
        query = query.where(Event.event_type == event_type)
    if source_ip:
        query = query.where(Event.source_ip == source_ip)
    if q:
        like = f"%{q}%"
        query = query.where(or_(Event.message.ilike(like), Event.username.ilike(like), Event.source_ip.ilike(like)))
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    rows = db.scalars(query.order_by(Event.timestamp, Event.id).limit(limit).offset(offset))
    return schemas.Page(total=total, items=[schemas.EventOut.model_validate(e) for e in rows])


@api.get("/events/types", response_model=list[str], tags=["events"])
def event_types(_: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return list(db.scalars(select(Event.event_type).distinct().order_by(Event.event_type)))


# ---------------------------------------------------------------- alerts (FR-6, FR-7, FR-8)
def _alert_query():
    return select(Alert).options(selectinload(Alert.rule).selectinload(DetectionRule.technique))


@api.get("/alerts", response_model=schemas.Page, tags=["alerts"])
def list_alerts(status_filter: str | None = Query(default=None, alias="status"), severity: str | None = None,
                log_file_id: int | None = None, limit: int = Query(default=50, ge=1, le=500),
                offset: int = Query(default=0, ge=0), _: User = Depends(get_current_user),
                db: Session = Depends(get_db)):
    query = _alert_query()
    if status_filter:
        query = query.where(Alert.status == status_filter)
    if severity:
        query = query.where(Alert.severity == severity)
    if log_file_id is not None:
        query = query.where(Alert.log_file_id == log_file_id)
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    rows = list(db.scalars(query.order_by(Alert.created_at.desc(), Alert.id.desc()).limit(limit).offset(offset)))
    return schemas.Page(total=total, items=[schemas.AlertOut.model_validate(a) for a in rows])


def _alert_detail(alert: Alert) -> schemas.AlertDetail:
    base = schemas.AlertOut.model_validate(alert).model_dump()
    events = sorted(alert.events, key=lambda e: (e.timestamp, e.id))
    return schemas.AlertDetail(**base, evidence=alert.evidence or {},
                               events=[schemas.EventOut.model_validate(e) for e in events],
                               allowed_transitions=sorted(TRANSITIONS.get(alert.status, set())))


@api.get("/alerts/{alert_id}", response_model=schemas.AlertDetail, tags=["alerts"])
def get_alert(alert_id: int, _: User = Depends(get_current_user), db: Session = Depends(get_db)):
    alert = db.scalar(_alert_query().options(selectinload(Alert.events)).where(Alert.id == alert_id))
    if alert is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Alert not found")
    return _alert_detail(alert)


@api.patch("/alerts/{alert_id}", response_model=schemas.AlertDetail, tags=["alerts"])
def update_alert(alert_id: int, body: schemas.AlertStatusUpdate, user: User = Depends(get_current_user),
                 db: Session = Depends(get_db)):
    alert = db.scalar(_alert_query().options(selectinload(Alert.events)).where(Alert.id == alert_id))
    if alert is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Alert not found")
    if body.status != alert.status:
        try:
            check_transition(alert.status, body.status)
        except InvalidTransition as exc:
            raise HTTPException(status.HTTP_409_CONFLICT, str(exc))
        stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        line = f"[{stamp}] {user.username}: {alert.status} -> {body.status}"
        alert.notes = (alert.notes + "\n" if alert.notes else "") + line
        alert.status = body.status
    if body.notes:
        alert.notes = (alert.notes + "\n" if alert.notes else "") + f"{user.username}: {body.notes.strip()}"
    db.commit()
    return _alert_detail(alert)


# ---------------------------------------------------------------- rules and MITRE (admin tunes)
@api.get("/rules", response_model=list[schemas.RuleOut], tags=["rules"])
def list_rules(_: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return list(db.scalars(select(DetectionRule).options(selectinload(DetectionRule.technique)).order_by(DetectionRule.id)))


@api.patch("/rules/{rule_id}", response_model=schemas.RuleOut, tags=["rules"])
def update_rule(rule_id: int, body: schemas.RuleUpdate, _: User = Depends(require_admin),
                db: Session = Depends(get_db)):
    rule = db.get(DetectionRule, rule_id)
    if rule is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Rule not found")
    for field in ("threshold", "window_seconds", "enabled"):
        value = getattr(body, field)
        if value is not None:
            setattr(rule, field, value)
    db.commit()
    return rule


@api.get("/mitre", response_model=list[schemas.TechniqueOut], tags=["rules"])
def list_mitre(_: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return list(db.scalars(select(MitreTechnique).order_by(MitreTechnique.id)))


# ---------------------------------------------------------------- dashboard
@api.get("/dashboard", tags=["dashboard"])
def dashboard(_: User = Depends(get_current_user), db: Session = Depends(get_db)):
    by_status = dict(db.execute(select(Alert.status, func.count()).group_by(Alert.status)).all())
    by_severity = dict(db.execute(select(Alert.severity, func.count()).group_by(Alert.severity)).all())
    by_technique = db.execute(
        select(MitreTechnique.id, MitreTechnique.name, MitreTechnique.tactic, func.count(Alert.id))
        .join(DetectionRule, DetectionRule.technique_id == MitreTechnique.id)
        .join(Alert, Alert.rule_id == DetectionRule.id)
        .group_by(MitreTechnique.id, MitreTechnique.name, MitreTechnique.tactic)
        .order_by(func.count(Alert.id).desc())).all()
    top_ips = db.execute(
        select(Alert.source_ip, func.count()).where(Alert.source_ip.is_not(None))
        .group_by(Alert.source_ip).order_by(func.count().desc()).limit(5)).all()
    return {
        "files": db.scalar(select(func.count(LogFile.id))) or 0,
        "events": db.scalar(select(func.count(Event.id))) or 0,
        "alerts": sum(by_status.values()),
        "open_alerts": by_status.get(AlertStatus.NEW, 0) + by_status.get(AlertStatus.INVESTIGATING, 0),
        "by_status": {s: by_status.get(s, 0) for s in AlertStatus.ALL},
        "by_severity": {s: by_severity.get(s, 0) for s in Severity.ORDER},
        "by_technique": [{"id": t, "name": n, "tactic": tac, "count": c} for t, n, tac, c in by_technique],
        "top_ips": [{"ip": ip, "count": c} for ip, c in top_ips],
    }
