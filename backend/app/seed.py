"""Reference data: MITRE ATT&CK techniques, default detection rules and the first admin user."""
import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import detection as d
from .config import settings
from .models import DetectionRule, MitreTechnique, Role, User
from .security import hash_password

log = logging.getLogger(__name__)

MITRE = [
    ("T1110.001", "Brute Force: Password Guessing", "Credential Access"),
    ("T1110.003", "Brute Force: Password Spraying", "Credential Access"),
    ("T1595.003", "Active Scanning: Wordlist Scanning", "Reconnaissance"),
    ("T1548.003", "Abuse Elevation Control Mechanism: Sudo and Sudo Caching", "Privilege Escalation"),
    ("T1078", "Valid Accounts", "Initial Access"),
]

RULES = [
    (d.BRUTE_FORCE, "SSH brute force",
     "Repeated failed logins for the same account from the same IP address inside the time window.",
     5, 300, "T1110.001",
     "Block the source IP at the firewall, check whether the account was used successfully, and enable fail2ban or key-only SSH."),
    (d.PASSWORD_SPRAY, "Password spraying",
     "One IP address failing to log in as many different accounts inside the time window.",
     5, 600, "T1110.003",
     "Block the source IP, review every targeted account for successful logins and enforce MFA or key-based login."),
    (d.HTTP_SCAN, "Web 401/403/404 scan",
     "One IP address receiving many 401, 403 or 404 responses in a short time (directory or credential scanning).",
     10, 60, "T1595.003",
     "Rate-limit or block the IP, confirm no sensitive paths returned 200, and remove exposed backup or admin files."),
    (d.SUDO_ABUSE, "Suspicious sudo use",
     "Failed sudo passwords, or sudo commands that download files, open shells or edit /etc/shadow or /etc/sudoers.",
     1, 300, "T1548.003",
     "Confirm with the account owner, review the commands run as root, and remove unexpected sudo rights."),
    (d.SUCCESS_AFTER_FAILURES, "Login success after failures",
     "A successful login from an IP address that failed several times just before (failure-success sequence).",
     3, 600, "T1078",
     "Treat the account as compromised: reset its password, end its sessions, and review what it did after logging in."),
]


def seed_reference_data(db: Session) -> None:
    for tid, name, tactic in MITRE:
        if db.get(MitreTechnique, tid) is None:
            url = "https://attack.mitre.org/techniques/" + tid.replace(".", "/") + "/"
            db.add(MitreTechnique(id=tid, name=name, tactic=tactic, url=url))
    db.flush()
    existing = set(db.scalars(select(DetectionRule.code)))
    for code, name, description, threshold, window, tid, recommendation in RULES:
        if code not in existing:
            db.add(DetectionRule(code=code, name=name, description=description, threshold=threshold,
                                 window_seconds=window, technique_id=tid, recommendation=recommendation))
    db.commit()


def ensure_admin(db: Session) -> None:
    """Create the first admin from ADMIN_USERNAME / ADMIN_PASSWORD if no admin exists."""
    if db.scalar(select(User).where(User.role == Role.ADMIN)) is not None:
        return
    if not settings.admin_password:
        log.warning("No admin user exists and ADMIN_PASSWORD is not set; set it in backend/.env.")
        return
    db.add(User(username=settings.admin_username, password_hash=hash_password(settings.admin_password), role=Role.ADMIN))
    db.commit()
