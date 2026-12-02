# Automated security operations

**Stage:** Offline detection prototype. No SIEM ingestion, live telemetry, automated containment, or measured response time yet.

The detector groups synthetic events by actor and finds repeated failed logins within a rolling ten-minute window. It emits alerts with evidence event IDs. The next increment will add identity, API, database, and AI application telemetry, then controlled incident scenarios and an approval-gated response playbook.

## Run

```powershell
python src/detect.py data/synthetic-events.json
python benchmarks/measure_detection.py
python -m unittest discover -s tests -v
```

## Operational rule

The local rule is a demonstration. Before deployment it needs tuning against benign traffic, a measured false-positive rate, duplicate suppression, escalation policy, and time synchronization assumptions.
The four synthetic benchmark scenarios test a rapid burst, distributed failures, mixed actors, and a later second burst. Their results are local scenario coverage only; they do not estimate field detection or false-positive rates.
