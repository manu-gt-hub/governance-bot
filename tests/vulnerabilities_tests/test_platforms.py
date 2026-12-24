"""Languages, servers and GitHub Actions of a project (no network)."""

import datetime as dt

import pytest

import security_check as gate
from vulnerabilities import review as module
from vulnerabilities.platforms import action_advisories, platforms
from vulnerabilities.report import to_markdown

TODAY = dt.date(2026, 11, 1)
PHP = "CVE-2026-109618"  # exploited since October 2026; fixed in 8.4.27


def test_what_a_project_runs_on():
    docker = (
        "FROM docker.io/library/node:22-slim AS js\nFROM php:8.4.10-fpm\nFROM js\nFROM myapp:1\n"
    )
    kube = "      - image: pgvector/pgvector:0.8.7-pg17  # arm64\n        image: evil/python:3.1\n"
    flow = (
        "  - uses: actions/checkout@v4\n  - uses: ./local\n  - uses: me/private@v1\n"
        "  - uses: a/b/sub@0123456789012345678901234567890123456789 # v2.1.3\n  - uses: c/d@main\n"
    )
    files = {"Dockerfile": docker, "k8s/db.yaml": kube, ".github/workflows/ci.yml": flow}
    found, unknown = platforms(files | {".python-version": "3.12\n"}, owner="me")
    assert found == {
        ("Bitnami", "node", "22.9999.9999"),
        ("Bitnami", "php", "8.4.10"),
        ("Bitnami", "postgresql", "17.9999"),
        ("Bitnami", "python", "3.12.9999"),
        ("GitHub Actions", "actions/checkout", "4.9999.9999"),
        ("GitHub Actions", "a/b", "2.1.3"),
    }
    assert unknown == {"myapp:1", "evil/python:3.1", "c/d@main"}


@pytest.mark.parametrize(
    ("version", "hit"),
    [("45.9999.9999", True), ("46.0.1", False), ("46.9999.9999", False), ("1.9999.9999", True)],
)
def test_versions_of_actions_are_compared_here(monkeypatch, version, hit):
    events = [{"introduced": "0"}, {"fixed": "46.0.1"}]
    entry = {"package": {"name": "x/y"}, "ranges": [{"events": events}], "versions": []}
    if version.startswith("1."):
        entry |= {"ranges": [], "versions": ["1"]}
    answer = {"vulns": [{"id": "GHSA-1", "aliases": None, "affected": [entry]}]}
    monkeypatch.setattr(gate, "fetch", lambda url, body=None: answer)
    assert bool(action_advisories([("GitHub Actions", "x/y", version)])) is hit


@pytest.fixture
def php(tmp_path, monkeypatch):
    """php(tag, ...) reviews a project that moves from no image to that one."""

    def fixed(version):
        return [int(n) for n in version.split(".")] >= [8, 4, 27]

    def advisories(deps):
        text = {"id": "BIT-php", "ids": ["BIT-php", PHP], "summary": "RCE", "severity": "Critical"}
        rest = {"fixed": ["8.4.27"], "links": []}
        return [
            {"ecosystem": e, "name": n, "version": v} | text | rest
            for e, n, v in deps
            if not fixed(v)
        ]

    kev = {"vulnerabilities": [{"cveID": PHP, "dateAdded": "2026-10-26"}]}
    monkeypatch.setattr(gate, "advisories", advisories)
    monkeypatch.setattr(gate, "fetch", lambda url, body=None: kev)

    def run(tag, exploited=True, today=TODAY):
        if not exploited:
            kev["vulnerabilities"].clear()
        (tmp_path / "Dockerfile").write_text(f"FROM php:{tag}\n")
        base = tmp_path / "base"
        base.mkdir()
        return module.review(tmp_path, base, today)

    return run


@pytest.mark.parametrize("tag", ["8.4.10-fpm", "7.4-cli"])
def test_an_exploited_language_blocks(php, tag):
    r = php(tag)
    assert r["blocked"] and "`php`" in to_markdown(r, "en")


def test_a_moving_tag_with_the_fix_asks_to_rebuild(php):
    r = php("8.4-fpm")
    assert not r["blocked"] and not r["findings"]
    assert "Rebuild the image of `php` 8.4:" in to_markdown(r, "en")


def test_the_rebuild_notice_is_only_for_recent_flaws(php):
    assert php("8.4-fpm", today=dt.date(2027, 6, 1))["rebuild"] == []


def test_a_moving_tag_with_pending_flaws_is_one_row_and_does_not_block(php):
    r = php("7.4-cli", exploited=False)
    assert not r["blocked"] and "1 known flaws" in to_markdown(r, "en")
