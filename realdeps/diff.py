"""Find manifests and the dependencies a change adds."""
from __future__ import annotations

import subprocess
from pathlib import Path

from .parse import Dep, ecosystem_of, parse

SKIP = {"node_modules", ".git", ".venv", "venv", "dist", "build", "site-packages"}


def find_manifests(root: str = ".") -> list[str]:
    out = []
    for p in Path(root).rglob("*"):
        if p.is_file() and not (SKIP & set(p.parts)) and ecosystem_of(str(p)):
            out.append(str(p.relative_to(root)))
    return sorted(out)


def git_show(ref: str, path: str, cwd: str = ".") -> str:
    r = subprocess.run(["git", "show", f"{ref}:{path}"], cwd=cwd, capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else ""


def added(path: str, head_text: str, base_text: str) -> list[Dep]:
    before = {d.name for d in parse(path, base_text)} if base_text.strip() else set()
    seen, out = set(), []
    for d in parse(path, head_text):
        if d.name not in before and d.name not in seen:
            seen.add(d.name); out.append(d)
    return out
