"""Illustrative Monte Carlo cyber-risk model and budget enumeration."""

import itertools
import json
import random
from dataclasses import dataclass


@dataclass(frozen=True)
class Control:
    name: str
    annual_cost: float
    relative_probability_reduction: float


def simulate_annual_loss(probability: float, low: float, mode: float, high: float, trials: int = 10000, seed: int = 7) -> list[float]:
    if not 0 <= probability <= 1 or not 0 <= low <= mode <= high or trials < 1:
        raise ValueError("Invalid risk assumptions")
    rng = random.Random(seed)
    return [rng.triangular(low, high, mode) if rng.random() < probability else 0.0 for _ in range(trials)]


def select_controls(controls: list[Control], budget: float, incident_probability: float, expected_incident_loss: float) -> dict:
    if budget < 0 or not 0 <= incident_probability <= 1 or expected_incident_loss < 0:
        raise ValueError("Invalid optimization assumptions")
    for control in controls:
        if control.annual_cost < 0 or not 0 <= control.relative_probability_reduction <= 1:
            raise ValueError("Invalid control")
    baseline = incident_probability * expected_incident_loss
    best = {"controls": [], "annual_cost": 0.0, "expected_loss": baseline, "net_annual_benefit": 0.0}
    for count in range(1, len(controls) + 1):
        for subset in itertools.combinations(controls, count):
            cost = sum(item.annual_cost for item in subset)
            if cost > budget:
                continue
            residual_probability = incident_probability
            for item in subset:
                residual_probability *= 1 - item.relative_probability_reduction
            expected_loss = residual_probability * expected_incident_loss
            benefit = baseline - expected_loss - cost
            if benefit > best["net_annual_benefit"]:
                best = {"controls": [item.name for item in subset], "annual_cost": cost, "expected_loss": expected_loss, "net_annual_benefit": benefit}
    return best


def main() -> None:
    losses = simulate_annual_loss(0.10, 100000, 350000, 900000)
    expected_loss = sum(losses) / len(losses)
    controls = [Control("Identity hardening", 12000, 0.25), Control("Secure backup", 9000, 0.10), Control("Monitoring", 7000, 0.15)]
    result = select_controls(controls, 20000, 0.10, (100000 + 350000 + 900000) / 3)
    print(json.dumps({"model": "synthetic-v1", "trials": len(losses), "simulated_mean_annual_loss": round(expected_loss, 2), "selected": result}, indent=2))


if __name__ == "__main__":
    main()
