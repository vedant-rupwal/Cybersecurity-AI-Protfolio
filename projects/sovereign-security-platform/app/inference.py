"""Local-only model gateway with explicit model and context policy."""

from __future__ import annotations

import hashlib
import re
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol


class InferenceRejected(Exception):
    """Raised when a model request violates local inference policy."""


SENSITIVE_OUTPUT = re.compile(
    r"-----BEGIN [^-]{1,64} PRIVATE KEY-----|"
    r"(?:api[_-]?key|password|passwd|secret|token|credential)\s*[:=]\s*[^\s,;]{8,}",
    re.IGNORECASE,
)


class LocalModelBackend(Protocol):
    def generate(self, *, model_id: str, prompt: str, context_refs: Sequence[str]) -> str:
        """Generate inside the customer boundary; no URL is accepted here."""


@dataclass(frozen=True)
class ModelProfile:
    model_id: str
    artifact_sha256: str
    max_input_chars: int = 32_000
    max_output_chars: int = 16_000
    allowed_classifications: frozenset[str] = frozenset({"public", "internal", "confidential", "restricted"})


@dataclass(frozen=True)
class InferenceResult:
    model_id: str
    prompt_sha256: str
    output: str
    context_refs: tuple[str, ...]
    mode: str = "local"


class LocalInferenceGateway:
    """Allow only pinned local models and bounded, reference-based context."""

    def __init__(self, backend: LocalModelBackend | None = None) -> None:
        self._backend = backend
        self._profiles: dict[str, ModelProfile] = {}

    def register_model(self, profile: ModelProfile) -> None:
        if not profile.model_id or len(profile.model_id) > 128:
            raise ValueError("model identity is invalid")
        if len(profile.artifact_sha256) != 64 or any(char not in "0123456789abcdef" for char in profile.artifact_sha256):
            raise ValueError("model digest must be a SHA-256 value")
        if profile.max_input_chars <= 0 or profile.max_input_chars > 1_000_000:
            raise ValueError("model input limit is invalid")
        if profile.max_output_chars <= 0 or profile.max_output_chars > 1_000_000:
            raise ValueError("model output limit is invalid")
        if profile.model_id in self._profiles and self._profiles[profile.model_id] != profile:
            raise InferenceRejected("model identity is already pinned to another artifact")
        self._profiles[profile.model_id] = profile

    def generate(self, *, model_id: str, prompt: str, context_refs: Sequence[str], classification: str) -> InferenceResult:
        profile = self._profiles.get(model_id)
        if profile is None:
            raise InferenceRejected("model is not registered")
        if classification not in profile.allowed_classifications:
            raise InferenceRejected("model is not approved for this classification")
        if not isinstance(prompt, str) or not prompt or len(prompt) > profile.max_input_chars:
            raise InferenceRejected("prompt is invalid or exceeds the local model limit")
        if not isinstance(context_refs, Sequence) or isinstance(context_refs, (str, bytes)) or len(context_refs) > 128:
            raise InferenceRejected("context references are invalid")
        if any(not isinstance(ref, str) or not ref or len(ref) > 256 for ref in context_refs):
            raise InferenceRejected("context references are invalid")
        if self._backend is None:
            raise InferenceRejected("no local model backend is configured")
        output = self._backend.generate(model_id=model_id, prompt=prompt, context_refs=tuple(context_refs))
        if not isinstance(output, str) or len(output) > profile.max_output_chars:
            raise InferenceRejected("local model output is invalid or exceeds the configured limit")
        if SENSITIVE_OUTPUT.search(output):
            raise InferenceRejected("local model output matches a credential pattern")
        return InferenceResult(
            model_id=model_id,
            prompt_sha256=hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
            output=output,
            context_refs=tuple(context_refs),
        )

