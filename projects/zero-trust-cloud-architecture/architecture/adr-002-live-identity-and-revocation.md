# ADR 002: Live identity and revocation for the local API

**Status:** Accepted for the local demonstration, 2026-12-02.

## Decision

Run Keycloak on the edge network and keep PostgreSQL on an internal network with the API. The API validates Keycloak RS256 signatures, issuer, audience, required claims, and department policy. It then introspects every protected token with a confidential client before reading a resource. A missing or inactive token is denied; an unavailable identity provider produces HTTP 503. Emit structured audit events without tokens or document contents.

When a user's role is removed, the administrator must also end that user's sessions. The live test confirms that the old token becomes inactive and a new token lacks the removed privilege. Rotate signing keys with an overlap period; the live test accepted old-key and new-key tokens before deleting the temporary test provider.

Use ordered, checksummed database migrations before API startup. Keep the PostgreSQL data in a named volume and verify backup/restore into a temporary database.

## Reason and consequences

Signature validation alone cannot detect a logged-out session before JWT expiry. Introspection closes that gap in this local design, at the cost of one Keycloak call per protected request and dependence on Keycloak availability. A 50-request sequential local sample measured p50 57.91 ms and p95 82.36 ms; these figures are not capacity estimates. Cached active-state checks could lower latency later but would lengthen the revocation window.

The local realm uses synthetic passwords and a direct grant for repeatable tests. A deployed design needs browser-based authorization code with PKCE for human users, TLS, managed secrets, hardened identity storage, and independent security review. The [Keycloak OIDC endpoint documentation](https://www.keycloak.org/securing-apps/oidc-layers) describes introspection and revocation; the [Keycloak administration guide](https://www.keycloak.org/docs/26.4.7/server_admin/) describes signing-key overlap during rotation.
