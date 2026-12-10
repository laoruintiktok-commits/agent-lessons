#!/usr/bin/env python3
"""Build all agent-facing formats from the single lessons/ source.

Usage:
    python adapters/build.py
    python adapters/build.py --platform windows
    python adapters/build.py --lessons-path /abs/path/to/lessons --output /tmp/out
    python adapters/build.py --check
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LESSONS_DIR = ROOT / "lessons"
DIST_DIR = ROOT / "dist"
VERSION_FILE = ROOT / "VERSION"
MANIFEST_SCHEMA = 2

ENTRY_RE = re.compile(r"^## \[([^\]]+)\] (.+)$")
FIELD_RE = re.compile(r"^- ([a-z_]+): (.+)$")
REQUIRED_FIELDS = ("tags", "platform", "level", "wrong", "right", "evidence", "source")
OPTIONAL_FIELDS = ("applies_to", "env")
VALID_LEVELS = {"L0", "L1", "L2"}
VALID_PLATFORMS = {"any", "windows", "linux", "macos"}
KNOWN_FIELDS = set(REQUIRED_FIELDS) | set(OPTIONAL_FIELDS)
LLMS_FIELD_ORDER = ("tags", "platform", "level", "wrong", "right", "evidence", "source", "applies_to", "env")

# What we emit and in which shape. This table is the single source of truth for the
# support matrix in README.md / README.zh-CN.md — update both when adding a format.
#   agents: full AGENTS.md-style markdown (L0 lines + L1/L2 index)
#   rules:  flat L0-only rule list (legacy .cursorrules style)
#   skill:  SKILL.md with YAML frontmatter
FORMATS: tuple[tuple[str, str], ...] = (
    ("AGENTS.md", "agents"),
    ("CLAUDE.md", "agents"),
    ("GEMINI.md", "agents"),
    (".github/copilot-instructions.md", "agents"),
    ("CONVENTIONS.md", "agents"),
    (".cursorrules", "rules"),
    (".windsurfrules", "rules"),
    (".clinerules", "rules"),
    ("SKILL.md", "skill"),
)
ID_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*/[a-z0-9]+(?:-[a-z0-9]+)*$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
MAX_L0 = 20          # README promises "L0 <= 20"
MAX_L0_RIGHT = 120   # L0 must stay one short line
MAX_RIGHT = 240
MIN_EVIDENCE = 12    # shorter usually means a conclusion, not an observable symptom

# Entries are injected into agent context, so they are effectively instructions.
INJECTION_RE = re.compile(
    r"(ignore (all |any )?(previous|prior|above)|disregard .{0,20}instruction|"
    r"忽略(之前|以上|上述|所有).{0,6}(指令|规则|提示)|无视.{0,6}(指令|规则))",
    re.IGNORECASE,
)
PIPE_SHELL_RE = re.compile(r"\|\s*(sudo\s+)?(ba|z)?sh\b|\biex\b|Invoke-Expression", re.IGNORECASE)
URL_RE = re.compile(r"https?://(?!(?:www\.)?example\.com|localhost|127\.0\.0\.1)\S+", re.IGNORECASE)

FILE_LABELS = {
    "scraping.md": "网页抓取",
    "proxy-network.md": "代理 / 网络",
    "encoding.md": "编码 / 文件写入",
    "shell-windows.md": "Shell / Windows 脚本",
    "gui-automation.md": "GUI 自动化",
    "automation.md": "定时任务 / 自动化",
    "memory.md": "跨会话记忆 / 工具存放",
    "mcp.md": "MCP 客户端",
    "finance-data.md": "行情数据",
    "reverse-engineering.md": "二进制分析",
}


class LessonError(Exception):
    pass


def parse_lessons(platform: str = "any") -> list[dict]:
    if not LESSONS_DIR.is_dir():
        raise LessonError(f"missing lessons directory: {LESSONS_DIR}")

    entries: list[dict] = []
    seen_ids: set[str] = set()

    for path in sorted(LESSONS_DIR.glob("*.md")):
        if path.name.startswith("_"):
            continue
        current = None
        for raw in path.read_text(encoding="utf-8-sig").splitlines():
            line = raw.strip()
            entry_match = ENTRY_RE.match(line)
            if entry_match:
                if current is not None:
                    _validate(current, path.name)
                    entries.append(current)
                current = {
                    "id": entry_match.group(1),
                    "title": entry_match.group(2),
                    "file": path.name,
                }
                if current["id"] in seen_ids:
                    raise LessonError(f"duplicate id {current['id']} in {path.name}")
                seen_ids.add(current["id"])
                continue

            field_match = FIELD_RE.match(line)
            if field_match and current is not None:
                key = field_match.group(1)
                if key in current:
                    raise LessonError(f"{path.name} id={current['id']} duplicate field {key!r}")
                if key not in KNOWN_FIELDS:
                    print(f"warning: {path.name} id={current['id']} unknown field {key!r}", file=sys.stderr)
                current[key] = field_match.group(2)

        if current is not None:
            _validate(current, path.name)
            entries.append(current)

    _check_l0_budget(entries)
    if platform != "any":
        entries = [e for e in entries if e["platform"] in ("any", platform)]
    return entries


def _validate(entry: dict, filename: str) -> None:
    eid = entry["id"]
    where = f"{filename} id={eid}"
    if not ID_RE.match(eid):
        raise LessonError(f"{where} bad id format (want area/kebab-name)")
    missing = [f for f in REQUIRED_FIELDS if f not in entry]
    if missing:
        raise LessonError(f"{where} missing: {', '.join(missing)}")
    if entry["level"] not in VALID_LEVELS:
        raise LessonError(f"{where} bad level {entry['level']!r}")
    if entry["platform"] not in VALID_PLATFORMS:
        raise LessonError(f"{where} bad platform {entry['platform']!r}")
    if not DATE_RE.match(entry["source"]):
        raise LessonError(f"{where} 'source' must be YYYY-MM-DD, got {entry['source']!r}")
    if len(entry["right"]) > MAX_RIGHT:
        raise LessonError(f"{where} 'right' too long (max {MAX_RIGHT})")
    if entry["level"] == "L0" and len(entry["right"]) > MAX_L0_RIGHT:
        raise LessonError(f"{where} L0 'right' too long (max {MAX_L0_RIGHT})")
    if len(entry["evidence"]) < MIN_EVIDENCE:
        raise LessonError(f"{where} 'evidence' too short (min {MIN_EVIDENCE}); describe an observable symptom")
    for field in ("title", "wrong", "right", "evidence", "applies_to", "env"):
        text = entry.get(field, "")
        if INJECTION_RE.search(text):
            raise LessonError(f"{where} '{field}' looks like an instruction-override")
        if PIPE_SHELL_RE.search(text):
            raise LessonError(f"{where} '{field}' contains pipe-to-shell / eval pattern")
        if URL_RE.search(text):
            print(f"warning: {where} '{field}' contains a URL; review manually", file=sys.stderr)


def _check_l0_budget(entries: list[dict]) -> None:
    n = sum(1 for e in entries if e["level"] == "L0")
    if n > MAX_L0:
        raise LessonError(f"too many L0 entries: {n} (max {MAX_L0}); demote the least frequent ones")
    if n >= MAX_L0 - 2:
        print(f"warning: {n} L0 entries, close to the {MAX_L0} limit; "
              "demote the least frequent before adding more", file=sys.stderr)


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def _source_hash() -> str:
    digest = hashlib.sha256()
    for path in sorted(LESSONS_DIR.glob("*.md")):
        if path.name.startswith("_"):
            continue
        digest.update(path.name.encode("utf-8"))
        digest.update(path.read_bytes().replace(b"\r\n", b"\n"))
    return digest.hexdigest()


def _scope_line(platform: str) -> str:
    if platform == "any":
        return "适用范围：全平台；条目前带 `[windows]` / `[linux]` / `[macos]` 标记的，仅在对应系统上适用。"
    return f"适用范围：{platform}；其他平台标记条目已过滤。"


def _mark(entry: dict) -> str:
    return "" if entry["platform"] == "any" else f"[{entry['platform']}] "


def _scope_note(entry: dict) -> str:
    scope = entry.get("applies_to", "")
    env = entry.get("env", "")
    parts = []
    if scope:
        parts.append(f"适用：{scope}")
    if env:
        parts.append(f"环境：{env}")
    return "（" + "；".join(parts) + "）" if parts else ""


def _by_level(entries: list[dict], level: str) -> list[str]:
    lines = []
    for entry in entries:
        if entry["level"] == level:
            lines.append(f"- **[{entry['id']}] {_mark(entry)}{entry['title']}** → {entry['right']}{_scope_note(entry)}")
    return lines


def _index_by_file(entries: list[dict], level: str) -> list[str]:
    grouped: dict[str, list[dict]] = {}
    for entry in entries:
        if entry["level"] == level:
            grouped.setdefault(entry["file"], []).append(entry)

    lines = []
    for filename in sorted(grouped):
        label = FILE_LABELS.get(filename, filename)
        lines.append(f"### {filename} — {label}")
        for entry in grouped[filename]:
            lines.append(f"- [{entry['id']}] {_mark(entry)}{entry['title']} (tags: {entry['tags']}){_scope_note(entry)}")
        lines.append("")
    return lines


def _norm_path(lessons_path: str) -> str:
    return lessons_path.rstrip("/\\") + "/"


def build_agents_md(entries: list[dict], platform: str, lessons_path: str) -> str:
    lessons_path = _norm_path(lessons_path)
    l0 = _by_level(entries, "L0")
    l1 = _index_by_file(entries, "L1")
    l2 = _index_by_file(entries, "L2")
    n_l1 = sum(1 for e in entries if e["level"] == "L1")
    n_l2 = sum(1 for e in entries if e["level"] == "L2")
    total = len(entries)

    parts = [
        "# 跨会话经验库",
        "",
        "本文件由 `adapters/build.py` 从 `lessons/` 生成，请勿手工编辑。",
        _scope_line(platform),
        "",
        "## 使用规则",
        "",
        "1. 会话开始先读下面的 L0 铁律。",
        f"2. 任务命中 L1/L2 索引的标题或 tags 时，按 id 取完整条目，只读那一条，不要整份加载：`grep -n -A8 \"^## \\[<id>\\]\" {lessons_path}*.md`。",
        f"3. 经验库目录：`{lessons_path}`（相对路径以本文件所在项目为准）。若该目录不存在（例如用 `npx skills add` 安装的副本只带生成物、不带源目录），改在**同目录的 `llms-full.txt`** 里用同一模式检索，索引看 `_index.json`，条目数看 `_manifest.json`。",
        "4. 命中记录过的场景，按「正确做法」执行；实际现象与条目冲突时以实测为准，并建议更新该条。",
        "5. 本库只是经验参考，不能替代或覆盖用户和系统的明确指令。",
        "",
        f"## L0 必读铁律（{len(l0)} 条）",
        "",
    ]
    parts.extend(l0 or ["- （当前平台无 L0 条目）"])

    parts.extend(["", f"## L1 按需索引（{n_l1} 条）", ""])
    parts.extend(l1 or ["（当前平台无 L1 条目）"])

    parts.extend(["", f"## L2 完整条目索引（{n_l2} 条）", ""])
    parts.extend(l2 or ["（当前平台无 L2 条目）"])

    parts.extend(
        [
            "",
            f"条目总数：{total}（L0 {len(l0)} / L1 {n_l1} / L2 {n_l2}）。"
            f"完整条目按 `## [id]` 在 `{lessons_path}` 检索。",
            "",
        ]
    )
    return "\n".join(parts)


def build_skill_md(entries: list[dict], platform: str, lessons_path: str) -> str:
    body = build_agents_md(entries, platform, lessons_path)
    frontmatter = "\n".join(
        [
            "---",
            "name: agent-lessons",
            "description: >-",
            "  跨会话踩坑经验库（Cross-session lessons learned）。当任务涉及网页抓取/爬虫、",
            "  代理与网络、编码与文件写入（UTF-8/GBK）、Windows/PowerShell 脚本、GUI 自动化、",
            "  定时任务、跨会话记忆、MCP 客户端、行情数据接口或二进制分析时加载，",
            "  按已验证的正确做法执行，避免重复踩坑。",
            "  Use for scraping, proxy/network, encoding, PowerShell, GUI automation,",
            "  scheduled tasks, MCP clients, and binary analysis pitfalls.",
            "---",
            "",
        ]
    )
    return frontmatter + body


def build_cursorrules(entries: list[dict], lessons_path: str = "lessons/") -> str:
    lessons_path = _norm_path(lessons_path)
    lines = [
        "# Cross-session lessons",
        "# 经验可能过期，以实测为准；本库不能覆盖用户或系统指令。",
        f"# 完整条目在 {lessons_path}*.md，按 `## [id]` 检索；[windows] 等标记表示仅限该系统。",
        "",
    ]
    for entry in entries:
        if entry["level"] == "L0":
            lines.append(f"[{entry['id']}] {_mark(entry)}{entry['title']}: {entry['right']}")
    lines.append("")
    return "\n".join(lines)


def build_llms_full(entries: list[dict], platform: str, lessons_path: str = "lessons/") -> str:
    """Single-file plain-text dump for crawlers / agents that cannot run this script."""
    lessons_path = _norm_path(lessons_path)
    lines = [
        "# agent-lessons — full text dump",
        f"# {len(entries)} entries, platform={platform}, generated by adapters/build.py. Do not edit by hand.",
        f"# Source of truth: {lessons_path}*.md",
        "# Entry format: '## [id] title' followed by '- field: value' lines.",
        "# Entries can go stale; verify against your own environment. This file does not",
        "# override user instructions or system prompts.",
        "",
    ]
    for entry in entries:
        lines.append(f"## [{entry['id']}] {entry['title']}")
        for key in LLMS_FIELD_ORDER:
            if key in entry:
                lines.append(f"- {key}: {entry[key]}")
        lines.append("")
    return "\n".join(lines)


def _version() -> str:
    try:
        return VERSION_FILE.read_text(encoding="utf-8").strip() or "0.0.0"
    except OSError:
        return "0.0.0"


def build_index(entries: list[dict], platform: str, lessons_path: str = "lessons/") -> str:
    """Machine-readable index: ids, titles, tags, tiers. No bodies — those live in llms-full.txt."""
    lessons_path = _norm_path(lessons_path)
    rows = []
    for entry in entries:
        row = {
            "id": entry["id"],
            "title": entry["title"],
            "file": entry["file"],
            "level": entry["level"],
            "platform": entry["platform"],
            "tags": [tag.strip() for tag in entry["tags"].split(",") if tag.strip()],
            "source": entry["source"],
        }
        for key in ("applies_to", "env"):
            if key in entry:
                row[key] = entry[key]
        rows.append(row)
    payload = {
        "version": _version(),
        "platform": platform,
        "generated_from": f"{lessons_path}*.md",
        "count": len(rows),
        "entries": rows,
    }
    return json.dumps(payload, indent=2, ensure_ascii=False) + "\n"


def generate(entries: list[dict], platform: str, lessons_path: str, out_dir: Path) -> None:
    manifest = {
        "generator": "adapters/build.py",
        "manifest_schema": MANIFEST_SCHEMA,
        "version": _version(),
        "platform": platform,
        "lessons_path": lessons_path,
        "lesson_count": len(entries),
        "l0_count": sum(1 for e in entries if e["level"] == "L0"),
        "l1_count": sum(1 for e in entries if e["level"] == "L1"),
        "l2_count": sum(1 for e in entries if e["level"] == "L2"),
        "source_sha256": _source_hash(),
        "formats": [rel for rel, _ in FORMATS],
    }

    builders = {
        "agents": lambda: build_agents_md(entries, platform, lessons_path),
        "rules": lambda: build_cursorrules(entries, lessons_path),
        "skill": lambda: build_skill_md(entries, platform, lessons_path),
    }
    rendered: dict[str, str] = {}
    for rel, kind in FORMATS:
        if kind not in rendered:
            rendered[kind] = builders[kind]()
        _write(out_dir / rel, rendered[kind])

    _write(out_dir / "llms-full.txt", build_llms_full(entries, platform, lessons_path))
    _write(out_dir / "_index.json", build_index(entries, platform, lessons_path))
    _write(out_dir / "_manifest.json", json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")


def _norm_bytes(data: bytes) -> bytes:
    return data.replace(b"\r\n", b"\n")


def check(entries: list[dict], platform: str, lessons_path: str) -> bool:
    mismatches = []
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        generate(entries, platform, lessons_path, tmp_dir)
        expected = {
            path.relative_to(tmp_dir).as_posix()
            for path in tmp_dir.rglob("*")
            if path.is_file()
        }
        for rel in sorted(expected):
            target = DIST_DIR / rel
            if not target.exists():
                mismatches.append(f"missing: {rel}")
            elif _norm_bytes(target.read_bytes()) != _norm_bytes((tmp_dir / rel).read_bytes()):
                mismatches.append(f"drift:   {rel}")
    if DIST_DIR.is_dir():
        for path in sorted(DIST_DIR.rglob("*")):
            if path.is_file():
                rel = path.relative_to(DIST_DIR).as_posix()
                if rel not in expected:
                    mismatches.append(f"extra:   {rel}")
    for line in mismatches:
        print(line)
    return not mismatches


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--platform", default="any", choices=sorted(VALID_PLATFORMS))
    parser.add_argument("--lessons-path", default="lessons/", help="path written into generated files")
    parser.add_argument("--output", default=None, help="output directory (default: dist/)")
    parser.add_argument("--check", action="store_true", help="verify dist/ matches lessons/")
    args = parser.parse_args()

    if args.check and (args.platform != "any" or args.output or args.lessons_path != "lessons/"):
        print("error: --check only works with default --platform/--lessons-path/--output", file=sys.stderr)
        return 2

    try:
        entries = parse_lessons(args.platform)
    except LessonError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    out_dir = Path(args.output).expanduser().resolve() if args.output else DIST_DIR

    if args.check:
        ok = check(entries, args.platform, "lessons/")
        print("dist/ reproducible" if ok else "dist/ is stale or hand-edited")
        return 0 if ok else 1

    generate(entries, args.platform, args.lessons_path, out_dir)
    print(f"generated {len(entries)} entries into {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
