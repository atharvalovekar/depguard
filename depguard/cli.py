"""depguard check [paths...] [--base REF] [--all] [--format text|md|github] [--fail-on block|warn]"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .checks import BLOCK, WARN, Policy, check
from .diff import added, find_manifests, git_show
from .parse import parse
from .registry import FixtureRegistry, LiveRegistry
from .report import github, markdown, text


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="depguard", description="Stop risky new dependencies before they merge.")
    ap.add_argument("--version", action="version", version=__version__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="check dependencies added since --base (or all with --all)")
    c.add_argument("paths", nargs="*", help="manifest files (default: find requirements*.txt, pyproject.toml, package.json)")
    c.add_argument("--base", help="git ref to compare with, e.g. origin/main")
    c.add_argument("--base-dir", help="compare with manifests in this folder instead of git")
    c.add_argument("--all", action="store_true", help="check every declared dependency")
    c.add_argument("--format", choices=["text", "md", "github"], default="text")
    c.add_argument("--fail-on", choices=["block", "warn", "never"], default="block")
    c.add_argument("--new-days", type=int, default=30)
    c.add_argument("--allow", default="", help="comma-separated names to skip")
    c.add_argument("--registry-fixture", help="JSON file standing in for the registries (tests, offline demos)")
    c.add_argument("--today", help="pretend today is this date (YYYY-MM-DD), for reproducible demos")
    c.add_argument("--summary-file", help="also write the Markdown report here (e.g. $GITHUB_STEP_SUMMARY)")
    a = ap.parse_args(argv)

    paths = a.paths or find_manifests(".")
    deps = []
    for p in paths:
        head = Path(p).read_text()
        if a.all:
            base = ""
        elif a.base_dir:
            bp = Path(a.base_dir) / Path(p).name
            base = bp.read_text() if bp.exists() else ""
        elif a.base:
            base = git_show(a.base, p)
        else:
            base = ""
        deps += added(p, head, base) if not a.all else parse(p, head)

    reg = FixtureRegistry(a.registry_fixture) if a.registry_fixture else LiveRegistry()
    pol = Policy(new_days=a.new_days, allow=frozenset(x.strip().lower() for x in a.allow.split(",") if x.strip()))
    from datetime import datetime, timezone
    now = datetime.fromisoformat(a.today).replace(tzinfo=timezone.utc) if a.today else None
    findings = []
    for d in deps:
        try:
            findings += check(d, reg.info(d.ecosystem, d.name), pol, now)
        except Exception as e:  # registry down: say so rather than pass silently
            from .checks import Finding
            findings.append(Finding(d, WARN, "lookup-failed", f"Could not reach the registry ({e.__class__.__name__})."))

    render = {"text": text, "md": markdown, "github": github}[a.format]
    print(render(deps, findings))
    if a.summary_file:
        with open(a.summary_file, "a") as f:
            f.write(markdown(deps, findings) + "\n")
    levels = {f.level for f in findings}
    if a.fail_on == "block" and BLOCK in levels or a.fail_on == "warn" and levels & {BLOCK, WARN}:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
