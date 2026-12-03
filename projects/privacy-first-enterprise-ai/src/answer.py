"""Deterministic citation-first answer adapter for authorized local context."""


def grounded_answer(query: str, sources: list[dict]) -> dict:
    """Return only claims copied from authorized source bodies and their IDs."""
    if not query.strip() or not sources:
        return {
            "answer": "I do not have enough authorized source context to answer that question.",
            "citations": [],
            "grounded": False,
        }
    citations = [source["id"] for source in sources]
    evidence = " ".join(f"{source['title']}: {source['body']}" for source in sources)
    return {
        "answer": evidence,
        "citations": citations,
        "grounded": True,
    }
