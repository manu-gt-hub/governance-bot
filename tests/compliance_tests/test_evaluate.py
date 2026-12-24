import json

from pptx import Presentation

from common.evidence import collect, matches
from compliance.evaluate import run
from compliance.report import MARKER, to_json, to_markdown
from compliance_tests.conftest import profile_dict


def statuses(result) -> dict[str, str]:
    return {f.item.id: f.status for f in result.findings}


def test_missing_documentation_gives_risks_and_missing_evidence(project):
    root = project(profile_dict())
    s = statuses(run(root, root / "compliance.yml"))
    assert s["core.transparency"] == "risk"  # high severity, nothing found
    assert s["core.records-of-processing"] == "missing-evidence"  # medium severity
    assert s["core.cookies"] == "not-applicable"
    assert s["core.dpia"] == "not-applicable"


def test_evidence_by_text_and_by_path(project):
    root = project(
        profile_dict(),
        {
            "docs/legal.md": "## Política de privacidad\nResponsable del tratamiento: ...",
            "docs/SECURITY.md": "Nothing to match here",
        },
    )
    result = run(root, root / "compliance.yml")
    found = {f.item.id: f for f in result.findings}
    assert found["core.transparency"].status == "ok"
    assert found["core.transparency"].evidence == ["docs/legal.md"]
    assert found["core.security"].evidence == ["docs/SECURITY.md"]  # by path


def test_unknown_profile_field_is_reported_not_treated_as_false(project):
    root = project(profile_dict(**{"personal_data.large_scale": "unknown"}))
    f = {f.item.id: f for f in run(root, root / "compliance.yml").findings}["core.dpia"]
    assert f.status == "missing-evidence" and f.applies is None
    assert f.reason == "reason.unknown" and f.params == {"fields": ["personal_data.large_scale"]}


def test_items_escalated_to_a_lawyer(project):
    root = project(
        profile_dict(**{"personal_data.special_categories": ["health"]}),
        {"docs/dpia.md": "Evaluación de impacto (EIPD) ..."},
    )
    found = {f.item.id: f for f in run(root, root / "compliance.yml").findings}
    assert found["core.dpia"].status == "needs-lawyer"
    assert found["core.dpia"].evidence == ["docs/dpia.md"]
    assert found["core.special-categories-basis"].status == "needs-lawyer"


def test_only_included_files_are_read(project):
    root = project(
        profile_dict(),
        {
            "docs/a.md": "política de privacidad",
            "tests/fixtures/x.md": "política de privacidad",
            "other/b.md": "política de privacidad",
            "README.md": "hello",
        },
    )
    files = collect(root, ["src/**", "docs/**", "*.md"], ["**/fixtures/**"])
    assert sorted(files.texts) == ["README.md", "docs/a.md"]


def test_globs():
    assert matches("docs/a/b.md", ["docs/**"])
    assert matches("README.md", ["*.md"]) and not matches("docs/x.md", ["*.md"])
    assert matches("a/b/PRIVACY.md", ["**/*privacy*"])
    assert matches(".git/config", [".git/**"])


def test_pptx_text_is_read(project, tmp_path):
    root = project(profile_dict())
    deck = Presentation()
    slide = deck.slides.add_slide(deck.slide_layouts[1])
    slide.shapes.title.text = "Registro de actividades de tratamiento"
    (root / "docs").mkdir(exist_ok=True)
    deck.save(root / "docs" / "deck.pptx")
    found = {f.item.id: f for f in run(root, root / "compliance.yml").findings}
    assert found["core.records-of-processing"].evidence == ["docs/deck.pptx"]


def test_code_signals_contradicting_the_profile(project):
    root = project(
        profile_dict(),
        {"src/app.py": "import openai\nGTAG = 'googletagmanager.com'\n"},
    )
    signals = {s.field for s in run(root, root / "compliance.yml").signals}
    assert signals == {"ai.used", "product.uses_cookies_or_trackers"}


