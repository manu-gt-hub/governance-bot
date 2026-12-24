"""Helpers: a filled profile and a tiny project on disk."""

from __future__ import annotations

import copy
from pathlib import Path

import pytest
import yaml

BASE_PROFILE = {
    "schema_version": 1,
    "reviewed": "2026-11-01",
    "project": {"name": "demo", "client": "acme", "sector": "generic", "countries": ["ES"]},
    "roles": {"controller": "client", "processors": []},
    "personal_data": {
        "processed": True,
        "categories": ["contact"],
        "special_categories": [],
        "data_subjects": ["customers"],
        "large_scale": False,
        "profiling_or_automated_decisions": False,
    },
    "hosting": {"regions": ["eu-west-1"], "providers": ["aws"], "transfers_outside_eea": False},
    "ai": {
        "used": False,
        "role": "none",
        "purposes": [],
        "models": [],
        "interacts_with_people": False,
        "generates_content": False,
    },
    "product": {
        "public_website_or_app": False,
        "sells_online": False,
        "uses_cookies_or_trackers": False,
        "essential_or_important_entity": False,
        "product_with_digital_elements_sold": False,
    },
    "evaluation": {
        "include": ["src/**", "docs/**", "*.md"],
        "exclude": ["**/fixtures/**"],
        "send_to_llm": False,
        "notes": "",
    },
}


def profile_dict(**changes) -> dict:
    """BASE_PROFILE with changes given as dotted paths: profile_dict(**{"ai.used": True})."""
    data = copy.deepcopy(BASE_PROFILE)
    for path, value in changes.items():
        node = data
        *parents, last = path.split(".")
        for p in parents:
            node = node[p]
        node[last] = value
    return data


@pytest.fixture
def project(tmp_path):
    """Writes a project: project(profile_dict, {"docs/x.md": "text"}) -> its root."""

    def make(profile: dict, files: dict[str, str] | None = None) -> Path:
        root = tmp_path / "project"
        root.mkdir(exist_ok=True)
        (root / "compliance.yml").write_text(yaml.safe_dump(profile), encoding="utf-8")
        for rel, text in (files or {}).items():
            path = root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        return root

    return make
