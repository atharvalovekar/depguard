"""Turn registry facts into findings with a clear reason and a level."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

from .names import lookalike
from .parse import Dep
from .registry import PackageInfo

BLOCK, WARN, INFO = "block", "warn", "info"
REG = {"pypi": "PyPI", "npm": "npm"}


@dataclass
class Policy:
    new_days: int = 30          # younger than this is "new"
    low_downloads: int = 100    # weekly downloads below this is "little used"
    allow: frozenset[str] = frozenset()


@dataclass
class Finding:
    dep: Dep
    level: str
    code: str
    message: str


def check(dep: Dep, info: PackageInfo, policy: Policy, now: datetime | None = None) -> list[Finding]:
    if dep.name in policy.allow:
        return []
    now = now or datetime.now(timezone.utc)
    reg = REG[dep.ecosystem]
    out: list[Finding] = []
    look = lookalike(dep.ecosystem, dep.name)

    if not info.exists:
        msg = f"'{dep.raw}' does not exist on {reg}. It may be a typo or a name an AI assistant made up; anyone can register it later and ship code to this project."
        if look:
            msg += f" Did you mean '{look[0]}'?"
        return [Finding(dep, BLOCK, "not-found", msg)]

    age = (now - info.created).days if info.created else None
    new = age is not None and age < policy.new_days
    if look:
        risky = new or info.install_scripts or (info.weekly_downloads is not None and info.weekly_downloads < policy.low_downloads)
        out.append(Finding(dep, BLOCK if risky else WARN, "lookalike",
                           f"'{dep.raw}' looks like the popular package '{look[0]}' ({look[1]}). Check this is the package you meant."))
    if new:
        out.append(Finding(dep, BLOCK if look else WARN, "new", f"First published {age} day{'s' if age != 1 else ''} ago."))
    if info.install_scripts:
        out.append(Finding(dep, BLOCK if (new or look) else WARN, "install-script",
                           f"Runs code at install time ({', '.join(info.install_scripts)})."))
    if info.weekly_downloads is not None and info.weekly_downloads < policy.low_downloads:
        out.append(Finding(dep, WARN, "low-use", f"Only {info.weekly_downloads} downloads last week."))
    if info.releases <= 1:
        out.append(Finding(dep, WARN, "single-release", "Has a single release."))
    if not info.has_repo:
        out.append(Finding(dep, INFO, "no-repo", "Links no source repository."))
    return out
