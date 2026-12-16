"""Read declared dependencies from requirements files, pyproject.toml and package.json."""
from __future__ import annotations

import json
import re
import tomllib
from dataclasses import dataclass
from pathlib import PurePath

_REQ = re.compile(r"^\s*([A-Za-z0-9][A-Za-z0-9._-]*)")


@dataclass(frozen=True)
class Dep:
    ecosystem: str   # "pypi" or "npm"
    name: str        # normalised name
    raw: str         # name as written
    file: str
    line: int


def normalise(ecosystem: str, name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower() if ecosystem == "pypi" else name.lower()


def ecosystem_of(path: str) -> str | None:
    n = PurePath(path).name
    if n == "package.json":
        return "npm"
    if n == "pyproject.toml" or (n.startswith("requirements") and n.endswith(".txt")):
        return "pypi"
    return None


def parse(path: str, text: str) -> list[Dep]:
    n = PurePath(path).name
    if n == "package.json":
        return _package_json(path, text)
    if n == "pyproject.toml":
        return _pyproject(path, text)
    return _requirements(path, text)


def _requirements(path: str, text: str) -> list[Dep]:
    out = []
    for i, line in enumerate(text.splitlines(), 1):
        line = line.split("#", 1)[0].strip()
        if not line or line.startswith(("-", "git+", "http:", "https:", "file:", ".")):
            continue  # options, includes, direct URLs and local paths are out of scope
        m = _REQ.match(line)
        if m:
            out.append(Dep("pypi", normalise("pypi", m.group(1)), m.group(1), path, i))
    return out


def _line_of(text: str, needle: str) -> int:
    for i, line in enumerate(text.splitlines(), 1):
        if needle in line:
            return i
    return 1


def _pyproject(path: str, text: str) -> list[Dep]:
    data = tomllib.loads(text)
    specs = list(data.get("project", {}).get("dependencies", []))
    for group in data.get("project", {}).get("optional-dependencies", {}).values():
        specs += group
    poetry = data.get("tool", {}).get("poetry", {})
    specs += [k for k in poetry.get("dependencies", {}) if k.lower() != "python"]
    out = []
    for s in specs:
        m = _REQ.match(s)
        if m:
            out.append(Dep("pypi", normalise("pypi", m.group(1)), m.group(1), path, _line_of(text, m.group(1))))
    return out


def _package_json(path: str, text: str) -> list[Dep]:
    data = json.loads(text)
    out = []
    for key in ("dependencies", "devDependencies", "optionalDependencies", "peerDependencies"):
        for name, spec in (data.get(key) or {}).items():
            if isinstance(spec, str) and spec.startswith(("file:", "link:", "git", "http", "workspace:")):
                continue
            out.append(Dep("npm", normalise("npm", name), name, path, _line_of(text, f'"{name}"')))
    return out
