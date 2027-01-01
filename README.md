# RealDeps

[![CI](https://github.com/atharvalovekar/realdeps/actions/workflows/ci.yml/badge.svg)](https://github.com/atharvalovekar/realdeps/actions/workflows/ci.yml)

Python 3.11–3.13 · zero dependencies · GitHub Action

Stops risky new dependencies at the pull request, before they are installed.

AI coding assistants now write a large share of new code, and they sometimes
suggest packages that do not exist. A 2025 USENIX Security study generated
576,000 code samples and found that at least 5.2% of packages suggested by
commercial models and 21.7% by open-source models did not exist, with 205,474
unique made-up names ([Spracklen et al.](https://www.usenix.org/conference/usenixsecurity25/presentation/spracklen)).
An attacker can register one of those names, or a look-alike of a popular
package, and wait for someone to install it. This is often called
*slopsquatting* or *typosquatting*.

Lockfile scanners and CVE tools check packages that are already known to be bad.
RealDeps checks the **new names a change adds** and asks simpler questions
that catch an attack before anyone has reported it:

| Check | Level |
|---|---|
| Name does not exist on PyPI or npm | block |
| Looks like a popular package (typo, swapped letters, separators, `rn`→`m`, added `python-`/`-js`) | block if also new, little used or runs install scripts, else warn |
| First published in the last 30 days | warn (block with a look-alike) |
| Runs code at install time (`preinstall`, `install`, `postinstall`) | warn (block if new or look-alike) |
| Fewer than 100 downloads last week | warn |
| Only one release | warn |
| No linked source repository | info |

Every finding says why in plain words, with the file and line.

## In a pull request

```yaml
# .github/workflows/realdeps.yml
on: pull_request
jobs:
  realdeps:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: atharvalovekar/realdeps@v1.0.0
        with:
          fail-on: block        # or warn, never
          allow: ""             # comma-separated names you have reviewed
```

Findings show as annotations on the changed lines, and a table goes into the
job summary. The check fails when anything is blocked. On a `push` event the
action compares with the commit before the push. This repository runs the
action on itself in CI (`action-selftest`).

## On the command line

```bash
pip install .
realdeps check --base origin/main          # new deps vs a git ref
realdeps check --all                       # every declared dependency
realdeps check requirements.txt --format md
```

Reads `requirements*.txt`, `pyproject.toml` (PEP 621 and Poetry) and
`package.json`. No third-party dependencies; Python 3.11+.

## Demo

`examples/pr/` holds a small change that adds six dependencies. Registry data
for the demo comes from `examples/registry_fixture.json`, which is
**illustrative, not real package records**, so the demo runs offline and gives
the same result every time:

```bash
cd examples/pr/head
realdeps check requirements.txt package.json --base-dir ../base \
  --registry-fixture ../../registry_fixture.json --today 2026-12-16
```

```
requirements.txt:5  reqeusts (pypi)
  BLOCK 'reqeusts' does not exist on PyPI. ... Did you mean 'requests'?

requirements.txt:6  fastapi-jwt-guardian (pypi)
  BLOCK 'fastapi-jwt-guardian' does not exist on PyPI. ...

package.json:6  expresss (npm)
  BLOCK 'expresss' looks like the popular package 'express' (1 edit away).
  BLOCK First published 4 days ago.
  BLOCK Runs code at install time (postinstall).
  ...

No concerns: python-dotenv, zod
```

The `live-smoke` CI job runs the same change against the real PyPI and npm
registries. On Dec 16, 2026 it blocked all three new PyPI names (none of them
exist) and warned on `expresss`, which does exist on npm as an old,
single-release look-alike of `express`. `python-dotenv` and `zod` passed.

## How it works

```
realdeps/parse.py     manifests -> (ecosystem, normalised name, file, line)
realdeps/diff.py      which names are new compared with the base
realdeps/registry.py  PyPI JSON API, npm registry and download counts (cached)
realdeps/names.py     look-alike detection (Damerau-Levenshtein + rules)
realdeps/checks.py    findings and levels
realdeps/report.py    text, Markdown summary, GitHub annotations
```

## Limits

- Checks names declared in manifests, not transitive dependencies in lockfiles.
- The popular-name lists are seed lists; `scripts/refresh_popular.py` pulls the top PyPI packages.
- A real new package from a trusted team will warn; add it to `allow`.
- Not a malware scanner: it flags risk signals, it does not read package code.
