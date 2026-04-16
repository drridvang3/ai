from __future__ import annotations

import re

from core.models import Plan


def _contains_math(prompt: str) -> bool:
    return bool(re.search(r"[0-9]\s*[-+*/^()]\s*[0-9]", prompt)) or any(
        ch in prompt for ch in ["calculate", "hesap", "solve", "math"]
    )


def _contains_time(prompt: str) -> bool:
    return any(word in prompt.lower() for word in ["time", "saat", "utc", "date", "day", "gün"])


def build_plan(prompt: str, memory_snippet: str | None = None) -> Plan:
    intent = "general_reasoning"
    tools: list[str] = []
    steps = [
        "Interpret the request",
        "Select a safe execution path",
        "Draft the answer",
    ]

    if _contains_math(prompt):
        intent = "calculation"
        tools.append("calculator")
        steps.insert(1, "Use calculator tool for arithmetic")
    if _contains_time(prompt):
        intent = "time_query"
        if "time" not in tools:
            tools.append("time")
        steps.insert(1, "Use time tool for current timestamp")

    if memory_snippet:
        steps.insert(1, "Consult recent memory for context")

    confidence = 0.92 if tools else 0.78
    return Plan(
        goal=prompt[:240],
        intent=intent,
        steps=steps,
        tools=tools,
        confidence=confidence,
    )
