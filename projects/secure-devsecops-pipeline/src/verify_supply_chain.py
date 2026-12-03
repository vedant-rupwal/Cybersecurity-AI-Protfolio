"""Verify the integrity of hosted image evidence before release."""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path


def verify(sbom_path: str, hash_path: str, image_id_path: str) -> None:
    sbom = Path(sbom_path).read_bytes()
    expected_line = Path(hash_path).read_text(encoding="utf-8").strip().split()
    if len(expected_line) < 1 or hashlib.sha256(sbom).hexdigest() != expected_line[0]:
        raise ValueError("SBOM hash mismatch")
    document = json.loads(sbom.decode("utf-8"))
    if not isinstance(document, dict) or not str(document.get("spdxVersion", "")).startswith("SPDX-"):
        raise ValueError("not an SPDX SBOM")
    image_id = Path(image_id_path).read_text(encoding="utf-8").strip()
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", image_id):
        raise ValueError("invalid immutable image ID")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit("usage: verify_supply_chain.py <sbom> <hash> <image-id>")
    try:
        verify(*sys.argv[1:])
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"BLOCK: {exc}", file=sys.stderr)
        raise SystemExit(1)
    print("PASS: SBOM hash, SPDX structure, and immutable image ID verified")
