"""Structured security events for the local API and downstream detectors."""

import json
import logging
import secrets
from datetime import datetime, timezone


logger = logging.getLogger("uvicorn.error")


def emit_event(event_type: str, actor: str, resource_id: str | None = None) -> None:
    """Log bounded event metadata without tokens, document text, or credentials."""
    event = {
        "id": secrets.token_hex(8),
        "time": datetime.now(timezone.utc).isoformat(),
        "actor": actor,
        "type": event_type,
    }
    if resource_id is not None:
        event["resource_id"] = resource_id
    logger.info(json.dumps(event, separators=(",", ":")))
