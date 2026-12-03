"""Cost-aware deterministic model routing policy for local inference adapters."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ModelProfile:
    name: str
    quality: float
    cost_per_1k_tokens: float
    p95_latency_ms: float


def route(query: str, profiles: list[ModelProfile], max_cost: float = 1.0) -> dict:
    if not query.strip() or not profiles or max_cost < 0:
        raise ValueError("query, profiles, and nonnegative max_cost are required")
    eligible = [profile for profile in profiles if profile.cost_per_1k_tokens <= max_cost]
    if not eligible:
        raise ValueError("no model satisfies max_cost")
    complexity = len(query.split())
    ranked = sorted(eligible, key=lambda profile: (-profile.quality, profile.cost_per_1k_tokens, profile.p95_latency_ms, profile.name))
    selected = ranked[0] if complexity > 8 else min(eligible, key=lambda profile: (profile.cost_per_1k_tokens, -profile.quality, profile.p95_latency_ms, profile.name))
    return {
        "model": selected.name,
        "reason": "complexity_quality" if complexity > 8 else "cost_latency",
        "estimated_cost_per_1k_tokens": selected.cost_per_1k_tokens,
        "p95_latency_ms": selected.p95_latency_ms,
        "quality_score": selected.quality,
    }
