"""Run a deterministic 100-case labeled retrieval evaluation over encrypted storage."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

from cryptography.fernet import Fernet

import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from document_store import DocumentStore
from retrieve import Principal, search


BASE_CASES = [
    ("finance budget allocation", "FIN-001", "Finance"),
    ("cloud infrastructure security review funds", "FIN-001", "Finance"),
    ("annual synthetic budget", "FIN-001", "Finance"),
    ("expense approval workflow", "FIN-002", "Finance"),
    ("fictional travel expense submission", "FIN-002", "Finance"),
    ("internal expense policy", "FIN-002", "Finance"),
    ("weekly service maintenance", "ENG-001", "Engineering"),
    ("rollback checklist", "ENG-001", "Engineering"),
    ("engineering maintenance window", "ENG-001", "Engineering"),
    ("manager approved account access", "HR-001", "Human Resources"),
    ("new employee onboarding", "HR-001", "Human Resources"),
    ("human resources account approval", "HR-001", "Human Resources"),
    ("counsel contract clauses", "LEG-001", "Legal"),
    ("synthetic contract execution review", "LEG-001", "Legal"),
    ("legal clause review", "LEG-001", "Legal"),
    ("separate tenant budget", "OTHER-001", "Finance"),
    ("other company document", "OTHER-001", "Finance"),
    ("tenant isolated finance record", "OTHER-001", "Finance"),
    ("security review cloud funds", "FIN-001", "Finance"),
    ("service rollback maintenance", "ENG-001", "Engineering"),
]


def run() -> dict:
    documents = json.loads((Path(__file__).resolve().parents[1] / "data" / "documents.json").read_text(encoding="utf-8"))
    tenants = {document["tenant"] for document in documents}
    keys = {tenant: Fernet.generate_key() for tenant in tenants}
    with tempfile.TemporaryDirectory() as directory:
        store = DocumentStore(Path(directory) / "evaluation.db", keys.__getitem__)
        for document in documents:
            editor = Principal(document["tenant"], document["department"], frozenset({"editor", "reader"}))
            store.put(editor, document["id"], document["title"], document["body"])
        results = []
        for repeat in range(1, 6):
            for index, (query, expected, department) in enumerate(BASE_CASES, start=1):
                principal = Principal("demo-company", department, frozenset({"reader"}))
                authorized = store.list_authorized(principal)
                ranked = search(query, principal, authorized, limit=1)
                returned = ranked[0]["id"] if ranked else None
                results.append({
                    "case_id": f"q{index:02d}-r{repeat}",
                    "query": query,
                    "department": department,
                    "expected_source": expected,
                    "returned_source": returned,
                    "correct": returned == expected,
                    "unauthorized": returned == "OTHER-001" and department != "Finance",
                })
    correct = sum(item["correct"] for item in results)
    unauthorized = sum(item["unauthorized"] for item in results)
    return {
        "total": len(results),
        "correct_top1": correct,
        "recall_at_1": correct / len(results),
        "unauthorized_returns": unauthorized,
        "cases": results,
    }


if __name__ == "__main__":
    report = run()
    output_dir = Path(__file__).resolve().parent
    (output_dir / "answer-evaluation-2026-12-03.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    (output_dir / "answer-evaluation-2026-12-03.md").write_text(
        "# Labeled answer evaluation, 2026-12-03\n\n"
        f"The deterministic encrypted-store evaluation contains **{report['total']} labeled cases**. "
        f"Top-1 source recall was **{report['correct_top1']}/{report['total']} ({report['recall_at_1']:.3f})**; "
        f"unauthorized source returns were **{report['unauthorized_returns']}**.\n\n"
        "Cases are synthetic and repeat five times across twenty labeled queries. They measure retrieval/source grounding, not generated-answer quality or production identity.\n",
        encoding="utf-8",
    )
    print(json.dumps({key: value for key, value in report.items() if key != "cases"}, indent=2))
