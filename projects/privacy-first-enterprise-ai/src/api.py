"""Authenticated API boundary for the encrypted enterprise document store."""

from __future__ import annotations

from typing import Protocol

from fastapi import Depends, FastAPI, Header, HTTPException, Query, status
from pydantic import BaseModel

from document_store import DocumentStore
from answer import grounded_answer
from retrieve import Principal, VerifiedPrincipal, search


class IdentityVerifier(Protocol):
    """Validated identity boundary; implementations must verify the bearer token."""

    def authenticate(self, token: str) -> VerifiedPrincipal: ...


class DocumentInput(BaseModel):
    title: str
    body: str


def create_app(store: DocumentStore, verifier: IdentityVerifier) -> FastAPI:
    app = FastAPI(title="Privacy-first enterprise AI", version="0.1.0")

    def current_principal(authorization: str | None = Header(default=None)) -> Principal:
        if not authorization or not authorization.startswith("Bearer "):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Bearer token required")
        token = authorization.removeprefix("Bearer ").strip()
        if not token:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Bearer token required")
        try:
            principal = verifier.authenticate(token)
        except Exception as exc:  # verifier failures are an authentication denial
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid identity") from exc
        if not isinstance(principal, VerifiedPrincipal):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid identity")
        return principal

    @app.get("/healthz", tags=["operations"])
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/documents", tags=["documents"])
    def list_documents(principal: Principal = Depends(current_principal)) -> dict[str, list[dict]]:
        try:
            return {"documents": store.list_authorized(principal)}
        except PermissionError as exc:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Reader role required") from exc

    @app.get("/documents/search", tags=["documents"])
    def search_documents(
        q: str = Query(min_length=1),
        principal: Principal = Depends(current_principal),
    ) -> dict[str, list[dict]]:
        try:
            documents = store.list_authorized(principal)
        except PermissionError as exc:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Reader role required") from exc
        return {"sources": search(q, principal, documents)}

    @app.get("/ask", tags=["documents"])
    def ask(
        q: str = Query(min_length=1),
        principal: Principal = Depends(current_principal),
    ) -> dict:
        try:
            documents = store.list_authorized(principal)
        except PermissionError as exc:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Reader role required") from exc
        return grounded_answer(q, search(q, principal, documents))

    @app.post("/documents/{document_id}", status_code=status.HTTP_201_CREATED, tags=["documents"])
    def put_document(
        document_id: str,
        payload: DocumentInput,
        principal: Principal = Depends(current_principal),
    ) -> dict[str, int | str]:
        try:
            version = store.put(principal, document_id, payload.title, payload.body)
        except PermissionError as exc:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Editor role required") from exc
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
        return {"document_id": document_id, "version": version}

    return app
