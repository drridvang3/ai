from __future__ import annotations

import ast
import operator as op
from datetime import datetime, timezone
from typing import Any

from core.models import ToolResult


_ALLOWED_OPERATORS = {
    ast.Add: op.add,
    ast.Sub: op.sub,
    ast.Mult: op.mul,
    ast.Div: op.truediv,
    ast.FloorDiv: op.floordiv,
    ast.Mod: op.mod,
    ast.Pow: op.pow,
    ast.USub: op.neg,
    ast.UAdd: op.pos,
}


class SafeEvalError(ValueError):
    pass


def safe_calculate(expression: str) -> str:
    try:
        tree = ast.parse(expression, mode="eval")
    except SyntaxError as exc:
        raise SafeEvalError(f"Invalid expression: {exc.msg}") from exc

    def _eval(node: ast.AST) -> Any:
        if isinstance(node, ast.Expression):
            return _eval(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in _ALLOWED_OPERATORS:
            return _ALLOWED_OPERATORS[type(node.op)](_eval(node.left), _eval(node.right))
        if isinstance(node, ast.UnaryOp) and type(node.op) in _ALLOWED_OPERATORS:
            return _ALLOWED_OPERATORS[type(node.op)](_eval(node.operand))
        raise SafeEvalError("Only basic arithmetic is allowed")

    result = _eval(tree)
    return str(result)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def run_tool(name: str, payload: str) -> ToolResult:
    name = name.lower().strip()
    try:
        if name == "calculator":
            output = safe_calculate(payload)
        elif name == "time":
            output = utc_now()
        else:
            raise ValueError(f"Unknown tool: {name}")
        return ToolResult(name=name, input=payload, output=output, ok=True)
    except Exception as exc:
        return ToolResult(name=name, input=payload, output=str(exc), ok=False)
