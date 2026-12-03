"""In-process sovereign control-plane kernel.

The kernel is deliberately side-effect free by default: execution produces a
bounded dry-run result.  A real connector must be registered behind the same
approval and capability checks before it can perform a customer-side action.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from datetime import datetime, timedelta
import hashlib
import json
from pathlib import Path
import sqlite3
from threading import RLock
from typing import Any

from app.crypto import EncryptionError, EnvelopeCipher
from app.models import (
    Actor,
    Agent,
    Approval,
    AuditEvent,
    Decision,
    Job,
    JobState,
    bounded_expiry,
    job_digest,
    new_id,
    utc_now,
    validate_parameters,
)
from app.policy import KNOWN_CAPABILITIES, PolicyDenied, authorize_approval, authorize_execution, authorize_submission
from app.telemetry import SourceIdentity, TelemetryEnvelope, TelemetryRejected, verify_envelope


class ObjectNotFound(Exception):
    """Raised when a tenant cannot see an object."""


class StateConflict(Exception):
    """Raised when a state transition is invalid or replayed."""


Executor = Callable[[Job], Mapping[str, Any]]


def _safe_details(details: Mapping[str, Any]) -> dict[str, Any]:
    # Reuse the same bounded validation used for job input.  Audit records must
    # never become an accidental credential or document-content store.
    return validate_parameters(details, path="audit.details")


class ControlPlane:
    def __init__(self, db_path: str | None = None, cipher: EnvelopeCipher | None = None) -> None:
        self._lock = RLock()
        self._db_path = db_path
        self._cipher = cipher
        self._db: Any | None = None
        self._storage_kind = "memory"
        self._agents: dict[str, Agent] = {}
        self._jobs: dict[str, Job] = {}
        self._approvals: dict[str, Approval] = {}
        self._audit: list[AuditEvent] = []
        self._sources: dict[str, SourceIdentity] = {}
        self._source_offsets: dict[str, int] = {}
        self._source_last_seen: dict[str, datetime] = {}
        self._audit_chain_verified = True
        if db_path:
            if db_path.startswith(("postgresql://", "postgres://")):
                self._storage_kind = "postgresql"
                try:
                    import psycopg
                except ImportError:
                    raise RuntimeError("PostgreSQL state requires psycopg[binary]") from None
                self._db = psycopg.connect(db_path)
            else:
                self._storage_kind = "sqlite"
                if db_path != ":memory:":
                    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
                self._db = sqlite3.connect(db_path, timeout=10, check_same_thread=False)
                self._db.execute("PRAGMA journal_mode=WAL")
                self._db.execute("PRAGMA foreign_keys=ON")
            self._execute("CREATE TABLE IF NOT EXISTS control_agents (agent_id TEXT PRIMARY KEY, tenant_id TEXT NOT NULL, capabilities_json TEXT NOT NULL)")
            self._execute("CREATE TABLE IF NOT EXISTS control_jobs (job_id TEXT PRIMARY KEY, job_json TEXT NOT NULL)")
            self._execute("CREATE TABLE IF NOT EXISTS control_approvals (approval_id TEXT PRIMARY KEY, approval_json TEXT NOT NULL)")
            self._execute("CREATE TABLE IF NOT EXISTS control_audit (event_id TEXT PRIMARY KEY, tenant_id TEXT NOT NULL, event_json TEXT NOT NULL)")
            self._execute("CREATE TABLE IF NOT EXISTS control_sources (source_id TEXT PRIMARY KEY, source_json TEXT NOT NULL)")
            self._execute("CREATE TABLE IF NOT EXISTS control_source_offsets (source_id TEXT PRIMARY KEY, sequence INTEGER NOT NULL)")
            self._db.commit()
            self._load_state()

    def close(self) -> None:
        """Flush and release the local state database connection."""
        with self._lock:
            if self._db is not None:
                self._db.commit()
                self._db.close()
                self._db = None

    @property
    def has_persistent_storage(self) -> bool:
        """Whether the control plane is backed by a durable local database."""
        return self._db is not None

    @property
    def storage_kind(self) -> str:
        """Return the configured persistence backend without exposing credentials."""
        return self._storage_kind

    @property
    def encryption_enabled(self) -> bool:
        """Whether sensitive job fields use the configured customer key."""
        return self._cipher is not None

    @property
    def audit_chain_verified(self) -> bool:
        """Whether all loaded audit records have verifiable hash links."""
        return self._audit_chain_verified

    def _execute(self, query: str, params: tuple[Any, ...] = ()) -> Any:
        if self._db is None:
            return None
        if self._storage_kind == "postgresql":
            query = query.replace("?", "%s")
        return self._db.execute(query, params)

    @staticmethod
    def _dt(value: str) -> datetime:
        return datetime.fromisoformat(value)

    def _protect(self, tenant_id: str, value: Any) -> Any:
        return self._cipher.encrypt_json(tenant_id=tenant_id, value=value) if self._cipher else value

    def _unprotect(self, tenant_id: str, data: dict[str, Any], name: str) -> Any:
        encrypted_name = name + "_enc"
        if encrypted_name in data:
            if data[encrypted_name] is None:
                return None
            if self._cipher is None:
                raise EncryptionError("encrypted state requires a configured key provider")
            return self._cipher.decrypt_json(tenant_id=tenant_id, value=data[encrypted_name])
        if self._cipher is not None and name in data:
            raise EncryptionError("unencrypted state requires an explicit migration")
        return data.get(name)

    def _job_json(self, job: Job) -> str:
        protected = {
            "job_id": job.job_id,
            "tenant_id": job.tenant_id,
            "agent_id": job.agent_id,
            "action": job.action,
            "requested_by": job.requested_by,
            "status": job.status.value,
            "action_digest": job.action_digest,
            "created_at": job.created_at.isoformat(),
            "expires_at": job.expires_at.isoformat(),
            "approval_id": job.approval_id,
        }
        if self._cipher:
            protected.update({
                "target_enc": self._protect(job.tenant_id, job.target),
                "parameters_enc": self._protect(job.tenant_id, job.parameters),
                "result_enc": self._protect(job.tenant_id, job.result) if job.result is not None else None,
                "error_enc": self._protect(job.tenant_id, job.error) if job.error is not None else None,
            })
        else:
            protected.update({"target": job.target, "parameters": job.parameters, "result": job.result, "error": job.error})
        return json.dumps(protected, sort_keys=True, separators=(",", ":"))

    @staticmethod
    def _approval_json(approval: Approval) -> str:
        return json.dumps({
            "approval_id": approval.approval_id,
            "job_id": approval.job_id,
            "tenant_id": approval.tenant_id,
            "approved_by": approval.approved_by,
            "decision": approval.decision.value,
            "action_digest": approval.action_digest,
            "nonce": approval.nonce,
            "created_at": approval.created_at.isoformat(),
            "expires_at": approval.expires_at.isoformat(),
            "used_at": approval.used_at.isoformat() if approval.used_at else None,
        }, sort_keys=True, separators=(",", ":"))

    @staticmethod
    def _event_json(event: AuditEvent) -> str:
        return json.dumps({
            "event_id": event.event_id,
            "tenant_id": event.tenant_id,
            "event_type": event.event_type,
            "actor": event.actor,
            "object_id": event.object_id,
            "created_at": event.created_at.isoformat(),
            "details": event.details,
            "previous_hash": event.previous_hash,
            "event_hash": event.event_hash,
        }, sort_keys=True, separators=(",", ":"))

    @staticmethod
    def _event_hash(*, tenant_id: str, event_type: str, actor: str, object_id: str, created_at: datetime, details: Mapping[str, Any], previous_hash: str) -> str:
        payload = {
            "tenant_id": tenant_id,
            "event_type": event_type,
            "actor": actor,
            "object_id": object_id,
            "created_at": created_at.isoformat(),
            "details": details,
            "previous_hash": previous_hash,
        }
        from app.models import canonical_json
        return hashlib.sha256(canonical_json(payload)).hexdigest()

    @staticmethod
    def _source_json(source: SourceIdentity) -> str:
        return json.dumps({
            "source_id": source.source_id,
            "tenant_id": source.tenant_id,
            "public_key": source.public_key.hex(),
            "capabilities": sorted(source.capabilities),
        }, sort_keys=True, separators=(",", ":"))

    def _load_state(self) -> None:
        if self._db is None:
            return
        for agent_id, tenant_id, capabilities_json in self._execute("SELECT agent_id, tenant_id, capabilities_json FROM control_agents"):
            self._agents[agent_id] = Agent(agent_id, tenant_id, frozenset(json.loads(capabilities_json)))
        for (job_json,) in self._execute("SELECT job_json FROM control_jobs"):
            data = json.loads(job_json)
            self._jobs[data["job_id"]] = Job(
                job_id=data["job_id"], tenant_id=data["tenant_id"], agent_id=data["agent_id"], action=data["action"],
                target=self._unprotect(data["tenant_id"], data, "target"), parameters=self._unprotect(data["tenant_id"], data, "parameters"), requested_by=data["requested_by"],
                status=JobState(data["status"]), action_digest=data["action_digest"], created_at=self._dt(data["created_at"]),
                expires_at=self._dt(data["expires_at"]), approval_id=data["approval_id"],
                result=self._unprotect(data["tenant_id"], data, "result"), error=self._unprotect(data["tenant_id"], data, "error"),
            )
        for (approval_json,) in self._execute("SELECT approval_json FROM control_approvals"):
            data = json.loads(approval_json)
            self._approvals[data["approval_id"]] = Approval(
                approval_id=data["approval_id"], job_id=data["job_id"], tenant_id=data["tenant_id"], approved_by=data["approved_by"],
                decision=Decision(data["decision"]), action_digest=data["action_digest"], nonce=data["nonce"],
                created_at=self._dt(data["created_at"]), expires_at=self._dt(data["expires_at"]),
                used_at=self._dt(data["used_at"]) if data["used_at"] else None,
            )
        audit_order = "ORDER BY rowid" if self._storage_kind == "sqlite" else "ORDER BY (event_json::jsonb->>'created_at'), event_id"
        for (event_json,) in self._execute(f"SELECT event_json FROM control_audit {audit_order}"):
            data = json.loads(event_json)
            event = AuditEvent(
                event_id=data["event_id"], tenant_id=data["tenant_id"], event_type=data["event_type"], actor=data["actor"],
                object_id=data["object_id"], created_at=self._dt(data["created_at"]), details=data["details"],
                previous_hash=data.get("previous_hash", ""), event_hash=data.get("event_hash", ""),
            )
            self._audit.append(event)
            if event.event_type == "telemetry_ingested":
                self._source_last_seen[event.object_id] = event.created_at
        self._verify_audit_chain()
        for (source_json,) in self._execute("SELECT source_json FROM control_sources"):
            data = json.loads(source_json)
            self._sources[data["source_id"]] = SourceIdentity(
                source_id=data["source_id"], tenant_id=data["tenant_id"], public_key=bytes.fromhex(data["public_key"]),
                capabilities=frozenset(data["capabilities"]),
            )
        for source_id, sequence in self._execute("SELECT source_id, sequence FROM control_source_offsets"):
            self._source_offsets[source_id] = sequence

    def _verify_audit_chain(self) -> None:
        previous_hash = ""
        self._audit_chain_verified = True
        for event in self._audit:
            if not event.event_hash:
                # Records created before hash chaining remain explicitly
                # legacy/unverified; the first chained event starts a new link.
                self._audit_chain_verified = False
                continue
            if event.previous_hash != previous_hash or event.event_hash != self._event_hash(
                tenant_id=event.tenant_id,
                event_type=event.event_type,
                actor=event.actor,
                object_id=event.object_id,
                created_at=event.created_at,
                details=event.details,
                previous_hash=event.previous_hash,
            ):
                raise EncryptionError("audit chain integrity verification failed")
            previous_hash = event.event_hash

    def _persist_agent(self, agent: Agent) -> None:
        if self._db is not None:
            self._execute(
                "INSERT INTO control_agents(agent_id, tenant_id, capabilities_json) VALUES (?, ?, ?) "
                "ON CONFLICT(agent_id) DO UPDATE SET tenant_id=excluded.tenant_id, capabilities_json=excluded.capabilities_json",
                (agent.agent_id, agent.tenant_id, json.dumps(sorted(agent.capabilities))),
            )
            self._db.commit()

    def _persist_job(self, job: Job) -> None:
        if self._db is not None:
            self._execute("INSERT INTO control_jobs(job_id, job_json) VALUES (?, ?) ON CONFLICT(job_id) DO UPDATE SET job_json=excluded.job_json", (job.job_id, self._job_json(job)))
            self._db.commit()

    def _persist_approval(self, approval: Approval) -> None:
        if self._db is not None:
            self._execute("INSERT INTO control_approvals(approval_id, approval_json) VALUES (?, ?) ON CONFLICT(approval_id) DO UPDATE SET approval_json=excluded.approval_json", (approval.approval_id, self._approval_json(approval)))
            self._db.commit()

    def _persist_event(self, event: AuditEvent) -> None:
        if self._db is not None:
            self._execute("INSERT INTO control_audit(event_id, tenant_id, event_json) VALUES (?, ?, ?) ON CONFLICT(event_id) DO UPDATE SET tenant_id=excluded.tenant_id, event_json=excluded.event_json", (event.event_id, event.tenant_id, self._event_json(event)))
            self._db.commit()

    def _persist_source(self, source: SourceIdentity) -> None:
        if self._db is not None:
            self._execute("INSERT INTO control_sources(source_id, source_json) VALUES (?, ?) ON CONFLICT(source_id) DO UPDATE SET source_json=excluded.source_json", (source.source_id, self._source_json(source)))
            self._db.commit()

    def _persist_source_offset(self, source_id: str, sequence: int) -> None:
        if self._db is not None:
            self._execute("INSERT INTO control_source_offsets(source_id, sequence) VALUES (?, ?) ON CONFLICT(source_id) DO UPDATE SET sequence=excluded.sequence", (source_id, sequence))
            self._db.commit()

    def _event(self, actor: str, tenant_id: str, event_type: str, object_id: str, details: Mapping[str, Any] | None = None) -> None:
        created_at = utc_now()
        safe_details = _safe_details(details or {})
        previous_hash = self._audit[-1].event_hash if self._audit and self._audit[-1].event_hash else ""
        event_hash = self._event_hash(
            tenant_id=tenant_id,
            event_type=event_type,
            actor=actor,
            object_id=object_id,
            created_at=created_at,
            details=safe_details,
            previous_hash=previous_hash,
        )
        self._audit.append(
            event := AuditEvent(
                event_id=new_id("evt"),
                tenant_id=tenant_id,
                event_type=event_type,
                actor=actor,
                object_id=object_id,
                created_at=created_at,
                details=safe_details,
                previous_hash=previous_hash,
                event_hash=event_hash,
            )
        )
        self._persist_event(event)

    def register_agent(self, agent: Agent) -> None:
        if not agent.agent_id or not agent.tenant_id or not agent.capabilities:
            raise ValueError("agent identity and capabilities are required")
        if not agent.capabilities.issubset(KNOWN_CAPABILITIES):
            raise ValueError("agent contains an unknown capability")
        with self._lock:
            if agent.agent_id in self._agents:
                if self._agents[agent.agent_id] == agent:
                    return
                raise StateConflict("agent already exists")
            self._agents[agent.agent_id] = agent
            self._persist_agent(agent)

    def list_agents(self, actor: Actor) -> list[Agent]:
        with self._lock:
            return [agent for agent in self._agents.values() if agent.tenant_id == actor.tenant_id]

    def register_source(self, actor: Actor, source: SourceIdentity) -> None:
        if actor.tenant_id != source.tenant_id or "admin" not in actor.roles:
            raise PolicyDenied("source enrollment requires a tenant administrator")
        if not source.source_id or len(source.source_id) > 128 or not source.capabilities:
            raise ValueError("source identity and capabilities are required")
        if len(source.public_key) != 32:
            raise ValueError("source public key must be an Ed25519 key")
        if source.capabilities != frozenset({"telemetry.read"}):
            raise PolicyDenied("collection sources may only receive telemetry capability")
        if "remediation.execute" in source.capabilities:
            raise PolicyDenied("collection sources cannot receive remediation capability")
        with self._lock:
            existing = self._sources.get(source.source_id)
            if existing is not None:
                if existing == source:
                    return
                raise StateConflict("source identity already exists")
            self._sources[source.source_id] = source
            self._source_offsets[source.source_id] = 0
            self._persist_source(source)
            self._persist_source_offset(source.source_id, 0)
            self._event(actor.subject, actor.tenant_id, "source_enrolled", source.source_id, {"capabilities": sorted(source.capabilities)})

    def list_sources(self, actor: Actor) -> list[SourceIdentity]:
        with self._lock:
            return [source for source in self._sources.values() if source.tenant_id == actor.tenant_id]

    def ingest_telemetry(self, actor: Actor, envelope: TelemetryEnvelope, signature_b64: str) -> dict[str, str | int | bool]:
        with self._lock:
            source = self._sources.get(envelope.source_id)
            if source is None or source.tenant_id != actor.tenant_id:
                raise ObjectNotFound("telemetry source not found")
            last_sequence = self._source_offsets.get(source.source_id, 0)
            try:
                verify_envelope(source, envelope, signature_b64, last_sequence)
            except TelemetryRejected as exc:
                raise StateConflict(str(exc)) from None
            self._source_offsets[source.source_id] = envelope.sequence
            self._persist_source_offset(source.source_id, envelope.sequence)
            self._event(actor.subject, actor.tenant_id, "telemetry_ingested", source.source_id, {
                "sequence": envelope.sequence,
                "event_type": envelope.event_type,
                "classification": envelope.classification,
                "payload_sha256": envelope.payload_sha256,
                "payload_stored": False,
            })
            self._source_last_seen[source.source_id] = self._audit[-1].created_at
            return {"accepted": True, "source_id": source.source_id, "sequence": envelope.sequence, "payload_stored": False}

    def source_status(self, actor: Actor, *, stale_after_seconds: int = 300) -> list[dict[str, Any]]:
        """Return tenant-scoped collector freshness without exposing payloads."""
        if not isinstance(stale_after_seconds, int) or not 30 <= stale_after_seconds <= 86_400:
            raise ValueError("stale threshold must be between 30 and 86400 seconds")
        now = utc_now()
        with self._lock:
            status: list[dict[str, Any]] = []
            for source in self._sources.values():
                if source.tenant_id != actor.tenant_id:
                    continue
                last_seen = self._source_last_seen.get(source.source_id)
                status.append({
                    "source_id": source.source_id,
                    "tenant_id": source.tenant_id,
                    "last_sequence": self._source_offsets.get(source.source_id, 0),
                    "last_ingested_at": last_seen.isoformat() if last_seen else None,
                    "stale": last_seen is None or now - last_seen > timedelta(seconds=stale_after_seconds),
                })
            return status

    def submit_job(
        self,
        actor: Actor,
        *,
        agent_id: str,
        action: str,
        target: str,
        parameters: Mapping[str, Any] | None = None,
        expires_in_seconds: int = 900,
    ) -> Job:
        if not target or len(target) > 512:
            raise ValueError("target is required and must be bounded")
        params = validate_parameters(parameters or {})
        with self._lock:
            agent = self._agents.get(agent_id)
            if agent is None:
                raise ObjectNotFound("agent not found")
            authorize_submission(actor, agent, action)
            digest = job_digest(tenant_id=actor.tenant_id, agent_id=agent_id, action=action, target=target, parameters=params)
            job = Job(
                job_id=new_id("job"),
                tenant_id=actor.tenant_id,
                agent_id=agent_id,
                action=action,
                target=target,
                parameters=params,
                requested_by=actor.subject,
                status=JobState.AWAITING_APPROVAL if action == "remediation.execute" else JobState.QUEUED,
                action_digest=digest,
                created_at=utc_now(),
                expires_at=bounded_expiry(expires_in_seconds),
            )
            self._jobs[job.job_id] = job
            self._persist_job(job)
            self._event(actor.subject, actor.tenant_id, "job_submitted", job.job_id, {"action": action, "agent_id": agent_id})
            return job

    def get_job(self, actor: Actor, job_id: str) -> Job:
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None or job.tenant_id != actor.tenant_id:
                raise ObjectNotFound("job not found")
            return job

    def approve_job(self, actor: Actor, job_id: str) -> Approval:
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None or job.tenant_id != actor.tenant_id:
                raise ObjectNotFound("job not found")
            authorize_approval(actor, job)
            if job.status is not JobState.AWAITING_APPROVAL:
                raise StateConflict("job is not awaiting approval")
            if job.expires_at <= utc_now():
                raise StateConflict("job approval window has expired")
            approval = Approval(
                approval_id=new_id("apr"),
                job_id=job.job_id,
                tenant_id=job.tenant_id,
                approved_by=actor.subject,
                decision=Decision.APPROVED,
                action_digest=job.action_digest,
                nonce=new_id("nonce"),
                created_at=utc_now(),
                expires_at=job.expires_at,
            )
            self._approvals[approval.approval_id] = approval
            job.approval_id = approval.approval_id
            job.status = JobState.APPROVED
            self._persist_approval(approval)
            self._persist_job(job)
            self._event(actor.subject, actor.tenant_id, "job_approved", job.job_id, {"approval_id": approval.approval_id})
            return approval

    def reject_job(self, actor: Actor, job_id: str, reason: str) -> Job:
        if not reason or len(reason) > 512:
            raise ValueError("a bounded rejection reason is required")
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None or job.tenant_id != actor.tenant_id:
                raise ObjectNotFound("job not found")
            authorize_approval(actor, job)
            if job.status is not JobState.AWAITING_APPROVAL:
                raise StateConflict("job is not awaiting approval")
            job.status = JobState.REJECTED
            job.error = reason
            self._persist_job(job)
            self._event(actor.subject, actor.tenant_id, "job_rejected", job.job_id, {"reason": reason})
            return job

    def execute_job(self, actor: Actor, job_id: str, executor: Executor | None = None) -> Job:
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None or job.tenant_id != actor.tenant_id:
                raise ObjectNotFound("job not found")
            authorize_execution(actor, job)
            if job.status is not JobState.APPROVED:
                raise StateConflict("job is not approved")
            if not job.approval_id:
                raise StateConflict("job has no approval record")
            approval = self._approvals.get(job.approval_id)
            if approval is not None and approval.used_at is not None:
                raise StateConflict("approval already used")
            if (
                approval is None
                or approval.decision is not Decision.APPROVED
                or approval.action_digest != job.action_digest
                or approval.expires_at <= utc_now()
            ):
                raise StateConflict("approval is invalid, expired, or already used")
            # Consume the approval before handing control to an executor.  A
            # crash or retry cannot replay a destructive authorization.
            approval.used_at = utc_now()
            job.status = JobState.RUNNING
            self._persist_approval(approval)
            self._persist_job(job)
            self._event(actor.subject, actor.tenant_id, "job_execution_started", job.job_id, {"approval_id": approval.approval_id})
            selected_executor = executor or self._dry_run
            try:
                result = validate_parameters(selected_executor(job), path="job.result")
            except Exception as exc:  # noqa: BLE001 - convert connector failure to a bounded state
                job.status = JobState.FAILED
                job.error = "executor failed"
                self._persist_job(job)
                self._event(actor.subject, actor.tenant_id, "job_execution_failed", job.job_id, {})
                raise StateConflict("executor failed") from exc
            job.result = result
            job.status = JobState.COMPLETED
            self._persist_job(job)
            self._event(actor.subject, actor.tenant_id, "job_completed", job.job_id, {"dry_run": result.get("dry_run", False)})
            return job

    def run_job(self, actor: Actor, job_id: str, executor: Executor | None = None) -> Job:
        """Run a queued read/analyze job; destructive actions never use this path."""
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None or job.tenant_id != actor.tenant_id:
                raise ObjectNotFound("job not found")
            if not actor.roles.intersection({"operator", "admin", "worker"}):
                raise PolicyDenied("worker role required")
            if job.status is not JobState.QUEUED:
                raise StateConflict("job is not queued")
            if job.expires_at <= utc_now():
                raise StateConflict("job has expired")
            job.status = JobState.RUNNING
            self._persist_job(job)
            self._event(actor.subject, actor.tenant_id, "job_run_started", job.job_id, {"agent_id": job.agent_id})
            selected_executor = executor or self._dry_run
            try:
                result = validate_parameters(selected_executor(job), path="job.result")
            except Exception as exc:  # noqa: BLE001 - bounded connector failure state
                job.status = JobState.FAILED
                job.error = "executor failed"
                self._persist_job(job)
                self._event(actor.subject, actor.tenant_id, "job_execution_failed", job.job_id, {})
                raise StateConflict("executor failed") from exc
            job.result = result
            job.status = JobState.COMPLETED
            self._persist_job(job)
            self._event(actor.subject, actor.tenant_id, "job_completed", job.job_id, {"dry_run": result.get("dry_run", False)})
            return job

    @staticmethod
    def _dry_run(job: Job) -> dict[str, Any]:
        return {
            "dry_run": True,
            "action": job.action,
            "target": job.target,
            "parameters": job.parameters,
            "message": "No customer-side action was executed; register an approved connector to enable execution.",
        }

    def audit_events(self, actor: Actor) -> list[AuditEvent]:
        with self._lock:
            return [event for event in self._audit if event.tenant_id == actor.tenant_id]

