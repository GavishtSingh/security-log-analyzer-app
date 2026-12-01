"""Detection engine: five sliding-window rules (FR-5).

The functions here are pure: they take normalized events and rule settings and
return findings. Persisting findings as alerts happens in services.py.
"""
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from typing import Callable, Iterable, Protocol

from .models import Severity


class EventLike(Protocol):
    timestamp: datetime
    event_type: str
    source_ip: str | None
    username: str | None
    http_status: int | None
    message: str
    process: str | None


@dataclass(frozen=True)
class RuleConfig:
    code: str
    threshold: int
    window_seconds: int
    enabled: bool = True


@dataclass
class Finding:
    rule_code: str
    severity: str
    title: str
    description: str
    events: list
    peak: int
    source_ip: str | None = None
    username: str | None = None
    details: dict = field(default_factory=dict)


BRUTE_FORCE = "BRUTE_FORCE"
PASSWORD_SPRAY = "PASSWORD_SPRAY"
HTTP_SCAN = "HTTP_401_SCAN"
SUDO_ABUSE = "SUDO_ABUSE"
SUCCESS_AFTER_FAILURES = "SUCCESS_AFTER_FAIL"

FAILED_LOGIN_TYPES = {"auth_failure", "invalid_user"}
SCAN_STATUSES = {401, 403, 404}
SUSPICIOUS_SUDO = re.compile(
    r"(/etc/shadow|/etc/sudoers|visudo|\buseradd\b|\busermod\b|\bpasswd\b|chmod\s+[0-7]*[4-7][0-7]{3}|chmod\s+\+?u?\+s|"
    r"\bnc\b|\bncat\b|\bnetcat\b|\bwget\b|\bcurl\b|bash\s+-i|/dev/tcp/|\bbase64\s+-d|python[0-9.]*\s+-c|\bcrontab\b)",
    re.IGNORECASE)


def brute_force_severity(failures: int, threshold: int = 5) -> str | None:
    """Severity of a brute-force burst.

    Returns None below the threshold, MEDIUM from threshold, HIGH from 2x threshold
    and CRITICAL from 4x threshold. Used for white-box and black-box testing.
    """
    if threshold < 1:
        raise ValueError("threshold must be at least 1")
    if failures < 0:
        raise ValueError("failures cannot be negative")
    if failures < threshold:
        return None
    if failures < 2 * threshold:
        return Severity.MEDIUM
    if failures < 4 * threshold:
        return Severity.HIGH
    return Severity.CRITICAL


def sliding_incidents(events: list, threshold: int, window_seconds: int,
                      measure_key: Callable | None = None) -> list[tuple[list, int]]:
    """Find bursts where some time window of `window_seconds` reaches `threshold`.

    Events must be sorted by timestamp. With `measure_key`, the window is measured by
    the number of distinct keys (e.g. distinct usernames) instead of the event count.
    Overlapping qualifying windows are merged into one incident.
    Returns (events in the incident, peak measure inside one window).
    """
    incidents: list[tuple[list, int]] = []
    keys: Counter = Counter()
    start = 0
    current: list[int] | None = None  # [first index, last index, peak]
    for end, event in enumerate(events):
        if measure_key:
            keys[measure_key(event)] += 1
        while (event.timestamp - events[start].timestamp).total_seconds() > window_seconds:
            if measure_key:
                old = measure_key(events[start])
                keys[old] -= 1
                if keys[old] == 0:
                    del keys[old]
            start += 1
        measure = len(keys) if measure_key else end - start + 1
        if measure >= threshold:
            if current is not None and start <= current[1]:
                current[1] = end
                current[2] = max(current[2], measure)
            else:
                if current is not None:
                    incidents.append((events[current[0]:current[1] + 1], current[2]))
                current = [start, end, measure]
    if current is not None:
        incidents.append((events[current[0]:current[1] + 1], current[2]))
    return incidents


def _group(events: Iterable, key: Callable) -> dict:
    groups: dict = defaultdict(list)
    for event in events:
        k = key(event)
        if k is not None:
            groups[k].append(event)
    for values in groups.values():
        values.sort(key=lambda e: e.timestamp)
    return groups


def detect_brute_force(events: list, rule: RuleConfig) -> list[Finding]:
    failures = [e for e in events if e.event_type in FAILED_LOGIN_TYPES and e.source_ip]
    findings = []
    for (ip, user), group in _group(failures, lambda e: (e.source_ip, e.username or "?")).items():
        for incident, peak in sliding_incidents(group, rule.threshold, rule.window_seconds):
            severity = brute_force_severity(peak, rule.threshold)
            findings.append(Finding(
                rule_code=rule.code, severity=severity, source_ip=ip, username=None if user == "?" else user,
                title=f"SSH brute force against '{user}' from {ip}",
                description=(f"{len(incident)} failed logins for user '{user}' from {ip}; peak {peak} "
                             f"within {rule.window_seconds} s (threshold {rule.threshold})."),
                events=incident, peak=peak))
    return findings