def test_invalid_profile_is_not_evaluated(project):
    root = project(profile_dict(**{"ai.used": "maybe"}))
    result = run(root, root / "compliance.yml")
    assert not result.profile.valid and result.findings == []
    md = to_markdown(result)
    assert "The profile is not valid" in md and "ai.used" in md


def test_report_markdown_and_json(project):
    root = project(profile_dict(**{"personal_data.large_scale": "unknown"}))
    result = run(root, root / "compliance.yml")
    md = to_markdown(result)
    assert md.startswith(MARKER)
    assert "This is not a compliance opinion" in md
    assert "corpus/eu/gdpr.md#art-13" in md
    assert "`personal_data.large_scale`" in md
    lowered = md.lower().replace("no es un dictamen de cumplimiento", "")
    assert " cumple" not in lowered and "compliant" not in lowered  # never a verdict
    data = json.loads(to_json(result))
    assert data["summary"]["risk"] == sum(f["status"] == "risk" for f in data["findings"])
    assert {"law": "gdpr", "article": "13"} in next(
        f["legal_refs"] for f in data["findings"] if f["id"] == "core.transparency"
    )


def test_report_in_english(project):
    root = project(
        profile_dict(**{"personal_data.large_scale": "unknown"}),
        {"src/app.py": "import openai\n"},
    )
    result = run(root, root / "compliance.yml")
    md = to_markdown(result, "english")
    assert "# Regulatory compliance report: demo" in md
    assert "This is not a compliance opinion" in md
    assert "Are data subjects informed" in md
    assert "[GDPR art. 13]" in md
    assert "Unknown whether it applies" in md
    assert "The code uses an AI or LLM library" in md
    assert "Informe" not in md and "Riesgo" not in md
    data = json.loads(to_json(result, "en"))
    assert data["language"] == "en"
    assert data["signals"][0]["message"] == "The code uses an AI or LLM library"


def test_english_by_default_and_unknown_language_is_reported(project):
    root = project(profile_dict())
    result = run(root, root / "compliance.yml")
    assert "# Regulatory compliance report: demo" in to_markdown(result, None)
    assert "[RGPD art. 13]" in to_markdown(result, "spanish")
    md = to_markdown(result, "klingon")
    assert "# Regulatory compliance report" in md
    assert 'language "klingon" not recognised' in md


HOME = {
    "personal_data.household_use": True,
    "personal_data.data_subjects": ["public"],
    "personal_data.special_categories": ["health"],
    "roles.processors": ["a-model-provider"],
    "hosting.transfers_outside_eea": True,
}


def test_household_use_turns_off_data_protection_law_but_not_security(project):
    root = project(profile_dict(**HOME))
    result = run(root, root / "compliance.yml")
    applicable = {i for i, status in statuses(result).items() if status != "not-applicable"}
    assert applicable == {"core.security"}
    report = to_markdown(result, "english")
    assert "Household use declared:** 10 data protection items" in report
    assert "gdpr.md#art-2)" in report


def test_household_use_does_not_turn_off_other_laws(project):
    root = project(profile_dict(**HOME, **{"product.uses_cookies_or_trackers": True}))
    assert statuses(run(root, root / "compliance.yml"))["core.cookies"] != "not-applicable"


def test_household_use_is_off_unless_declared(project):
    declared = HOME | {"personal_data.household_use": "unknown"}
    missing = {k: v for k, v in HOME.items() if k != "personal_data.household_use"}
    for changes in (declared, missing):
        root = project(profile_dict(**changes))
        assert statuses(run(root, root / "compliance.yml"))["core.lawful-basis"] == "risk"


def test_household_use_is_ignored_when_the_profile_contradicts_it(project):
    for change in (
        {"product.public_website_or_app": True},
        {"personal_data.data_subjects": ["customers"]},
    ):
        root = project(profile_dict(**(HOME | change)))
        result = run(root, root / "compliance.yml")
        assert statuses(result)["core.lawful-basis"] == "risk"
        assert "household_use is ignored" in to_markdown(result, "english")
