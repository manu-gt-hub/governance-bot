"""The rules themselves: every citation exists in the corpus, conditions are well formed."""

import pytest

from common.conditions import ConditionError, evaluate
from compliance.checklists import load_checklists, validate_rules
from compliance.corpus import citation_error, load_corpus
from compliance.profile import Profile
from compliance.sources import load_sources


def test_checklists_cite_only_the_corpus():
    assert validate_rules(load_checklists()) == []


def test_corpus_matches_sources_and_has_metadata():
    corpus = load_corpus()
    for law in load_sources():
        loaded = corpus[law["id"]]
        assert list(loaded.articles) == law["articles"]
        assert loaded.official_url.startswith(("https://www.boe.es/", "https://eur-lex.europa.eu/"))
        assert loaded.consolidated_as_of


def test_citation_errors():
    corpus = load_corpus()
    assert citation_error("gdpr", "13", corpus) is None
    assert "not in the corpus" in citation_error("gdpr", "99", corpus)
    assert "not in the corpus" in citation_error("nis2", "1", corpus)


def test_validate_rules_catches_problems():
    [core] = load_checklists()
    bad = core.items[0].__class__(
        **{
            **core.items[0].__dict__,
            "id": "other.x",
            "legal_refs": (core.items[0].legal_refs[0].__class__("gdpr", "99"),),
            "patterns": ("(",),
            "applies_if": {"field": "a"},
        }
    )
    core.items.append(bad)
    problems = validate_rules([core])
    assert any("must start with 'core.'" in p for p in problems)
    assert any("article 99" in p for p in problems)
    assert any("bad pattern" in p for p in problems)
    assert any("bad applies_if" in p for p in problems)


@pytest.mark.parametrize(
    "cond,expected",
    [
        ({"field": "a.b", "is": True}, True),
        ({"field": "a.c", "is": True}, None),  # "unknown"
        ({"field": "a.missing", "is": True}, None),
        ({"field": "a.list", "contains": "x"}, True),
        ({"field": "a.list", "not_empty": True}, True),
        ({"field": "a.empty", "not_empty": True}, False),
        ({"field": "a.s", "in": ["energy", "health"]}, True),
        ({"all": [{"field": "a.b", "is": True}, {"field": "a.c", "is": True}]}, None),
        ({"all": [{"field": "a.b", "is": False}, {"field": "a.c", "is": True}]}, False),
        ({"any": [{"field": "a.b", "is": True}, {"field": "a.c", "is": True}]}, True),
        ({"any": [{"field": "a.b", "is": False}, {"field": "a.c", "is": True}]}, None),
        ({"not": {"field": "a.b", "is": True}}, False),
        ({"not": {"field": "a.c", "is": True}}, None),
    ],
)
def test_three_valued_conditions(cond, expected):
    profile = Profile({"a": {"b": True, "c": "unknown", "list": ["x"], "empty": [], "s": "energy"}})
    assert evaluate(cond, profile) is expected


def test_malformed_conditions():
    with pytest.raises(ConditionError):
        evaluate({"field": "a", "is": 1, "in": [1]}, Profile({}))
    with pytest.raises(ConditionError):
        evaluate({}, Profile({}))
