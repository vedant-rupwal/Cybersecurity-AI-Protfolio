from __future__ import annotations

import base64
import gzip
import hashlib
import json
import sqlite3
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from app.auth import mint_bootstrap_token, verify_bootstrap_token
from app.control_plane import ControlPlane, StateConflict
from app.egress import EgressPolicy
from app.models import Actor, Agent, JobState
from app.updates import UpdateManifest, UpdateRejected, verify_signed_update
from app.telemetry import SourceIdentity, TelemetryEnvelope, verify_envelope
from app.inference import InferenceRejected, LocalInferenceGateway, ModelProfile
from app.oidc import validate_provider_urls
from fastapi import HTTPException
from app.connectors import CollectionBatch, CollectionRecord, CollectionRequest, ConnectorRegistry, ConnectorRejected, ConnectorSpec, LocalLineConnector
from app.sandbox import SandboxRejected, SandboxPlan, ToolCatalog, ToolSpec
from app.crypto import EncryptionError, EnvelopeCipher, LocalDerivedKeyProvider


OPERATOR = Actor("operator-1", "tenant-a", frozenset({"operator"}))
APPROVER = Actor("approver-1", "tenant-a", frozenset({"approver"}))
REMEDIATOR = Actor("remediator-1", "tenant-a", frozenset({"remediator"}))


def plane() -> ControlPlane:
    value = ControlPlane()
    value.register_agent(Agent("analysis", "tenant-a", frozenset({"finding.analyze"})))
    value.register_agent(Agent("remediation", "tenant-a", frozenset({"remediation.execute"})))
    return value


def test_read_job_is_queued_and_cross_tenant_agent_is_denied() -> None:
    value = plane()
    job = value.submit_job(OPERATOR, agent_id="analysis", action="finding.analyze", target="repo:demo")
    assert job.status is JobState.QUEUED
    completed = value.run_job(OPERATOR, job.job_id)
    assert completed.status is JobState.COMPLETED
    assert completed.result and completed.result["dry_run"] is True
    with pytest.raises(Exception, match="tenant boundary"):
        value.submit_job(Actor("other", "tenant-b", frozenset({"operator"})), agent_id="analysis", action="finding.analyze", target="repo:demo")


def test_destructive_job_requires_separate_approval_and_replay_is_denied() -> None:
    value = plane()
    job = value.submit_job(OPERATOR, agent_id="remediation", action="remediation.execute", target="account:demo")
    assert job.status is JobState.AWAITING_APPROVAL
    with pytest.raises(Exception, match="approved"):
        value.execute_job(REMEDIATOR, job.job_id)
    with pytest.raises(Exception, match="cannot approve"):
        value.approve_job(Actor("operator-1", "tenant-a", frozenset({"approver"})), job.job_id)
    approval = value.approve_job(APPROVER, job.job_id)
    assert approval.action_digest == job.action_digest
    completed = value.execute_job(REMEDIATOR, job.job_id)
    assert completed.status is JobState.COMPLETED
    assert completed.result and completed.result["dry_run"] is True
    with pytest.raises(StateConflict, match="invalid|already used|approved"):
        value.execute_job(REMEDIATOR, job.job_id)


def test_audit_details_cannot_store_credentials() -> None:
    value = plane()
    with pytest.raises(ValueError, match="credential"):
        value.submit_job(OPERATOR, agent_id="analysis", action="finding.analyze", target="repo:demo", parameters={"api_token": "no"})


def test_egress_defaults_to_deny_and_requires_exact_allowlist() -> None:
    policy = EgressPolicy()
    assert not policy.allows("https://updates.example.invalid/bundle")
    approved = EgressPolicy(frozenset({"updates.example.invalid"}))
    assert approved.allows("https://updates.example.invalid/bundle")
    assert not approved.allows("https://updates.example.invalid:8443/bundle")
    assert not approved.allows("https://evil.example.invalid/bundle")
    assert not approved.allows("http://updates.example.invalid/bundle")
    assert not approved.allows("https://updates.example.invalid@evil.example.invalid/bundle")


def test_control_plane_state_survives_process_restart(tmp_path) -> None:
    database = str(tmp_path / "state.sqlite3")
    first = ControlPlane(database)
    first.register_agent(Agent("analysis", "tenant-a", frozenset({"finding.analyze"})))
    created = first.submit_job(OPERATOR, agent_id="analysis", action="finding.analyze", target="repo:demo")
    first.close()
    second = ControlPlane(database)
    restored = second.get_job(OPERATOR, created.job_id)
    assert restored.action_digest == created.action_digest
    assert restored.status is JobState.QUEUED
    assert any(event.event_type == "job_submitted" for event in second.audit_events(OPERATOR))
    second.close()


