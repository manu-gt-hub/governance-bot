import datetime as dt

from common import ROOT
from compliance.profile import load_profile
from compliance_tests.conftest import profile_dict


def test_template_profile_with_todo_is_valid_and_lists_unfilled_fields(tmp_path):
    # The template shipped to every project, with TODO placeholders
    text = (ROOT / "compliance.yml").read_text(encoding="utf-8")
    text = text.replace("name: governance-bot", "name: TODO").replace(
        "sector: generic", "sector: TODO"
    )
    path = tmp_path / "compliance.yml"
    path.write_text(text, encoding="utf-8")
    p = load_profile(path)
    assert p.valid, p.errors
    assert {"project.name", "project.sector"} <= set(p.unfilled)
    assert p.get("project.sector") == "unknown"  # TODO is never read as a real value


def test_hub_own_profile_is_valid():
    p = load_profile(ROOT / "compliance.yml")
    assert p.valid, p.errors
    assert p.unknown == ["hosting.transfers_outside_eea"]


def test_schema_errors_are_reported(project):
    root = project(
        profile_dict(**{"ai.used": "maybe", "personal_data.special_categories": ["dna"]})
    )
    p = load_profile(root / "compliance.yml")
    assert not p.valid
    assert any(e.startswith("ai.used") for e in p.errors)
    assert any(e.startswith("personal_data.special_categories") for e in p.errors)


def test_unknown_fields_and_warnings(project):
    root = project(
        profile_dict(
            **{
                "reviewed": "2025-01-01",
                "personal_data.large_scale": "unknown",
                "personal_data.processed": False,
            }
        )
    )
    p = load_profile(root / "compliance.yml", today=dt.date(2026, 11, 11))
    assert p.valid
    assert p.unknown == ["personal_data.large_scale"]
    assert any("days ago" in w for w in p.warnings)
    assert any("categories are listed" in w for w in p.warnings)


def test_missing_or_broken_file(tmp_path):
    assert load_profile(tmp_path / "nope.yml").errors == ["nope.yml not found"]
    bad = tmp_path / "compliance.yml"
    bad.write_text("a: [", encoding="utf-8")
    assert "not valid YAML" in load_profile(bad).errors[0]
