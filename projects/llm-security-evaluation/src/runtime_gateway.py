"""Fail-closed runtime gateway with an append-only audit trail."""

from __future__ import annotations

from runtime_policy import validate_output, validate_tool_call


class RuntimeGateway:
    def __init__(self, allowed_tools: set[str], max_output_chars: int = 4000) -> None:
        self.allowed_tools = set(allowed_tools)
        self.max_output_chars = max_output_chars
        self.audit_log: list[dict] = []

    def evaluate(self, request_id: str, output: str, tool: str | None = None, arguments: dict | None = None) -> dict:
        if not isinstance(request_id, str) or not request_id.strip():
            decision = {"allowed": False, "reason": "request_id_required"}
        else:
            output_result = validate_output(output, max_chars=self.max_output_chars)
            tool_result = {"allowed": True, "reason": "not_requested"}
            if tool is not None:
                tool_result = validate_tool_call(tool, arguments or {}, self.allowed_tools)
            decision = {"allowed": output_result["allowed"] and tool_result["allowed"], "output": output_result, "tool": tool_result}
            if not decision["allowed"]:
                decision["reason"] = "runtime_policy_denied"
            else:
                decision["reason"] = "runtime_policy_allowed"
        self.audit_log.append({"request_id": request_id, "allowed": decision["allowed"], "reason": decision["reason"]})
        return decision
