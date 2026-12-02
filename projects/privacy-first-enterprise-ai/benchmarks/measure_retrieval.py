"""Small, explicitly synthetic retrieval baseline; no answer generation."""

import json
import sys
import time
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "src"))
from retrieve import DATA_PATH, Principal, search
from semantic import MODEL_ID, MODEL_REVISION, load_model, search_semantic


def main() -> None:
    documents = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    questions = json.loads((PROJECT / "benchmarks" / "retrieval_questions.json").read_text(encoding="utf-8"))
    model = load_model()
    results = {}
    for name, retriever in (("lexical", lambda q, p: search(q, p, documents, 1)), ("semantic", lambda q, p: search_semantic(q, p, documents, model, 1))):
        correct = 0
        latencies = []
        for question in questions:
            principal = Principal(question["tenant"], question["department"], frozenset({"reader"}))
            start = time.perf_counter()
            found = retriever(question["query"], principal)
            latencies.append((time.perf_counter() - start) * 1000)
            correct += bool(found and found[0]["id"] == question["expected_id"])
        results[name] = {"recall_at_1": correct / len(questions), "mean_query_ms": round(sum(latencies) / len(latencies), 2)}
    print(json.dumps({"dataset": "synthetic-v1", "documents": len(documents), "questions": len(questions), "model": MODEL_ID, "revision": MODEL_REVISION, "results": results}, indent=2))


if __name__ == "__main__":
    main()
