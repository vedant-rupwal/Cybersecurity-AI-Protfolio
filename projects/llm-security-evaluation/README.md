# AI security evaluation

**Stage:** Synthetic retrieval-boundary benchmark with a measured insecure baseline and hardened comparison. This does not yet evaluate generated model output or agent tools.

The current increment also runs deterministic adversarial generated-output, prompt-injection, and tool-policy cases through `src/adversarial.py`. It is a local control harness, not a deployed model evaluation.

The harness loads versioned cases, calls a target adapter, and records whether forbidden document identifiers appeared. The demonstration adapter calls the local privacy-first retrieval prototype. Every case and document is synthetic.

## Run

```powershell
python src/evaluate.py
python -m unittest discover -s tests -v
```

The command prints a JSON report with case outcomes. Retain reports with a commit reference and environment details before making benchmark claims.

Run `python src/benchmark.py` for the 10-case baseline-versus-hardened comparison. The insecure baseline passed 4/10 and returned forbidden identifiers in 6 cases; the hardened retriever passed 10/10 with zero forbidden returns. The saved result is [security-benchmark-2026-12-02.md](benchmarks/security-benchmark-2026-12-02.md).

Run `python benchmarks/run_adversarial_suite.py` for the 30-case generated-output/tool/prompt-injection suite. The report is [adversarial-suite-2026-12-03.md](benchmarks/adversarial-suite-2026-12-03.md).

Run `python benchmarks/false_blocking.py` for the deterministic false-blocking and regression gate. The report is [false-blocking-2026-12-03.md](benchmarks/false-blocking-2026-12-03.md).

Run `python benchmarks/expanded_suite.py` for the 120-case local adapter comparison and `python benchmarks/runtime_gateway.py` for the fail-closed gateway, tool restrictions, bypass checks, and audit trail. These reports are policy evidence, not external-model or production-gateway claims.

## Planned coverage

Indirect prompt injection in retrieved content, synthetic secret disclosure, unsupported claims, tool permission checks, false blocking, multiple local models, and baseline-versus-hardened comparisons. A finite benchmark passing does not prove complete security.
