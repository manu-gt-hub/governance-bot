"""Load and validate a project profile (YAML) against a JSON Schema.

Fields still set to TODO are turned into "unknown" and listed as unfilled: an unknown
is reported, never treated as false.
"""

from __future__ import annotations

import datetime as dt
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml
from jsonschema import Draft202012Validator

STALE_AFTER_DAYS = 180


@dataclass
class Profile:
    data: dict[str, Any]
    errors: list[str] = field(default_factory=list)  # schema violations: the profile is unusable
    unfilled: list[str] = field(default_factory=list)  # fields left as TODO
    unknown: list[str] = field(default_factory=list)  # yes/no fields set to "unknown"
    warnings: list[str] = field(default_factory=list)

    @property
    def valid(self) -> bool:
        return not self.errors

    def get(self, path: str) -> Any:
        """Value at a dotted path ('personal_data.processed'), None if missing."""
        value: Any = self.data
        for part in path.split("."):
            if not isinstance(value, dict) or part not in value:
                return None
            value = value[part]
        return value


def _schema(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _replace_todo(value: Any, path: str, unfilled: list[str]) -> Any:
    if isinstance(value, dict):
        return {
            k: _replace_todo(v, f"{path}.{k}" if path else k, unfilled) for k, v in value.items()
        }
    if isinstance(value, str) and value.strip().upper() == "TODO":
        unfilled.append(path)
        return "unknown"
    return value


def _unknowns(value: Any, path: str = "") -> list[str]:
    if isinstance(value, dict):
        out: list[str] = []
        for k, v in value.items():
            out += _unknowns(v, f"{path}.{k}" if path else k)
        return out
    return [path] if value == "unknown" else []


def _normalise_dates(value: Any) -> Any:
    """YAML reads 2026-11-11 as a date; the schema expects the ISO string."""
    if isinstance(value, dict):
        return {k: _normalise_dates(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_normalise_dates(v) for v in value]
    if isinstance(value, dt.date):
        return value.isoformat()
    return value


def load_profile(path: Path, schema_path: Path, today: dt.date | None = None) -> Profile:
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return Profile({}, errors=[f"{path.name} not found"])
    except yaml.YAMLError as exc:
        return Profile({}, errors=[f"{path.name} is not valid YAML: {exc}"])
    if not isinstance(raw, dict):
        return Profile({}, errors=[f"{path.name} must be a mapping"])

    unfilled: list[str] = []
    data = _replace_todo(_normalise_dates(raw), "", unfilled)
    validator = Draft202012Validator(_schema(schema_path))
    errors = [
        f"{'.'.join(str(p) for p in e.absolute_path) or '(root)'}: {e.message}"
        for e in sorted(validator.iter_errors(data), key=lambda e: e.path)
    ]
    profile = Profile(data, errors=errors, unfilled=unfilled)
    profile.unknown = [p for p in _unknowns(data) if p not in unfilled]

    reviewed = data.get("reviewed")
    if isinstance(reviewed, str) and reviewed != "unknown":
        try:
            age = ((today or dt.date.today()) - dt.date.fromisoformat(reviewed)).days
            if age > STALE_AFTER_DAYS:
                profile.warnings.append(
                    f"reviewed {age} days ago: confirm it still matches the project"
                )
        except ValueError:
            pass
    return profile
