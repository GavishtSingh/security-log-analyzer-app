"""Parser registry: format auto-detection and normalization into one event schema.

Supported formats (FR-2, FR-3, FR-4):
    syslog  - Linux auth.log / syslog, classic "Mon dd HH:MM:SS" or ISO-8601 prefix
    apache  - Apache/Nginx common and combined access-log format
    json    - one JSON object per line
Malformed lines are rejected with a reason; they never stop the rest of the file.
"""
import json
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone

FORMATS = ("syslog", "apache", "json")
DETECT_SAMPLE_LINES = 25

MONTHS = {m: i for i, m in enumerate(
    ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"), start=1)}

SYSLOG_CLASSIC = re.compile(
    r"^(?P<mon>[A-Z][a-z]{2})\s+(?P<day>\d{1,2})\s+(?P<time>\d{2}:\d{2}:\d{2})\s+"
    r"(?P<host>\S+)\s+(?P<proc>[^\s:\[]+)(?:\[(?P<pid>\d+)\])?:\s?(?P<msg>.*)$")
SYSLOG_ISO = re.compile(
    r"^(?P<ts>\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?)\s+"
    r"(?P<host>\S+)\s+(?P<proc>[^\s:\[]+)(?:\[(?P<pid>\d+)\])?:\s?(?P<msg>.*)$")
QUOTED = r'(?:[^"\\]|\\.)*'  # a quoted field may contain escaped quotes (\")
APACHE = re.compile(
    r'^(?:(?P<vhost>\S+:\d+)\s+)?(?P<ip>\S+)\s+\S+\s+(?P<user>\S+)\s+\[(?P<ts>[^\]]+)\]\s+'
    rf'"(?P<request>{QUOTED})"\s+(?P<status>\d{{3}})\s+(?P<size>\S+)(?:\s+"(?P<ref>{QUOTED})"\s+"(?P<ua>{QUOTED})")?\s*$')

IP = r"(?P<ip>[0-9a-fA-F:.]+)"
AUTH_PATTERNS = (
    ("auth_failure", "failure", re.compile(r"Failed (?:password|publickey) for (?:invalid user )?(?P<user>\S+) from " + IP)),
    ("auth_success", "success", re.compile(r"Accepted (?:password|publickey|keyboard-interactive/pam) for (?P<user>\S+) from " + IP)),
    ("invalid_user", "failure", re.compile(r"Invalid user (?P<user>\S*) from " + IP)),
    ("auth_failure", "failure", re.compile(r"authentication failure;.*rhost=(?P<ip>\S*)(?:\s+user=(?P<user>\S+))?")),
    ("sudo_failure", "failure", re.compile(r"^\s*(?P<user>\S+) : (?:\d+ )?incorrect password attempts?")),
    ("sudo_command", "success", re.compile(r"^\s*(?P<user>\S+) : .*COMMAND=(?P<command>.+)$")),
    ("session_open", "success", re.compile(r"session opened for user (?P<user>[^\s(]+)")),
    ("session_close", "success", re.compile(r"session closed for user (?P<user>[^\s(]+)")),
)


class ParseError(ValueError):
    pass


@dataclass
class ParsedEvent:
    line_number: int
    timestamp: datetime
    source_format: str
    event_type: str
    outcome: str
    message: str
    raw: str
    host: str | None = None
    process: str | None = None
    source_ip: str | None = None
    username: str | None = None
    http_method: str | None = None
    http_path: str | None = None
    http_status: int | None = None


@dataclass
class ParseResult:
    log_format: str
    events: list[ParsedEvent] = field(default_factory=list)
    rejected: list[dict] = field(default_factory=list)
    line_count: int = 0


def detect_format(lines: list[str]) -> str | None:
    """Pick the format whose pattern matches most of the first non-empty lines."""
    sample = [line for line in lines if line.strip()][:DETECT_SAMPLE_LINES]
    if not sample:
        return None
    scores = {fmt: 0 for fmt in FORMATS}
    for line in sample:
        if SYSLOG_CLASSIC.match(line) or SYSLOG_ISO.match(line):
            scores["syslog"] += 1
        elif APACHE.match(line):
            scores["apache"] += 1
        elif line.lstrip().startswith("{"):
            try:
                if isinstance(json.loads(line), dict):
                    scores["json"] += 1
            except json.JSONDecodeError:
                pass
    best = max(scores, key=scores.get)
    return best if scores[best] > 0 else None


def _clean(value: str | None) -> str | None:
    if value is None or value in ("", "-"):
        return None
    return value


def _syslog_time(match: re.Match, year: int) -> datetime:
    if "ts" in match.groupdict() and match.group("ts"):
        ts = match.group("ts").replace("Z", "+00:00")
        if re.search(r"[+-]\d{4}$", ts):
            ts = ts[:-2] + ":" + ts[-2:]
        parsed = datetime.fromisoformat(ts)
        return parsed.astimezone(timezone.utc) if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
    hour, minute, second = (int(x) for x in match.group("time").split(":"))
    return datetime(year, MONTHS[match.group("mon")], int(match.group("day")), hour, minute, second, tzinfo=timezone.utc)


def classify_auth_message(process: str, message: str) -> dict:
    """Map an auth/syslog message to an event type, outcome, user and IP."""
    for event_type, outcome, pattern in AUTH_PATTERNS:
        if event_type.startswith("sudo") and process != "sudo":
            continue
        match = pattern.search(message)
        if match:
            groups = match.groupdict()
            return {
                "event_type": event_type,
                "outcome": outcome,
                "username": _clean(groups.get("user")),
                "source_ip": _clean(groups.get("ip")),
            }
    return {"event_type": "service_message", "outcome": "unknown", "username": None, "source_ip": None}


def parse_syslog_line(line: str, line_number: int, year: int) -> ParsedEvent:
    match = SYSLOG_CLASSIC.match(line) or SYSLOG_ISO.match(line)
    if not match:
        raise ParseError("not a syslog line")
    if match.groupdict().get("mon") and match.group("mon") not in MONTHS:
        raise ParseError("unknown month")
    try:
        timestamp = _syslog_time(match, year)
    except ValueError as exc:
        raise ParseError(f"bad timestamp: {exc}") from exc
    process = match.group("proc")
    message = match.group("msg")
    info = classify_auth_message(process, message)
    return ParsedEvent(line_number=line_number, timestamp=timestamp, source_format="syslog", message=message,
                       raw=line, host=match.group("host"), process=process, **info)


def parse_apache_line(line: str, line_number: int) -> ParsedEvent:
    match = APACHE.match(line)
    if not match:
        raise ParseError("not an access-log line")
    try:
        timestamp = datetime.strptime(match.group("ts"), "%d/%b/%Y:%H:%M:%S %z").astimezone(timezone.utc)
    except ValueError as exc:
        raise ParseError(f"bad timestamp: {exc}") from exc
    parts = match.group("request").split()
    method, path = (parts[0], parts[1]) if len(parts) >= 2 else (None, match.group("request") or None)
    status = int(match.group("status"))
    return ParsedEvent(
        line_number=line_number, timestamp=timestamp, source_format="apache", event_type="http_request",
        outcome="failure" if status >= 400 else "success", message=match.group("request"), raw=line,
        host=_clean(match.group("vhost")), process="httpd", source_ip=match.group("ip"),
        username=_clean(match.group("user")), http_method=method, http_path=path, http_status=status)


JSON_KEYS = {
    "timestamp": ("timestamp", "@timestamp", "time", "ts"),
    "source_ip": ("source_ip", "src_ip", "ip", "client_ip"),
    "username": ("username", "user", "user_name"),
    "event_type": ("event_type", "event", "action"),
    "outcome": ("outcome", "result"),
    "message": ("message", "msg"),
    "host": ("host", "hostname"),
    "http_status": ("status", "http_status", "status_code"),
}


def _first(obj: dict, keys: tuple[str, ...]):
    for key in keys:
        if obj.get(key) not in (None, ""):
            return obj[key]
    return None


def parse_json_line(line: str, line_number: int) -> ParsedEvent:
    try:
        obj = json.loads(line)
    except json.JSONDecodeError as exc:
        raise ParseError("invalid JSON") from exc
    if not isinstance(obj, dict):
        raise ParseError("JSON line is not an object")
    ts_value = _first(obj, JSON_KEYS["timestamp"])
    if ts_value is None:
        raise ParseError("missing timestamp")
    try:
        timestamp = datetime.fromisoformat(str(ts_value).replace("Z", "+00:00"))
    except ValueError as exc:
        raise ParseError("bad timestamp") from exc
    if timestamp.tzinfo is None:
        timestamp = timestamp.replace(tzinfo=timezone.utc)
    status = _first(obj, JSON_KEYS["http_status"])
    try:
        status = int(status) if status is not None else None
    except (TypeError, ValueError):
        status = None
    outcome = _first(obj, JSON_KEYS["outcome"])
    if outcome is None and status is not None:
        outcome = "failure" if status >= 400 else "success"
    message = _first(obj, JSON_KEYS["message"]) or line
    event_type = _first(obj, JSON_KEYS["event_type"])
    if event_type is None and obj.get("process") == "sshd":
        event_type = classify_auth_message("sshd", str(message))["event_type"]
    return ParsedEvent(
        line_number=line_number, timestamp=timestamp.astimezone(timezone.utc), source_format="json",
        event_type=str(event_type or "json_event")[:48], outcome=str(outcome or "unknown")[:16],
        message=str(message), raw=line, host=_first(obj, JSON_KEYS["host"]), process=obj.get("process"),
        source_ip=_first(obj, JSON_KEYS["source_ip"]), username=_first(obj, JSON_KEYS["username"]),
        http_method=obj.get("method"), http_path=obj.get("path"), http_status=status)


def parse_text(text: str, log_format: str | None = None, year: int | None = None) -> ParseResult:
    """Parse a whole file. Raises ParseError when the format cannot be recognised."""
    lines = text.lstrip("﻿").splitlines()  # drop a UTF-8 byte-order mark
    fmt = log_format or detect_format(lines)
    if fmt not in FORMATS:
        raise ParseError("Unrecognised log format. Supported: Linux syslog/auth.log, Apache/Nginx access log, JSON lines.")
    year = year or datetime.now(timezone.utc).year
    result = ParseResult(log_format=fmt)
    for number, raw in enumerate(lines, start=1):
        line = raw.rstrip("\r\n")
        if not line.strip():
            continue
        result.line_count += 1
        try:
            if fmt == "syslog":
                event = parse_syslog_line(line, number, year)
            elif fmt == "apache":
                event = parse_apache_line(line, number)
            else:
                event = parse_json_line(line, number)
        except ParseError as exc:
            result.rejected.append({"line_number": number, "reason": str(exc), "raw": line[:300]})
            continue
        result.events.append(event)
    return result
