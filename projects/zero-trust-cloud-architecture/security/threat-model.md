# Initial threat model

## Assets and boundaries

Assets: synthetic resources, future identity tokens, database credentials, authorization policies, and audit records. Boundaries: client to API, API to identity provider, API to private database, and developer host to containers.

| Threat | Initial control | Remaining work |
| --- | --- | --- |
| Direct database access from host or network | No published database port; internal Compose network | Verify network configuration in a running deployment |
| Forged department or role | RS256 token validation with configured issuer and audience | Integrate a live identity provider, key rotation and revocation; never trust caller headers for identity |
| Cross-department data access | Department-scoped SQL and deny-by-default policy | Validate against a running database and add audit evidence |
| Stolen database credential | Local environment file excluded from Git | Add secret management and credential rotation for deployment |
| Service compromise | Non-root API container user | Pin and scan images; restrict egress and capabilities |
| Missing investigation trail | None yet | Add structured authorization and administrative audit events |

The current state does not meet the proposed unauthorized-access targets. Local tests pass, but live integration, broader attack cases and recorded deployment evidence are required.
