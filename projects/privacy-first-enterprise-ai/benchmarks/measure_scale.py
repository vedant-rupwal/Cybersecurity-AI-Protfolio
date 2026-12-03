"""Small deterministic scale benchmark for authorized lexical retrieval."""

import json
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from retrieve import Principal, search


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    documents = json.loads((root / "data" / "documents.json").read_text(encoding="utf-8"))
    principal = Principal("demo-company", "Finance", frozenset({"reader"}))
    queries = ["budget security", "expense policy", "budget", "travel approval"] * 250
    timings = []
    for query in queries:
        start = time.perf_counter_ns()
        search(query, principal, documents)
        timings.append((time.perf_counter_ns() - start) / 1_000_000)
    ordered = sorted(timings)
    p95 = ordered[int(len(ordered) * 0.95) - 1]
    print(json.dumps({"queries": len(queries), "documents": len(documents), "mean_ms": round(statistics.mean(timings), 4), "p95_ms": round(p95, 4), "queries_per_second": round(1000 / statistics.mean(timings), 2)}, indent=2))


if __name__ == "__main__":
    main()
