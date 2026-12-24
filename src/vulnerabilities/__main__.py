"""Command line: python -m vulnerabilities evaluate --project DIR [--base DIR] [--out DIR].

Writes report.md, report.json and publish.json. Exit code 1 when the pull request must stop.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from vulnerabilities.report import publish_texts, to_markdown
from vulnerabilities.review import review


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="vulnerabilities", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    e = sub.add_parser("evaluate", help="write the vulnerability report of a project")
    e.add_argument("--project", default=".")
    e.add_argument("--base", help="the same project before the pull request")
    e.add_argument("--out", default="vulnerability-report")
    e.add_argument("--language", default=os.environ.get("DEFAULT_LANGUAGE"))
    args = parser.parse_args(argv)

    result = review(Path(args.project), Path(args.base) if args.base else None)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    texts = json.dumps(publish_texts(args.language), ensure_ascii=False)
    data = json.dumps(result, ensure_ascii=False, indent=2)
    (out / "report.md").write_text(to_markdown(result, args.language), encoding="utf-8")
    (out / "report.json").write_text(data, encoding="utf-8")
    (out / "publish.json").write_text(texts, encoding="utf-8")
    blocking = sum(f["blocks"] for f in result["findings"])
    print(
        f"{result['packages']} packages, {len(result['platforms'])} platforms, "
        f"{len(result['findings'])} known vulnerabilities, "
        f"{blocking} blocking, {len(result['errors'])} errors"
    )
    return 1 if result["blocked"] else 0


if __name__ == "__main__":
    sys.exit(main())
