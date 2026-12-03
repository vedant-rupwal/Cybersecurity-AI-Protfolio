"""Bounded validation for the LANL 2015 sample files kept outside Git."""

from __future__ import annotations

import gzip
import hashlib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2] / "datasets" / "lanl-2015"
FILES = (
    ROOT / "auth.txt.gz.sample",
    ROOT / "proc.txt.gz.sample",
    ROOT / "flows.txt.gz.sample",
    ROOT / "dns.txt.gz.sample",
    ROOT / "redteam.txt.gz",
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    for path in FILES:
        if not path.is_file():
            raise FileNotFoundError(path)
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
            # Bounded samples intentionally have no gzip footer; lines read before
            # the truncation are still useful, but the condition is recorded.
            error = type(exc).__name__
        print(
            path.name,
            f"bytes={path.stat().st_size}",
            f"sha256={sha256(path)}",
            f"readable_lines={len(lines)}",
            f"field_counts={[line.count(',') + 1 for line in lines]}",
            f"read_error={error or 'none'}",
        )

        if path.name == "redteam.txt.gz":
            with gzip.open(path, "rt", encoding="utf-8", errors="replace") as stream:
                records = [line.rstrip("\n") for line in stream if line.strip()]
            print(
                path.name,
                f"record_count={len(records)}",
                f"record_field_counts={sorted({record.count(',') + 1 for record in records})}",
            )


if __name__ == "__main__":
    main()
