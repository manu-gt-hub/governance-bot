"""Watchers: parsing of feeds, pages and the BOE summary on inline samples (no network)."""

import datetime as dt
import json

from common import feeds
from common.feeds import Item

RSS = b"""<?xml version="1.0"?><rss version="2.0"><channel><title>x</title>
<item><title>EDPB adopts guidelines on AI</title><link>https://ex.org/a</link>
<guid>https://ex.org/a</guid><pubDate>Mon, 07 Dec 2026 10:00:00 GMT</pubDate></item>
<item><title>Second</title><link>https://ex.org/b</link></item></channel></rss>"""

ATOM = b"""<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom"><title>x</title>
<entry><title>Modular monolith</title><id>tag:ex,1</id>
<link rel="alternate" href="https://ex.org/mm"/><updated>2026-12-01T00:00:00Z</updated></entry>
</feed>"""

PAGE = """<html><body><nav><a href="/">Inicio</a></nav>
<a href="/prensa/notas/la-aepd-publica-una-guia">La AEPD publica una guía sobre IA</a>
<a href="/prensa/notas/la-aepd-publica-una-guia#top">La AEPD publica una guía sobre IA</a>
<a href="https://otro.es/prensa/notas/x">Enlace externo a otro sitio web</a>
<a href="/prensa/notas/otra">Leer más</a></body></html>"""

BOE = {
    "status": {"code": "200"},
    "data": {
        "sumario": {
            "diario": [
                {
                    "sumario_diario": {"identificador": "BOE-S-2026-300"},
                    "seccion": [
                        {
                            "departamento": [
                                {
                                    "epigrafe": [
                                        {
                                            "item": [
                                                {
                                                    "identificador": "BOE-A-2026-1",
                                                    "titulo": "Ley de Protección de Datos ...",
                                                    "url_html": "https://www.boe.es/a1",
                                                },
                                                {
                                                    "identificador": "BOE-A-2026-2",
                                                    "titulo": "Orden de pesca",
                                                    "url_pdf": {"texto": "https://b/p.pdf"},
                                                },
                                            ]
                                        }
                                    ]
                                }
                            ]
                        }
                    ],
                }
            ]
        }
    },
}


def test_parse_rss_and_atom():
    rss = feeds.parse_feed(RSS)
    assert [i.title for i in rss] == ["EDPB adopts guidelines on AI", "Second"]
    assert rss[0].url == "https://ex.org/a" and "2026" in rss[0].published
    atom = feeds.parse_feed(ATOM)
    assert atom == [Item("tag:ex,1", "Modular monolith", "https://ex.org/mm", atom[0].published)]


def test_parse_page_keeps_same_host_matching_links_with_text():
    items = feeds.parse_page(PAGE, "https://www.aepd.es/prensa/notas", "/prensa/notas/.+")
    assert [i.url for i in items] == ["https://www.aepd.es/prensa/notas/la-aepd-publica-una-guia"]


def test_parse_boe_summary_finds_provisions_only():
    items = feeds.parse_boe_summary(json.dumps(BOE).encode())
    assert [(i.id, i.url) for i in items] == [
        ("BOE-A-2026-1", "https://www.boe.es/a1"),
        ("BOE-A-2026-2", "https://b/p.pdf"),
    ]


def test_keywords_ignore_accents_and_case():
    item = Item("1", "Ley de PROTECCION de datos", "u")
    assert feeds.matches_keywords(item, ["protección de datos"])
    assert not feeds.matches_keywords(item, ["inteligencia artificial"])
    assert feeds.matches_keywords(item, [])


def _fetcher(items_by_source):
    def fetch(source, _today):
        value = items_by_source[source["id"]]
        if isinstance(value, Exception):
            raise value
        return value

    return fetch


