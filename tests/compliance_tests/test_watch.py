"""The legal watcher writes an issue body in the chosen language (no network)."""

import datetime as dt

from common.feeds import Item, load_sources, validate_sources
from compliance import watch


def test_watch_yml_is_valid():
    assert validate_sources(load_sources(watch.SOURCES)) == []


def test_watch_writes_issue_body(tmp_path, monkeypatch):
    state = tmp_path / "state.json"
    state.write_text('{"boe": [], "edpb-news": []}', encoding="utf-8")
    monkeypatch.setattr(watch, "STATE", state)

    def fetcher(source, _today):
        if source["id"] == "boe":
            return [Item("BOE-A-1", "Real Decreto sobre inteligencia artificial", "https://b")]
        if source["id"] == "edpb-news":
            return [Item("n1", "EDPB statement", "https://e")]
        return []

    results, changed = watch.run(tmp_path / "out", "spanish", dt.date(2026, 12, 14), fetcher)
    body = (tmp_path / "out" / "watch.md").read_text(encoding="utf-8")
    assert changed
    assert body.startswith("# Vigilancia legal 2026-12-14")
    assert "Real Decreto sobre inteligencia artificial" in body and "EDPB statement" in body
    assert "inicializadas" in body  # sources without state were only seeded
