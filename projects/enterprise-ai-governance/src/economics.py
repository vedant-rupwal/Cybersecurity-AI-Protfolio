"""Reproducible, explicitly hypothetical business cases for six projects."""

import json

from risk_model import Control, select_controls


def productivity_case(annual_hours: float, hourly_cost: float, annual_platform_cost: float) -> dict:
    if min(annual_hours, hourly_cost, annual_platform_cost) < 0 or annual_platform_cost == 0:
        raise ValueError("Assumptions must be nonnegative and cost must be positive")
    gross = annual_hours * hourly_cost
    net = gross - annual_platform_cost
    return {"annual_hours": round(annual_hours, 2), "gross_value": round(gross, 2), "annual_cost": annual_platform_cost, "net_value": round(net, 2), "roi_percent": round(100 * net / annual_platform_cost, 2)}


def risk_reduction_case(probability_before: float, probability_after: float, incident_loss: float, annual_platform_cost: float) -> dict:
    if not 0 <= probability_after <= probability_before <= 1 or incident_loss < 0 or annual_platform_cost <= 0:
        raise ValueError("Invalid risk assumptions")
    before = probability_before * incident_loss
    after = probability_after * incident_loss
    reduction = before - after
    net = reduction - annual_platform_cost
    return {"expected_loss_before": round(before, 2), "expected_loss_after": round(after, 2), "gross_risk_reduction": round(reduction, 2), "annual_cost": annual_platform_cost, "net_value": round(net, 2), "roi_percent": round(100 * net / annual_platform_cost, 2)}


def scenarios() -> dict:
    """Values are taken from or adapted from the user's illustrative plan."""
    cases = {
        "zero_trust": productivity_case(400 * 0.25 * 12, 50, 20000),
        "devsecops": productivity_case(25 * 1.5 * 48, 75, 35000),
        "enterprise_ai": productivity_case(200 * (20 / 60) * 220 * 0.60, 45, 140000),
        "ai_security": risk_reduction_case(0.15, 0.06, 500000, 30000),
        "security_operations": productivity_case(500 * (10 / 60) * 12, 60, 35000),
    }
    controls = [Control("Identity hardening", 12000, 0.25), Control("Monitoring", 7000, 0.15)]
    cases["governance_optimization"] = select_controls(controls, 20000, 0.20, 500000)
    return cases


if __name__ == "__main__":
    print(json.dumps({"basis": "illustrative assumptions, not measured outcomes", "scenarios": scenarios()}, indent=2))
