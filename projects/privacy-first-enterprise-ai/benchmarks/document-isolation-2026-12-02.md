# Encrypted document isolation check, 2026-12-02

Command: `python -m unittest discover -s tests -v` from the project directory. Result: 11 tests passed.

`DocumentStore` persists versioned synthetic documents in SQLite. It encrypts each document's title and body with a tenant-provided Fernet key before writing. Tenant, department, document ID, version, and deletion status remain plaintext metadata so the store can authorize and locate records. Keys are supplied by the caller and are not stored in SQLite.

The access matrix inserted one uniquely marked document in each of four departments for two synthetic tenants. For each of the eight readers, it searched for all seven documents outside that reader's tenant and department, plus attempted a read without the reader role: **64 unauthorized attempts, all denied**. Tests also cover a cross-department overwrite and deletion attempt, version updates, a deletion tombstone, and the absence of plaintext document bodies in SQLite payloads.

This verifies the local store and retrieval boundary under the stated synthetic test cases. It does not verify OIDC identity, a deployed chatbot, network egress, key management, or answer grounding.
