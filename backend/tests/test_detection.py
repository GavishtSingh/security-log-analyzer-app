"""Unit tests: the five sliding-window rules and the triage state machine."""
from datetime import datetime, timedelta, timezone

import pytest

from app import detection as d
from app.parsers import parse_text
from app.simulator import access_log, auth_log
from app.triage import InvalidTransition, check_transition

T0 = datetime(2026, 3, 3, 10, 0, tzinfo=timezone.utc)
RULES = {
    d.BRUTE_FORCE: d.RuleConfig(d.BRUTE_FORCE, 5, 300),
    d.PASSWORD_SPRAY: d.RuleConfig(d.PASSWORD_SPRAY, 5, 600),
    d.HTTP_SCAN: d.RuleConfig(d.HTTP_SCAN, 10, 60),
    d.SUDO_ABUSE: d.RuleConfig(d.SUDO_ABUSE, 1, 300),
    d.SUCCESS_AFTER_FAILURES: d.RuleConfig(d.SUCCESS_AFTER_FAILURES, 3, 600),
}


class E:
    """Minimal event object for rule tests."""

    def __init__(self, seconds, event_type, ip=None, user=None, status=None, message="", process="sshd"):
        self.timestamp = T0 + timedelta(seconds=seconds)
        self.event_type, self.source_ip, self.username = event_type, ip, user
        self.http_status, self.message, self.process = status, message, process


def fails(n, ip="203.0.113.5", user="root", step=10, start=0):
    return [E(start + i * step, "auth_failure", ip, user) for i in range(n)]


# ---------------------------------------------------------------- sliding window helper
def test_sliding_window_merges_overlapping_windows():
    events = fails(8, step=10)
    incidents = d.sliding_incidents(events, 5, 300)
    assert len(incidents) == 1 and len(incidents[0][0]) == 8 and incidents[0][1] == 8


def test_sliding_window_respects_window_length():
    events = fails(5, step=100)          # 5 failures spread over 400 s
    assert d.sliding_incidents(events, 5, 300) == []
    assert len(d.sliding_incidents(events, 4, 300)) == 1


def test_two_separate_bursts_make_two_incidents():
    events = fails(5) + fails(5, start=3600)
    assert len(d.sliding_incidents(events, 5, 300)) == 2


# ---------------------------------------------------------------- rule 1: brute force
def test_brute_force_alerts_with_severity():
    findings = d.detect_brute_force(fails(12), RULES[d.BRUTE_FORCE])
    assert len(findings) == 1 and findings[0].severity == "HIGH" and findings[0].username == "root"


def test_brute_force_below_threshold_is_quiet():
    assert d.detect_brute_force(fails(4), RULES[d.BRUTE_FORCE]) == []


# ---------------------------------------------------------------- rule 2: password spray
def test_password_spray_counts_distinct_users():
    events = [E(i * 20, "invalid_user", "198.51.100.2", f"user{i}") for i in range(6)]
    findings = d.detect_password_spray(events, RULES[d.PASSWORD_SPRAY])
    assert len(findings) == 1 and findings[0].peak == 6


def test_many_failures_on_one_user_is_not_spray():
    assert d.detect_password_spray(fails(20), RULES[d.PASSWORD_SPRAY]) == []


# ---------------------------------------------------------------- rule 3: 401/403/404 scan
def test_http_scan():
    events = [E(i * 2, "http_request", "203.0.113.77", status=404) for i in range(12)]
    assert len(d.detect_http_scan(events, RULES[d.HTTP_SCAN])) == 1


def test_scattered_404s_are_not_a_scan():
    events = [E(i * 30, "http_request", "203.0.113.77", status=404) for i in range(12)]
    assert d.detect_http_scan(events, RULES[d.HTTP_SCAN]) == []


# ---------------------------------------------------------------- rule 4: sudo abuse
def test_suspicious_sudo_command():
    bad = E(0, "sudo_command", user="eve", process="sudo", message="eve : USER=root ; COMMAND=/usr/bin/cat /etc/shadow")
    ok = E(5, "sudo_command", user="ops", process="sudo", message="ops : USER=root ; COMMAND=/usr/bin/systemctl restart nginx")
    findings = d.detect_sudo_abuse([bad, ok], RULES[d.SUDO_ABUSE])
    assert len(findings) == 1 and findings[0].username == "eve"


# ---------------------------------------------------------------- rule 5: success after failures
def test_success_after_failures():
    events = fails(4, user="deploy") + [E(60, "auth_success", "203.0.113.5", "deploy")]
    findings = d.detect_success_after_failures(events, RULES[d.SUCCESS_AFTER_FAILURES])
    assert len(findings) == 1 and findings[0].severity == "CRITICAL" and len(findings[0].events) == 5


def test_single_typo_then_success_is_quiet():
    events = fails(1, user="bob") + [E(15, "auth_success", "203.0.113.5", "bob")]
    assert d.detect_success_after_failures(events, RULES[d.SUCCESS_AFTER_FAILURES]) == []


def test_disabled_rule_does_not_run():
    rule = d.RuleConfig(d.BRUTE_FORCE, 5, 300, enabled=False)
    assert d.run_rules(fails(30), [rule]) == []


# ---------------------------------------------------------------- simulator end to end
def test_simulated_logs_trigger_every_rule_once_per_attack():
    rules = list(RULES.values())
    auth = d.run_rules(parse_text(auth_log()).events, rules)
    web = d.run_rules(parse_text(access_log()).events, rules)
    codes = sorted(f.rule_code for f in auth + web)
    assert codes == sorted([d.BRUTE_FORCE, d.BRUTE_FORCE, d.PASSWORD_SPRAY, d.SUDO_ABUSE,
                            d.SUCCESS_AFTER_FAILURES, d.HTTP_SCAN])


# ---------------------------------------------------------------- triage state machine (FR-8)
@pytest.mark.parametrize("current, target", [
    ("NEW", "INVESTIGATING"), ("NEW", "FALSE_POSITIVE"),
    ("INVESTIGATING", "RESOLVED"), ("INVESTIGATING", "FALSE_POSITIVE"),
])
def test_allowed_transitions(current, target):
    check_transition(current, target)


@pytest.mark.parametrize("current, target", [
    ("NEW", "RESOLVED"), ("RESOLVED", "NEW"), ("FALSE_POSITIVE", "INVESTIGATING"), ("NEW", "DELETED"),
])
def test_blocked_transitions(current, target):
    with pytest.raises(InvalidTransition):
        check_transition(current, target)
