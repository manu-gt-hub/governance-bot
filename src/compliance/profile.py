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

__all__ = ["SCHEMA_PATH", "Profile", "household_use", "load_profile"]


# Any of these means the data is not used only at home, whatever the profile declares.
OUTSIDE_HOME = {
    "product.public_website_or_app": "the website or app is public",
    "product.sells_online": "it sells online",
    "product.product_with_digital_elements_sold": "it is sold as a product",
}
OTHER_PEOPLE = {"customers", "employees", "patients"}


def _outside_home(profile: Profile) -> list[str]:
    reasons = [text for path, text in OUTSIDE_HOME.items() if profile.get(path) is True]
    people = OTHER_PEOPLE & set(profile.get("personal_data.data_subjects") or [])
    return reasons + [f"it has data about {p}" for p in sorted(people)]


def household_use(profile: Profile) -> bool:
    """Purely personal or household use (GDPR art. 2.2.c): declared, and nothing contradicts it."""
    return profile.get("personal_data.household_use") is True and not _outside_home(profile)


def load_profile(path: Path, today: dt.date | None = None) -> Profile:
    profile = _load(path, SCHEMA_PATH, today)
    data = profile.data
    if data.get("personal_data", {}).get("processed") is False and (
        data["personal_data"].get("categories") or data["personal_data"].get("special_categories")
    ):
        profile.warnings.append("personal_data.processed is false but data categories are listed")
    if profile.get("personal_data.household_use") is True and _outside_home(profile):
        why = ", ".join(_outside_home(profile))
        profile.warnings.append(f"personal_data.household_use is ignored: {why}")
    return profile
