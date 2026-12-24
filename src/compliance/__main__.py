"""Command line: python -m compliance <command>.

validate PROFILE                   check compliance.yml against schema v1
evaluate --project DIR [--profile compliance.yml] [--out DIR] [--language LANG]
                                   write report.md, report.json (and publish.json)
check-rules                        checklists cite only the corpus, conditions are valid
fetch-corpus                       re-download the corpus from official sources
watch [--out DIR] [--language LANG] new items in official sources -> DIR/watch.md (issue body)
check-sources                      watch.yml is well formed
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path


def _validate(args) -> int:
    from compliance.profile import load_profile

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
    from compliance.evaluate import run
    from compliance.report import publish_texts, to_json, to_markdown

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
        f"{s}={result.count(s)}" for s in ("risk", "needs-lawyer", "missing-evidence", "ok")
    )
    print(f"report written to {out} ({summary})")
    return 0 if result.profile.valid else 1


def _check_rules(_args) -> int:
    from compliance.checklists import load_checklists, validate_rules

    problems = validate_rules(load_checklists())
    for p in problems:
        print(f"error: {p}")
    print("rules OK" if not problems else f"{len(problems)} problem(s)")
    return 1 if problems else 0


def _fetch_corpus(_args) -> int:
    from compliance.sources import fetch_all

    written = fetch_all()
    for path in written:
        print(f"updated {path}")
    print("corpus unchanged" if not written else f"{len(written)} file(s) updated: review the diff")
    return 0


def _watch(args) -> int:
    from compliance.watch import run

    results, changed = run(Path(args.out), args.language)
    for r in results:
        status = "error: " + r.error if r.error else ("seeded" if r.seeded else f"{len(r.new)} new")
        print(f"{r.source['id']}: {status}")
    print("state updated" if changed else "state unchanged")
    return 0


def _check_sources(_args) -> int:
    from common.feeds import load_sources, validate_sources
    from compliance.watch import SOURCES

    problems = validate_sources(load_sources(SOURCES))
    for p in problems:
        print(f"error: {p}")
    print("sources OK" if not problems else f"{len(problems)} problem(s)")
    return 1 if problems else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="compliance", description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    v = sub.add_parser("validate", help="check a compliance.yml")
    v.add_argument("profile", nargs="?", default="compliance.yml")
    v.set_defaults(func=_validate)
    e = sub.add_parser("evaluate", help="write the compliance report of a project")
    e.add_argument("--project", default=".")
    e.add_argument("--profile", default="compliance.yml", help="relative to --project")
    e.add_argument("--out", default="compliance-report")
    e.add_argument(
        "--language",
        default=os.environ.get("DEFAULT_LANGUAGE"),
        help="report language: english (default) or spanish; also DEFAULT_LANGUAGE",
    )
    e.set_defaults(func=_evaluate)
    sub.add_parser("check-rules", help="validate checklists against the corpus").set_defaults(
        func=_check_rules
    )
    sub.add_parser("fetch-corpus", help="download the corpus again").set_defaults(
        func=_fetch_corpus
    )
    w = sub.add_parser("watch", help="new items in the official sources (issue body)")
    w.add_argument("--out", default="watch-report")
    w.add_argument("--language", default=os.environ.get("DEFAULT_LANGUAGE"))
    w.set_defaults(func=_watch)
    sub.add_parser("check-sources", help="validate watch.yml").set_defaults(func=_check_sources)
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
