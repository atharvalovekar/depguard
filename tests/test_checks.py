from datetime import datetime, timezone

from depguard.checks import BLOCK, INFO, WARN, Policy, check
from depguard.names import distance, lookalike
from depguard.parse import Dep
from depguard.registry import PackageInfo

NOW = datetime(2026, 12, 16, tzinfo=timezone.utc)
OLD = datetime(2015, 1, 1, tzinfo=timezone.utc)
NEW = datetime(2026, 12, 12, tzinfo=timezone.utc)


def dep(name, eco="pypi"):
    return Dep(eco, name, name, "requirements.txt", 1)


def codes(fs):
    return {(f.code, f.level) for f in fs}


def test_distance_counts_transpositions_as_one():
    assert distance("reqeusts", "requests") == 1 and distance("abc", "abc") == 0


def test_lookalikes():
    assert lookalike("pypi", "reqeusts")[0] == "requests"
    assert lookalike("pypi", "scikitlearn")[0] == "scikit-learn"
    assert lookalike("pypi", "rnatplotlib")[0] == "matplotlib"
    assert lookalike("npm", "expresss")[0] == "express"
    assert lookalike("pypi", "requests") is None
    assert lookalike("pypi", "pytest-cov") is None and lookalike("npm", "preact") is None


def test_missing_package_blocks_and_suggests():
    fs = check(dep("reqeusts"), PackageInfo(False), Policy(), NOW)
    assert fs[0].level == BLOCK and "requests" in fs[0].message


def test_established_package_is_clean():
    assert check(dep("flask"), PackageInfo(True, OLD, 80, True, [], 9_000_000), Policy(), NOW) == []


def test_new_lookalike_with_install_script_blocks():
    fs = check(dep("expresss", "npm"), PackageInfo(True, NEW, 1, False, ["postinstall"], 40), Policy(), NOW)
    assert {("lookalike", BLOCK), ("new", BLOCK), ("install-script", BLOCK), ("no-repo", INFO)} <= codes(fs)


def test_new_unknown_package_only_warns():
    fs = check(dep("pandas-quickstats"), PackageInfo(True, NEW, 1, False, [], 12), Policy(), NOW)
    assert all(f.level != BLOCK for f in fs) and ("new", WARN) in codes(fs)


def test_old_lookalike_with_real_use_only_warns():
    fs = check(dep("request"), PackageInfo(True, OLD, 20, True, [], 50_000), Policy(), NOW)
    assert codes(fs) == {("lookalike", WARN)}


def test_allow_list_skips():
    assert check(dep("reqeusts"), PackageInfo(False), Policy(allow=frozenset({"reqeusts"})), NOW) == []
