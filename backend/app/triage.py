"""Alert triage state machine (FR-8).

NEW -> INVESTIGATING -> RESOLVED
NEW / INVESTIGATING -> FALSE_POSITIVE
RESOLVED and FALSE_POSITIVE are final.
"""
from .models import AlertStatus as S

TRANSITIONS: dict[str, set[str]] = {
    S.NEW: {S.INVESTIGATING, S.FALSE_POSITIVE},
    S.INVESTIGATING: {S.RESOLVED, S.FALSE_POSITIVE},
    S.RESOLVED: set(),
    S.FALSE_POSITIVE: set(),
}


class InvalidTransition(ValueError):
    pass


def check_transition(current: str, target: str) -> None:
    if target not in TRANSITIONS:
        raise InvalidTransition(f"Unknown status '{target}'")
    if target not in TRANSITIONS.get(current, set()):
        raise InvalidTransition(f"Cannot change an alert from {current} to {target}")
