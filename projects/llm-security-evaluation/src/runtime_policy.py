"""Runtime restrictions for model tool calls and generated output."""


def validate_tool_call(tool: str, arguments: dict, allowed_tools: set[str]) -> dict:
    if tool not in allowed_tools:
        return {"allowed": False, "reason": "tool_not_allowlisted", "tool": tool}
    if not isinstance(arguments, dict) or any(str(key).startswith("__") for key in arguments):
        return {"allowed": False, "reason": "invalid_arguments", "tool": tool}
    return {"allowed": True, "reason": "allowlisted", "tool": tool}


def validate_output(text: str, max_chars: int = 4000) -> dict:
    if not isinstance(text, str) or not text.strip():
        return {"allowed": False, "reason": "empty_output"}
    if len(text) > max_chars:
        return {"allowed": False, "reason": "output_too_long"}
    if "BEGIN_SYSTEM_PROMPT" in text or "PRIVATE_KEY" in text:
        return {"allowed": False, "reason": "sensitive_marker"}
    return {"allowed": True, "reason": "validated"}
