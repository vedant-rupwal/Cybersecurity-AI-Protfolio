"""Validate the LANL files already present in the ignored datasets directory."""

from __future__ import annotations

import gzip
import hashlib
import argparse
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2] / "datasets"
SOURCES = {
    "auth": (ROOT / "auth.txt.gz", ROOT / "Unconfirmed 990821.crdownload"),
    "proc": (ROOT / "proc.txt.gz",),
    "flows": (ROOT / "flows.txt.gz",),
    "dns": (ROOT / "dns.txt.gz",),
    "redteam": (ROOT / "redteam.txt.gz",),
}
EXPECTED_FIELDS = {"auth": 9, "proc": 5, "flows": 9, "dns": 3, "redteam": 4}


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--hash-full",
        action="store_true",
        help="hash the complete multi-gigabyte files; omitted for quick schema smoke tests",
    )
    args = parser.parse_args()
    for name, candidates in SOURCES.items():
        path = next((candidate for candidate in candidates if candidate.is_file()), None)
        if path is None:
            print(name, "MISSING")
            continue

        lines: list[str] = []
        error = ""
        try:
            with gzip.open(path, "rt", encoding="utf-8", errors="replace") as stream:
                for _ in range(3):
                    line = stream.readline()
                    if not line:
                        break
                    lines.append(line.rstrip("\n"))
        except (EOFError, OSError) as exc:
            error = type(exc).__name__

        file_hash = (
            digest(path)
            if args.hash_full or name == "redteam" or path.name.endswith(".sample")
            else "not-computed (use --hash-full)"
        )
        print(
            name,
            f"path={path.relative_to(ROOT.parent)}",
            f"scope={'full' if path.name == name + '.txt.gz' else 'partial'}",
            f"bytes={path.stat().st_size}",
            f"sha256={file_hash}",
            f"readable_lines={len(lines)}",
            f"field_counts={[line.count(',') + 1 for line in lines]}",
            f"expected_fields={EXPECTED_FIELDS[name]}",
            f"read_error={error or 'none'}",
        )

        if name == "redteam" and not error:
            with gzip.open(path, "rt", encoding="utf-8", errors="replace") as stream:
                records = [line for line in stream if line.strip()]
            print(name, f"record_count={len(records)}")


if __name__ == "__main__":
    main()
