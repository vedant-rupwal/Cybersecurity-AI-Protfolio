# Open gate audit

**Audited at:** `2026-12-03 15:43:22 -06:00`

This audit preserves the requested end state. It distinguishes evidence that exists from gates that require an authorized human, external participant, or production environment. No open gate is marked complete by inference.

| Gate | Current status | Evidence inspected | Required closure evidence | Safe next action |
| --- | --- | --- | --- | --- |
| Applicability review | **OPEN** | `applicability-review-worksheet.md`; `review-assessment-2026-12-03.md` | Organization/system boundary, framework version, decision for every row, rationale/exceptions, named reviewer and owner/risk acceptance sign-off | Authorized reviewer completes the worksheet and signs the dated decision record |
| External pilot consent | **OPEN** | `pilot-consent-record.template.json`; `pilot-protocol.md` | Written external participant/organization consent, approved data categories, retention/deletion plan, incident contact, approver, and production authorization | Obtain written consent through the external organization’s approved channel; do not paste credentials or private data here |
| Production deployment verification | **OPEN** | `local-deployment-2026-12-03.json`; `local-deployment-reverification-2026-12-03.md`; hosted CI runs | Authorized production target, deployment identity/configuration, authenticated health checks, monitoring, rollback, and owner acceptance in that target | Provide an authorized staging/production target and deployment owner; run the production verification procedure there |
| Production outcomes | **OPEN** | `production-outcomes-template.md`; `pilot-protocol.md` | Actual authorized pilot/production run ID, approved data handling, monitoring output, outcome metrics, incident review, and named reviewer | After consent and deployment authorization, run the pilot and append observed results only |

## Current conclusion

The repository is publication-ready and has local demonstration evidence, but it is not pilot-ready. `final_evidence.py` intentionally reports `pilot_ready=false` because applicability sign-off, external consent, production authorization/deployment evidence, and real outcomes are absent. Synthetic benchmark results cannot populate the production-outcomes ledger.

The fictional demonstration personas and Northbridge Digital Solutions scenario are authorized for local/publication demonstration only in [`fictional-demo-authorization-2026-12-03.json`](fictional-demo-authorization-2026-12-03.json). That record explicitly keeps external consent, production authorization, and production outcomes false.

## Reproducible checks

```powershell
python projects/enterprise-ai-governance/benchmarks/final_evidence.py
git status --short
```

The final-evidence check reports `publication_ready=true`, `pilot_ready=false`, and explicit false values for `production_deployment_verification`, `applicability_signoff`, `consent_record`, and `pilot_outcomes`.

