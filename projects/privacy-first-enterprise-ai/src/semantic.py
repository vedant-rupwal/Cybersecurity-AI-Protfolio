"""Offline semantic retrieval over documents authorized before embedding."""

import json
import os
import sys
from pathlib import Path

os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"

from retrieve import DATA_PATH, Principal

MODEL_ID = "sentence-transformers/all-MiniLM-L6-v2"
MODEL_REVISION = "c9745ed1d9f207416be6d2e6f8de32d1f16199bf"


def load_model():
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(MODEL_ID, revision=MODEL_REVISION, local_files_only=True)


def search_semantic(query: str, principal: Principal, documents: list[dict], model, limit: int = 5) -> list[dict]:
    if not query.strip() or limit < 1 or "reader" not in principal.roles:
        return []
    eligible = [
        document for document in documents
        if document.get("tenant") == principal.tenant
        and document.get("department") == principal.department
    ]
    if not eligible:
        return []
    text = [f"{document['title']}. {document['body']}" for document in eligible]
    vectors = model.encode([query, *text], normalize_embeddings=True)
    scores = vectors[1:] @ vectors[0]
    ranked = sorted(zip(scores, eligible), key=lambda pair: (-float(pair[0]), pair[1]["id"]))
    return [document for _, document in ranked[:limit]]


def main(query: str, department: str) -> None:
    documents = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    model = load_model()
    principal = Principal("demo-company", department, frozenset({"reader"}))
    for document in search_semantic(query, principal, documents, model):
        print(f"{document['id']}: {document['title']}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: python semantic.py <query> <department>")
    main(sys.argv[1], sys.argv[2])
