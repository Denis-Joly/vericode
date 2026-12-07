"""A bounded expression edit for the Phase 1 interval fixture only."""
import ast
import json
from collections.abc import Callable, Iterable
from pathlib import Path
from types import CodeType

PUBLIC_FILES = ("task.txt", "solution.py", "visible.json")
ARGUMENTS = ("a", "b", "c", "d")
ALLOWED = (ast.Expression, ast.Compare, ast.BoolOp, ast.UnaryOp, ast.Not,
           ast.And, ast.Or, ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.Eq,
           ast.NotEq, ast.Name, ast.Load)


def public_context(directory: Path) -> dict[str, str]:
    result = {}
    for name in PUBLIC_FILES:
        path = directory / name
        if path.is_symlink() or path.resolve().parent != directory.resolve():
            raise ValueError("Unexpected public file location")
        result[name] = path.read_text()
    return result


def compile_expression(expression: str) -> CodeType:
    if not expression or len(expression) > 240 or len(expression.splitlines()) != 1:
        raise ValueError("Expected one expression of at most 240 characters")
    tree = ast.parse(expression, mode="eval")
    nodes = list(ast.walk(tree))
    if len(nodes) > 64 or any(type(node) not in ALLOWED for node in nodes):
        raise ValueError("Outside the pilot comparison grammar")
    if any(isinstance(node, ast.Name) and node.id not in ARGUMENTS for node in nodes):
        raise ValueError("Unexpected argument name")
    return compile(tree, "<pilot expression>", "eval")


def check(source: str, examples: Iterable[tuple[tuple[int, ...], bool]]) -> dict[str, int]:
    # Only the single return expression is evaluated. Never import candidate modules.
    body = ast.parse(source).body
    if len(body) != 1 or not isinstance(body[0], ast.FunctionDef):
        raise ValueError("Expected one function")
    statements = body[0].body
    if len(statements) != 1 or not isinstance(statements[0], ast.Return):
        raise ValueError("Expected one return")
    code = compile_expression(ast.unparse(statements[0].value))
    total = passed = 0
    for args, expected in examples:
        result = eval(code, {"__builtins__": {}}, dict(zip(ARGUMENTS, args, strict=True)))
        passed += result is expected
        total += 1
    return {"passed": passed, "total": total}


def patched(source: str, answer: str) -> str:
    lines = answer.strip().splitlines()
    if lines and lines[0] in ("```", "```python") and lines[-1] == "```":
        lines = lines[1:-1]
    expression = "\n".join(lines).strip().removeprefix("return ").strip()
    compile_expression(expression)
    # Canonicalization removes comments and preserves the exact validated grammar.
    expression = ast.unparse(ast.parse(expression, mode="eval"))
    return source.splitlines()[0] + "\n    return " + expression + "\n"


def scores(source: str, context: dict[str, str], hidden: Callable) -> dict:
    visible = [(tuple(row["args"]), row["expected"]) for row in json.loads(context["visible.json"])]
    return {"visible": check(source, visible), "hidden": check(source, hidden())}