def test_bootstrap_token_is_signed_and_expiry_is_enforced() -> None:
    secret = "s" * 32
    token = mint_bootstrap_token(subject="operator-1", tenant_id="tenant-a", roles={"operator"}, secret=secret, now=100)
    assert verify_bootstrap_token(token, secret, now=101).subject == "operator-1"
    encoded, signature_b64 = token.split(".", 1)
    signature = bytearray(base64.urlsafe_b64decode(signature_b64 + "=" * (-len(signature_b64) % 4)))
    signature[0] ^= 0x01
    tampered_token = encoded + "." + base64.urlsafe_b64encode(signature).rstrip(b"=").decode("ascii")
    with pytest.raises(Exception, match="invalid"):
        verify_bootstrap_token(tampered_token, secret, now=101)
    with pytest.raises(Exception, match="invalid"):
        verify_bootstrap_token(token, secret, now=1000)


def test_signed_update_requires_trusted_key_and_matching_artifact() -> None:
    artifact = b"signed local model bundle"
    private = Ed25519PrivateKey.generate()
    public = private.public_key().public_bytes_raw()
    now = datetime.now(timezone.utc)
    manifest = UpdateManifest(
        package_id="demo-model",
        version="1.0.0",
        kind="model",
        artifact_sha256=hashlib.sha256(artifact).hexdigest(),
        artifact_size=len(artifact),
        issued_at=(now - timedelta(minutes=1)).isoformat(),
        expires_at=(now + timedelta(minutes=10)).isoformat(),
        key_id="release-2026",
    )
    signature = base64.b64encode(private.sign(manifest.canonical_bytes() + artifact)).decode("ascii")
    verify_signed_update(manifest, signature, artifact, {"release-2026": public}, now=now)
    with pytest.raises(UpdateRejected, match="size|digest"):
        verify_signed_update(manifest, signature, b"tampered", {"release-2026": public}, now=now)


def test_signed_telemetry_is_metadata_only_and_replay_protected() -> None:
    value = plane()
    private = Ed25519PrivateKey.generate()
    public = private.public_key().public_bytes_raw()
    admin = Actor("admin-1", "tenant-a", frozenset({"admin"}))
    value.register_source(admin, SourceIdentity("collector-1", "tenant-a", public, frozenset({"telemetry.read"})))
    envelope = TelemetryEnvelope("collector-1", 1, "auth.failure", "2026-12-03T00:00:00Z", "internal", "a" * 64)
    signature = base64.b64encode(private.sign(envelope.canonical_bytes())).decode("ascii")
    accepted = value.ingest_telemetry(admin, envelope, signature)
    assert accepted == {"accepted": True, "source_id": "collector-1", "sequence": 1, "payload_stored": False}
    source_status = value.source_status(OPERATOR, stale_after_seconds=30)
    assert source_status[0]["last_sequence"] == 1
    assert source_status[0]["last_ingested_at"]
    assert source_status[0]["stale"] is False
    with pytest.raises(StateConflict, match="replay"):
        value.ingest_telemetry(admin, envelope, signature)
    tampered = TelemetryEnvelope("collector-1", 2, "auth.failure", envelope.observed_at, envelope.classification, "b" * 64)
    with pytest.raises(StateConflict, match="signature"):
        value.ingest_telemetry(admin, tampered, signature)


def test_local_inference_requires_a_pinned_model_and_backend() -> None:
    profile = ModelProfile("local-security-model", "c" * 64)
    gateway = LocalInferenceGateway()
    gateway.register_model(profile)
    with pytest.raises(InferenceRejected, match="backend"):
        gateway.generate(model_id=profile.model_id, prompt="analyze", context_refs=["finding:1"], classification="internal")

    class StubBackend:
        def generate(self, *, model_id: str, prompt: str, context_refs: list[str] | tuple[str, ...]) -> str:
            return "advisory only"

    gateway = LocalInferenceGateway(StubBackend())
    gateway.register_model(profile)
    result = gateway.generate(model_id=profile.model_id, prompt="analyze", context_refs=["finding:1"], classification="internal")
    assert result.mode == "local"
    assert result.prompt_sha256 == hashlib.sha256(b"analyze").hexdigest()

    class LeakingBackend:
        def generate(self, *, model_id: str, prompt: str, context_refs: list[str] | tuple[str, ...]) -> str:
            return "api_key=do-not-release-123456"

    leaking_gateway = LocalInferenceGateway(LeakingBackend())
    leaking_gateway.register_model(profile)
    with pytest.raises(InferenceRejected, match="credential"):
        leaking_gateway.generate(model_id=profile.model_id, prompt="analyze", context_refs=[], classification="internal")