def test_first_run_seeds_then_reports_only_new_matching_items():
    config = {
        "keywords": ["datos"],
        "sources": [{"id": "s", "name": "S", "type": "feed", "url": "https://x"}],
    }
    a, b, c = Item("a", "datos 1", "u"), Item("b", "datos 2", "u"), Item("c", "pesca", "u")
    results, state = feeds.run(config, {}, dt.date(2026, 12, 13), _fetcher({"s": [a]}))
    assert results[0].seeded and not results[0].new and state == {"s": ["a"]}
    results, state = feeds.run(config, state, dt.date(2026, 12, 14), _fetcher({"s": [a, b, c]}))
    assert [i.id for i in results[0].new] == ["b"]
    assert state["s"][:3] == ["b", "c", "a"]


def test_errors_are_reported_not_raised_and_body_lists_them():
    config = {"sources": [{"id": "s", "name": "S", "type": "feed", "url": "https://x"}]}
    results, state = feeds.run(config, {"s": []}, None, _fetcher({"s": OSError("boom")}))
    assert "boom" in results[0].error and state == {"s": []}
    body = feeds.to_markdown(results, "T", "intro", {"errors": "Errores"})
    assert "## Errores" in body and "boom" in body


def test_empty_body_when_nothing_new():
    config = {"sources": [{"id": "s", "name": "S", "type": "feed", "url": "https://x"}]}
    results, _ = feeds.run(config, {"s": ["a"]}, None, _fetcher({"s": [Item("a", "t", "u")]}))
    assert feeds.to_markdown(results, "T", "i", {}) == ""


def test_save_state_only_when_changed(tmp_path):
    path = tmp_path / "state.json"
    assert feeds.save_state(path, {"s": ["a"]})
    assert not feeds.save_state(path, {"s": ["a"]})
    assert feeds.load_state(path) == {"s": ["a"]}


def test_validate_sources():
    bad = {
        "sources": [
            {"id": "x", "name": "X", "type": "feed", "url": "http://insecure"},
            {"id": "x", "name": "X", "type": "rss", "url": "https://ok"},
            {"id": "p", "name": "P", "type": "page", "url": "https://ok", "link_pattern": "("},
        ]
    }
    problems = feeds.validate_sources(bad)
    assert any("https" in p for p in problems)
    assert any("duplicate" in p for p in problems)
    assert any("type must be" in p for p in problems)
    assert any("link_pattern" in p for p in problems)


def test_exclude_keywords_global_and_per_source():
    config = {
        "keywords": ["architecture"],
        "exclude_keywords": ["webinar"],
        "sources": [
            {
                "id": "s",
                "name": "S",
                "type": "feed",
                "url": "https://x",
                "exclude_keywords": ["hiring"],
            },
            {"id": "t", "name": "T", "type": "feed", "url": "https://y", "keywords": []},
        ],
    }
    items = {
        "s": [
            Item("1", "Event-driven architecture lessons", "u"),
            Item("2", "Webinar: architecture for everyone", "u"),
            Item("3", "Architecture team is hiring", "u"),
            Item("4", "Release notes", "u"),
        ],
        "t": [Item("5", "Anything at all", "u"), Item("6", "Join our webinar", "u")],
    }
    results, _ = feeds.run(config, {"s": [], "t": []}, None, _fetcher(items))
    assert [i.id for i in results[0].new] == ["1"]
    assert [i.id for i in results[1].new] == ["5"]


def test_a_feed_cannot_inject_markdown_in_the_issue():
    title = "Hi @someone <img src=x> [a](https://evil.example)"
    items = [feeds.Item("1", title, "javascript:alert(1)"), feeds.Item("2", "Ok", "https://a.es/b")]
    result = feeds.SourceResult({"id": "s", "name": "S"}, new=items)
    md = feeds.to_markdown([result], "T", "intro", {})
    assert "- [ ] [Ok](https://a.es/b)" in md
    for bad in ("@someone", " <img", "](https://evil", "](javascript:"):
        assert bad not in md
