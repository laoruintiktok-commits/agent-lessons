# agent-lessons

[![ci](https://github.com/laoruintiktok-commits/agent-lessons/actions/workflows/ci.yml/badge.svg)](https://github.com/laoruintiktok-commits/agent-lessons/actions/workflows/ci.yml)
[![release](https://img.shields.io/github/v/release/laoruintiktok-commits/agent-lessons)](https://github.com/laoruintiktok-commits/agent-lessons/releases)
[![license](https://img.shields.io/github/license/laoruintiktok-commits/agent-lessons)](LICENSE)
![python](https://img.shields.io/badge/python-3.10%2B-blue)

<p align="center">
  <img src="assets/social-preview.png" alt="agent-lessons — cross-session lessons for coding agents" width="760">
</p>

**English** | [简体中文](README.zh-CN.md)

Verified pitfalls for coding agents, written once in Markdown, compiled into every instruction-file format your agent already reads.

> Entries are currently written in **Simplified Chinese**. The tooling, field names and generated files are language-neutral — only the prose is Chinese. If you need an English corpus, the format is documented below and PRs are welcome.

## The problem

Every new session, the agent forgets what it learned last time: the same encoding bug, the same anti-bot page, the same PowerShell quoting trap — rediscovered from scratch, at full token cost.

This repo turns "hit a wall → verify → write it down → load it next time" into a portable mechanism: **one source** (`lessons/`), **nine output formats**, **three loading tiers**.

**Why not just dump everything into `CLAUDE.md`?** Two reasons. Long instruction files get ignored in the middle (lost-in-the-middle), and they occupy the context window permanently. Tiers fix the first; the second is a tradeoff, not a win.

To be honest about the token math: global instruction files usually hit prompt cache, so **saving tokens is not the main benefit**. The benefit is that the agent reads the right lesson at the right moment, and that the knowledge can outlive one agent's private memory file.

### What the agent actually sees

At session start the agent loads `AGENTS.md`, whose head is the must-read tier, one line per rule:

```text
## L0 must-read (14)

- [scraping/verify-body] HTTP 200 does not mean you got the body → check for body fingerprints, swap channel on miss
- [encoding/utf8-first] UTF-8 first, GBK second → try UTF-8, then GBK, only then other codecs
- [memory/single-source] Cross-session memory = pointer file + fixed-path body → keep the profile file as a pointer, put content in a fixed directory
...
```

When a task matches an index entry, the agent reads that single entry — wrong approach / right approach / evidence / date — instead of loading the whole library.

## Supported formats

`dist/` contains all of these. `build.py` is the single source of truth for this table (`FORMATS`), and `selftest.py` asserts the two never diverge.

| Agent / editor | File | How it is used | Status |
|---|---|---|---|
| Claude Code (skill) | `dist/SKILL.md` | loaded as a skill | **tested** — `install.py --agent claude` |
| Claude Code (project memory) | `dist/CLAUDE.md` | project instruction file | **tested** — marker block injected |
| WorkBuddy | `dist/SKILL.md` + user `MEMORY.md` | skill + hook | **tested** — `install.py --agent workbuddy` |
| Codex CLI / generic agents | `dist/AGENTS.md` | repo root instruction file | **tested** — `install.py --agent generic` |
| Cursor (legacy rules) | `dist/.cursorrules` | project root | **tested** — `install.py --agent cursor` |
| Gemini CLI | `dist/GEMINI.md` | project root context file | file only — per vendor docs |
| GitHub Copilot | `dist/.github/copilot-instructions.md` | repo-level instructions | file only — per vendor docs |
| Windsurf | `dist/.windsurfrules` | project root | file only — per vendor docs |
| Cline / Roo Code | `dist/.clinerules` | project root | file only — per vendor docs |
| Aider | `dist/CONVENTIONS.md` | project root conventions | file only — per vendor docs |

**`tested`** means `install.py` writes it and CI verifies the bytes; **`file only`** means we emit the documented filename and format but have not run that client in this repo's CI. Treat the second column of statuses as an honest boundary, not a marketing claim.

If your client is not listed: copy the file whose name matches its convention into your project root. Nothing else is required — the generated files are self-contained except for the `lessons/` path they point at.

## Install

### Fastest path: one command, 79 agents

```bash
npx skills add laoruintiktok-commits/agent-lessons
```

Requires Node 22.20+. The [skills CLI](https://github.com/vercel-labs/skills) copies the generated files into `.agents/skills/agent-lessons/` and links them to whichever agents it detects — 79 are supported, far more than the nine formats we map by hand.

One caveat, stated up front: this copies **only the generated files, not `lessons/`**. Full entries remain reachable through the bundled `llms-full.txt` and `_index.json`, and the generated instructions say so explicitly. If you want the authoring workflow (`add_lesson` / `search` / `audit` / `selftest`), clone the repo instead — that is the next section.

### Clone and install

Clone first, then pick your agent. Running `install.py` **inside the skill directory is safe**: when source equals target, it does not delete or copy the repo — it only generates absolute-path files into `local/installed/`, leaving the committed `dist/` untouched. Use `--dry-run` to preview every change.

```bash
git clone https://github.com/laoruintiktok-commits/agent-lessons.git
cd agent-lessons
python scripts/install.py --dry-run          # preview
```

**Claude Code** (as a skill):

```bash
git clone https://github.com/laoruintiktok-commits/agent-lessons.git \
  ~/.claude/skills/agent-lessons
python ~/.claude/skills/agent-lessons/scripts/install.py
```

**WorkBuddy**:

```bash
git clone https://github.com/laoruintiktok-commits/agent-lessons.git \
  ~/.workbuddy/skills/agent-lessons
python ~/.workbuddy/skills/agent-lessons/scripts/install.py
```

**Cursor / any project-scoped agent**:

```bash
python scripts/install.py --agent generic --target /path/to/your/project
```

`install.py` pins the **absolute path** of `lessons/` into the generated file, and writes a pointer block into your `MEMORY.md` / `CLAUDE.md`. So even if the instruction file gets copied to another project, the agent can still find the full library. Re-running is idempotent — the block is delimited by markers and replaced in place.

**Verify the install**: look for `<!-- agent-lessons:installed -->` in your user-level `MEMORY.md` (WorkBuddy) or `CLAUDE.md` (Claude Code). Without that block, L0 will not auto-load.

## Tiering

| Tier | Content | When it is read |
|---|---|---|
| L0 | ≤20 highest-frequency rules, one line each | start of every session |
| L1 | index by category: id + title + tags | when a task matches a keyword |
| L2 | full entry: wrong / right / evidence / date | on an explicit hit, by id |

L0 + L1 + L2 are all listed in the generated file, and the totals are printed at the end — so you will never see "the entry exists but the index does not list it".

Lookup after a hit: `python scripts/search.py --id <id> --full`, or `--q "keyword"` for a fuzzy match. The script prints **nothing** when there is no match, so a miss never pollutes the context.

Two ground rules:

- Lessons expire. When reality disagrees with an entry, reality wins — and the entry should be updated.
- This library is reference material. It does **not** override user or system instructions.

## Layout

```text
lessons/                     single source of truth, one file per topic
  _inbox.md                  agent-written entries awaiting review (build.py skips it)
  scraping.md                web scraping
  proxy-network.md           proxy / network
  encoding.md                encoding / file writes
  shell-windows.md           shell / Windows scripting
  gui-automation.md          GUI automation
  automation.md              scheduled tasks
  memory.md                  cross-session memory / tool placement
  mcp.md                     MCP clients
  finance-data.md            market data APIs
  reverse-engineering.md     binary analysis
adapters/build.py            generator (stdlib only)
dist/                        generated, committed, never edit by hand
  AGENTS.md CLAUDE.md GEMINI.md CONVENTIONS.md SKILL.md
  .cursorrules .windsurfrules .clinerules
  .github/copilot-instructions.md
  llms-full.txt              every entry in one plain-text file
  _index.json                id / title / tags / level / platform, no bodies
  _manifest.json             counts + source hash + version + format list
scripts/add_lesson.py        append + rebuild (+ sync), --pending for agent writes
scripts/search.py            exact lookup; prints nothing on no match
scripts/audit.py             staleness, weak evidence, near-duplicates, L0 budget
scripts/selftest.py          end-to-end assertions in a temp copy
scripts/redact.py            pre-publish private-data scan
scripts/install.py           install into an agent
local/overlay.example.yaml   local config template (real one is gitignored)
llms.txt                     crawler entry point (llmstxt.org convention)
MIGRATE.md                   prompt to convert an existing rules file into entries
```

## Entry format

```markdown
## [scraping/verify-body] HTTP 200 does not mean you got the body
- tags: scraping, verification, http
- platform: any
- level: L0
- wrong: judging success by HTTP 200 and character count alone
- right: check for body fingerprints, swap channel on a miss
- evidence: Zhihu hot list returned 498 chars, all of it a login page
- source: 2026-11-30
- applies_to: (optional) tools this depends on
- env: (optional) software + version it was verified on
```

- `level`: `L0` / `L1` / `L2` — decides which tier it lands in.
- `platform`: `any` / `windows` / `linux` / `macos`. Do not mark a platform-specific rule as `any`.
- `applies_to` / `env`: optional. Fill them when the entry depends on a specific tool or version; the agent uses them to decide applicability.
- Only write what you verified. `evidence` must be an observable, reproducible symptom — not a conclusion.
- No personal paths, usernames, intranet addresses, accounts or keys in entries.
- Field values must be single-line; ids look like `area/kebab-name`, dates are `YYYY-MM-DD`. The builder enforces all of this.

## Usage

Add an entry (non-interactive, for facts you already verified):

```bash
python scripts/add_lesson.py \
  --file scraping.md --id scraping/new-rule \
  --title "title" --tags "a,b" --platform any --level L1 \
  --wrong "wrong approach" --right "right approach" \
  --evidence "evidence" --source 2026-12-07 \
  --applies-to "tool" --env "version"
```

**When an agent writes entries itself, always pass `--pending`.** The entry lands in `lessons/_inbox.md`, which `build.py` never reads, so it cannot reach the agent's context until a human reviews it. This is the guard against an agent reading a hostile page and writing poisoned text straight into L0. The hook that `install.py` injects uses `--pending` by default.

Precise lookup (cheaper and more reliable than having the agent read whole files):

```bash
python scripts/search.py --q "gbk encoding"          # keyword, silent on no match
python scripts/search.py --id scraping/verify-body --full
python scripts/search.py --tag proxy --level L1
python scripts/search.py --stats
```

Build and verify:

```bash
python adapters/build.py                             # regenerate dist/
python adapters/build.py --platform windows          # Windows subsets only
python adapters/build.py --check                     # assert dist/ matches lessons/
python scripts/audit.py                              # quality / retention audit
python scripts/selftest.py                           # end-to-end (CI runs this too)
python scripts/redact.py                             # private-data scan
```

## Local overlay

Copy `local/overlay.example.yaml` to `local/overlay.yaml` (gitignored) and fill in machine-specific paths and environment variable **names**. Never write keys, only names. `add_lesson.py` uses its `lessons_file` key to sync confirmed entries back to your original `LESSONS.md` without breaking your habits. `build.py` does not read it.

## Migrating an existing rules file

`MIGRATE.md` contains a prompt you can paste into any agent, together with your current `CLAUDE.md` / `LESSONS.md` / `.cursorrules`, to convert it into the entry format above. Start there rather than rewriting by hand.

## Contributing

- Report a pitfall via the [issue form](.github/ISSUE_TEMPLATE/lesson-report.md): wrong approach, right approach, evidence, date.
- Optional local gate: `git config core.hooksPath .githooks` — runs `build --check` and `redact` before each commit.
- PRs: edit one or more entries in `lessons/*.md`. CI checks field completeness, `dist/` consistency and private data. **Never hand-edit `dist/`.**
- Mark platform-specific lessons with `platform`, tool-specific ones with `applies_to`. Do not label a Windows-only rule as `any`.
- See [CONTRIBUTING.md](CONTRIBUTING.md) and [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).

## Security

Entries are read automatically by agents, which makes them **instructions written for agents**. When reviewing PRs and the inbox:

- Entries describe "symptom → correct approach". Text telling an agent to ignore instructions, visit a specific link, run downloaded content or exfiltrate data is rejected.
- Commands in `right` must be side-effect free, or explicitly labeled as risky. Bypassing a security policy (e.g. `-ExecutionPolicy Bypass`) must state its scope and require user consent first.
- Anything downloaded from a mirror/CDN must be hash- or signature-verified, and never executed directly.
- Evidence must not contain personal data. `redact.py` catches common patterns but does not replace human review.
- Agent-written entries go through `_inbox.md` review. The builder rejects injection phrasing, newline-forged entries and pipe-to-shell patterns.

Report security issues per [SECURITY.md](SECURITY.md), not as a public issue.

## License

MIT — see [LICENSE](LICENSE).
