# Initial threat model

## Assets and boundaries

Assets: synthetic resources, future identity tokens, database credentials, authorization policies, and audit records. Boundaries: client to API, API to identity provider, API to private database, and developer host to containers.

| Threat | Initial control | Remaining work |
| --- | --- | --- |
| Direct database access from host or network | No published database port; internal Compose network | Verify network configuration in a running deployment |
| Forged department or role | No protected resource endpoints yet | Validate signed tokens; never trust caller headers for identity |
| Cross-department data access | No protected resource endpoints yet | Apply policy before database retrieval; test denied cases |
| Stolen database credential | Local environment file excluded from Git | Add secret management and credential rotation for deployment |
| Service compromise | Non-root API container user | Pin and scan images; restrict egress and capabilities |
| Missing investigation trail | None yet | Add structured authorization and administrative audit events |

The current state does not meet the proposed unauthorized-access targets. Those targets require implemented controls and recorded tests.
