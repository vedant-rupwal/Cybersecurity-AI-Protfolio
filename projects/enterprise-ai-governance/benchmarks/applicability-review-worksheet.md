# Human applicability review worksheet

**Status:** OPEN — human applicability decisions and owner sign-off are not recorded.

**Last updated:** `2026-12-03 12:58:39 -06:00`

This worksheet turns the evidence crosswalk into a reviewable decision record. It is not an audit opinion, certification, or assertion that a framework applies. The reviewer must confirm the organization, system boundary, data types, contractual obligations, framework version, and any exclusions before signing.

| Control | Proposed review scope (not a decision) | Proposed owner | Evidence to inspect | Applicability decision | Rationale / exception | Reviewer and date |
| --- | --- | --- | --- | --- | --- | --- |
| NIST-CSF-PR.AA — Identity management and access control | Identity, authentication, authorization, and privilege boundaries in the platform | Security Engineering | `projects/zero-trust-cloud-architecture/app/auth.py`; `benchmarks/week2-identity-2026-12-02.md` | **PENDING** | **PENDING** | **PENDING** |
| NIST-CSF-PR.DS — Data security and recovery | Tenant/department isolation, encryption, backup, and restoration controls | Platform Engineering | `projects/zero-trust-cloud-architecture/database/verify_restore.sh`; `projects/privacy-first-enterprise-ai/benchmarks/document-isolation-2026-12-02.md` | **PENDING** | **PENDING** | **PENDING** |
| NIST-AI-RMF-MEASURE — Measure AI security and performance | Synthetic AI security, retrieval quality, latency, cost, and bounded research-dataset evaluation inputs | AI Platform | `projects/llm-security-evaluation/benchmarks/security-benchmark-2026-12-02.md`; `projects/privacy-first-enterprise-ai/benchmarks/local-baseline-2026-12-02.md`; `readiness/datasets/acquisition-assessment-2026-12-03.md` | **PENDING** | **PENDING** | **PENDING** |
| NIST-AI-RMF-MANAGE — Manage identified AI risks | Risk treatment, incident response, control selection, and governance decisions | Risk Owner | `projects/enterprise-ai-governance/benchmarks/sensitivity-2026-12-02.md`; `projects/automated-security-operations/benchmarks/correlation-response-2026-12-02.md` | **PENDING** | **PENDING** | **PENDING** |
| ISO/IEC 42001-DATA — AI data governance evidence | Data inventory, access boundaries, retention, source authorization, and governance evidence | Data Governance | `projects/privacy-first-enterprise-ai/src/document_store.py`; `projects/privacy-first-enterprise-ai/benchmarks/document-isolation-2026-12-02.md`; `readiness/datasets/manifest.json`; `readiness/datasets/authorization-record-2026-12-03.md` | **PENDING** | **PENDING** | **PENDING** |

## Required human decisions

1. Name the organization and system boundary for this review.
2. Confirm the applicable framework version and obligations.
3. Decide `Applicable`, `Not applicable`, or `Applicable with exception` for every row.
4. Record the rationale, exception owner, due date, and evidence link for every exception.
5. Obtain owner and risk-acceptance sign-off before calling the review complete.

Until those decisions are recorded, the crosswalk remains `review_required` and no compliance or certification claim is permitted.

## Provisional reviewer input

The user-supplied reviewer assessment dated 2026-12-03 marked all five controls **Applicable** and assessed implementation as partially verified, limited validation, or insufficient governance evidence. This is recorded in [the assessment record](review-assessment-2026-12-03.md), but the decision and sign-off columns above remain **PENDING** until an authorized owner accepts them.
