# Four-source telemetry ingestion

Generated: `2026-12-03T15:41:56-06:00`

The append-only collector accepted **6** of **8** input rows and rejected **2** rows (one malformed timestamp and one replayed ID). It normalized identity, API, database, and model events before correlation.

Correlation produced **1** actor-scoped incidents. Ingestion took **0.097 ms** in this local run. This is offline synthetic evidence; it does not claim SIEM availability or production throughput.
