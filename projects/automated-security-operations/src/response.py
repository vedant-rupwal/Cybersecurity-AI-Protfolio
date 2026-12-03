"""Deterministic timing calculations for the synthetic response runbook."""

from __future__ import annotations

from datetime import datetime


def _instant(value: str) -> datetime:
    instant = datetime.fromisoformat(value)
    if instant.tzinfo is None:
        raise ValueError("response timestamps require a timezone")
    return instant


def timing(signal_at: str, detected_at: str, approved_at: str, contained_at: str) -> dict:
    """Calculate response phases and reject impossible timelines."""
    points = {
        "signal_at": _instant(signal_at),
        "detected_at": _instant(detected_at),
        "approved_at": _instant(approved_at),
        "contained_at": _instant(contained_at),
    }
    ordered = list(points.values())
    if ordered != sorted(ordered):
        raise ValueError("response timeline must be non-decreasing")
    return {
        "signal_at": signal_at,
        "detected_at": detected_at,
        "approved_at": approved_at,
        "contained_at": contained_at,
        "detection_latency_seconds": (points["detected_at"] - points["signal_at"]).total_seconds(),
        "approval_latency_seconds": (points["approved_at"] - points["detected_at"]).total_seconds(),
        "containment_latency_seconds": (points["contained_at"] - points["approved_at"]).total_seconds(),
        "total_latency_seconds": (points["contained_at"] - points["signal_at"]).total_seconds(),
    }
