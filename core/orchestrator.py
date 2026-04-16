from __future__ import annotations

from dataclasses import asdict

from core.config import Settings
from core.llm import LLMEngine
from core.memory import MemoryStore
from core.models import Plan, ToolResult, TurnResult
from core.planner import build_plan
from core.tools import run_tool


SYSTEM_PROMPT = """You are a production agent orchestrator.
Be concise, honest, and useful.
Use tool outputs when available.
If information is missing, say so.
Do not claim abilities you do not have.
"""


class AgentOrchestrator:
    def __init__(self, settings: Settings | None = None):
        self.settings = settings or Settings()
        self.memory = MemoryStore(self.settings.data_dir)
        self.llm = LLMEngine(self.settings)

    def _memory_snippet(self, session_id: str) -> str:
        items = self.memory.recent(session_id, limit=self.settings.max_memory_items)
        if not items:
            return ""
        tail = items[-4:]
        return "\n".join(f"{item['role']}: {item['content'][:160]}" for item in tail)

    def _execute_tools(self, plan: Plan, prompt: str) -> list[ToolResult]:
        results: list[ToolResult] = []
        for tool in plan.tools:
            if tool == "calculator":
                expr = self._extract_expression(prompt) or prompt
                results.append(run_tool("calculator", expr))
            elif tool == "time":
                results.append(run_tool("time", "utc_now"))
        return results

    def _extract_expression(self, prompt: str) -> str | None:
        import re
        candidates = re.findall(r"[-+*/().0-9\s]+", prompt)
        if not candidates:
            return None
        expr = max(candidates, key=len).strip()
        return expr if any(ch.isdigit() for ch in expr) else None

    def _reflect(self, prompt: str, response: str, tools: list[ToolResult]) -> str:
        signals = [
            "answered",
            "tool_used" if tools else "no_tool",
            "length_ok" if len(response) < 1200 else "verbose",
        ]
        if len(prompt.strip()) < 4:
            signals.append("clarify_input")
        return " | ".join(signals)

    def handle_turn(self, session_id: str, prompt: str) -> TurnResult:
        self.memory.add(session_id, "user", prompt)

        snippet = self._memory_snippet(session_id)
        plan = build_plan(prompt, memory_snippet=snippet or None)
        tool_results = self._execute_tools(plan, prompt)

        tool_text = "\n".join(
            f"- {tool.name}: {tool.output}" for tool in tool_results
        ) or "No tools were needed."

        history = self.memory.recent(session_id, limit=self.settings.max_memory_items)
        messages = []
        for item in history[-6:]:
            messages.append({"role": item["role"], "content": item["content"]})
        messages.append(
            {
                "role": "user",
                "content": (
                    f"Prompt: {prompt}\n\n"
                    f"Plan intent: {plan.intent}\n"
                    f"Plan steps: {'; '.join(plan.steps)}\n"
                    f"Tool results:\n{tool_text}\n"
                    f"Memory snippet:\n{snippet or 'none'}"
                ),
            }
        )

        llm_response = self.llm.generate(SYSTEM_PROMPT, messages)
        answer = self._compose_answer(prompt, plan, tool_results, llm_response.text, llm_response.used_remote)

        self.memory.add(session_id, "assistant", answer, meta={
            "plan": asdict(plan),
            "tool_results": [asdict(t) for t in tool_results],
            "used_remote": llm_response.used_remote,
        })

        reflection = self._reflect(prompt, answer, tool_results) if self.settings.enable_reflection else None
        if reflection:
            self.memory.add(session_id, "system", reflection, meta={"kind": "reflection"})

        return TurnResult(
            session_id=session_id,
            user_message=prompt,
            response=answer,
            plan=plan,
            tools=tool_results,
            reflection=reflection,
        )

    def _compose_answer(
        self,
        prompt: str,
        plan: Plan,
        tools: list[ToolResult],
        llm_text: str,
        used_remote: bool,
    ) -> str:
        lines = []
        lines.append(f"Mode: {'remote-llm' if used_remote else 'local-fallback'}")
        lines.append(f"Intent: {plan.intent}")
        if tools:
            lines.append("Tool output:")
            for tool in tools:
                status = "ok" if tool.ok else "error"
                lines.append(f"  - {tool.name} ({status}): {tool.output}")
        else:
            lines.append("Tool output: none")
        lines.append("")
        lines.append("Answer:")
        if llm_text.strip():
            lines.append(llm_text.strip())
        else:
            lines.append(
                "I have parsed the request, but the response generator returned empty output. "
                "Please provide a narrower prompt."
            )
        return "\n".join(lines)
