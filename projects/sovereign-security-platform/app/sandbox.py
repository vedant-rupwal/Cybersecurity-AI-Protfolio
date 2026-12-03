"""Capability-bound OCI sandbox plans for agent tools.

This module plans an isolated command; it does not execute arbitrary commands.
An OCI runtime, admission policy, and the control-plane approval must be
present before a future executor is allowed to run a plan.
"""

from __future__ import annotations

import hashlib
import re
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from app.models import canonical_json
from app.policy import KNOWN_CAPABILITIES


class SandboxRejected(Exception):
    """Raised when a tool cannot be represented as a bounded sandbox plan."""


IMAGE_RE = re.compile(r"^[a-z0-9][a-z0-9./:@_-]{0,254}$")
SECRET_PARTS = ("password", "passwd", "secret", "token", "private_key", "credential")


@dataclass(frozen=True)
class ToolSpec:
    tool_id: str
    image: str
    capability: str
    argv_prefix: tuple[str, ...] = ()
    side_effects: bool = False
    timeout_seconds: int = 60
    memory_mb: int = 512
    pids_limit: int = 64

    def validate(self) -> None:
        if not self.tool_id or len(self.tool_id) > 128 or not IMAGE_RE.fullmatch(self.image):
            raise SandboxRejected("tool identity or image is invalid")
        if self.capability not in KNOWN_CAPABILITIES:
            raise SandboxRejected("tool capability is not registered")
        if self.side_effects and self.capability != "remediation.execute":
            raise SandboxRejected("side-effecting tools require remediation capability")
        if not 1 <= self.timeout_seconds <= 900 or not 16 <= self.memory_mb <= 65_536 or not 16 <= self.pids_limit <= 4_096:
            raise SandboxRejected("tool resource limits are invalid")
        if any(not isinstance(arg, str) or not arg or len(arg) > 256 or any(ord(char) < 32 for char in arg) for arg in self.argv_prefix):
            raise SandboxRejected("tool argv prefix is invalid")


@dataclass(frozen=True)
class SandboxPlan:
    tool_id: str
    command: tuple[str, ...]
    command_digest: str
    network_mode: str = "none"
    read_only_filesystem: bool = True
    requires_approval: bool = False


class ToolCatalog:
    def __init__(self) -> None:
        self._tools: dict[str, ToolSpec] = {}

    def register(self, spec: ToolSpec) -> None:
        spec.validate()
        if spec.tool_id in self._tools:
            raise SandboxRejected("tool identity is already registered")
        self._tools[spec.tool_id] = spec

    def list_tools(self) -> list[ToolSpec]:
        return list(self._tools.values())

    def plan(self, tool_id: str, arguments: Sequence[str] = ()) -> SandboxPlan:
        spec = self._tools.get(tool_id)
        if spec is None:
            raise SandboxRejected("tool is not registered")
        if not isinstance(arguments, Sequence) or isinstance(arguments, (str, bytes)) or len(arguments) > 128:
            raise SandboxRejected("tool arguments are invalid")
        bounded: list[str] = []
        for argument in arguments:
            if not isinstance(argument, str) or not argument or len(argument) > 512 or any(ord(char) < 32 for char in argument):
                raise SandboxRejected("tool arguments are invalid")
            lowered = argument.lower()
            if any(part in lowered for part in SECRET_PARTS):
                raise SandboxRejected("secrets must not be passed as command arguments")
            bounded.append(argument)
        command = (
            "docker", "run", "--rm", "--network=none", "--read-only", "--cap-drop=ALL",
            "--security-opt=no-new-privileges", f"--pids-limit={spec.pids_limit}",
            f"--memory={spec.memory_mb}m", f"--stop-timeout={spec.timeout_seconds}", spec.image,
            *spec.argv_prefix, *bounded,
        )
        digest = hashlib.sha256(canonical_json({"tool_id": tool_id, "command": command})).hexdigest()
        return SandboxPlan(tool_id, command, digest, requires_approval=spec.side_effects)

