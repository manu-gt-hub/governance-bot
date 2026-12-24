"""Helpers: a filled architecture profile and a tiny project on disk."""

from __future__ import annotations

import copy
from pathlib import Path

import pytest
import yaml

BASE_PROFILE = {
    "schema_version": 1,
    "reviewed": "2026-12-01",
    "project": {"name": "demo", "kind": ["agent"], "stage": "mvp"},
    "areas": ["software", "ai", "deployment", "testing", "security", "models", "data"],
    "software": {
        "languages": ["python"],
        "style": "modular-monolith",
        "exposes_api": False,
        "async_messaging": False,
    },
    "data": {"used": False, "processing": [], "storage": [], "platforms": [], "volume": "small"},
    "ai": {
        "used": True,
        "kinds": ["rag", "llm"],
        "purposes": ["search"],
        "models": [],
        "data_must_stay_local": False,
    },
    "deployment": {"targets": ["kubernetes"], "containers": True, "iac": True, "ci_cd": True},
    "testing": {"unit": True, "integration": False, "end_to_end": False},
    "security": {"internet_facing": True, "authentication": "oauth", "handles_secrets": True},
    "evaluation": {"include": ["**"], "exclude": ["**/fixtures/**"], "notes": ""},
}


def profile_dict(**changes) -> dict:
    """BASE_PROFILE with changes given as dotted paths: profile_dict(**{"ai.used": False})."""
    data = copy.deepcopy(BASE_PROFILE)
    for path, value in changes.items():
        node = data
        *parents, last = path.split(".")
        for p in parents:
            node = node[p]
        node[last] = value
    return data


@pytest.fixture
def arch_project(tmp_path):
    """Writes a project: arch_project(profile_dict, {"src/x.py": "text"}) -> its root."""

    def make(profile: dict, files: dict[str, str] | None = None) -> Path:
        root = tmp_path / "project"
        root.mkdir(exist_ok=True)
        (root / "architecture.yml").write_text(yaml.safe_dump(profile), encoding="utf-8")
        for rel, text in (files or {}).items():
            path = root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        return root

    return make
