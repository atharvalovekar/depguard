from depguard.diff import added
from depguard.parse import parse

REQ = """# app deps
requests>=2.31  # http
Flask_Cors==4.0
-r other.txt
git+https://github.com/x/y.git
./local-pkg
"""


def test_requirements_names_are_normalised_and_options_skipped():
    deps = parse("requirements.txt", REQ)
    assert [(d.name, d.line) for d in deps] == [("requests", 2), ("flask-cors", 3)]


def test_pyproject_project_and_poetry():
    txt = '[project]\ndependencies = ["httpx>=0.27", "Rich"]\n[project.optional-dependencies]\ndev = ["pytest"]\n[tool.poetry.dependencies]\npython = "^3.11"\nloguru = "*"\n'
    assert {d.name for d in parse("pyproject.toml", txt)} == {"httpx", "rich", "pytest", "loguru"}


def test_package_json_skips_local_and_git_specs():
    txt = '{"dependencies": {"zod": "^3", "mine": "file:../mine"}, "devDependencies": {"@types/node": "^20", "x": "github:a/b"}}'
    assert {d.name for d in parse("package.json", txt)} == {"zod", "@types/node"}


def test_added_only_reports_new_names():
    new = added("requirements.txt", "requests\npandas\nnumpy\n", "requests\npandas==2.0\n")
    assert [d.name for d in new] == ["numpy"]
