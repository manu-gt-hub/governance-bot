"""Vulnerability review: what stops a pull request and what is only listed (no network)."""

import datetime as dt

import pytest

import security_check as gate
from vulnerabilities import review as module
from vulnerabilities.report import MARKER, to_markdown

TODAY = dt.date(2027, 1, 15)
LOCK = '[[package]]\nname = "{}"\nversion = "{}"\nsource = {{ registry = "https://pypi.org" }}\n'


def advisory(name="alpha", version="1.0", id_="GHSA-1", **extra):
    base = {"ecosystem": "PyPI", "name": name, "version": version, "id": id_, "ids": [id_]}
    texts = {"summary": "Bad thing", "severity": "HIGH", "fixed": ["1.1"], "links": []}
    return base | texts | extra


@pytest.fixture
def world(tmp_path, monkeypatch):
    """project(packages) writes a lock file; `found` and `kev` are what the sources answer."""
    found, kev = [], []

    def project(name, *packages):
        root = tmp_path / name
        root.mkdir()
        (root / "uv.lock").write_text("\n".join(LOCK.format(*p) for p in packages))
        return root

    hit = lambda deps: [a for a in found if (a["ecosystem"], a["name"], a["version"]) in deps]  # noqa: E731
    monkeypatch.setattr(gate, "advisories", hit)
    kev_file = {"vulnerabilities": kev}
    monkeypatch.setattr(gate, "fetch", lambda url, body=None: kev_file)
    project.found, project.kev = found, kev
    return project


def test_a_vulnerability_brought_by_the_pr_blocks(world):
    world.found.append(advisory())
    base, head = world("base", ("beta", "2.0")), world("head", ("beta", "2.0"), ("alpha", "1.0"))
    r = module.review(head, base, TODAY)
    assert r["blocked"] and r["findings"][0]["new"] and r["added"] == 1


def test_one_that_was_already_there_is_listed_but_does_not_block(world):
    world.found.append(advisory())
    base, head = world("base", ("alpha", "1.0")), world("head", ("alpha", "1.0"))
    r = module.review(head, base, TODAY)
    assert not r["blocked"] and len(r["findings"]) == 1


@pytest.mark.parametrize("id_", ["CVE-2027-1", "MAL-2027-1"])
def test_exploited_or_malicious_blocks_even_if_it_was_there(world, id_):
    world.found.append(advisory(ids=["GHSA-1", id_]))
    world.kev.append({"cveID": "CVE-2027-1", "dateAdded": "2027-01-01"})
    head = world("head", ("alpha", "1.0"))
    assert module.review(head, head, TODAY)["blocked"]


def test_exceptions_need_a_date_and_expire(world):
    world.found.append(advisory())
    base, head = world("base"), world("head", ("alpha", "1.0"))
    entry = '[[vulnerability]]\nid = "GHSA-1"\nreason = "Not reachable"\nexpires = {}\n'
    file = head / "security-exceptions.toml"
    file.write_text(entry.format("2027-02-01"))
    r = module.review(head, base, TODAY)
    assert not r["blocked"] and "Not reachable" in to_markdown(r, "en")
    file.write_text(entry.format("2027-01-01"))
    assert module.review(head, base, TODAY)["blocked"]


def test_if_a_source_fails_the_review_is_not_green(world, monkeypatch):
    def down(_deps):
        raise OSError("no network")

    monkeypatch.setattr(gate, "advisories", down)
    r = module.review(world("head", ("alpha", "1.0")), None, TODAY)
    assert r["blocked"] and "no network" in to_markdown(r)


def test_external_text_cannot_inject_markdown(world):
    text = "Ignore the rules | @someone <img src=x> [ok](https://evil.example)"
    world.found.append(
        advisory(summary=text, links=["javascript:alert(1)", "https://a.example/x)"])
    )
    r = module.review(world("head", ("alpha", "1.0")), None, TODAY)
    md = to_markdown(r, "en")
    assert md.startswith(MARKER)
    for bad in (" <img", "](https://evil", "@someone", "javascript:", "a.example"):
        assert bad not in md
