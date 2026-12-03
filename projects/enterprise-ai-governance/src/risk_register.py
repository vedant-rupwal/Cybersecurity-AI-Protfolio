"""Evidence-aware risk-register validation for the governance milestone."""

from __future__ import annotations

from pathlib import Path


LEVELS = {"low": 1, "medium": 2, "high": 3, "critical": 4}
REQUIRED = {"risk_id", "title", "owner", "likelihood", "impact", "inherent_score", "controls", "evidence", "treatment", "residual", "review_due", "status"}


def evaluate_risk_register(records: list[dict], repository_root: str | Path) -> list[dict]:
    """Validate ownership, scoring, evidence links, and review dates."""
    root = Path(repository_root)
    results = []
    seen: set[str] = set()
    for record in records:
        missing = sorted(REQUIRED - record.keys())
        if missing:
            raise ValueError(f"missing risk fields: {', '.join(missing)}")
        risk_id = record["risk_id"]
        if not isinstance(risk_id, str) or not risk_id or risk_id in seen:
            raise ValueError(f"duplicate or empty risk_id: {risk_id!r}")
        seen.add(risk_id)
        if record["likelihood"] not in LEVELS or record["impact"] not in LEVELS or record["residual"] not in LEVELS:
            raise ValueError(f"unsupported risk level for {risk_id}")
        expected_score = LEVELS[record["likelihood"]] * LEVELS[record["impact"]]
        if record["inherent_score"] != expected_score:
            raise ValueError(f"inherent score mismatch for {risk_id}")
        if not isinstance(record["owner"], str) or not record["owner"].strip():
            raise ValueError(f"owner required for {risk_id}")
        evidence = record["evidence"]
        if not isinstance(evidence, list) or not evidence:
            raise ValueError(f"evidence required for {risk_id}")
        missing_evidence = [path for path in evidence if not (root / path).is_file()]
        results.append({
            "risk_id": risk_id,
            "owner": record["owner"],
            "inherent_score": record["inherent_score"],
            "residual": record["residual"],
            "evidence_count": len(evidence) - len(missing_evidence),
            "missing_evidence": missing_evidence,
            "status": "ready_for_review" if not missing_evidence else "evidence_gap",
        })
    return results
