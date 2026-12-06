#!/usr/bin/env python3
"""Audit the lessons library: stale entries, weak evidence, duplicates, tier pressure.

A static library has no runtime hit counters, so retention is approximated from
the metadata that does exist: age, evidence quality, near-duplicate titles and
L0 budget pressure. This is the maintenance counterpart to build.py.

    python scripts/audit.py
    python scripts/audit.py --strict          # exit 1 on any finding (CI opt-in)
    python scripts/audit.py --max-age 90
    python scripts/audit.py --json

Exit code is 0 unless --strict is given and findings exist.
"""
from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LESSONS_DIR = ROOT / "lessons"
ENTRY_RE = re.compile(r"^## \[([^\]]+)\] (.+)$")

# Windows CI runs with a cp1252 console; printing CJK must not raise.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
FIELD_RE = re.compile(r"^- ([a-z_]+): (.+)$")

MAX_L0 = 20
MIN_EVIDENCE = 20          # characters; shorter usually means "a conclusion, not a phenomenon"
L0_RIGHT_WARN = 100        # approaching the 120 hard limit
RIGHT_WARN = 200           # approaching the 240 hard limit
DUP_RATIO = 0.82

FILE_PREFIX = {
    "scraping.md": "scraping",
    "proxy-network.md": "proxy",
    "encoding.md": "encoding",
    "shell-windows.md": "shell",
    "gui-automation.md": "gui",
    "automation.md": "automation",
    "memory.md": "memory",
    "mcp.md": "mcp",
    "finance-data.md": "data",
    "reverse-engineering.md": "re",
}

PLATFORM_HINTS = {
    "windows": re.compile(r"(?i)power" + r"shell|\.ps1|schtasks|\bHKEY\b|\bbat\b|cmd\.exe|registry"),
    "linux": re.compile(r"(?i)apt-get|systemctl|/etc/|/usr/bin/|bashrc"),
    "macos": re.compile(r"(?i)launchd|\.app/Contents|/Library/|osascript"),
}

SCOPE_HINTS = re.compile(
    r"(?i)enable_toolset|--all-tools|cwds|doctor|setup|WorkBuddy|Claude Code|Cursor|dsh\b"
)


def parse() -> list[dict]:
    entries: list[dict] = []
    for path in sorted(LESSONS_DIR.glob("*.md")):
        if path.name.startswith("_"):
            continue
        current = None
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            m = ENTRY_RE.match(line.strip())
            if m:
                if current:
                    entries.append(current)
                current = {"id": m.group(1), "title": m.group(2), "file": path.name}
                continue
            fm = FIELD_RE.match(line.strip())
            if fm and current:
                current.setdefault(fm.group(1), fm.group(2))
        if current:
            entries.append(current)
    return entries


def norm_title(title: str) -> str:
    return re.sub(r"[\s\W_]+", "", title.lower()).strip()


def age_days(source: str) -> int | None:
    try:
        y, m, d = (int(x) for x in source.split("-"))
        return (date.today() - date(y, m, d)).days
    except (ValueError, TypeError):
        return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--max-age", type=int, default=180, help="flag entries older than N days (default 180)")
    parser.add_argument("--strict", action="store_true", help="exit 1 when any finding is reported")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    entries = parse()
    findings: list[dict] = []

    def add(kind: str, entry: dict, detail: str) -> None:
        findings.append({"kind": kind, "id": entry["id"], "level": entry.get("level", "?"),
                         "file": entry["file"], "detail": detail})

    l0 = [e for e in entries if e.get("level") == "L0"]
    if len(l0) >= MAX_L0 - 2:
        findings.append({"kind": "l0-budget", "id": "*", "level": "L0", "file": "*",
                         "detail": f"{len(l0)} L0 entries, limit {MAX_L0}; demote the least frequent"})

    seen_title: list[tuple[str, dict]] = []
    for e in entries:
        ev = e.get("evidence", "")
        if len(ev) < MIN_EVIDENCE:
            add("weak-evidence", e, f"evidence is {len(ev)} chars; rewrite as an observable symptom")
        if e.get("level") == "L0" and len(e.get("right", "")) >= L0_RIGHT_WARN:
            add("l0-long", e, f"L0 right is {len(e.get('right',''))} chars; must stay one short line")
        if len(e.get("right", "")) >= RIGHT_WARN:
            add("long-right", e, f"right is {len(e.get('right',''))} chars; nearing the 240 limit")
        age = age_days(e.get("source", ""))
        if age is not None and age > args.max_age:
            add("stale", e, f"source is {age} days old; re-verify before relying on it")

        expected = FILE_PREFIX.get(e["file"])
        if expected and e["id"].split("/")[0] != expected:
            add("id-prefix", e, f"id prefix does not match {e['file']} (expected {expected}/)")

        body = " ".join(e.get(k, "") for k in ("title", "wrong", "right", "evidence"))
        if e.get("platform") == "any":
            for platform, rx in PLATFORM_HINTS.items():
                if rx.search(body):
                    add("platform-mismatch", e, f"mentions {platform}-specific terms but platform is any")
                    break
        if not e.get("applies_to") and SCOPE_HINTS.search(body):
            add("missing-scope", e, "mentions a specific tool; add applies_to so other agents can skip it")

        nt = norm_title(e["title"])
        for other_nt, other in seen_title:
            ratio = difflib.SequenceMatcher(None, nt, other_nt).ratio()
            if ratio >= DUP_RATIO:
                add("near-duplicate", e, f"title {ratio:.0%} similar to {other['id']}; consider merging")
                break
        seen_title.append((nt, e))

    by_kind: dict[str, list[dict]] = {}
    for f in findings:
        by_kind.setdefault(f["kind"], []).append(f)

    if args.json:
        print(json.dumps({"total": len(entries), "findings": findings}, ensure_ascii=False, indent=2))
    elif not findings:
        print(f"clean: {len(entries)} entries, no retention issues")
    else:
        print(f"{len(entries)} entries, {len(findings)} finding(s)\n")
        for kind in sorted(by_kind):
            print(f"[{kind}] {len(by_kind[kind])}")
            for f in by_kind[kind]:
                print(f"  {f['id']}  ({f['level']}, {f['file']})  {f['detail']}")
            print()

    if args.strict and findings:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