def detect_password_spray(events: list, rule: RuleConfig) -> list[Finding]:
    failures = [e for e in events if e.event_type in FAILED_LOGIN_TYPES and e.source_ip and e.username]
    findings = []
    for ip, group in _group(failures, lambda e: e.source_ip).items():
        for incident, peak in sliding_incidents(group, rule.threshold, rule.window_seconds,
                                                measure_key=lambda e: e.username):
            users = sorted({e.username for e in incident})
            findings.append(Finding(
                rule_code=rule.code, severity=Severity.HIGH, source_ip=ip,
                title=f"Password spraying from {ip} across {len(users)} accounts",
                description=(f"{ip} failed to log in as {len(users)} different users; peak {peak} distinct "
                             f"users within {rule.window_seconds} s (threshold {rule.threshold})."),
                events=incident, peak=peak, details={"usernames": users[:50]}))
    return findings


def detect_http_scan(events: list, rule: RuleConfig) -> list[Finding]:
    errors = [e for e in events if e.http_status in SCAN_STATUSES and e.source_ip]
    findings = []
    for ip, group in _group(errors, lambda e: e.source_ip).items():
        for incident, peak in sliding_incidents(group, rule.threshold, rule.window_seconds):
            statuses = Counter(e.http_status for e in incident)
            findings.append(Finding(
                rule_code=rule.code, severity=Severity.MEDIUM, source_ip=ip,
                title=f"Web scan from {ip}: {len(incident)} denied or missing pages",
                description=(f"{ip} received {len(incident)} HTTP 401/403/404 responses; peak {peak} "
                             f"within {rule.window_seconds} s (threshold {rule.threshold})."),
                events=incident, peak=peak, details={"status_counts": {str(k): v for k, v in statuses.items()}}))
    return findings


def _is_sudo_abuse(event) -> bool:
    if event.process != "sudo":
        return False
    if event.event_type == "sudo_failure":
        return True
    return event.event_type == "sudo_command" and bool(SUSPICIOUS_SUDO.search(event.message))


def detect_sudo_abuse(events: list, rule: RuleConfig) -> list[Finding]:
    suspicious = [e for e in events if _is_sudo_abuse(e)]
    findings = []
    for user, group in _group(suspicious, lambda e: e.username or "?").items():
        for incident, peak in sliding_incidents(group, rule.threshold, rule.window_seconds):
            commands = [e.message.split("COMMAND=", 1)[1] for e in incident if "COMMAND=" in e.message]
            findings.append(Finding(
                rule_code=rule.code, severity=Severity.HIGH, username=None if user == "?" else user,
                title=f"Suspicious sudo activity by '{user}'",
                description=(f"{len(incident)} suspicious sudo events by '{user}' (failed sudo password or "
                             f"commands such as downloads, shells or edits to /etc/shadow and /etc/sudoers)."),
                events=incident, peak=peak, details={"commands": commands[:20]}))
    return findings


def detect_success_after_failures(events: list, rule: RuleConfig) -> list[Finding]:
    relevant = [e for e in events if e.source_ip and (e.event_type in FAILED_LOGIN_TYPES or e.event_type == "auth_success")]
    findings = []
    for ip, group in _group(relevant, lambda e: e.source_ip).items():
        recent: list = []
        for event in group:
            recent = [f for f in recent if (event.timestamp - f.timestamp).total_seconds() <= rule.window_seconds]
            if event.event_type == "auth_success":
                if len(recent) >= rule.threshold:
                    findings.append(Finding(
                        rule_code=rule.code, severity=Severity.CRITICAL, source_ip=ip, username=event.username,
                        title=f"Successful login as '{event.username}' from {ip} after {len(recent)} failures",
                        description=(f"{ip} logged in as '{event.username}' after {len(recent)} failed attempts "
                                     f"within {rule.window_seconds} s. The account may be compromised."),
                        events=recent + [event], peak=len(recent)))
                recent = []
            else:
                recent.append(event)
    return findings


DETECTORS = {
    BRUTE_FORCE: detect_brute_force,
    PASSWORD_SPRAY: detect_password_spray,
    HTTP_SCAN: detect_http_scan,
    SUDO_ABUSE: detect_sudo_abuse,
    SUCCESS_AFTER_FAILURES: detect_success_after_failures,
}


def run_rules(events: list, rules: Iterable[RuleConfig]) -> list[Finding]:
    findings: list[Finding] = []
    for rule in rules:
        if rule.enabled and rule.code in DETECTORS:
            findings.extend(DETECTORS[rule.code](events, rule))
    return findings
