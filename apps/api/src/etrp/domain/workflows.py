ALLOWED_TRANSITIONS: dict[str, dict[str, set[str]]] = {
    "scan": {
        "pending": {"ingesting"},
        "ingesting": {"analyzing", "failed"},
        "analyzing": {"normalizing", "failed"},
        "normalizing": {"completed", "failed"},
        "completed": set(),
        "failed": set(),
    },
    "finding": {
        "detected": {"ranked"},
        "ranked": {"planned"},
        "planned": {"approved"},
        "approved": {"patch_generated"},
        "patch_generated": {"validated", "partially_validated", "failed_validation", "manual_review"},
        "validated": set(),
        "partially_validated": set(),
        "failed_validation": set(),
        "manual_review": set(),
    },
    "validation": {
        "queued": {"running"},
        "running": {"success", "partial", "failed", "manual_review_required"},
        "success": set(),
        "partial": set(),
        "failed": set(),
        "manual_review_required": set(),
    },
}


def can_transition(entity_type: str, current_status: str, next_status: str) -> bool:
    entity_transitions = ALLOWED_TRANSITIONS.get(entity_type, {})
    return next_status in entity_transitions.get(current_status, set())
