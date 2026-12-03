# Local Zero Trust threat model

## Assets and boundaries

Assets: synthetic resources, identity tokens, database credentials, authorization policies, client secret, and audit records. Boundaries: client to API, API to Keycloak, API to private database, and developer host to containers.

| Threat | Initial control | Remaining work |
| --- | --- | --- |
| Direct database access from host or network | No published database port; internal Compose network verified in the local stack | Recheck on any new deployment target |
| Forged department or role | RS256 token validation with Keycloak-issued tokens, issuer and audience; tampered token denied | Expand adversarial cases; never trust caller headers for identity |
| Stale or logged-out token | Active-token introspection on each protected request; live logout check passed | Test identity failover and measure latency under load |
| Role removal leaves old JWT claims | Tested workflow removes role and ends sessions; old token denied and new token lacked privilege | Automate session invalidation with administrative role changes |
| Signing-key change | Old-key and new-key tokens were accepted during a live overlap test | Document scheduled rotation and key retirement procedures |
| Cross-department data access | Department-scoped SQL and deny-by-default policy; live denial and JSON audit events | Broaden policy cases and correlate repeated lookup misses |
| Stolen database credential | Local environment file excluded from Git | Add secret management and credential rotation for deployment |
| Service compromise | Non-root API container user | Pin and scan images; restrict egress and capabilities |
| Missing investigation trail | JSON API authentication and resource-access events without tokens or document text | Centralize logs, add retention and integrity controls, correlate Keycloak admin events |
| Identity provider outage | Protected reads return HTTP 503 when introspection is unavailable | Add high availability and an outage runbook for deployment |

The local Week 2 gates passed, including nine live access cases, key rotation, the role-removal workflow, migrations, and restore. This does not meet production or larger benchmark targets. Broader attacks, cloud deployment, high availability, and independent review remain open.
