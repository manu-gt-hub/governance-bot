"""Command line: python -m radar <command>.

validate PROFILE                   check architecture.yml against schema v1
evaluate --project DIR [--profile architecture.yml] [--out DIR] [--language LANG]
                                   write report.md, report.json (and publish.json)
check-catalog                      the catalog is well formed (rings, texts, sources, conditions)
watch [--out DIR] [--language LANG] new items in the architecture sources -> DIR/watch.md
check-sources                      watch.yml is well formed
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path


def _validate(args) -> int:
    from radar.profile import load_profile

    p = load_profile(Path(args.profile))
    for e in p.errors:
        print(f"error: {e}")
    for f in p.unfilled:
        print(f"unfilled: {f}")
    for f in p.unknown:
        print(f"unknown: {f}")
    for w in p.warnings:
        print(f"warning: {w}")
    print("profile is valid" if p.valid else "profile is NOT valid")
    return 0 if p.valid else 1


def _evaluate(args) -> int:
    from radar.evaluate import run
    from radar.report import publish_texts, to_json, to_markdown

    project = Path(args.project).resolve()
    result = run(project, project / args.profile)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    lang = args.language
    (out / "report.md").write_text(to_markdown(result, lang), encoding="utf-8")
    (out / "report.json").write_text(to_json(result, lang), encoding="utf-8")
    (out / "publish.json").write_text(
        json.dumps(publish_texts(lang), ensure_ascii=False), encoding="utf-8"
    )
    summary = ", ".join(
        f"{s}={result.count(s)}" for s in ("review", "consider", "explore", "unknown", "in-use")
    )
    print(f"report written to {out} ({summary})")
    return 0 if result.profile.valid else 1


def _check_catalog(_args) -> int:
    from radar.catalog import load_catalog, validate_catalog

    problems = validate_catalog(load_catalog())
    for p in problems:
        print(f"error: {p}")
    print("catalog OK" if not problems else f"{len(problems)} problem(s)")
    return 1 if problems else 0


def _watch(args) -> int:
    from radar.watch import run

    results, changed = run(Path(args.out), args.language)
    for r in results:
        status = "error: " + r.error if r.error else ("seeded" if r.seeded else f"{len(r.new)} new")
        print(f"{r.source['id']}: {status}")
    print("state updated" if changed else "state unchanged")
    return 0


def _check_sources(_args) -> int:
    from common.feeds import load_sources, validate_sources
    from radar.watch import SOURCES

    problems = validate_sources(load_sources(SOURCES))
    for p in problems:
        print(f"error: {p}")
    print("sources OK" if not problems else f"{len(problems)} problem(s)")
    return 1 if problems else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="radar", description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    v = sub.add_parser("validate", help="check an architecture.yml")
    v.add_argument("profile", nargs="?", default="architecture.yml")
    v.set_defaults(func=_validate)
    e = sub.add_parser("evaluate", help="write the architecture report of a project")
    e.add_argument("--project", default=".")
    e.add_argument("--profile", default="architecture.yml", help="relative to --project")
    e.add_argument("--out", default="architecture-report")
    e.add_argument("--language", default=os.environ.get("DEFAULT_LANGUAGE"))
    e.set_defaults(func=_evaluate)
    sub.add_parser("check-catalog", help="validate the pattern catalog").set_defaults(
        func=_check_catalog
    )
    w = sub.add_parser("watch", help="new items in the architecture sources (issue body)")
    w.add_argument("--out", default="watch-report")
    w.add_argument("--language", default=os.environ.get("DEFAULT_LANGUAGE"))
    w.set_defaults(func=_watch)
    sub.add_parser("check-sources", help="validate watch.yml").set_defaults(func=_check_sources)
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
