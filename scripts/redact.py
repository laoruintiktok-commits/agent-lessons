#!/usr/bin/env python3
"""Scan for private data leaks before publishing. CI uses this as a gate.

    python scripts/redact.py
    python scripts/redact.py --fix
    python scripts/redact.py --path ~/notes/CLAUDE.md --path ~/notes/lessons/

Exit code 1 means leaks (or unreadable files) were found. Rules that are
heuristic are reported as "review" and never auto-replaced.

Project-specific private words (your handle, account names, internal hosts)
do NOT belong in this public file. Put one regex per line in
local/redact-private.txt (gitignored), or comma-separated in the environment
variable AGENT_LESSONS_PRIVATE_TERMS.

Suppress a known false positive by adding "redact: allow" on the same line.
Matches are masked in the output so CI logs never contain a full secret.
--fix never touches dist/ (rebuild it with adapters/build.py instead).
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP_PARTS = {".git", "__pycache__", "node_modules", ".venv"}
# files that are gitignored anyway; skipped explicitly for the non-git fallback scan
SKIP_FILES = {"redact-private.txt", "overlay.yaml"}
ALLOW_MARK = "redact: allow"
PLACEHOLDER = r"(?!(?:user|username|you|name|example|me|xxx|your[-_]?\w*)\b)"

AUTO_RULES = [
    ("home-windows", re.compile(r"[A-Za-z]:[\\/]Users[\\/]" + PLACEHOLDER + r"[^\s\\/\"'`<>|]+"), "<HOME>"),
    ("home-unix", re.compile(r"(?<![\w.])/(?:Users|home)/" + PLACEHOLDER + r"[^\s\\/\"'`<>|]+"), "<HOME>"),
    ("local-port", re.compile(r"127\.0\.0\.1:\d{2,5}"), "127.0.0.1:<PORT>"),
    ("api-key", re.compile(
        r"\b(?:(?:ek|sk)-[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{20,}"
        r"|AKIA[0-9A-Z]{16}|xox[baprs]-[A-Za-z0-9-]{10,}|AIza[0-9A-Za-z_-]{30,})"), "<API_KEY>"),
]

REVIEW_RULES = [
    ("credential-assignment", re.compile(
        r"(?i)(?:api[_-]?key|secret|token|passw(?:or)?d)\s*[:=]\s*['\"]?[A-Za-z0-9_\-+/=.]{16,}")),
    ("private-key-block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("bearer-token", re.compile(r"(?i)\bbearer\s+[A-Za-z0-9_\-.=]{20,}")),
    ("abs-path-windows", re.compile(r"\b[A-Za-z]:[\\/](?!Users[\\/])[^\s\"'`<>|]{3,}")),
    ("private-ip", re.compile(r"\b(?:10\.\d{1,3}|192\.168|172\.(?:1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}\b")),
    ("email", re.compile(r"\b[\w.+-]+@(?!example\.(?:com|org)\b|users\.noreply\.github\.com\b)[\w-]+\.[\w.-]+\b")),
]


def private_rules() -> list[tuple[str, re.Pattern]]:
    patterns: list[str] = []
    local = ROOT / "local" / "redact-private.txt"
    if local.is_file():
        for line in local.read_text(encoding="utf-8-sig").splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                patterns.append(line)
    patterns += [p.strip() for p in os.environ.get("AGENT_LESSONS_PRIVATE_TERMS", "").split(",") if p.strip()]
    return [("private-term", re.compile(p, re.I)) for p in patterns]


def collect_files(extra: list[str] | None = None) -> list[Path]:
    if extra:
        # explicit target mode: used by MIGRATE.md to vet files outside the repo
        picked: set[Path] = set()
        for item in extra:
            target = Path(item).expanduser()
            if target.is_dir():
                picked.update(p for p in target.rglob("*") if p.is_file())
            elif target.is_file():
                picked.add(target)
            else:
                print(f"skip (not found): {item}")
        return sorted(picked)

    self_path = Path(__file__).resolve()
    files: list[Path] = []
    try:
        out = subprocess.run(
            ["git", "-C", str(ROOT), "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
            capture_output=True, check=True,
        ).stdout.decode("utf-8", "replace")
        candidates = [ROOT / name for name in out.split("\0") if name]
    except (OSError, subprocess.CalledProcessError):
        candidates = [p for p in ROOT.rglob("*")]
    for path in candidates:
        if not path.is_file() or path.resolve() == self_path:
            continue
        if path.name in SKIP_FILES:
            continue
        if any(part in SKIP_PARTS for part in path.relative_to(ROOT).parts):
            continue
        files.append(path)
    return sorted(set(files))


def mask(snippet: str) -> str:
    return snippet[:4] + "…(" + str(len(snippet)) + " chars)" if len(snippet) > 8 else "…"


def _display(path: Path) -> str:
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def _in_dist(path: Path) -> bool:
    try:
        return "dist" in path.relative_to(ROOT).parts
    except ValueError:
        return False


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--fix", action="store_true", help="apply AUTO_RULES replacements (not in dist/)")
    parser.add_argument("--path", action="append", metavar="PATH",
                        help="scan these files/dirs instead of git-tracked files (repeatable)")
    args = parser.parse_args()

    review_rules = REVIEW_RULES + private_rules()
    findings: list[tuple[Path, int, str, str, str]] = []
    fix_count = 0

    for path in collect_files(args.path):
        raw = path.read_bytes()
        if b"\0" in raw[:4096]:
            continue                                   # binary
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            findings.append((path, 0, "unreadable", "review", "not valid UTF-8; scan by hand"))
            continue

        new_lines = []
        for lineno, line in enumerate(text.splitlines(keepends=True), 1):
            if ALLOW_MARK in line:
                new_lines.append(line)
                continue
            for label, pattern, replacement in AUTO_RULES:
                for match in pattern.finditer(line):
                    findings.append((path, lineno, label, "auto", mask(match.group(0))))
                line = pattern.sub(replacement, line)
            for label, pattern in review_rules:
                for match in pattern.finditer(line):
                    findings.append((path, lineno, label, "review", mask(match.group(0))))
            new_lines.append(line)
        new_text = "".join(new_lines)

        in_dist = _in_dist(path)
        if args.fix and new_text != text.lstrip("\ufeff") and not in_dist:
            with path.open("w", encoding="utf-8", newline="") as handle:   # keep original line endings
                handle.write(new_text)
            fix_count += 1

    if not findings:
        print("clean: no private data patterns found")
        return 0

    rel = _display
    for path, lineno, label, kind, shown in findings:
        print(f"{kind:6} {label:22} {rel(path)}:{lineno}  {shown}")

    if args.fix:
        print(f"applied replacements in {fix_count} file(s); dist/ untouched (run adapters/build.py); "
              "review entries still need a human decision")
    else:
        print(f"found {len(findings)} potential leak(s); run with --fix to auto-replace safe patterns")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
