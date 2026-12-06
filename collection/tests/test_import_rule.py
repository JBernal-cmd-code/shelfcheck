"""The one-way import rule: `pricing` → `catalog`, `collection` → `catalog` + `pricing`.
`catalog` imports neither, and `pricing` never imports `collection` (its compare page reaches
collection data only through the `collection_tags` template tag)."""

import ast
from pathlib import Path

import pytest
from django.conf import settings

FORBIDDEN = {"catalog": {"pricing", "collection"}, "pricing": {"collection"}}


def imported_apps(path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            yield from (alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            yield node.module.split(".")[0]


@pytest.mark.parametrize("app", sorted(FORBIDDEN))
def test_app_code_never_imports_downstream_apps(app):
    offenders = [
        f"{path.relative_to(settings.BASE_DIR)} imports {name}"
        for path in (Path(settings.BASE_DIR) / app).rglob("*.py")
        for name in imported_apps(path)
        if name in FORBIDDEN[app]
    ]
    assert offenders == []
