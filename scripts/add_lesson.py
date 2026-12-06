#!/usr/bin/env python3
"""Append a verified lesson to lessons/<file>.md, rebuild dist/, sync local LESSONS.md.

Non-interactive (preferred for agents):
    python scripts/add_lesson.py --file scraping.md --id scraping/new-rule \
      --title "标题" --tags "a,b" --platform any --level L1 \
      --wrong "错误做法" --right "正确做法" --evidence "证据" --source 2026-12-07

Interactive (human at terminal):
    python scripts/add_lesson.py
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LESSONS_DIR = ROOT / "lessons"
OVERLAY = ROOT / "local" / "overlay.yaml"

ENTRY_RE = re.compile(r"^## \[([^\]]+)\]")
VALID_LEVELS = ("L0", "L1", "L2")
VALID_PLATFORMS = ("any", "windows", "linux", "macos")


def ask(prompt: str, default: str = "") -> str:
    if default:
        value = input(f"{prompt} [{default}]: ").strip()
        return value or default
    return input(f"{prompt}: ").strip()


def read_overlay_lessons_path() -> Path | None:
    if not OVERLAY.exists():
        return None
    for line in OVERLAY.read_text(encoding="utf-8").splitlines():
        match = re.match(r"^lessons_file:\s*(.+)$", line.strip())
        if match:
            raw = match.group(1).strip().strip('"\'')
            return Path(raw).expanduser()
    return None


def sync_local(lesson: dict) -> None:
    target = read_overlay_lessons_path()
    if target is None:
        print("skip local sync (local/overlay.yaml has no lessons_file)")
        return
    if not target.exists():
        print(f"skip local sync (file not found: {target})")
        return

    marker = f"[{lesson['id']}]"
    text = target.read_text(encoding="utf-8")
    if marker in text:
        print(f"local sync: {marker} already present")
        return

    line = (
        f"- **[已核实] {lesson['title']}**：{lesson['wrong']} → {lesson['right']}。"
        f"来源：{lesson['source']}（{marker}）\n"
    )
    with target.open("a", encoding="utf-8", newline="\n") as handle:
        if not text.endswith("\n"):
            handle.write("\n")
        handle.write(line)
    print(f"synced to local: {target}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--file", help="target file under lessons/, e.g. scraping.md")
    parser.add_argument("--id", help="unique slug, e.g. scraping/new-rule")
    parser.add_argument("--title")
    parser.add_argument("--tags")
    parser.add_argument("--platform", choices=VALID_PLATFORMS, default=None)
    parser.add_argument("--level", choices=VALID_LEVELS, default=None)
    parser.add_argument("--wrong")
    parser.add_argument("--right")
    parser.add_argument("--evidence")
    parser.add_argument("--source", default=date.today().isoformat())
    parser.add_argument("--no-build", action="store_true")
    parser.add_argument("--no-sync", action="store_true")
    args = parser.parse_args()

    if not args.file and not args.id:
        print("interactive mode")
    elif not (args.file and args.id and args.title and args.right and args.evidence):
        parser.error("--file --id --title --right --evidence are required in non-interactive mode")

    file_name = args.file or ask("target lessons file", "scraping.md")
    lesson_id = args.id or ask("id slug")
    title = args.title or ask("title")
    tags = args.tags or ask("tags (comma separated)", "misc")
    platform = args.platform or ask("platform", "any")
    level = args.level or ask("level", "L1")
    wrong = args.wrong or ask("wrong approach")
    right = args.right or ask("correct approach")
    evidence = args.evidence or ask("evidence")
    source = args.source or ask("source date", date.today().isoformat())

    if platform not in VALID_PLATFORMS:
        parser.error(f"bad platform: {platform}")
    if level not in VALID_LEVELS:
        parser.error(f"bad level: {level}")

    target = LESSONS_DIR / file_name
    if not target.exists():
        parser.error(f"not found: {target}")

    existing = target.read_text(encoding="utf-8")
    if any(ENTRY_RE.match(line) and f"[{lesson_id}]" in line for line in existing.splitlines()):
        parser.error(f"id already exists: {lesson_id}")

    block = "\n".join(
        [
            "",
            f"## [{lesson_id}] {title}",
            f"- tags: {tags}",
            f"- platform: {platform}",
            f"- level: {level}",
            f"- wrong: {wrong}",
            f"- right: {right}",
            f"- evidence: {evidence}",
            f"- source: {source}",
            "",
        ]
    )
    with target.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(block)
    print(f"added {lesson_id} to {target}")

    lesson = {
        "id": lesson_id,
        "title": title,
        "wrong": wrong,
        "right": right,
        "source": source,
    }

    if not args.no_build:
        result = subprocess.run(
            [sys.executable, str(ROOT / "adapters" / "build.py")],
            cwd=ROOT,
            check=False,
        )
        if result.returncode != 0:
            print("rebuild failed", file=sys.stderr)
            return result.returncode
        print("rebuilt dist/")

    if not args.no_sync:
        sync_local(lesson)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
