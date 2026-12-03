"""Prove the local semantic model can load with network egress denied."""

from __future__ import annotations

import json
import os
import socket
import sys
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))


def run() -> dict:
    attempts: list[str] = []

    def blocked(*args, **kwargs):
        attempts.append(repr(args[:2]))
        raise AssertionError("network egress attempted")

    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    with patch("socket.create_connection", side_effect=blocked), patch.object(socket.socket, "connect", blocked):
        from semantic import load_model

        load_model()
    return {
        "hf_hub_offline": os.environ.get("HF_HUB_OFFLINE"),
        "transformers_offline": os.environ.get("TRANSFORMERS_OFFLINE"),
        "network_attempts": len(attempts),
        "model_load": "passed",
    }


if __name__ == "__main__":
    report = run()
    output_dir = Path(__file__).resolve().parent
    (output_dir / "offline-egress-2026-12-03.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    (output_dir / "offline-egress-2026-12-03.md").write_text(
        "# Offline egress check, 2026-12-03\n\n"
        f"The cached semantic model loaded with `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1`; "
        f"the socket guard observed **{report['network_attempts']} network attempts**.\n\n"
        "This is a local cached-model check, not proof of a production firewall or endpoint policy.\n",
        encoding="utf-8",
    )
    print(json.dumps(report, indent=2))
