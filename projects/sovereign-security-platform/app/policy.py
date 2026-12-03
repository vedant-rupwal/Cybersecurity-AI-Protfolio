"""Fail-closed authorization for jobs, agents, and approvals."""

from __future__ import annotations

from dataclasses import dataclass

from app.models import Actor, Agent, Job


class PolicyDenied(Exception):
    """Raised when a control-plane policy denies an operation."""


READ_ACTIONS = frozenset({"telemetry.collect", "finding.analyze", "model.infer", "remediation.propose"})
DESTRUCTIVE_ACTIONS = frozenset({"remediation.execute"})
ACTION_CAPABILITIES = {
    "telemetry.collect": "telemetry.read",
    "finding.analyze": "finding.analyze",
    "model.infer": "model.infer",
    "remediation.propose": "remediation.propose",
    "remediation.execute": "remediation.execute",
}
KNOWN_CAPABILITIES = frozenset(ACTION_CAPABILITIES.values())


def required_capability(action: str) -> str:
    try:
        return ACTION_CAPABILITIES[action]
    except KeyError:
        raise PolicyDenied("action is not registered") from None


def authorize_submission(actor: Actor, agent: Agent, action: str) -> None:
    if actor.tenant_id != agent.tenant_id:
        raise PolicyDenied("tenant boundary violation")
    if required_capability(action) not in agent.capabilities:
        raise PolicyDenied("agent lacks the required capability")
    if not actor.roles.intersection({"operator", "analyst", "admin"}):
        raise PolicyDenied("operator role required")
    if action in DESTRUCTIVE_ACTIONS and not actor.roles.intersection({"operator", "admin"}):
        raise PolicyDenied("remediation operator role required")


def authorize_approval(actor: Actor, job: Job) -> None:
    if actor.tenant_id != job.tenant_id:
        raise PolicyDenied("tenant boundary violation")
    if not actor.roles.intersection({"approver", "admin"}):
        raise PolicyDenied("approver role required")
    if actor.subject == job.requested_by:
        raise PolicyDenied("requester cannot approve the same job")


def authorize_execution(actor: Actor, job: Job) -> None:
    if actor.tenant_id != job.tenant_id:
        raise PolicyDenied("tenant boundary violation")
    if not actor.roles.intersection({"remediator", "admin"}):
        raise PolicyDenied("remediator role required")

