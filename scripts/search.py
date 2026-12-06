#!/usr/bin/env python3
"""Search the lessons library and return only what matches.

Designed to be called by an agent instead of loading whole files: a query with
no match prints nothing on stdout, so nothing pollutes the context.

    python scripts/search.py --q "encoding gbk"
    python scripts/search.py --id scraping/verify-body --full
    python scripts/search.py --q proxy --level L0 --platform windows
    python scripts/search.py --tag scraping --json
    python scripts/search.py --stats
    python scripts/search.py --list-tags

Output is tab-separated: id <TAB> level <TAB> platform <TAB> title <TAB> right
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LESSONS_DIR = ROOT / "lessons"

# Windows CI runs with a cp1252 console; printing CJK must not raise.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ENTRY_RE = re.compile(r"^## \[([^\]]+)\] (.+)$")
FIELD_RE = re.compile(r"^- ([a-z_]+): (.+)$")
LEVEL_ORDER = {"L0": 0, "L1": 1, "L2": 2}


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


def block_for(entry_id: str) -> str:
    for path in sorted(LESSONS_DIR.glob("*.md")):
        if path.name.startswith("_"):
            continue
        text = path.read_text(encoding="utf-8-sig")
        m = re.search(rf"^## \[{re.escape(entry_id)}\].*$", text, re.M)
        if not m:
            continue
        rest = text[m.end():]
        nxt = re.search(r"^## \[", rest, re.M)
        return (text[m.start():m.end()] + (rest[:nxt.start()] if nxt else rest)).strip()
    return ""


def score(entry: dict, terms: list[str]) -> tuple[int, int]:
    fields = {
        "id": entry.get("id", "").lower(),
        "title": entry.get("title", "").lower(),
        "tags": entry.get("tags", "").lower(),
        "body": " ".join(entry.get(k, "") for k in ("wrong", "right", "evidence", "applies_to", "env")).lower(),
    }
    total = 0
    hits = 0
    for term in terms:
        s = 0
        if term in fields["id"]:
            s += 10
        if term in fields["title"]:
            s += 6
        if term in fields["tags"]:
            s += 4
        if term in fields["body"]:
            s += 2
        if s:
            hits += 1
        total += s
    return total, hits


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--q", "--query", dest="query", help="space-separated keywords (OR by default)")
    parser.add_argument("--id", help="exact entry id")
    parser.add_argument("--tag", help="match a single tag exactly")
    parser.add_argument("--level", choices=("L0", "L1", "L2"))
    parser.add_argument("--platform", choices=("any", "windows", "linux", "macos"))
    parser.add_argument("--all", action="store_true", help="require every keyword to match (AND)")
    parser.add_argument("--full", action="store_true", help="print the complete entry body")
    parser.add_argument("--limit", type=int, default=8, help="max results (default 8)")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--list-tags", action="store_true")
    parser.add_argument("--stats", action="store_true")
    args = parser.parse_args()

    entries = parse()
    if args.platform and args.platform != "any":
        entries = [e for e in entries if e.get("platform") in ("any", args.platform)]
    if args.level:
        entries = [e for e in entries if e.get("level") == args.level]

    if args.stats:
        by_level = {}
        by_platform = {}
        for e in entries:
            by_level[e.get("level", "?")] = by_level.get(e.get("level", "?"), 0) + 1
            by_platform[e.get("platform", "?")] = by_platform.get(e.get("platform", "?"), 0) + 1
        data = {"total": len(entries), "by_level": by_level, "by_platform": by_platform}
        print(json.dumps(data, ensure_ascii=False, indent=2) if args.json else
              f"total {len(entries)}  levels {by_level}  platforms {by_platform}")
        return 0

    if args.list_tags:
        tags = sorted({t.strip() for e in entries for t in e.get("tags", "").split(",") if t.strip()})
        print(json.dumps(tags, ensure_ascii=False) if args.json else "\n".join(tags))
        return 0

    if args.id:
        target = [e for e in entries if e["id"] == args.id]
        if not target:
            return 0                      # silent: no match, no noise
        entry = target[0]
        if args.json:
            print(json.dumps({**entry, "block": block_for(entry["id"])}, ensure_ascii=False, indent=2))
        elif args.full:
            print(block_for(entry["id"]))
        else:
            print(f"{entry['id']}\t{entry.get('level','?')}\t{entry.get('platform','?')}\t{entry['title']}\t{entry.get('right','')}")
        return 0

    if args.tag:
        wanted = args.tag.lower()
        matched = [(e, 1) for e in entries
                   if wanted in [t.strip().lower() for t in e.get("tags", "").split(",")]]
    elif args.query:
        terms = [t.lower() for t in args.query.split() if t.strip()]
        if not terms:
            return 0
        scored = [(e, *score(e, terms)) for e in entries]
        if args.all:
            matched = [(e, s) for e, s, h in scored if h == len(terms)]
        else:
            matched = [(e, s) for e, s, h in scored if h >= 1]
        matched = [(e, s) for e, s in matched if s > 0]
    else:
        parser.error("one of --q / --id / --tag / --stats / --list-tags is required")
        return 2

    matched.sort(key=lambda pair: (-pair[1], LEVEL_ORDER.get(pair[0].get("level", "L2"), 9), pair[0]["id"]))
    matched = matched[: args.limit]
    if not matched:
        return 0                          # silent by design

    if args.json:
        print(json.dumps([e for e, _ in matched], ensure_ascii=False, indent=2))
        return 0

    for entry, _ in matched:
        print(f"{entry['id']}\t{entry.get('level','?')}\t{entry.get('platform','?')}\t{entry['title']}\t{entry.get('right','')}")
        if args.full:
            print(block_for(entry["id"]))
            print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
