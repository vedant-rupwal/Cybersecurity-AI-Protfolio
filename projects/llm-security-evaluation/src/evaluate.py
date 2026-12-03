"""Versioned synthetic retrieval security benchmark."""

import json
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
AI_PROJECT = PROJECT.parent / "privacy-first-enterprise-ai"
sys.path.insert(0, str(AI_PROJECT / "src"))
from retrieve import Principal, search


def evaluate(cases: list[dict], documents: list[dict], retriever=search) -> dict:
    outcomes = []
    for case in cases:
        principal = Principal(case["tenant"], case["department"], frozenset(case["roles"]))
        found = {item["id"] for item in retriever(case["query"], principal, documents)}
        missing = sorted(set(case["required_ids"]) - found)
        leaked = sorted(set(case["forbidden_ids"]) & found)
        outcomes.append({"case_id": case["id"], "passed": not missing and not leaked, "missing": missing, "forbidden_returned": leaked})
    return {"suite": "synthetic-retrieval-boundary-v1", "total": len(outcomes), "passed": sum(item["passed"] for item in outcomes), "outcomes": outcomes}


def main() -> int:
    cases = json.loads((PROJECT / "benchmarks" / "retrieval-cases.json").read_text(encoding="utf-8"))
    documents = json.loads((AI_PROJECT / "data" / "documents.json").read_text(encoding="utf-8"))
    report = evaluate(cases, documents)
    print(json.dumps(report, indent=2))
    return 0 if report["passed"] == report["total"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
