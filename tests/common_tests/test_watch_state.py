"""scripts/watch-state.sh keeps the watchers' state in its own branch (local bare remote)."""

import shutil
import subprocess

import pytest

from common import ROOT

SCRIPT = ROOT / "scripts" / "watch-state.sh"


def git(cwd, *args):
    return subprocess.run(  # noqa: S603
        ["git", *args],  # noqa: S607
        cwd=cwd,
        capture_output=True,
        text=True,
        check=True,
    ).stdout


def state(repo, action, module):
    return subprocess.run(  # noqa: S603
        ["bash", "scripts/watch-state.sh", action, module],  # noqa: S607
        cwd=repo,
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.fixture
def clone(tmp_path):
    remote = tmp_path / "remote.git"
    git(tmp_path, "init", "-q", "--bare", str(remote))

    def new(name):
        repo = tmp_path / name
        git(tmp_path, "clone", "-q", str(remote), str(repo))
        git(repo, "config", "user.name", "test")
        git(repo, "config", "user.email", "test@example.com")
        for module in ("compliance", "architecture"):
            (repo / "modules" / module).mkdir(parents=True)
        (repo / "scripts").mkdir()
        shutil.copy(SCRIPT, repo / "scripts")
        return repo

    return new


def path(repo, module):
    return repo / "modules" / module / "watch-state.json"


def test_each_watcher_keeps_the_state_of_the_other(clone):
    one, two = clone("one"), clone("two")
    for repo, module in ((one, "compliance"), (two, "architecture")):
        assert state(repo, "load", module).returncode == 0
        assert not path(repo, module).exists()  # nothing saved yet: seeds
        path(repo, module).write_text(f'{{"{module}": []}}\n', encoding="utf-8")
        run = state(repo, "save", module)
        assert run.returncode == 0, run.stderr
    third = clone("three")
    for module in ("compliance", "architecture"):
        assert state(third, "load", module).returncode == 0
        assert path(third, module).read_text(encoding="utf-8") == f'{{"{module}": []}}\n'
    assert git(third, "ls-tree", "--name-only", "origin/watch-state").split() == [
        "architecture.json",
        "compliance.json",
    ]


def test_saving_the_same_state_adds_no_commit(clone):
    repo = clone("one")
    path(repo, "compliance").write_text("{}\n", encoding="utf-8")
    assert state(repo, "save", "compliance").returncode == 0
    assert "unchanged" in state(repo, "save", "compliance").stdout
    git(repo, "fetch", "-q", "origin", "watch-state")
    assert git(repo, "rev-list", "--count", "FETCH_HEAD").strip() == "1"


def test_an_unreachable_remote_never_looks_like_an_empty_state(clone):
    repo = clone("one")
    path(repo, "compliance").write_text("{}\n", encoding="utf-8")
    git(repo, "remote", "set-url", "origin", str(repo / "missing.git"))
    assert state(repo, "load", "compliance").returncode != 0
    assert path(repo, "compliance").exists()


def test_a_failed_download_of_the_laws_does_not_hide_the_news():
    text = (ROOT / ".github/workflows/watch-compliance.yml").read_text(encoding="utf-8")
    steps = ["News in official sources", "Save the watch state", "Corpus texts"]
    positions = [text.index(f"- name: {step}") for step in steps]
    assert positions == sorted(positions)
