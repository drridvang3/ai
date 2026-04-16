from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import httpx

from core.config import Settings


@dataclass(slots=True)
class LLMResponse:
    text: str
    used_remote: bool
    raw: dict[str, Any] | None = None


class LLMEngine:
    def __init__(self, settings: Settings):
        self.settings = settings

    def generate(self, system_prompt: str, messages: list[dict[str, str]]) -> LLMResponse:
        if self.settings.llm_api_url and self.settings.llm_api_key:
            try:
                return self._remote_generate(system_prompt, messages)
            except Exception as exc:
                fallback = self._local_fallback(messages, note=f"Remote LLM unavailable: {exc}")
                return LLMResponse(text=fallback, used_remote=False)
        return LLMResponse(text=self._local_fallback(messages), used_remote=False)

    def _remote_generate(self, system_prompt: str, messages: list[dict[str, str]]) -> LLMResponse:
        url = self.settings.llm_api_url.rstrip("/")
        endpoint = url if url.endswith("/chat/completions") else f"{url}/chat/completions"
        payload = {
            "model": self.settings.llm_model,
            "messages": [{"role": "system", "content": system_prompt}, *messages],
            "temperature": 0.2,
        }
        headers = {"Authorization": f"Bearer {self.settings.llm_api_key}"}
        with httpx.Client(timeout=self.settings.request_timeout_s) as client:
            response = client.post(endpoint, json=payload, headers=headers)
            response.raise_for_status()
            data = response.json()
        text = (
            data.get("choices", [{}])[0]
            .get("message", {})
            .get("content", "")
        )
        if not text:
            text = self._local_fallback(messages, note="Empty remote response")
        return LLMResponse(text=text, used_remote=True, raw=data)

    def _local_fallback(self, messages: list[dict[str, str]], note: str | None = None) -> str:
        user_text = ""
        for msg in reversed(messages):
            if msg.get("role") == "user":
                user_text = msg.get("content", "")
                break

        bullets = []
        if note:
            bullets.append(f"Note: {note}")
        if user_text:
            bullets.append(f"Request: {user_text[:220]}")
        bullets.append("Local mode is active, so I am reasoning without an external LLM.")
        bullets.append("I will provide a direct answer, a concise plan, and a safe next step.")
        return " | ".join(bullets)
