"""Fail-closed policy gate for a Trivy-style vulnerability report."""

import json
import sys
from pathlib import Path

BLOCKED = {"HIGH", "CRITICAL"}
VALID_SEVERITIES = {"LOW", "MEDIUM", "HIGH", "CRITICAL"}


def blocked_findings(report: object) -> list[str]:
    if not isinstance(report, dict) or report.get("SchemaVersion") not in (2,):
        raise ValueError("Unsupported or missing scanner schema")
    if "Results" not in report:
        raise ValueError("Missing scanner results")
    results = report.get("Results")
    # Trivy emits `Results: null` or an empty Results list for a clean scan and
    # may represent a target with no findings as `Vulnerabilities: null`.
    # These are valid scan evidence, not malformed reports.
    if results is None:
        results = []
    if not isinstance(results, list):
        raise ValueError("Missing scanner results")
    blocked: list[str] = []
    for result in results:
        if not isinstance(result, dict):
            raise ValueError("Malformed scanner result")
        vulnerabilities = result.get("Vulnerabilities", [])
        if vulnerabilities is None:
            vulnerabilities = []
        if not isinstance(vulnerabilities, list):
            raise ValueError("Malformed scanner result")
        for finding in vulnerabilities:
            if not isinstance(finding, dict):
                raise ValueError("Malformed vulnerability")
            severity = finding.get("Severity")
            vuln_id = finding.get("VulnerabilityID")
            if not isinstance(severity, str) or not isinstance(vuln_id, str) or not vuln_id:
                raise ValueError("Incomplete vulnerability")
            if severity.upper() not in VALID_SEVERITIES:
                raise ValueError("Unknown vulnerability severity")
            if severity.upper() in BLOCKED:
                blocked.append(vuln_id)
    return blocked


def main(path: str) -> int:
    try:
        report = json.loads(Path(path).read_text(encoding="utf-8"))
        blocked = blocked_findings(report)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"::error title=Invalid scan evidence::{exc}")
        print(f"BLOCK: invalid scan evidence: {exc}", file=sys.stderr)
        return 2
    if blocked:
        for vuln_id in sorted(set(blocked))[:50]:
            print(f"::error title=Release policy finding::{vuln_id}")
        if len(set(blocked)) > 50:
            print(f"::error title=Release policy finding::additional findings omitted: {len(set(blocked)) - 50}")
        print(f"BLOCK: {len(blocked)} high-severity findings: {', '.join(blocked)}")
        return 1
    print("PASS: no unexcepted HIGH or CRITICAL findings in report")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python evaluate_findings.py <trivy-report.json>", file=sys.stderr)
        raise SystemExit(2)
    raise SystemExit(main(sys.argv[1]))
