"""The dependency rule of docs/ARCHITECTURE.md, checked on the import lines of every source file.

Dependencies point inward. A Django import in the core, or an outbound adapter that reaches back
into the inbound side, passes every other test and only shows up as pain later.
"""

import ast
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
STDLIB = set(sys.stdlib_module_names)

# Layer folder -> the prefixes its files may import. The standard library is always allowed.
ALLOWED = {
    "domain": ("domain",),
    "application": ("application", "domain"),
}

# Layer folder -> the prefixes its files must not import. Everything else is allowed.
FORBIDDEN = {
    "adapters/inbound": ("adapters.outbound",),
    "adapters/outbound": ("adapters.inbound", "pykaraoke.composition"),
}


def imported_modules(path: Path) -> list[str]:
    modules = []
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            modules.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            modules.append(node.module)
    return modules


def sources(layer: str) -> list[Path]:
    return sorted((ROOT / layer).rglob("*.py"))


def is_under(module: str, prefix: str) -> bool:
    return module == prefix or module.startswith(prefix + ".")


@pytest.mark.parametrize("layer", ALLOWED)
def test_core_imports_only_the_standard_library_and_inner_layers(layer: str) -> None:
    allowed = ALLOWED[layer]
    leaks = [
        f"{path.relative_to(ROOT)} imports {module}"
        for path in sources(layer)
        for module in imported_modules(path)
        if module.split(".")[0] not in STDLIB and not any(is_under(module, p) for p in allowed)
    ]

    assert leaks == []


@pytest.mark.parametrize("layer", FORBIDDEN)
def test_adapters_do_not_import_across_the_hexagon(layer: str) -> None:
    forbidden = FORBIDDEN[layer]
    leaks = [
        f"{path.relative_to(ROOT)} imports {module}"
        for path in sources(layer)
        for module in imported_modules(path)
        if any(is_under(module, p) for p in forbidden)
    ]

    assert leaks == []
