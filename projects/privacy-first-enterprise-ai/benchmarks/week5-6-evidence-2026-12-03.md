# Weeks 5–6 enterprise AI evidence, 2026-12-03

## Week 5 — authenticated local enterprise AI

- The FastAPI boundary accepts only `Authorization: Bearer` tokens and delegates validation to an injected identity verifier; tenant and department headers are never trusted.
- Authorized editors can ingest encrypted document versions; readers can list/search only their tenant and department; `/ask` returns only citation-first content from authorized sources.
- The privacy project suite passed 22 tests, including anonymous/invalid-token rejection, editor/reader separation, signed JWT claim validation, and tenant-key rotation.
- The semantic retriever loaded the pinned cached model with offline flags and no socket attempts.

## Week 6 — privacy and evaluation

- The deterministic encrypted-store evaluation covered 100 labeled synthetic source-grounding cases: 85/100 top-1 recall and zero unauthorized source returns.
- The egress guard observed zero network attempts while loading the cached semantic model.
- Tenant keys are versioned and rotatable through an injected provider boundary. The current provider is an in-process test implementation; managed KMS storage, rotation scheduling, and production identity deployment remain open.

These are reproducible local/prototype measurements. They are not production quality, privacy certification, or evidence of an external pilot.
