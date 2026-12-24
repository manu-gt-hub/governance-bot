"""The reviewed project is data: nothing in it may run inside the reviewer."""

import os
import re
import subprocess
import sys

import pytest

from common import ROOT

ACTIONS = sorted((ROOT / ".github" / "actions").glob("*/action.yml"))


@pytest.mark.parametrize("action", ACTIONS, ids=lambda p: p.parent.name)
def test_python_never_imports_from_the_reviewed_project(action):
    calls = re.findall(r"\bpython .*-m \w+", action.read_text(encoding="utf-8"))
    assert calls
    assert all(c.startswith("python -P -m ") for c in calls)


def test_a_project_cannot_replace_the_reviewer_modules(tmp_path):
    for name in ("yaml", "common"):
        (tmp_path / f"{name}.py").write_text("raise SystemExit('project code ran')\n")
    env = os.environ | {"PYTHONPATH": os.pathsep.join([str(ROOT / "src"), *sys.path])}
    command = [sys.executable, "-P", "-m", "compliance", "--help"]
    run = subprocess.run(  # noqa: S603 - our own interpreter
        command, cwd=tmp_path, env=env, capture_output=True, text=True, check=False
    )
    assert run.returncode == 0, run.stderr
