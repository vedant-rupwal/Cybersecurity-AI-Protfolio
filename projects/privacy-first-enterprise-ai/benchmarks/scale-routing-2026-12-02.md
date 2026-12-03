# AI scale and routing check, 2026-12-02

The local scale script runs 1,000 authorized lexical queries over the six-document synthetic corpus and reports mean latency, p95 latency, and throughput. It is a repeatable harness, not a production capacity claim. The routing policy chooses a lower-cost local profile for short requests and a higher-quality profile for complex requests when the budget allows; its tests cover budget filtering and invalid decisions.

The corpus is intentionally too small to establish indexing throughput, concurrency behavior, or recovery capacity. Docker and a persistent vector index remain unavailable while WSL is down.
