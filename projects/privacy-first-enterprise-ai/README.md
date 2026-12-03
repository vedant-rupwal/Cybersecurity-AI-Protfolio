# Privacy-first enterprise AI

**Stage:** Authenticated API boundary over offline authorized lexical and semantic retrieval with an encrypted, versioned local document store. No external connector or production identity deployment yet.

The eventual product will answer questions over enterprise documents while respecting tenant and departmental access. This increment demonstrates the order of operations: authorize first, rank only eligible documents, and return source identifiers. It uses synthetic data and makes no external AI request.

## Run

```powershell
python -m unittest discover -s tests -v
python src/retrieve.py "budget" Finance
```

The command-line principal is a **local demonstration input**. It is not authentication and must not be used in a deployed API. All documents are synthetic.

`src/document_store.py` adds SQLite-backed ingestion, versioning, and deletion. Callers supply a tenant key; title and body are encrypted before storage. The store checks tenant, department, and role before returning documents to either retriever. Metadata remains plaintext. [The isolation check](benchmarks/document-isolation-2026-12-02.md) records 64 denied cross-boundary or missing-role retrieval attempts. This is a local library boundary; a deployed service still needs validated identity and managed keys.

`src/api.py` adds an authenticated FastAPI boundary. It accepts only bearer tokens passed to an injected identity verifier, then authorizes document ingestion and retrieval through the encrypted store. The verifier is intentionally a dependency so production OIDC validation can be supplied without trusting tenant or department headers. The API tests cover anonymous rejection, invalid-token rejection, authorized ingestion, source-returning search, and reader/editor separation.

`src/answer.py` is a citation-first local answer adapter: it refuses to answer without authorized sources and copies only the source text returned after authorization. It is a deterministic grounding control, not a claim of production LLM quality.

`src/identity.py` provides strict RS256/issuer/audience/tenant/department/role validation for injection into the API, and `src/key_provider.py` demonstrates a versioned tenant-key boundary with rotation. These are integration contracts; production deployment still needs a managed OIDC/JWKS service and KMS-backed key provider.

An optional semantic retriever uses a locally cached `sentence-transformers/all-MiniLM-L6-v2` revision with offline mode and `local_files_only=True`. It filters by tenant and department before embedding documents. Run `python benchmarks/measure_retrieval.py` to compare it with lexical retrieval on four synthetic questions. This benchmark is too small to support a general quality claim.
Install `requirements-semantic.txt` in a separate environment if the embedding model is not already available locally; the pinned model revision must also be cached before offline execution. The measured local run is recorded in [the baseline report](benchmarks/local-baseline-2026-12-02.md).

## Next gates

- Replace local principal input with validated OIDC identity and tenant membership.
- Connect the encrypted document store to an authenticated API and managed tenant keys.
- Benchmark hybrid search and reranking using a labeled question set.
- Integrate approved local inference and enforce citation grounding.
- Test unauthorized retrieval, prompt injection, answer quality, latency, and cost.

Run `python benchmarks/evaluate_answers.py` for 100 labeled synthetic source-grounding cases over encrypted storage. See [the evaluation report](benchmarks/answer-evaluation-2026-12-03.md); it is not a generated-answer or production-quality claim.

Run `python benchmarks/reliability_recovery.py` for indexed-query and checksummed recovery evidence, and `python benchmarks/routing_matrix.py` for the cost/quality/latency routing matrix. Both reports label synthetic assumptions and do not claim production capacity or external-model performance.
