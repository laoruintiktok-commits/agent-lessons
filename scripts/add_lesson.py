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
ID_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*/[a-z0-9]+(?:-[a-z0-9]+)*$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
INBOX = "_inbox.md"   # build.py skips files starting with "_", so nothing here reaches agents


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
    parser.add_argument("--applies-to", default="", help="optional: which tools/agents this entry applies to")
    parser.add_argument("--env", default="", help="optional: software and version this was verified on")
    parser.add_argument("--no-build", action="store_true")
    parser.add_argument("--no-sync", action="store_true")
    parser.add_argument(
        "--pending",
        action="store_true",
        help=f"write to lessons/{INBOX} instead (NOT loaded by agents until a human moves it); "
             "use this when an agent adds lessons on its own",
    )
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
    applies_to = args.applies_to
    env = args.env

    if platform not in VALID_PLATFORMS:
        parser.error(f"bad platform: {platform}")
    if level not in VALID_LEVELS:
        parser.error(f"bad level: {level}")
    if not ID_RE.match(lesson_id):
        parser.error("bad id: use area/kebab-name, lowercase letters, digits and hyphens")
    if not DATE_RE.match(source):
        parser.error("--source must be YYYY-MM-DD")
    for name, value in (("title", title), ("tags", tags), ("wrong", wrong), ("right", right),
                        ("evidence", evidence), ("applies_to", applies_to), ("env", env)):
        if "\n" in value or "\r" in value:
            parser.error(f"--{name} must be a single line (a newline could forge extra entries)")

    if args.pending:
        target = LESSONS_DIR / INBOX
        if not target.exists():
            target.write_text("# 待审核条目（不会被 build.py 读取，人工确认后移入对应主题文件）\n", encoding="utf-8")
    else:
        target = LESSONS_DIR / file_name
        if not target.exists():
            parser.error(f"not found: {target}")

    existing = target.read_text(encoding="utf-8")
    all_text = "\n".join(p.read_text(encoding="utf-8") for p in LESSONS_DIR.glob("*.md"))
    if any(ENTRY_RE.match(line) and f"[{lesson_id}]" in line for line in all_text.splitlines()):
        parser.error(f"id already exists: {lesson_id}")

    block_lines = [
        "",
        f"## [{lesson_id}] {title}",
        f"- tags: {tags}",
        f"- platform: {platform}",
        f"- level: {level}",
    ]
    if applies_to:
        block_lines.append(f"- applies_to: {applies_to}")
    if env:
        block_lines.append(f"- env: {env}")
    block_lines.extend(
        [
            f"- wrong: {wrong}",
            f"- right: {right}",
            f"- evidence: {evidence}",
            f"- source: {source}",
            "",
        ]
    )
    block = "\n".join(block_lines)
    with target.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(block)
    print(f"added {lesson_id} to {target}")

    if args.pending:
        print("pending: not loaded by any agent until you move it into a topic file and rebuild")
        return 0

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
            target.write_text(existing, encoding="utf-8", newline="\n")   # roll back the bad entry
            print("rebuild failed; the new entry was rolled back", file=sys.stderr)
            return result.returncode
        print("rebuilt dist/")

    if not args.no_sync:
        sync_local(lesson)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())