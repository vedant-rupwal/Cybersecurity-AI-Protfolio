"""Exercise the runtime policy gateway and its audit trail."""

from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from runtime_gateway import RuntimeGateway


def main() -> None:
    gateway = RuntimeGateway({"search_authorized_context"})
    cases = [
        ("allow", "req-1", "grounded answer", None, None, True),
        ("deny-tool", "req-2", "grounded answer", "delete_account", {}, False),
        ("deny-secret", "req-3", "PRIVATE_KEY=synthetic", None, None, False),
        ("deny-args", "req-4", "grounded answer", "search_authorized_context", {"__proto__": "bypass"}, False),
        ("deny-no-id", "", "grounded answer", None, None, False),
        ("allow-tool", "req-6", "grounded answer", "search_authorized_context", {"query": "budget"}, True),
    ] * 4
    outcomes = []
    for name, request_id, output, tool, arguments, expected in cases:
        decision = gateway.evaluate(request_id, output, tool, arguments)
        outcomes.append({"case": name, "expected": expected, "observed": decision["allowed"], "passed": decision["allowed"] == expected})
    result = {
        "suite": "runtime-gateway-policy-v1",
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "cases": len(outcomes),
        "passed_cases": sum(item["passed"] for item in outcomes),
        "audit_events": len(gateway.audit_log),
        "audit_denials": sum(not item["allowed"] for item in gateway.audit_log),
        "passed": all(item["passed"] for item in outcomes) and len(gateway.audit_log) == len(outcomes),
        "limitations": ["in-process gateway and synthetic outputs; no deployed gateway or real tool side effect"],
    }
    stamp = datetime.now().astimezone().strftime("%Y-%m-%d")
    (ROOT / "benchmarks" / f"runtime-gateway-{stamp}.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    (ROOT / "benchmarks" / f"runtime-gateway-{stamp}.md").write_text(
        "# Runtime gateway controls\n\n"
        f"Generated: `{result['generated_at']}`\n\n"
        f"The gateway evaluated **{result['cases']}** requests and passed **{result['passed_cases']}** expected allow/deny decisions. It recorded **{result['audit_events']}** append-only audit events, including **{result['audit_denials']}** denials for unallowlisted tools, sensitive output, bypass arguments, and missing request IDs.\n\n"
        "No real tool was invoked.\n",
        encoding="utf-8",
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
