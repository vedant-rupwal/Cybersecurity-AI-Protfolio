"""Prove that the pinned Gitleaks scanner blocks a generated fake token."""

import secrets
import string
import subprocess
import tempfile
from pathlib import Path


IMAGE = "ghcr.io/gitleaks/gitleaks@sha256:c00b6bd0aeb3071cbcb79009cb16a60dd9e0a7c60e2be9ab65d25e6bc8abbb7f"


def main() -> None:
    alphabet = string.ascii_letters + string.digits
    # Build the provider prefix at runtime so the test fixture itself is not
    # mistaken for a committed credential by the repository history scanner.
    synthetic = "g" + "hp_" + "".join(secrets.choice(alphabet) for _ in range(36))
    with tempfile.TemporaryDirectory(prefix="portfolio-secret-gate-") as directory:
        Path(directory, "fake-token.txt").write_text(f"test_token={synthetic}\n", encoding="utf-8")
        result = subprocess.run(
            ["docker", "run", "--rm", "--mount", f"type=bind,src={directory},dst=/scan,readonly", IMAGE,
             "dir", "/scan", "--redact", "--no-banner"],
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
    output = result.stdout + result.stderr
    if synthetic in output:
        raise AssertionError("Scanner output exposed the synthetic token")
    if result.returncode != 1:
        raise AssertionError(f"Expected Gitleaks block (exit 1), got {result.returncode}: {output[-500:]}")
    print("Synthetic secret blocked by Gitleaks (exit 1); scanner output was redacted")


if __name__ == "__main__":
    main()
