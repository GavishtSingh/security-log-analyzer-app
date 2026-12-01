"""Use-case services: ingest a log file (parse, persist, detect, alert)."""
import time

from sqlalchemy import select
from sqlalchemy.orm import Session

from .detection import RuleConfig, run_rules
from .models import Alert, DetectionRule, Event, LogFile, User
from .parsers import parse_text


def ingest_log(db: Session, user: User, filename: str, content: bytes, log_format: str | None = None,
               year: int | None = None) -> tuple[LogFile, list[dict], float]:
    """Parse, store and analyse one log file. Raises parsers.ParseError for unknown formats."""
    started = time.perf_counter()
    text = content.decode("utf-8", errors="replace")
    result = parse_text(text, log_format=log_format, year=year)

    log_file = LogFile(filename=filename[:255], log_format=result.log_format, size_bytes=len(content),
                       line_count=result.line_count, parsed_count=len(result.events),
                       rejected_count=len(result.rejected), uploaded_by=user)
    db.add(log_file)
    db.flush()

    events = [Event(log_file_id=log_file.id, **vars(parsed)) for parsed in result.events]
    db.add_all(events)
    db.flush()  # assigns event ids in one batched insert

    rules = list(db.scalars(select(DetectionRule)))
    by_code = {rule.code: rule for rule in rules}
    configs = [RuleConfig(r.code, r.threshold, r.window_seconds, r.enabled) for r in rules]
    findings = run_rules(events, configs)
    for finding in findings:
        rule = by_code[finding.rule_code]
        ordered = sorted(finding.events, key=lambda e: e.timestamp)
        evidence = {
            "peak": finding.peak,
            "threshold": rule.threshold,
            "window_seconds": rule.window_seconds,
            "technique": rule.technique_id,
            "recommendation": rule.recommendation,
            "sample_lines": [e.raw for e in ordered[:10]],
            **finding.details,
        }
        db.add(Alert(rule=rule, log_file_id=log_file.id, severity=finding.severity, title=finding.title[:255],
                     description=finding.description, source_ip=finding.source_ip, username=finding.username,
                     first_seen=ordered[0].timestamp, last_seen=ordered[-1].timestamp,
                     event_count=len(ordered), evidence=evidence, events=ordered))
    log_file.alert_count = len(findings)
    db.commit()
    return log_file, result.rejected[:20], round(time.perf_counter() - started, 3)
