import ast
from pathlib import Path


def test_core_does_not_import_bank_modules():
    core_dir = Path(__file__).resolve().parents[1] / "src" / "core"
    for py in core_dir.rglob("*.py"):
        tree = ast.parse(py.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for a in node.names:
                    assert not a.name.startswith("bank_modules"), f"{py} импортирует {a.name}"
            elif isinstance(node, ast.ImportFrom) and node.module:
                assert not node.module.startswith("bank_modules"), f"{py} импортирует {node.module}"