# Changelog

所有值得一提的改动都会记在这里。格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，
版本号遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

条目 id 与 `lessons/*.md` 中的 `## [id]` 对应，方便追溯。

## [Unreleased]

## [0.3.0] — 2026-12-07

### Added

- `llms.txt`（仓库根）：按 [llmstxt.org](https://llmstxt.org/) 约定写给 AI 抓取端的索引入口——先说清本项目是什么、产物在哪、agent 该怎么按需读，再给链接。目标是让别家 agent 把它当资料而不是当网页。
- `dist/llms-full.txt`：53 条全文的纯文本单文件，由 `build.py` 生成并纳入 `--check` 比对。给跑不了本地脚本的消费方（在线 agent、只读抓取的宿主）一次拉完。
- `dist/_index.json`：结构化索引（`id` / `title` / `tags` / `level` / `platform` / `source` / 可选 `applies_to`、`env`），不含正文。消费方可以先筛后取，比读全量省上下文。同样由 `build.py` 生成并纳入 `--check`。
- `dist/_manifest.json` 新增 `manifest_schema: 2` 与 `version`（读自 `VERSION`），消费方可以据此判断格式兼容性和是否需要重新拉取。
- `CHANGELOG.md`：本文件，回填 v0.1.0 与 v0.2.0。
- `CODE_OF_CONDUCT.md`：Contributor Covenant 2.1 本地化改写，额外把「往条目里塞指令」明确列为不可接受行为。
- Issue 表单：`bug-report.yml`（强制贴真实回显、最小复现、环境）、`feature-request.yml`（强制确认只用标准库 + 可写入 selftest）、`config.yml`（关空白 issue，引导到 Discussions 与私下渠道报安全问题）。

### Changed

- `VERSION` 从 `0.1.0` 更正为与已发布版本一致；此前 release 已到 v0.2.0 而文件仍停在 0.1.0。

## [0.2.0] — 2026-12-07

### Added

- `scripts/search.py`：精确检索。`--q` 全文、`--id` 条目、`--tag` / `--level` / `--platform` 过滤、`--full` 输出完整条目、`--json` 机器可读、`--stats` 规模统计。
- `scripts/audit.py`：质量审计。检查过期来源（>180 天）、证据过弱（`MIN_EVIDENCE` 以下）、近似重复标题、L0 预算超限、`platform` 与 `applies_to` 互相矛盾。
- `scripts/selftest.py`：19 条端到端断言，在临时副本里跑，覆盖 build / check / 注入拦截 / 去重 / 回滚 / 平台过滤。
- `.githooks/pre-commit`：可选本地质量闸，装了就不用等 CI 报错。
- `_manifest.json` 新增 `version` 与 `manifest_schema` 字段，消费方可以据此判断格式兼容性。

### Changed

- **agent 自写条目默认隔离**：`scripts/add_lesson.py` 默认写 `lessons/_inbox.md`（`_` 前缀被 build 跳过），必须人工过一遍再加 `--pending` 之外的目标文件。防的是 agent 把自己的错误结论直接灌进 L0 铁律。
- 发布内容去私有化：`redact.py` 的私有词表从代码里挪到被 gitignore 的 `local/redact-private.txt`，仓库不再自带任何本机标识。
- `redact.py` 的扫描范围修正：不再整目录跳过 `local/`，改为按文件名精确豁免 `redact-private.txt` / `overlay.yaml`，`*.example.yaml` 仍会被扫。
- L0 生成行带平台前缀（`[windows]`），跨平台读者不会误用仅限本系统的做法。
- 平台标注收窄：README 与实际支持的 agent 对齐，不再声称未验证的组合。

### Fixed

- `install.py` 在源目录等于目标目录时会删仓库 —— 改为只输出到 `local/installed/`。
- `--check` 在 CRLF 检出下误报 —— 比较前统一换行，并加 `.gitattributes`（`* text=auto eol=lf`）固定仓库内换行。
- Windows CI 上 CJK 输出抛 `UnicodeEncodeError`（cp1252 控制台）—— 三个脚本 `sys.stdout.reconfigure(encoding="utf-8")`，子进程注入 `PYTHONIOENCODING=utf-8`。
- `selftest` 恢复现场时漏删 `probe.md`，残留会污染下次运行。
- README 的 `lessons//*.md` 双斜杠路径失效。

## [0.1.0] — 2026-12-07

### Added

- 单源生成链路：`lessons/*.md` → `adapters/build.py` → `dist/{AGENTS.md, SKILL.md, CLAUDE.md, .cursorrules, _manifest.json}`。
- 三级加载：L0 必读（≤20 条、单条 `right` ≤120 字）、L1 索引、L2 按需。
- `scripts/install.py`：装到 Claude Code / Codex / Cursor，标记块原地替换（幂等），旧目录先备份。
- `scripts/add_lesson.py`：交互式加条目，校验 id 格式、日期格式、重复 id、换行注入；build 失败自动回滚。
- `scripts/redact.py`：发布前私有数据扫描，`redact: allow` 可豁免单行。
- 10 个分类共 53 条已核实条目，L0 14 / L1 32 / L2 7。
- GitHub Actions：Ubuntu（3.10 / 3.13）+ Windows，跑 `--check`、三平台变体构建、私有数据扫描、selftest、audit。
