"""Look-alike name detection against widely used packages."""
from __future__ import annotations

import re
from functools import lru_cache
from importlib import resources

CONFUSABLE = [("rn", "m"), ("vv", "w"), ("0", "o"), ("1", "l"), ("l", "i")]
AFFIXES = ["python-", "py-", "-python", "-py", "py", "node-", "-js", "js", "-node", "-cli", "-sdk", "-lib", "lib"]


@lru_cache(maxsize=None)
def popular(ecosystem: str) -> tuple[str, ...]:
    txt = resources.files("depguard.data").joinpath(f"popular_{ecosystem}.txt").read_text()
    return tuple(l.strip().lower() for l in txt.splitlines() if l.strip() and not l.startswith("#"))


def distance(a: str, b: str) -> int:
    """Damerau-Levenshtein (optimal string alignment)."""
    d = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in range(len(a) + 1):
        d[i][0] = i
    for j in range(len(b) + 1):
        d[0][j] = j
    for i in range(1, len(a) + 1):
        for j in range(1, len(b) + 1):
            cost = a[i - 1] != b[j - 1]
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + cost)
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                d[i][j] = min(d[i][j], d[i - 2][j - 2] + 1)
    return d[-1][-1]


def _squash(n: str) -> str:
    return re.sub(r"[-_.@/]", "", n)


def lookalike(ecosystem: str, name: str) -> tuple[str, str] | None:
    """Return (popular package, reason) if `name` imitates a popular package it is not."""
    pop = popular(ecosystem)
    if name in pop:
        return None
    sq = _squash(name)
    for p in pop:
        if _squash(p) == sq:
            return p, "same letters with different separators"
    for p in pop:
        for a, b in CONFUSABLE:
            if name.replace(a, b) == p or name.replace(b, a) == p:
                return p, f"swaps '{b}' for '{a}'"
    for p in pop:
        for aff in AFFIXES:
            if len(p) >= 4 and name in (aff + p, p + aff):
                return p, f"adds '{aff.strip('-')}' to a popular name"
    best = None
    for p in pop:
        if abs(len(p) - len(name)) > 2 or len(p) < 5:
            continue
        dist = distance(name, p)
        limit = 1 if len(p) < 8 else 2
        if dist <= limit and (best is None or dist < best[1]):
            best = (p, dist)
    if best:
        return best[0], f"{best[1]} edit{'s' if best[1] > 1 else ''} away"
    return None
