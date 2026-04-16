from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class ToolResult:
    name: str
    input: str
    output: str
    ok: bool = True
    meta: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class Plan:
    goal: str
    intent: str
    steps: list[str]
    tools: list[str]
    confidence: float


@dataclass(slots=True)
class TurnResult:
    session_id: str
    user_message: str
    response: str
    plan: Plan
    tools: list[ToolResult]
    reflection: str | None
