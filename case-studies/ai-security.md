# Case study: AI security evaluation

## Problem

Retrieval, generated output, prompt-injection handling, and tool calls need explicit safe decisions that can be regression-tested.

## Implementation

The evaluator compares an intentionally insecure retrieval baseline with a hardened boundary, then applies deterministic output validation, prompt-injection controls, and allow/deny tool policy. A false-blocking study and fail-closed regression gate protect the policy from silent drift.

## Evidence

- The retrieval benchmark improved from 4/10 baseline cases to 10/10 hardened cases, with zero forbidden returns in the hardened run.
- The adversarial suite passed 30/30 synthetic prompt-injection, generated-output, and tool-policy decisions.
- The false-blocking study measured 20 benign and 20 unsafe cases: false-positive rate 0.0, false negatives 0, unsafe block rate 1.0.

See the [AI security README](../projects/llm-security-evaluation/README.md), [adversarial report](../projects/llm-security-evaluation/benchmarks/adversarial-suite-2026-12-03.md), and [false-blocking report](../projects/llm-security-evaluation/benchmarks/false-blocking-2026-12-03.md).

## Boundary

The policy fixtures are deterministic and local; they do not replace testing against a deployed external model or a larger representative attack corpus.
