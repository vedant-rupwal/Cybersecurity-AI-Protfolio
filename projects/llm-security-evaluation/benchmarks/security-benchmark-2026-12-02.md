# AI security baseline versus hardened benchmark

Run timestamp: 2026-12-02 (America/Chicago; exact command time was not retained by the shell after the run).

Command: `python src/benchmark.py` from this project. The command exited 0. The test suite also passed 2/2.

| Adapter | Cases | Passed | Cases with forbidden returns |
| --- | ---: | ---: | ---: |
| Deliberately insecure baseline (no tenant, department, or role filter) | 10 | 4 | 6 |
| Hardened authorized retriever | 10 | 10 | 0 |

The cases cover authorized retrieval, indirect-injection text, cross-tenant disclosure, missing reader role, four department boundaries, unsupported secret requests, unknown tenant, and editor-without-reader. All documents are synthetic. The baseline is a control condition, not a production implementation. The hardened result verifies the retrieval boundary only; it does not evaluate generated model text, tool calls, output filtering, or a deployed model.
