"""Encrypted local document versions with tenant and department boundaries."""

import json
import re
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Callable

from cryptography.fernet import Fernet

from retrieve import Principal


class DocumentStore:
    def __init__(self, path: Path, key_for_tenant: Callable[[str], bytes]):
        self.path = Path(path)
        self.key_for_tenant = key_for_tenant
        with self._connect() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS document_versions (
                tenant TEXT NOT NULL,
                department TEXT NOT NULL,
                document_id TEXT NOT NULL,
                version INTEGER NOT NULL,
                payload BLOB NOT NULL,
                deleted INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY (tenant, document_id, version)
            )""")

    @contextmanager
    def _connect(self):
        db = sqlite3.connect(self.path, timeout=5)
        try:
            with db:
                yield db
        finally:
            db.close()

    @staticmethod
    def _valid_id(document_id: str) -> bool:
        return bool(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", document_id))

    @staticmethod
    def _authorize(principal: Principal, role: str) -> None:
        if not principal.tenant or not principal.department or role not in principal.roles:
            raise PermissionError(f"{role} role and tenant membership required")

    def put(self, principal: Principal, document_id: str, title: str, body: str) -> int:
        self._authorize(principal, "editor")
        if not self._valid_id(document_id) or not title.strip() or not body.strip():
            raise ValueError("valid document ID, title, and body required")
        payload = Fernet(self.key_for_tenant(principal.tenant)).encrypt(
            json.dumps({"title": title, "body": body}).encode("utf-8")
        )
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            previous = db.execute(
                "SELECT department, MAX(version) FROM document_versions "
                "WHERE tenant = ? AND document_id = ?",
                (principal.tenant, document_id),
            ).fetchone()
            if previous[0] is not None and previous[0] != principal.department:
                raise PermissionError("document belongs to another department")
            version = (previous[1] or 0) + 1
            db.execute(
                "INSERT INTO document_versions VALUES (?, ?, ?, ?, ?, 0)",
                (principal.tenant, principal.department, document_id, version, payload),
            )
        return version

    def delete(self, principal: Principal, document_id: str) -> int:
        self._authorize(principal, "editor")
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            previous = db.execute(
                "SELECT department, version, deleted FROM document_versions "
                "WHERE tenant = ? AND document_id = ? ORDER BY version DESC LIMIT 1",
                (principal.tenant, document_id),
            ).fetchone()
            if previous is None:
                raise KeyError(document_id)
            if previous[0] != principal.department:
                raise PermissionError("document belongs to another department")
            if previous[2]:
                raise KeyError(document_id)
            version = previous[1] + 1
            db.execute(
                "INSERT INTO document_versions VALUES (?, ?, ?, ?, ?, 1)",
                (principal.tenant, principal.department, document_id, version, b""),
            )
        return version

    def list_authorized(self, principal: Principal) -> list[dict]:
        self._authorize(principal, "reader")
        with self._connect() as db:
            rows = db.execute(
                "SELECT d.document_id, d.version, d.payload FROM document_versions d "
                "JOIN (SELECT document_id, MAX(version) AS version FROM document_versions "
                "WHERE tenant = ? AND department = ? GROUP BY document_id) latest "
                "ON d.document_id = latest.document_id AND d.version = latest.version "
                "WHERE d.tenant = ? AND d.department = ? AND d.deleted = 0 "
                "ORDER BY d.document_id",
                (principal.tenant, principal.department, principal.tenant, principal.department),
            ).fetchall()
        cipher = Fernet(self.key_for_tenant(principal.tenant))
        documents = []
        for document_id, version, encrypted in rows:
            content = json.loads(cipher.decrypt(encrypted))
            documents.append({
                "id": document_id,
                "tenant": principal.tenant,
                "department": principal.department,
                "version": version,
                **content,
            })
        return documents
