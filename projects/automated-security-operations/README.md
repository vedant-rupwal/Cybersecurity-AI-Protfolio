# Automated security operations

**Stage:** Offline four-source telemetry ingestion, multi-source correlation, and approval-gated response-timing prototype. No live SIEM, queue, or production responder is connected.

The detector groups synthetic events by actor and finds repeated failed logins within a rolling ten-minute window. It emits alerts with evidence event IDs. `src/telemetry.py` validates identity, API, database, and model events, rejects malformed rows and replayed IDs, and hands only normalized records to correlation. `src/response.py` measures detection, approval, and containment phases without touching real systems.

## Run

```powershell
python src/detect.py data/synthetic-events.json
python benchmarks/measure_detection.py
python -m unittest discover -s tests -v
```

## Operational rule

The local rule is a demonstration. Before deployment it needs tuning against benign traffic, a measured false-positive rate, duplicate suppression, escalation policy, and time synchronization assumptions.
The four synthetic benchmark scenarios test a rapid burst, distributed failures, mixed actors, and a later second burst. Their results are local scenario coverage only; they do not estimate field detection or false-positive rates.

`src/correlate.py` joins identity, privilege, AI, and database signals by actor and time window. `src/playbook.py` requires exact incident-scoped approval before changing state. See [the correlation report](benchmarks/correlation-response-2026-12-02.md).

Run `python benchmarks/validate_detection.py` for a 20-case controlled study of recall and false-positive rate. See [the validation report](benchmarks/false-positive-study-2026-12-02.md).

Run `python benchmarks/telemetry_ingestion.py` for four-source normalization/replay evidence and `python benchmarks/response_timing.py` for the approval-gated timing runbook. The generated reports explicitly distinguish synthetic local evidence from live SIEM and production response validation.

Run `python benchmarks/incident_graph.py` for representative multi-source graph evidence and `python benchmarks/runbook_review.py` for the five-phase operational review. Proposed owners still require real SOC signoff.
