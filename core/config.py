from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def _env(name: str, default: str | None = None) -> str | None:
    value = os.getenv(name)
    return value if value not in (None, "") else default


@dataclass(slots=True)
class Settings:
    app_name: str = _env("APP_NAME", "V2 Production AGI") or "V2 Production AGI"
    data_dir: Path = Path(_env("DATA_DIR", "./data") or "./data")
    llm_api_url: str | None = _env("LLM_API_URL")
    llm_api_key: str | None = _env("LLM_API_KEY")
    llm_model: str = _env("LLM_MODEL", "gpt-4o-mini") or "gpt-4o-mini"
    max_memory_items: int = int(_env("MAX_MEMORY_ITEMS", "12") or "12")
    request_timeout_s: float = float(_env("REQUEST_TIMEOUT_S", "30") or "30")
    enable_reflection: bool = (_env("ENABLE_REFLECTION", "1") or "1") not in {"0", "false", "False"}
