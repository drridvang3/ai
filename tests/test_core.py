from pathlib import Path

from core.config import Settings
from core.memory import MemoryStore
from core.orchestrator import AgentOrchestrator
from core.planner import build_plan
from core.tools import safe_calculate


def test_safe_calculate():
    assert safe_calculate("2 + 3 * 4") == "14"


def test_planner_math():
    plan = build_plan("What is 5 * 9?")
    assert plan.intent == "calculation"
    assert "calculator" in plan.tools


def test_memory_roundtrip(tmp_path: Path):
    store = MemoryStore(tmp_path)
    store.add("s1", "user", "hello")
    items = store.recent("s1")
    assert items[-1]["content"] == "hello"


def test_agent_local_fallback(tmp_path: Path):
    settings = Settings(data_dir=tmp_path)
    agent = AgentOrchestrator(settings)
    result = agent.handle_turn("s1", "Calculate 8 + 2")
    assert "Answer:" in result.response
    assert result.session_id == "s1"
