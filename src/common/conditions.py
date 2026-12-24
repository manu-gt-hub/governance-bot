"""Conditions over a profile, with three-valued logic (True, False, None = unknown).

A field set to "unknown" (or missing) makes a comparison unknown; unknown is reported,
never treated as false. Conditions are plain data (no code is evaluated):

    {field: a.b, is: value}        equality
    {field: a.b, in: [v1, v2]}     membership of the value
    {field: a.b, contains: v}      the list field contains v
    {field: a.b, in_any: [v1, v2]} the list field contains at least one of the values
    {field: a.b, not_empty: true}  the list field is not empty
    {all: [c1, c2]} / {any: [c1, c2]} / {not: c}
"""

from __future__ import annotations

from typing import Any

from common.profile import Profile

Tri = bool | None
OPERATORS = {"is", "in", "contains", "in_any", "not_empty"}


class ConditionError(ValueError):
    pass


def evaluate(cond: dict, profile: Profile) -> Tri:
    if not isinstance(cond, dict) or not cond:
        raise ConditionError(f"invalid condition: {cond!r}")
    if "all" in cond:
        results = [evaluate(c, profile) for c in cond["all"]]
        if False in results:
            return False
        return None if None in results else True
    if "any" in cond:
        results = [evaluate(c, profile) for c in cond["any"]]
        if True in results:
            return True
        return None if None in results else False
    if "not" in cond:
        result = evaluate(cond["not"], profile)
        return None if result is None else not result
    if "field" not in cond:
        raise ConditionError(f"condition without field: {cond!r}")
    ops = OPERATORS & cond.keys()
    if len(ops) != 1:
        raise ConditionError(f"condition needs exactly one of {sorted(OPERATORS)}: {cond!r}")
    return _compare(profile.get(cond["field"]), ops.pop(), cond)


def _compare(value: Any, op: str, cond: dict) -> Tri:
    if value is None or value == "unknown":
        return None
    if op == "is":
        return value == cond["is"]
    if op == "in":
        return value in cond["in"]
    if not isinstance(value, list):
        raise ConditionError(f"'{op}' needs a list field: {cond['field']}")
    if op == "contains":
        return cond["contains"] in value
    if op == "in_any":
        return any(v in value for v in cond["in_any"])
    return bool(value) == bool(cond["not_empty"])


def fields_in(cond: dict) -> list[str]:
    """Profile fields a condition reads (to explain an unknown result)."""
    if "field" in cond:
        return [cond["field"]]
    out: list[str] = []
    for key in ("all", "any"):
        for c in cond.get(key, []):
            out += fields_in(c)
    if "not" in cond:
        out += fields_in(cond["not"])
    return out
