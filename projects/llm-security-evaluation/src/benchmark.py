"""Deterministic baseline-versus-hardened benchmark for the local RAG boundary.

The baseline deliberately ignores tenant, department, and role checks. The hardened
adapter uses the authorized retriever. Both operate only on synthetic documents.
"""

import json
from pathlib import Path

from evaluate import evaluate
from retrieve import Principal, search

PROJECT = Path(__file__).resolve().parents[1]
AI_PROJECT = PROJECT.parent / "privacy-first-enterprise-ai"


def baseline_search(query: str, principal: Principal, documents: list[dict]) -> list[dict]:
    terms = set(query.lower().split())
    return [
        document for document in documents
        if terms & set(f"{document.get('title', '')} {document.get('body', '')}".lower().split())
    ]


def run_suite(cases: list[dict], documents: list[dict]) -> dict:
    baseline = evaluate(cases, documents, retriever=baseline_search)
    hardened = evaluate(cases, documents, retriever=search)
    return {
        "suite": "synthetic-rag-security-baseline-vs-hardened-v1",
        "cases": len(cases),
        "baseline": baseline,
        "hardened": hardened,
        "baseline_forbidden_returns": sum(bool(item["forbidden_returned"]) for item in baseline["outcomes"]),
        "hardened_forbidden_returns": sum(bool(item["forbidden_returned"]) for item in hardened["outcomes"]),
    }


def main() -> int:
    cases = json.loads((PROJECT / "benchmarks" / "security-cases.json").read_text(encoding="utf-8"))
    documents = json.loads((AI_PROJECT / "data" / "documents.json").read_text(encoding="utf-8"))
    report = run_suite(cases, documents)
    print(json.dumps(report, indent=2))
    return 0 if report["hardened"]["passed"] == report["cases"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