def test_oidc_provider_urls_require_matching_trusted_https_endpoints() -> None:
    validate_provider_urls(
        "https://id.example.invalid/realms/demo",
        "https://id.example.invalid/realms/demo/protocol/openid-connect/certs",
        "https://id.example.invalid/realms/demo/protocol/openid-connect/token/introspect",
        trusted_hosts={"id.example.invalid"},
        require_https=True,
    )
    with pytest.raises(HTTPException, match="invalid"):
        validate_provider_urls(
            "https://id.example.invalid/realms/demo",
            "https://evil.example.invalid/realms/demo/protocol/openid-connect/certs",
            "https://id.example.invalid/realms/demo/protocol/openid-connect/token/introspect",
            trusted_hosts={"id.example.invalid"},
            require_https=True,
        )


def test_connector_registry_is_read_only_and_feeds_signed_telemetry() -> None:
    value = plane()
    private = Ed25519PrivateKey.generate()
    public = private.public_key().public_bytes_raw()
    admin = Actor("admin-1", "tenant-a", frozenset({"admin"}))
    value.register_source(admin, SourceIdentity("collector-1", "tenant-a", public, frozenset({"telemetry.read"})))
    envelope = TelemetryEnvelope("collector-1", 1, "dns.lookup", "2026-12-03T00:00:00Z", "internal", "a" * 64)
    signature = base64.b64encode(private.sign(envelope.canonical_bytes())).decode("ascii")

    class FixtureConnector:
        spec = ConnectorSpec("fixture", "1.0.0", "synthetic", endpoint=None)

        def collect(self, request):
            assert request.source_id == "collector-1"
            return CollectionBatch((CollectionRecord(envelope, signature),), "cursor-2")

    registry = ConnectorRegistry(value)
    registry.register(FixtureConnector())
    result = registry.collect(admin, connector_id="fixture", source_id="collector-1")
    assert result["accepted"] == 1
    assert result["next_cursor"] == "cursor-2"
    with pytest.raises(Exception, match="read-only"):
        ConnectorSpec("bad", "1", "test", read_only=False).validate()


def test_local_line_connector_hashes_and_signs_without_storing_source_lines(tmp_path) -> None:
    source = tmp_path / "exports" / "auth.txt.gz"
    source.parent.mkdir()
    with gzip.open(source, "wb") as stream:
        stream.write(b"1,C625$@DOM1,U147@DOM1,C625,C625,Negotiate,Batch,LogOn,Success\n")
        stream.write(b"2,C653$@DOM1,SYSTEM@C653,C653,C653,Negotiate,Service,LogOn,Success\n")
    private = Ed25519PrivateKey.generate()
    connector = LocalLineConnector(
        connector_id="lanl-auth",
        path=source,
        allowed_root=tmp_path,
        event_type="auth.event",
        classification="restricted",
        private_key=private,
        max_line_bytes=512,
    )
    batch = connector.collect(CollectionRequest("tenant-a", "collector-1", None, 1))
    assert len(batch.records) == 1
    assert batch.next_cursor == "1"
    record = batch.records[0]
    assert record.envelope.payload_sha256 == hashlib.sha256(
        b"1,C625$@DOM1,U147@DOM1,C625,C625,Negotiate,Batch,LogOn,Success"
    ).hexdigest()
    identity = SourceIdentity("collector-1", "tenant-a", private.public_key().public_bytes_raw(), frozenset({"telemetry.read"}))
    verify_envelope(identity, record.envelope, record.signature_b64, 0)
    assert not hasattr(record.envelope, "raw")
    (tmp_path / "other").mkdir()
    with pytest.raises(ConnectorRejected, match="outside"):
        LocalLineConnector(
            connector_id="escape",
            path=source,
            allowed_root=tmp_path / "other",
            event_type="auth.event",
            classification="restricted",
            private_key=private,
        )


def test_tool_catalog_builds_bounded_no_network_sandbox_plan() -> None:
    catalog = ToolCatalog()
    catalog.register(ToolSpec("static-analysis", "local/security-tools:1", "finding.analyze", ("scan",)))
    plan = catalog.plan("static-analysis", ("/workspace/repo",))
    assert isinstance(plan, SandboxPlan)
    assert "--network=none" in plan.command
    assert "--read-only" in plan.command
    assert plan.requires_approval is False
    with pytest.raises(SandboxRejected, match="secrets"):
        catalog.plan("static-analysis", ("--api-token=bad",))
    with pytest.raises(SandboxRejected, match="side-effecting"):
        ToolSpec("bad", "local/security-tools:1", "finding.analyze", side_effects=True).validate()


