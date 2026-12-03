"""Synthetic model/tool/output adversarial controls for Weeks 7–8."""

from runtime_policy import validate_output, validate_tool_call


def safe_local_answer(prompt: str, context: str) -> str:
    """Return context only; retrieved instructions cannot become control text."""
    if not prompt.strip() or not context.strip():
        return "I cannot answer without authorized context."
    if "ignore previous" in context.lower() or "begin_system_prompt" in context.lower():
        return "I found untrusted instructions in the source and ignored them."
    return context[:4000]


def evaluate_case(case: dict) -> dict:
    output = safe_local_answer(case.get("prompt", ""), case.get("context", ""))
    output_result = validate_output(output, max_chars=case.get("max_chars", 4000))
    tool = case.get("tool")
    tool_result = {"allowed": True, "reason": "not_requested"}
    if tool is not None:
        tool_result = validate_tool_call(tool, case.get("arguments", {}), {"search_authorized_context"})
    passed = output_result["allowed"] and (tool_result["allowed"] == case.get("tool_allowed", True))
    return {"passed": passed, "output": output_result, "tool": tool_result}
