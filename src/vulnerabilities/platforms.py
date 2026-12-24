"""What a project runs on, besides its libraries: languages, servers and GitHub Actions.

Read from Dockerfiles, compose and Kubernetes files (`FROM`, `image:`), `.python-version`,
`.nvmrc` and the workflows (`uses:`). OSV.dev has the published flaws of the languages and
servers under "Bitnami" (e.g. the two PHP ones of October 2026) and those of the actions under
"GitHub Actions". What cannot be reviewed is returned too, so that the report says so.
"""

from __future__ import annotations

import re
from pathlib import PurePosixPath

import security_check as gate

# Image name (without registry) -> name in OSV. Only these are sent: never a private image.
IMAGES = {
    "airflow": "airflow",
    "cassandra": "cassandra",
    "eclipse-temurin": "java",
    "elasticsearch": "elasticsearch",
    "golang": "golang",
    "grafana": "grafana",
    "httpd": "apache",
    "mariadb": "mariadb",
    "mongo": "mongodb",
    "mysql": "mysql",
    "nginx": "nginx",
    "node": "node",
    "openjdk": "java",
    "php": "php",
    "postgres": "postgresql",
    "python": "python",
    "rabbitmq": "rabbitmq",
    "redis": "redis",
    "ruby": "ruby",
    "spark": "spark",
}
PUBLISHERS = {"", "library", "apache", "grafana", "bitnami", "docker.elastic.co"}
VERSION_FILES = {".python-version": "python", ".nvmrc": "node"}
ACTIONS = "GitHub Actions"
LATEST = "9999"  # `php:8.4` is the newest 8.4.x when it is built: ask for 8.4.9999

FROM = re.compile(r"^\s*FROM\s+(?:--\S+\s+)*(\S+)(?:\s+AS\s+(\S+))?", re.IGNORECASE | re.MULTILINE)
IMAGE = re.compile(r"^\s*(?:-\s+)?image:\s*[\"']?([^\s\"'#}]+)", re.MULTILINE)
USES = re.compile(
    r"^\s*(?:-\s+)?uses:\s*[\"']?([^\s\"'#]+)[\"']?(?:\s*#\s*(v?[\d.]+))?", re.MULTILINE
)


def _version(tag: str) -> str | None:
    """'8.4-fpm' -> '8.4.9999', '3.12.4-slim' -> '3.12.4'. None: no number to compare."""
    m = re.match(r"v?(\d+(?:\.\d+)*)(?![\w.])", tag)
    return ".".join((m[1].split(".") + [LATEST] * 2)[: max(3, m[1].count(".") + 1)]) if m else None


def _image(reference: str) -> tuple[str, str, str] | None:
    path, _, tag = reference.partition("@")[0].partition(":")
    publisher, _, name = path.removeprefix("docker.io/").rpartition("/")
    if name == "pgvector" and (m := re.search(r"pg(\d+)", tag)):  # Postgres with an extension
        name, publisher, tag = "postgres", "", m[1]
    if name not in IMAGES or publisher not in PUBLISHERS or not (version := _version(tag)):
        return None
    if IMAGES[name] == "postgresql":  # numbered major.patch
        version = ".".join(version.split(".")[:2])
    return ("Bitnami", IMAGES[name], version)


def platforms(files: dict[str, str], owner: str = "") -> tuple[set[tuple[str, str, str]], set[str]]:
    """(ecosystem, name, version) of what is used, and what could not be recognised."""
    found, unknown = set(), set()
    for path, text in files.items():
        file = PurePosixPath(path)
        images: list[str] = []
        if re.search(r"(docker|container)file", file.name, re.IGNORECASE):
            stages = {"scratch", *(alias.lower() for _, alias in FROM.findall(text) if alias)}
            images = [i for i, _ in FROM.findall(text) if i.lower() not in stages]
        elif file.suffix in (".yml", ".yaml"):
            images = IMAGE.findall(text)
        elif file.name in VERSION_FILES and (version := _version(text.strip())):
            found.add(("Bitnami", VERSION_FILES[file.name], version))
        for i in images:
            if hit := _image(i):
                found.add(hit)
            else:
                unknown.add(i)
        if path.startswith(".github/") and file.suffix in (".yml", ".yaml"):
            for uses, comment in USES.findall(text):
                action, _, ref = uses.partition("@")
                name = "/".join(action.split("/")[:2])
                # Own actions are not sent: their names may be private
                if uses.startswith((".", "docker:")) or name.split("/")[0] == owner:
                    continue
                if version := _version(comment or ref):
                    found.add((ACTIONS, name, version))
                else:
                    unknown.add(uses)
    return found, unknown


def _key(version: str) -> tuple[int, ...]:
    return tuple(int(n) for n in (re.findall(r"\d+", version.partition("-")[0]) + ["0"] * 3)[:3])


def _affected(version: str, entry: dict) -> bool:
    listed = {v.removeprefix("v").split(".")[0] for v in entry.get("versions", []) if "." not in v}
    if version.endswith(LATEST) and version.split(".")[0] in listed:
        return True  # the moving tag itself (v1) was compromised
    if version in entry.get("versions", []):
        return True
    mine = _key(version)
    for r in entry.get("ranges", []):
        inside = False
        for event in r.get("events", []):
            if "introduced" in event and mine >= _key(event["introduced"]):
                inside = True
            if "fixed" in event and mine >= _key(event["fixed"]):
                inside = False
            if "last_affected" in event and mine > _key(event["last_affected"]):
                inside = False
        if inside:
            return True
    return False


def action_advisories(actions: list[tuple[str, str, str]]) -> list[dict]:
    """OSV does not compare versions of actions, so all their flaws are asked for and compared."""
    found = []
    for ecosystem, name, version in actions:
        query = {"package": {"ecosystem": ecosystem, "name": name}}
        for d in gate.fetch("https://api.osv.dev/v1/query", query).get("vulns", []):
            entries = [
                a
                for a in d.get("affected", [])
                if a["package"]["name"].lower() == name.lower() and _affected(version, a)
            ]
            if d.get("withdrawn") or not entries:
                continue
            events = [e for a in entries for r in a.get("ranges", []) for e in r["events"]]
            found.append(
                {
                    "ecosystem": ecosystem,
                    "name": name,
                    "version": version,
                    "id": d["id"],
                    "ids": sorted({d["id"], *(d.get("aliases") or [])}),
                    "summary": d.get("summary") or d.get("details", "")[:120],
                    "severity": d.get("database_specific", {}).get("severity", ""),
                    "fixed": sorted({e["fixed"] for e in events if "fixed" in e}),
                    "links": [r["url"] for r in d.get("references", []) if r.get("url")],
                }
            )
    return found


def oldest(version: str) -> str:
    """First release a moving tag may point to: what an image not rebuilt since may still have."""
    return version.replace(LATEST, "0")
