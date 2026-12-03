# Reviewer remediation tracker

**Source:** User-supplied final reviewer assessment dated 2026-12-03.  
**Status:** Open; no remediation item is represented as complete by this tracker alone.

## Priority 0 — security foundations

- [ ] Bind OIDC endpoints to explicitly trusted hosts and restrict redirects.
- [ ] Enforce HTTPS in production configurations.
- [ ] Verify trusted identity propagation into the document store.
- [ ] Implement secure tenant-key management and rotation.
- [ ] Authenticate incident approvers and prevent approval replay.

## Priority 1 — AI security and privacy

- [ ] Add end-to-end LLM prompt-injection testing.
- [ ] Test generated responses for unauthorized information disclosure.
- [ ] Verify tool-call authorization and output filtering.
- [ ] Implement network egress monitoring and restrictions.
- [ ] Implement retention policies and permanent document deletion.
- [ ] Expand cross-tenant and cross-department security tests.

## Priority 2 — reliability and performance

- [ ] Expand retrieval benchmarks to larger representative datasets.
- [ ] Measure concurrent-user latency, throughput, and resource consumption.
- [ ] Test identity-provider outages and failover.
- [ ] Verify complete database backup and restoration.
- [ ] Establish and measure RTO and RPO.
- [ ] Scan dependencies, container images, and repository secrets.

## Priority 3 — governance documentation

- [ ] Create an AI system inventory and data inventory.
- [ ] Create a formal threat model and risk register.
- [ ] Document AI impact assessments and human oversight.
- [ ] Establish risk-acceptance and incident-escalation procedures.
- [ ] Map evidence to exact framework requirements.
- [ ] Prepare reproducible evidence and obtain human sign-off.

No production deployment, external pilot, or production outcome may be declared complete while the applicable items remain unchecked and authorized evidence is absent.
