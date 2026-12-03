"""Approval-gated response actions for correlated synthetic incidents."""


def contain(incident: dict, approval: str | None = None) -> dict:
    expected = f"APPROVED:{incident['incident_id']}"
    if approval != expected:
        return {
            "incident_id": incident["incident_id"],
            "action": "contain",
            "status": "awaiting_approval",
            "changed": False,
            "reason": "exact incident approval is required",
        }
    return {
        "incident_id": incident["incident_id"],
        "action": "contain",
        "status": "executed",
        "changed": True,
        "reason": "explicit incident-scoped approval",
    }
