"""Render findings as plain text, Markdown (PR summary) or GitHub annotations."""
from __future__ import annotations

from .checks import BLOCK, INFO, WARN, Finding
from .parse import Dep

ICON = {BLOCK: "BLOCK", WARN: "WARN ", INFO: "info "}
ORDER = {BLOCK: 0, WARN: 1, INFO: 2}


def _group(findings: list[Finding]) -> dict[Dep, list[Finding]]:
    g: dict[Dep, list[Finding]] = {}
    for f in sorted(findings, key=lambda f: (ORDER[f.level], f.dep.file, f.dep.line)):
        g.setdefault(f.dep, []).append(f)
    return g


def text(deps: list[Dep], findings: list[Finding]) -> str:
    if not deps:
        return "depguard: no new dependencies."
    lines = [f"depguard: checked {len(deps)} new dependenc{'y' if len(deps) == 1 else 'ies'}."]
    flagged = _group(findings)
    for dep, fs in flagged.items():
        lines.append(f"\n{dep.file}:{dep.line}  {dep.raw} ({dep.ecosystem})")
        lines += [f"  {ICON[f.level]} {f.message}" for f in fs]
    clean = [d.raw for d in deps if d not in flagged]
    if clean:
        lines.append(f"\nNo concerns: {', '.join(clean)}")
    return "\n".join(lines)


def markdown(deps: list[Dep], findings: list[Finding]) -> str:
    if not deps:
        return "### DepGuard\nNo new dependencies in this change."
    nb = len({f.dep for f in findings if f.level == BLOCK})
    head = f"### DepGuard: {nb} package{'s' if nb != 1 else ''} blocked" if nb else "### DepGuard: nothing blocked"
    rows = ["| Package | File | Level | Why |", "|---|---|---|---|"]
    for dep, fs in _group(findings).items():
        for f in fs:
            rows.append(f"| `{dep.raw}` | `{dep.file}:{dep.line}` | {f.level} | {f.message} |")
    flagged = {f.dep for f in findings}
    clean = [f"`{d.raw}`" for d in deps if d not in flagged]
    tail = f"\n\nNo concerns: {', '.join(clean)}" if clean else ""
    return head + f"\n\nChecked {len(deps)} new dependencies.\n\n" + ("\n".join(rows) if findings else "") + tail


def github(deps: list[Dep], findings: list[Finding]) -> str:
    kind = {BLOCK: "error", WARN: "warning", INFO: "notice"}
    out = [f"::{kind[f.level]} file={f.dep.file},line={f.dep.line},title=depguard {f.code}: {f.dep.raw}::{f.message}" for f in findings]
    return "\n".join(out + [text(deps, findings)])
