# Privacy-first enterprise AI

**Stage:** Offline authorized retrieval prototype. No model inference, generated answers, connectors, or production identity integration yet.

The eventual product will answer questions over enterprise documents while respecting tenant and departmental access. This increment demonstrates the order of operations: authorize first, rank only eligible documents, and return source identifiers. It uses synthetic data and makes no external AI request.

## Run

```powershell
python -m unittest discover -s tests -v
python src/retrieve.py "budget" Finance
```

The command-line principal is a **local demonstration input**. It is not authentication and must not be used in a deployed API. All documents are synthetic.

## Next gates

- Replace local principal input with validated OIDC identity and tenant membership.
- Add document ingestion, deletion, versioning, and storage encryption.
- Benchmark hybrid search and reranking using a labeled question set.
- Integrate approved local inference and enforce citation grounding.
- Test unauthorized retrieval, prompt injection, answer quality, latency, and cost.
