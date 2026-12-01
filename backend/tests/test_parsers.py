"""Unit tests: format detection and normalization (FR-2, FR-3, FR-4)."""
import pytest

from app.parsers import ParseError, detect_format, parse_text

AUTH = """Mar  3 10:00:01 web01 sshd[101]: Failed password for root from 203.0.113.5 port 4000 ssh2
Mar  3 10:00:05 web01 sshd[102]: Invalid user oracle from 203.0.113.6 port 4001
Mar  3 10:00:09 web01 sshd[103]: Accepted publickey for alice from 192.0.2.10 port 4002 ssh2: ED25519 SHA256:x
Mar  3 10:01:00 web01 sudo:    alice : TTY=pts/0 ; PWD=/home/alice ; USER=root ; COMMAND=/usr/bin/cat /etc/shadow
Mar  3 10:01:30 web01 sudo:    bob : 3 incorrect password attempts ; TTY=pts/1 ; PWD=/home/bob ; USER=root ; COMMAND=/bin/ls
Mar  3 10:02:00 web01 CRON[200]: pam_unix(cron:session): session opened for user root(uid=0) by (uid=0)
"""

APACHE = ('203.0.113.9 - - [02/Oct/2025:15:32:00 +0700] "GET /x.php?c=cat%20/etc/passwd HTTP/1.0" 404 656 '
          '"<?php \\"system\\"($c);" "Mozilla/5.0"\n'
          '192.0.2.10 - alice [02/Oct/2025:15:32:01 +0700] "POST /login HTTP/1.1" 200 120\n')

JSON_LINES = ('{"timestamp": "2025-10-02T08:00:00Z", "src_ip": "203.0.113.1", "user": "root", '
              '"event": "auth_failure", "outcome": "failure", "message": "bad password"}\n'
              '{"time": "2025-10-02T08:00:05+00:00", "ip": "203.0.113.1", "status": 404, "path": "/admin"}\n')


def test_detects_each_format():
    assert detect_format(AUTH.splitlines()) == "syslog"
    assert detect_format(APACHE.splitlines()) == "apache"
    assert detect_format(JSON_LINES.splitlines()) == "json"
    assert detect_format(["hello", "world"]) is None
    assert detect_format([]) is None


def test_unknown_format_is_rejected():
    with pytest.raises(ParseError):
        parse_text("just some text\nnothing useful\n")


def test_syslog_normalization():
    result = parse_text(AUTH, year=2026)
    assert result.log_format == "syslog" and result.rejected == []
    types = [(e.event_type, e.outcome, e.username, e.source_ip) for e in result.events]
    assert types[0] == ("auth_failure", "failure", "root", "203.0.113.5")
    assert types[1] == ("invalid_user", "failure", "oracle", "203.0.113.6")
    assert types[2] == ("auth_success", "success", "alice", "192.0.2.10")
    assert types[3][:3] == ("sudo_command", "success", "alice")
    assert types[4][:3] == ("sudo_failure", "failure", "bob")
    assert types[5][:3] == ("session_open", "success", "root")
    first = result.events[0]
    assert (first.timestamp.year, first.timestamp.month, first.timestamp.day, first.timestamp.hour) == (2026, 3, 3, 10)


def test_iso_syslog_timestamp():
    line = "2025-10-02T10:30:00.123+02:00 db01 sshd[9]: Failed password for bob from 198.51.100.4 port 22 ssh2"
    event = parse_text(line).events[0]
    assert event.timestamp.hour == 8 and event.username == "bob"


def test_apache_with_escaped_quotes_and_timezone():
    result = parse_text(APACHE)
    assert len(result.events) == 2 and result.rejected == []
    first, second = result.events
    assert first.http_status == 404 and first.outcome == "failure" and first.http_method == "GET"
    assert first.timestamp.hour == 8                    # 15:32 +0700 -> 08:32 UTC
    assert second.username == "alice" and second.outcome == "success"


def test_json_lines():
    events = parse_text(JSON_LINES).events
    assert events[0].username == "root" and events[0].event_type == "auth_failure"
    assert events[1].http_status == 404 and events[1].outcome == "failure"


def test_malformed_lines_do_not_stop_parsing():
    text = AUTH + "garbage line here\n" + "Mar  3 10:05:00 web01 sshd[1]: Failed password for root from 203.0.113.5 port 1 ssh2\n"
    result = parse_text(text)
    assert len(result.events) == 7
    assert result.rejected[0]["line_number"] == 7


def test_byte_order_mark_and_blank_lines():
    result = parse_text("﻿" + AUTH.replace("\n", "\n\n"))
    assert len(result.events) == 6 and result.line_count == 6
