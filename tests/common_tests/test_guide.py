"""The guide is what other repositories follow, so it cannot drift from the files it describes."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def test_guide_template_and_own_workflow_are_the_same():
    template = read("templates/governance.yml")
    assert read(".github/workflows/governance.yml") == template
    assert f"```yaml\n{template}```" in read("docs/use-in-a-repository.md")


def test_guide_names_every_lock_file_that_is_read():
    import security_check

    guide = read("docs/use-in-a-repository.md")
    assert all(f"`{name}`" in guide for name in security_check.LOCKS)
