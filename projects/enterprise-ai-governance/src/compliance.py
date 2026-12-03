"""Evidence-oriented control crosswalk; it does not assert compliance."""

from pathlib import Path


def evaluate_controls(crosswalk: list[dict], repository_root: Path) -> list[dict]:
    results = []
    for control in crosswalk:
        evidence = [str(path) for path in control.get("evidence", [])]
        present = [path for path in evidence if (repository_root / path).exists()]
        results.append({
            "control_id": control["control_id"],
            "framework": control["framework"],
            "title": control["title"],
            "evidence_count": len(present),
            "missing_evidence": [path for path in evidence if path not in present],
            "status": "evidence_present" if present and len(present) == len(evidence) else "evidence_gap",
            "claim": "local evidence only; not a compliance certification",
        })
    return results
