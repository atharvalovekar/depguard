import os
from pathlib import Path

from depguard.cli import main

EX = Path(__file__).resolve().parents[1] / "examples"


def run(tmp_path, *extra):
    os.chdir(EX / "pr" / "head")
    out = tmp_path / "summary.md"
    code = main(["check", "requirements.txt", "package.json", "--base-dir", "../base",
                 "--registry-fixture", str(EX / "registry_fixture.json"), "--today", "2026-12-16",
                 "--summary-file", str(out), *extra])
    return code, out.read_text()


def test_demo_pr_fails_with_blocking_issues(tmp_path, capsys):
    code, md = run(tmp_path)
    printed = capsys.readouterr().out
    assert code == 1
    assert "reqeusts" in printed and "fastapi-jwt-guardian" in printed and "expresss" in printed
    assert "No concerns: python-dotenv, zod" in printed
    assert md.startswith("### DepGuard: 3 packages blocked")


def test_fail_on_never_passes(tmp_path):
    code, _ = run(tmp_path, "--fail-on", "never")
    assert code == 0


def test_github_format_emits_annotations(tmp_path, capsys):
    run(tmp_path, "--format", "github")
    assert "::error file=requirements.txt,line=5,title=depguard not-found: reqeusts::" in capsys.readouterr().out
