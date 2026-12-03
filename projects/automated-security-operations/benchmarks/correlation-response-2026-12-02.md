# SOC correlation and response check, 2026-12-02

The added synthetic correlation suite passed 8 tests across the existing detector and the new multi-source rules. The correlation engine groups events by actor and a 15-minute window, then joins identity/privilege signals or AI/database signals into an incident with signal IDs, types, timestamps, and a bounded risk score.

The response playbook is approval-gated. Missing approval and approval for another incident both leave `changed=false`; only the exact `APPROVED:<incident_id>` value executes the synthetic containment action. No real account, host, or network is modified.

Coverage includes a correlated identity/privilege incident, correlated AI/database signals, separate actors, out-of-window events, and exact approval enforcement. This is a deterministic local test, not a SIEM deployment or operational response-time measurement.
