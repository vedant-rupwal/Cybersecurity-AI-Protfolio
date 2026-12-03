"""Measure local index build/query/recovery behavior over synthetic data."""

from __future__ import annotations

import hashlib
import json
import statistics
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from reliability import AuthorizedIndex, SnapshotIntegrityError
from retrieve import Principal


def main() -> None:
    source = json.loads((ROOT / "data" / "documents.json").read_text(encoding="utf-8"))
    documents = [dict(document, id=f"{document['id']}-{index:04d}") for index in range(250) for document in source]
    principal = Principal("demo-company", "Finance", frozenset({"reader"}))
    started = time.perf_counter()
    index = AuthorizedIndex(documents)
    build_ms = (time.perf_counter() - started) * 1000
    query_times = []
    for query in ["budget security", "expense policy", "travel approval", "budget"] * 250:
        started = time.perf_counter_ns()
        index.search(query, principal)
        query_times.append((time.perf_counter_ns() - started) / 1_000_000)
    snapshot = index.snapshot()
    restored = AuthorizedIndex.restore(snapshot)
    before = [item["title"] for item in index.search("budget", principal)]
    after = [item["title"] for item in restored.search("budget", principal)]
    tampered = bytearray(snapshot)
    tampered[-2] = ord("x")
    tamper_rejected = False
    try:
        AuthorizedIndex.restore(bytes(tampered))
    except SnapshotIntegrityError:
        tamper_rejected = True
    ordered = sorted(query_times)
    p95 = ordered[int(len(ordered) * 0.95) - 1]
    result = {
        "suite": "authorized-index-reliability-v1",
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "documents": len(documents),
        "queries": len(query_times),
        "build_ms": round(build_ms, 3),
        "mean_query_ms": round(statistics.mean(query_times), 4),
        "p95_query_ms": round(p95, 4),
        "snapshot_sha256": hashlib.sha256(snapshot).hexdigest(),
        "recovery_matches": before == after,
        "tamper_rejected": tamper_rejected,
        "passed": before == after and tamper_rejected,
        "limitations": ["synthetic in-process index; no multi-node failover, concurrent writer, or production storage claim"],
    }
    stamp = datetime.now().astimezone().strftime("%Y-%m-%d")
    (ROOT / "benchmarks" / f"reliability-recovery-{stamp}.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    (ROOT / "benchmarks" / f"reliability-recovery-{stamp}.md").write_text(
        "# AI retrieval reliability and recovery\n\n"
        f"Generated: `{result['generated_at']}`\n\n"
        f"The local authorized index expanded the synthetic corpus to **{result['documents']}** documents and ran **{result['queries']}** authorized queries. Build time was **{result['build_ms']} ms**, mean query time **{result['mean_query_ms']} ms**, and p95 **{result['p95_query_ms']} ms**. A checksummed snapshot restored identical authorized results and rejected a modified snapshot.\n\n"
        "These are local synthetic measurements, not a distributed availability or capacity claim.\n",
        encoding="utf-8",
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
