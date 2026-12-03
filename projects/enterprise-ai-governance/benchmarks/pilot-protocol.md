# Pilot protocol

This protocol is ready for a future consented pilot; it is not evidence that a pilot occurred.

Before start: obtain written participant consent, define data retention and deletion, create a tenant and department allowlist, approve the model and tools, establish an incident contact, and record baseline task time and quality.

During the pilot, collect only synthetic or explicitly approved data: request ID, tenant, department, retrieval citations, answer rating, correction count, latency, token/cost estimate, blocked-request count, and user-reported satisfaction. Do not collect secrets or raw confidential documents in this repository.

Success measures: at least 90% grounded-answer acceptance on the labeled task set, zero unauthorized retrievals, no external egress in the monitored offline mode, median task-time change, p95 latency, cost per accepted answer, and participant satisfaction. Stop immediately for any cross-tenant disclosure, unapproved egress, or unexplained privilege escalation.

The [consent-record template](pilot-consent-record.template.json) and [production-outcomes ledger](production-outcomes-template.md) are placeholders only. They do not represent participant consent, production authorization, or pilot results.
