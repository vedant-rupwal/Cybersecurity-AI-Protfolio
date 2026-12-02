# Privacy-first enterprise AI

**Stage:** Offline authorized lexical and semantic retrieval prototypes. No answer generation, connectors, or production identity integration yet.

The eventual product will answer questions over enterprise documents while respecting tenant and departmental access. This increment demonstrates the order of operations: authorize first, rank only eligible documents, and return source identifiers. It uses synthetic data and makes no external AI request.

## Run

```powershell
python -m unittest discover -s tests -v
python src/retrieve.py "budget" Finance
```

The command-line principal is a **local demonstration input**. It is not authentication and must not be used in a deployed API. All documents are synthetic.

An optional semantic retriever uses a locally cached `sentence-transformers/all-MiniLM-L6-v2` revision with offline mode and `local_files_only=True`. It filters by tenant and department before embedding documents. Run `python benchmarks/measure_retrieval.py` to compare it with lexical retrieval on four synthetic questions. This benchmark is too small to support a general quality claim.
Install `requirements-semantic.txt` in a separate environment if the embedding model is not already available locally; the pinned model revision must also be cached before offline execution. The measured local run is recorded in [the baseline report](benchmarks/local-baseline-2026-12-02.md).

## Next gates

- Replace local principal input with validated OIDC identity and tenant membership.
- Add document ingestion, deletion, versioning, and storage encryption.
- Benchmark hybrid search and reranking using a labeled question set.
- Integrate approved local inference and enforce citation grounding.
- Test unauthorized retrieval, prompt injection, answer quality, latency, and cost.
