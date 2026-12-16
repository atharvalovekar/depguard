"""Package registry lookups (PyPI, npm) with a JSON fixture stand-in for tests and offline runs."""
from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone

UA = "depguard/0.1 (+https://github.com/atharvalovekar/depguard)"


@dataclass
class PackageInfo:
    exists: bool
    created: datetime | None = None
    releases: int = 0
    has_repo: bool = False
    install_scripts: list[str] = field(default_factory=list)
    weekly_downloads: int | None = None


def _get(url: str, timeout: float = 15) -> dict | None:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise


def _iso(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(timezone.utc)


class LiveRegistry:
    def __init__(self) -> None:
        self._cache: dict[tuple[str, str], PackageInfo] = {}

    def info(self, ecosystem: str, name: str) -> PackageInfo:
        key = (ecosystem, name)
        if key not in self._cache:
            self._cache[key] = self._pypi(name) if ecosystem == "pypi" else self._npm(name)
        return self._cache[key]

    def _pypi(self, name: str) -> PackageInfo:
        js = _get(f"https://pypi.org/pypi/{urllib.parse.quote(name)}/json")
        if js is None:
            return PackageInfo(exists=False)
        uploads = [f["upload_time_iso_8601"] for files in js.get("releases", {}).values() for f in files if f.get("upload_time_iso_8601")]
        urls = js.get("info", {}).get("project_urls") or {}
        repo = any(h in (u or "") for u in urls.values() for h in ("github.com", "gitlab.com", "bitbucket.org", "codeberg.org"))
        dl = None
        try:
            stats = _get(f"https://pypistats.org/api/packages/{urllib.parse.quote(name)}/recent")
            dl = stats["data"]["last_week"] if stats else None
        except Exception:  # download stats are a nice-to-have
            dl = None
        return PackageInfo(True, min(map(_iso, uploads)) if uploads else None,
                           sum(1 for files in js.get("releases", {}).values() if files), repo, [], dl)

    def _npm(self, name: str) -> PackageInfo:
        js = _get(f"https://registry.npmjs.org/{urllib.parse.quote(name, safe='@')}")
        if js is None or "versions" not in js:
            return PackageInfo(exists=False)
        latest = (js.get("dist-tags") or {}).get("latest")
        scripts = ((js["versions"].get(latest) or {}).get("scripts") or {}) if latest else {}
        hooks = [k for k in ("preinstall", "install", "postinstall") if k in scripts]
        repo = bool(js.get("repository"))
        dl = None
        try:
            d = _get(f"https://api.npmjs.org/downloads/point/last-week/{urllib.parse.quote(name, safe='@')}")
            dl = d.get("downloads") if d else None
        except Exception:
            dl = None
        created = (js.get("time") or {}).get("created")
        return PackageInfo(True, _iso(created) if created else None, len(js["versions"]), repo, hooks, dl)


class FixtureRegistry:
    """Reads {"pypi": {"name": {...}}, "npm": {...}} from a JSON file. Unknown names do not exist."""

    def __init__(self, path: str) -> None:
        with open(path) as f:
            self.data = json.load(f)

    def info(self, ecosystem: str, name: str) -> PackageInfo:
        d = self.data.get(ecosystem, {}).get(name)
        if d is None:
            return PackageInfo(exists=False)
        return PackageInfo(True, _iso(d["created"]) if d.get("created") else None, d.get("releases", 1),
                           d.get("has_repo", False), d.get("install_scripts", []), d.get("weekly_downloads"))
