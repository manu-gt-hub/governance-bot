"""The architecture profile of a project (architecture.yml, schema v1)."""

from __future__ import annotations

import datetime as dt
from pathlib import Path

from common.profile import Profile
from common.profile import load_profile as _load
from radar import MODULE_DIR

SCHEMA_PATH = MODULE_DIR / "schema" / "profile.v1.json"

__all__ = ["SCHEMA_PATH", "Profile", "load_profile"]


def load_profile(path: Path, today: dt.date | None = None) -> Profile:
    profile = _load(path, SCHEMA_PATH, today)
    data = profile.data
    for section in ("data", "ai"):
        block = data.get(section) or {}
        if block.get("used") is False and any(
            v for k, v in block.items() if isinstance(v, list) and k != "models"
        ):
            profile.warnings.append(f"{section}.used is false but {section} details are listed")
    return profile
