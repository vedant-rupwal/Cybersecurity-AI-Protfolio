# Runtime control check, 2026-12-02

The runtime policy allows only explicitly allowlisted tools, rejects malformed argument keys, and blocks empty, oversized, or sensitive-marker output. The tests cover an allowed search, an unknown destructive tool, prototype-style argument keys, a private-key marker, excessive output, and a normal cited answer.

These are local deterministic controls. They do not prove that a model will never attempt a forbidden tool call, and they are not a substitute for gateway enforcement, sandboxing, or downstream authorization.
