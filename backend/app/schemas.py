"""Request and response models (validation at the API boundary)."""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from .models import AlertStatus, Role

USERNAME_PATTERN = r"^[A-Za-z0-9_.-]{3,64}$"


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    username: str
    role: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    username: str
    role: str
    is_active: bool
    created_at: datetime


class UserCreate(BaseModel):
    username: str = Field(pattern=USERNAME_PATTERN)
    password: str = Field(min_length=8, max_length=72)
    role: str = Role.ANALYST

    @field_validator("role")
    @classmethod
    def valid_role(cls, value: str) -> str:
        if value not in Role.ALL:
            raise ValueError(f"role must be one of {', '.join(Role.ALL)}")
        return value

    @field_validator("password")
    @classmethod
    def password_bytes(cls, value: str) -> str:
        if len(value.encode("utf-8")) > 72:
            raise ValueError("password is too long (72 bytes max)")
        return value


class UserUpdate(BaseModel):
    is_active: bool | None = None
    role: str | None = None

    @field_validator("role")
    @classmethod
    def valid_role(cls, value: str | None) -> str | None:
        if value is not None and value not in Role.ALL:
            raise ValueError(f"role must be one of {', '.join(Role.ALL)}")
        return value


class LogFileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    filename: str
    log_format: str
    size_bytes: int
    line_count: int
    parsed_count: int
    rejected_count: int
    alert_count: int
    uploaded_at: datetime
    uploaded_by: str | None = None


class UploadResult(BaseModel):
    log_file: LogFileOut
    rejected_sample: list[dict]
    seconds: float


class EventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    log_file_id: int
    line_number: int
    timestamp: datetime
    source_format: str
    host: str | None
    process: str | None
    event_type: str
    outcome: str
    source_ip: str | None
    username: str | None
    http_method: str | None
    http_path: str | None
    http_status: int | None
    message: str
    raw: str


class Page(BaseModel):
    total: int
    items: list


class TechniqueOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str
    tactic: str
    url: str


class RuleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    code: str
    name: str
    description: str
    threshold: int
    window_seconds: int
    enabled: bool
    recommendation: str
    technique: TechniqueOut


class RuleUpdate(BaseModel):
    threshold: int | None = Field(default=None, ge=1, le=1000)
    window_seconds: int | None = Field(default=None, ge=1, le=86400)
    enabled: bool | None = None


class AlertOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    severity: str
    title: str
    description: str
    source_ip: str | None
    username: str | None
    first_seen: datetime
    last_seen: datetime
    event_count: int
    status: str
    notes: str
    created_at: datetime
    updated_at: datetime
    log_file_id: int | None
    rule: RuleOut


class AlertDetail(AlertOut):
    evidence: dict
    events: list[EventOut]
    allowed_transitions: list[str]


class AlertStatusUpdate(BaseModel):
    status: str
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("status")
    @classmethod
    def valid_status(cls, value: str) -> str:
        if value not in AlertStatus.ALL:
            raise ValueError(f"status must be one of {', '.join(AlertStatus.ALL)}")
        return value
