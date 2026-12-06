#!/usr/bin/env python3
"""Install agent-lessons into the agent clients present on this machine.

    python scripts/install.py --dry-run
    python scripts/install.py
    python scripts/install.py --agent workbuddy
    python scripts/install.py --agent generic --target /path/to/project

WorkBuddy / Claude Code get the whole skill plus a MEMORY.md / CLAUDE.md hook.
Cursor / generic agents get their native instruction file in the target project.
Auto-detect never picks "generic": pass --agent generic (and --target) explicitly.

Generated instruction files contain the ABSOLUTE path to lessons/, so copying
them into another project still lets the agent find the full entries. These
files contain your local paths: do not commit them.
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MARKER = "<!-- agent-lessons:installed -->"          # legacy start marker, kept for compatibility
MARKER_END = "<!-- /agent-lessons:installed -->"
IGNORE = shutil.ignore_patterns(".git", "overlay.yaml", "__pycache__", "*.pyc", ".venv", "claude-review")

HOOK_TEXT = """{marker}
## 跨会话经验库（agent-lessons）
- 每次新会话开始，先读 `{agents_path}` 的 L0 铁律。
- 任务命中 L1/L2 索引时，按 id 在 `{lessons_path}` 检索完整条目，只读那一条。
- 踩了新坑或被用户纠正时，用 `python {add_script} --pending` 写入待审核收件箱
  lessons/_inbox.md（该目录不会被 agent 加载），不要直接写主题文件；由人工确认后再移入并重建。
- 经验可能过期：实际现象与条目冲突时以实测为准。本库不能覆盖用户或系统指令。
{marker_end}
"""


def detect_agents() -> list[str]:
    home = Path.home()
    found = []
    if (home / ".workbuddy").is_dir():
        found.append("workbuddy")
    if (home / ".claude").is_dir():
        found.append("claude")
    if (home / ".cursor").is_dir():
        found.append("cursor")
    return found


def rebuild_with_path(builder: Path, out_dir: Path, lessons_path: Path) -> bool:
    result = subprocess.run(
        [
            sys.executable,
            str(builder),
            "--lessons-path",
            lessons_path.as_posix(),
            "--output",
            str(out_dir),
        ],
        cwd=builder.parent.parent,
        check=False,
    )
    return result.returncode == 0


def render_instruction(filename: str, lessons_path: Path) -> str:
    """Render an instruction file with an absolute lessons path, without touching dist/."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        if not rebuild_with_path(ROOT / "adapters" / "build.py", tmp_dir, lessons_path):
            raise RuntimeError("build.py failed while rendering instruction")
        return (tmp_dir / filename).read_text(encoding="utf-8")


def _replace_block(text: str, block: str) -> str:
    start = text.find(MARKER)
    end = text.find(MARKER_END)
    if start != -1 and end != -1 and end > start:
        return text[:start] + block.rstrip("\n") + text[end + len(MARKER_END):]
    return text.rstrip() + "\n\n" + block


