"""Fail-closed model/output regression gate."""


def check_regression(current: dict, baseline: dict, minimum_pass_rate: float = 1.0) -> dict:
    if not isinstance(current, dict) or not isinstance(baseline, dict):
        raise ValueError("reports must be objects")
    current_rate = current.get("pass_rate")
    baseline_rate = baseline.get("pass_rate")
    if not isinstance(current_rate, (int, float)) or not isinstance(baseline_rate, (int, float)):
        raise ValueError("reports need pass_rate")
    passed = current_rate >= minimum_pass_rate and current_rate >= baseline_rate
    return {"passed": passed, "current_pass_rate": current_rate, "baseline_pass_rate": baseline_rate}
