"""The compliance profile of a project (compliance.yml, schema v1).

Fields still set to TODO are turned into "unknown" and listed as unfilled: an unknown
is reported, never treated as false.
"""

from __future__ import annotations

import datetime as dt
from pathlib import Path

from common.profile import Profile
from common.profile import load_profile as _load
from compliance import MODULE_DIR

SCHEMA_PATH = MODULE_DIR / "schema" / "profile.v1.json"

__all__ = ["SCHEMA_PATH", "Profile", "load_profile"]


def load_profile(path: Path, today: dt.date | None = None) -> Profile:
    profile = _load(path, SCHEMA_PATH, today)
    data = profile.data
    if data.get("personal_data", {}).get("processed") is False and (
        data["personal_data"].get("categories") or data["personal_data"].get("special_categories")
    ):
        profile.warnings.append("personal_data.processed is false but data categories are listed")
    return profile
