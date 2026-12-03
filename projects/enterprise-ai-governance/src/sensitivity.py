"""Sensitivity analysis for the illustrative governance optimization model."""

from risk_model import Control, select_controls


def sensitivity(
    probabilities: list[float],
    incident_losses: list[float],
    budget: float = 20_000,
) -> list[dict]:
    if not probabilities or not incident_losses:
        raise ValueError("at least one probability and loss are required")
    controls = [
        Control("Identity hardening", 12_000, 0.25),
        Control("Monitoring", 7_000, 0.15),
    ]
    rows = []
    for probability in probabilities:
        for loss in incident_losses:
            result = select_controls(controls, budget, probability, loss)
            rows.append({
                "incident_probability": probability,
                "incident_loss": loss,
                "selected_controls": result["controls"],
                "annual_cost": result["annual_cost"],
                "expected_loss": round(result["expected_loss"], 2),
                "net_annual_benefit": round(result["net_annual_benefit"], 2),
            })
    return rows
