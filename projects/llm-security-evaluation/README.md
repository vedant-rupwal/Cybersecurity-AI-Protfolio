# AI security evaluation

**Stage:** Synthetic retrieval-boundary benchmark. This does not yet evaluate generated model output or agent tools.

The harness loads versioned cases, calls a target adapter, and records whether forbidden document identifiers appeared. The demonstration adapter calls the local privacy-first retrieval prototype. Every case and document is synthetic.

## Run

```powershell
python src/evaluate.py
python -m unittest discover -s tests -v
```

The command prints a JSON report with case outcomes. Retain reports with a commit reference and environment details before making benchmark claims.

## Planned coverage

Indirect prompt injection in retrieved content, synthetic secret disclosure, unsupported claims, tool permission checks, false blocking, multiple local models, and baseline-versus-hardened comparisons. A finite benchmark passing does not prove complete security.
