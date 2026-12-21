"""Перевірка релізу: метадані, тести, аналіз, збирання та Git."""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
failed = []


def run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        args,
        cwd=ROOT,
        text=True,
        capture_output=True,
        encoding="utf-8",
        check=False,
    )


def check(label: str, ok: bool) -> None:
    print(f"{'OK' if ok else 'FAIL'}: {label}")
    if not ok:
        failed.append(label)


def main() -> int:
    project = tomllib.loads((ROOT / "pyproject.toml").read_text("utf-8"))[
        "project"
    ]
    version = re.search(
        r'__version__ = "([^"]+)"',
        (ROOT / "src/planner/__init__.py").read_text(),
    ).group(1)
    check("назва пакета", project["name"] == "planner-autoservice")
    check(
        "версія 1.0.0",
        version == "1.0.0"
        and "[1.0.0]" in (ROOT / "CHANGELOG.md").read_text(),
    )
    check(
        "ліцензія Apache-2.0",
        "Apache License" in (ROOT / "LICENSE").read_text(),
    )
    tests = run(sys.executable, "-m", "pytest", "--cov", "-q")
    print(tests.stdout)
    check("pytest і coverage", tests.returncode == 0)
    ruff = run(sys.executable, "-m", "ruff", "check", "src", "tests")
    print(ruff.stdout or ruff.stderr)
    check("ruff", ruff.returncode == 0)
    mypy = run(sys.executable, "-m", "mypy", "--strict", "src/planner")
    print(mypy.stdout or mypy.stderr)
    check("mypy", mypy.returncode == 0)
    build = run(sys.executable, "-m", "build")
    print(build.stdout or build.stderr)
    check("build", build.returncode == 0)
    git = shutil.which("git") or r"C:\Program Files\Git\cmd\git.exe"
    tags = run(git, "tag", "--list").stdout.split()
    log = run(git, "log", "--no-merges", "--format=%s").stdout.splitlines()
    merges = run(git, "log", "--merges", "--oneline").stdout.splitlines()
    pattern = re.compile(
        r"^(feat|fix|docs|test|refactor|perf|style|build|ci|chore|"
r"revert)(\([\w.-]+\))?!?: \S"
    )
    check(
    "не менше 10 Conventional Commits",
    sum(bool(pattern.match(x)) for x in log) >= 10,
)
    check("merge commit", bool(merges))
    check("тег v1.0.0", "v1.0.0" in tags)
    print(
        "Усі перевірки пройдено"
        if not failed
        else "Не пройдено: " + ", ".join(failed)
    )
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