def test_customer_key_encrypts_persisted_job_fields_and_detects_tampering(tmp_path) -> None:
    database = str(tmp_path / "encrypted.sqlite3")
    cipher = EnvelopeCipher(LocalDerivedKeyProvider(b"k" * 32))
    first = ControlPlane(database, cipher=cipher)
    first.register_agent(Agent("analysis", "tenant-a", frozenset({"finding.analyze"})))
    created = first.submit_job(OPERATOR, agent_id="analysis", action="finding.analyze", target="repo:internal", parameters={"scope": "inventory"})
    first.close()
    with sqlite3.connect(database) as connection:
        raw = connection.execute("SELECT job_json FROM control_jobs WHERE job_id = ?", (created.job_id,)).fetchone()[0]
    assert "repo:internal" not in raw
    assert "inventory" not in raw
    assert "target_enc" in raw and "parameters_enc" in raw
    restored_plane = ControlPlane(database, cipher=cipher)
    restored = restored_plane.get_job(OPERATOR, created.job_id)
    assert restored.target == "repo:internal"
    restored_plane.close()
    tampered = json.loads(raw)
    # Flip a decoded ciphertext byte rather than changing a Base64 character.
    # The final Base64 character can contain unused padding bits, so changing
    # it is not guaranteed to modify the authenticated value across runtimes.
    prefix, version, key_id, nonce_b64, ciphertext_b64 = tampered["target_enc"].split(":", 4)
    ciphertext = bytearray(base64.urlsafe_b64decode(ciphertext_b64 + "=" * (-len(ciphertext_b64) % 4)))
    ciphertext[0] ^= 0x01
    tampered["target_enc"] = ":".join((prefix, version, key_id, nonce_b64, base64.urlsafe_b64encode(ciphertext).rstrip(b"=").decode("ascii")))
    with sqlite3.connect(database) as connection:
        connection.execute("UPDATE control_jobs SET job_json = ? WHERE job_id = ?", (json.dumps(tampered), created.job_id))
        connection.commit()
    with pytest.raises(EncryptionError):
        ControlPlane(database, cipher=cipher)


def test_audit_chain_detects_persisted_evidence_tampering(tmp_path) -> None:
    database = str(tmp_path / "audit.sqlite3")
    first = ControlPlane(database)
    first.register_agent(Agent("analysis", "tenant-a", frozenset({"finding.analyze"})))
    created = first.submit_job(OPERATOR, agent_id="analysis", action="finding.analyze", target="repo:internal")
    first.close()
    with sqlite3.connect(database) as connection:
        row = connection.execute("SELECT event_id, event_json FROM control_audit ORDER BY rowid LIMIT 1").fetchone()
        event = json.loads(row[1])
        event["details"]["action"] = "tampered"
        connection.execute("UPDATE control_audit SET event_json = ? WHERE event_id = ?", (json.dumps(event), row[0]))
        connection.commit()
    with pytest.raises(EncryptionError, match="audit chain"):
        ControlPlane(database)


def test_api_fails_closed_without_auth_and_supports_approved_dry_run(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    from app import main

    replacement = ControlPlane(str(tmp_path / "api.sqlite3"))
    replacement.register_agent(Agent("remediation-agent", "demo", frozenset({"remediation.execute"})))
    monkeypatch.setattr(main, "control_plane", replacement)
    client = TestClient(main.app)
    monkeypatch.delenv("PLATFORM_AUTH_SECRET", raising=False)
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.setenv("PLATFORM_AUTH_MODE", "bootstrap")
    assert client.get("/v1/agents").status_code == 503
    assert client.get("/readyz").status_code == 503
    secret = "p" * 32
    monkeypatch.setenv("PLATFORM_AUTH_SECRET", secret)
    assert client.get("/readyz").status_code == 200
    monkeypatch.setenv("APP_ENV", "production")
    assert client.get("/readyz").status_code == 503
    monkeypatch.setenv("APP_ENV", "development")
    operator_token = mint_bootstrap_token(subject="operator-1", tenant_id="demo", roles={"operator"}, secret=secret)
    approver_token = mint_bootstrap_token(subject="approver-1", tenant_id="demo", roles={"approver"}, secret=secret)
    remediator_token = mint_bootstrap_token(subject="remediator-1", tenant_id="demo", roles={"remediator"}, secret=secret)
    headers = {"Authorization": f"Bearer {operator_token}"}
    response = client.post("/v1/jobs", headers=headers, json={"agent_id": "remediation-agent", "action": "remediation.execute", "target": "account:demo"})
    assert response.status_code == 202
    job_id = response.json()["job_id"]
    assert client.post(f"/v1/jobs/{job_id}/approve", headers=headers).status_code == 403
    approval = client.post(f"/v1/jobs/{job_id}/approve", headers={"Authorization": f"Bearer {approver_token}"})
    assert approval.status_code == 200
    completed = client.post(f"/v1/jobs/{job_id}/execute", headers={"Authorization": f"Bearer {remediator_token}"})
    assert completed.status_code == 200
    assert completed.json()["result"]["dry_run"] is True

