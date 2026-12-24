"""Architecture module: catalog, profile, evaluation and report (no network)."""

import datetime as dt
import json

from common import ROOT
from common.conditions import evaluate
from common.feeds import Item, load_sources, validate_sources
from common.profile import Profile
from radar import watch
from radar.catalog import AREAS, load_catalog, validate_catalog
from radar.evaluate import run
from radar.profile import load_profile
from radar.report import MARKER, publish_texts, to_json, to_markdown
from radar_tests.conftest import profile_dict


def _by_id(result):
    return {f.pattern.id: f for f in result.findings}


def test_catalog_is_valid_and_covers_every_area():
    catalog = load_catalog()
    assert validate_catalog(catalog) == []
    assert {a.area for a in catalog} == set(AREAS)


def test_validate_catalog_reports_problems():
    catalog = load_catalog()
    area = catalog[0]
    broken = area.items[0].__class__(
        **{**area.items[0].__dict__, "ring": "maybe", "sources": (), "added": "ayer"}
    )
    area.items = [broken, broken]
    problems = " ".join(validate_catalog([area]))
    assert "ring must be" in problems and "no sources" in problems
    assert "added must be" in problems and "duplicate id" in problems


def test_in_any_condition():
    p = Profile({"ai": {"kinds": ["rag"]}})
    assert evaluate({"field": "ai.kinds", "in_any": ["agents", "rag"]}, p) is True
    assert evaluate({"field": "ai.kinds", "in_any": ["agents"]}, p) is False
    assert evaluate({"field": "x.y", "in_any": ["a"]}, p) is None


def test_hub_own_profile_is_valid():
    assert load_profile(ROOT / "architecture.yml").valid


def test_profile_warns_on_contradictions(arch_project):
    root = arch_project(profile_dict(**{"ai.used": False}))
    assert any("ai.used is false" in w for w in load_profile(root / "architecture.yml").warnings)


def test_statuses(arch_project):
    root = arch_project(
        profile_dict(),
        {
            "src/app.py": "from rank_bm25 import BM25Okapi\n",
            "evals/cases.yml": "- q: hola\n",
            "src/train.py": "from peft import LoraConfig\n",
        },
    )
    found = _by_id(run(root, root / "architecture.yml"))
    assert found["ai.contextual-hybrid-retrieval"].status == "in-use"
    assert found["ai.llm-evals"].status == "in-use"
    assert found["ai.fine-tuning-first"].status == "review"  # hold, but used
    assert found["deployment.gitops"].status == "consider"  # trial, not used
    assert found["deployment.progressive-delivery"].status == "not-applicable"  # stage mvp
    assert found["models.local-open-weights"].status == "not-applicable"
    assert "data.medallion" not in found  # area data does not apply (data.used false)


def test_unknown_profile_fields_give_unknown(arch_project):
    root = arch_project(profile_dict(**{"deployment.containers": "unknown"}))
    f = _by_id(run(root, root / "architecture.yml"))["deployment.multi-arch-images"]
    assert f.status == "unknown" and f.unknown_fields == ["deployment.containers"]


def test_only_selected_areas(arch_project):
    root = arch_project(profile_dict(areas=["testing"]))
    result = run(root, root / "architecture.yml")
    assert result.areas == ["testing"]
    assert all(f.pattern.area == "testing" for f in result.findings)


def test_report_markdown_and_json(arch_project):
    root = arch_project(profile_dict(), {"src/app.py": "import ollama\n"})
    result = run(root, root / "architecture.yml")
    md = to_markdown(result, "spanish")
    assert md.startswith(MARKER) and "Radar de arquitectura: demo" in md
    assert "💡 Considerar" in md and "https://" in md
    en = to_markdown(result, "english")
    assert "Architecture radar: demo" in en
    data = json.loads(to_json(result, "en"))
    assert data["summary"]["consider"] == result.count("consider")
    assert publish_texts("es")["marker"] == MARKER


def test_invalid_profile_report(arch_project):
    root = arch_project({"schema_version": 1})
    result = run(root, root / "architecture.yml")
    assert not result.profile.valid and "no es válido" in to_markdown(result, "es")


def test_watch_yml_is_valid_and_has_areas():
    config = load_sources(watch.SOURCES)
    assert validate_sources(config) == []
    assert {s["area"] for s in config["sources"]} <= set(AREAS)


def test_watch_writes_monthly_issue(tmp_path, monkeypatch):
    state = tmp_path / "state.json"
    state.write_text('{"kubernetes": []}', encoding="utf-8")
    monkeypatch.setattr(watch, "STATE", state)

    def fetcher(source, _today):
        if source["id"] == "kubernetes":
            return [
                Item("k1", "Kubernetes v1.36: deprecations and removals", "https://k"),
                Item("k2", "KubeCon recap: deprecations everywhere", "https://k2"),
                Item("k3", "Contributor spotlight", "https://k3"),
            ]
        return []

    watch.run(tmp_path / "out", "es", dt.date(2026, 12, 14), fetcher)
    body = (tmp_path / "out" / "watch.md").read_text(encoding="utf-8")
    assert body.startswith("# Radar mensual 2026-12")
    assert "## Despliegues" in body and "Kubernetes v1.36" in body
    assert "KubeCon" not in body  # excluded keyword
    assert "Contributor spotlight" not in body  # no decision keyword


def test_profile_with_todo_is_valid_and_lists_unfilled_fields(tmp_path):
    text = (ROOT / "architecture.yml").read_text(encoding="utf-8")
    text = text.replace("name: governance-bot", "name: TODO").replace("stage: mvp", "stage: TODO")
    path = tmp_path / "architecture.yml"
    path.write_text(text, encoding="utf-8")
    p = load_profile(path)
    assert p.valid, p.errors
    assert {"project.name", "project.stage"} <= set(p.unfilled)
    assert p.get("project.stage") == "unknown"


def test_report_details_only_the_top_findings(arch_project):
    from radar.report import MAX_DETAILED, split_open

    root = arch_project(profile_dict(**{"project.stage": "production"}))
    result = run(root, root / "architecture.yml")
    detailed, rest = split_open(result)
    assert len(detailed) <= MAX_DETAILED
    assert all(f.status in ("review", "consider", "explore") for f in detailed)
    open_count = sum(result.count(s) for s in ("review", "consider", "explore", "unknown"))
    assert len(detailed) + len(rest) == open_count
    md = to_markdown(result, "es")
    assert md.count("\n### ") == len(detailed)
    if rest:
        assert f"de menor prioridad ({len(rest)})" in md
