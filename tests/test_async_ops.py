"""Anki's QueryOp takes parent/op/success as keyword-only arguments (aqt 24.11+ and 26.x)."""
import ast
from pathlib import Path

PKG = Path(__file__).resolve().parents[1] / "src" / "projekt_anki_notetypes"


def test_query_op_is_always_called_with_keywords():
    offenders = []
    for path in PKG.rglob("*.py"):
        if "ankiaddonconfig" in path.parts:
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "QueryOp" and node.args:
                offenders.append(f"{path.relative_to(PKG)}:{node.lineno}")
    assert offenders == [], f"QueryOp called with positional arguments: {offenders}"