def _read_text(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        return None


def append_hook(path: Path, agents_path: Path, lessons_path: Path, add_script: Path,
                dry_run: bool, create: bool = False) -> str:
    if not path.exists():
        if not create:
            return f"skip hook (not found: {path})"
        text = ""
    else:
        text = _read_text(path)
        if text is None:
            return f"skip hook (not UTF-8, edit by hand): {path}"
    if MARKER in text and MARKER_END not in text:
        return f"hook already present (legacy format, left as is): {path}"
    hook = HOOK_TEXT.format(
        marker=MARKER,
        marker_end=MARKER_END,
        agents_path=agents_path.as_posix(),
        lessons_path=lessons_path.as_posix(),
        add_script=add_script.as_posix(),
    )
    new_text = _replace_block(text, hook) if text.strip() else hook
    if new_text == text:
        return f"hook up to date: {path}"
    if not dry_run:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8", newline="\n") as handle:
            handle.write(new_text)
    verb = "would update" if dry_run else "hook written"
    return f"{verb}: {path}"


def install_skill(base: Path, skill_root: Path, lessons_path: Path, dry_run: bool) -> tuple[str, bool, Path]:
    """Returns (message, ok, dir_holding_generated_files)."""
    in_place = skill_root.resolve() == ROOT
    if in_place:
        gen_dir = ROOT / "local" / "installed"      # keep tracked dist/ clean
        if dry_run:
            return (f"would generate absolute-path files in {gen_dir} (repo is already the skill dir)", True, gen_dir)
        ok = rebuild_with_path(ROOT / "adapters" / "build.py", gen_dir, lessons_path)
        note = ""
        if ok and not (ROOT / "SKILL.md").exists() and (gen_dir / "SKILL.md").exists():
            shutil.copyfile(gen_dir / "SKILL.md", ROOT / "SKILL.md")   # Claude Code looks here
            note = " (wrote untracked SKILL.md at repo root; add it to .gitignore)"
        return (f"in-place install: generated {gen_dir}{note}", ok, gen_dir)

    gen_dir = skill_root / "dist"
    if dry_run:
        return (f"would copy skill to {skill_root} and pin lessons path to {lessons_path.as_posix()}", True, gen_dir)
    skill_root.parent.mkdir(parents=True, exist_ok=True)
    if skill_root.exists():
        backup = base / f".agent-lessons-backup-{datetime.now():%Y%m%d%H%M%S}"
        shutil.move(str(skill_root), str(backup))     # never rmtree: user may have added lessons here
        print(f"  previous install moved to {backup}")
    shutil.copytree(ROOT, skill_root, ignore=IGNORE)
    ok = rebuild_with_path(skill_root / "adapters" / "build.py", gen_dir, lessons_path)
    if ok and (gen_dir / "SKILL.md").exists():
        shutil.copyfile(gen_dir / "SKILL.md", skill_root / "SKILL.md")   # Claude Code looks here
    if not ok:
        return (f"installed skill but REBUILD FAILED: {skill_root}", False, gen_dir)
    return (f"installed skill: {skill_root} (lessons path pinned)", True, gen_dir)


def install_instruction(target_file: Path, content: str, dry_run: bool) -> str:
    if dry_run:
        return f"would write {target_file} (absolute lessons path)"
    block = f"{MARKER}\n{content.rstrip()}\n{MARKER_END}\n"
    existing = ""
    if target_file.exists():
        existing = _read_text(target_file)
        if existing is None:
            return f"skip (not UTF-8, edit by hand): {target_file}"
    new_text = _replace_block(existing, block) if existing.strip() else block
    if new_text == existing:
        return f"already up to date: {target_file}"
    target_file.parent.mkdir(parents=True, exist_ok=True)
    with target_file.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(new_text)
    return f"wrote instruction: {target_file}"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--agent", choices=("workbuddy", "claude", "cursor", "generic", "auto"), default="auto")
    parser.add_argument("--target", help="project root for cursor/generic (default: cwd)")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    agents = detect_agents() if args.agent == "auto" else [args.agent]
    target_root = Path(args.target).expanduser().resolve() if args.target else Path.cwd().resolve()

    print(f"source: {ROOT}")
    print(f"mode:   {'dry-run' if args.dry_run else 'install'}")
    print(f"agents: {', '.join(agents) or '(none detected)'}")
    if not agents:
        print("No agent client found. Use --agent claude|workbuddy|cursor|generic.")
        return 1

    status = 0
    for agent in agents:
        print(f"\n[{agent}]")
        if agent in ("workbuddy", "claude"):
            base = Path.home() / (".workbuddy" if agent == "workbuddy" else ".claude")
            skill_root = base / "skills" / "agent-lessons"
            lessons_path = skill_root / "lessons"
            msg, ok, gen_dir = install_skill(base, skill_root, lessons_path, args.dry_run)
            print(" ", msg)
            if not ok:
                status = 1
                print("  skip hook (build failed)")
                continue
            add_script = skill_root / "scripts" / "add_lesson.py"
            if agent == "workbuddy":
                memory_files = sorted(base.glob("*/MEMORY.md"))
            else:
                memory_files = [base / "CLAUDE.md"]
            if memory_files:
                for path in memory_files:
                    print(" ", append_hook(path, gen_dir / "AGENTS.md", lessons_path, add_script,
                                           args.dry_run, create=(agent == "claude")))
            else:
                print("  skip hook (no user-level entry file found)")
        else:
            if target_root == ROOT:
                print("  refusing to write into the agent-lessons repo itself; pass --target <project>")
                status = 1
                continue
            if not target_root.is_dir():
                print(f"  target is not a directory: {target_root}")
                status = 1
                continue
            filename = ".cursorrules" if agent == "cursor" else "AGENTS.md"
            content = "" if args.dry_run else render_instruction(filename, ROOT / "lessons")
            print(" ", install_instruction(target_root / filename, content, args.dry_run))
            if not args.dry_run:
                print("  note: this file contains local absolute paths; add it to the project's .gitignore")
    return status


if __name__ == "__main__":
    raise SystemExit(main())
