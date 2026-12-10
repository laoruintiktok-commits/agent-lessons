# Changelog

所有值得一提的改动都会记在这里。格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，
版本号遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

条目 id 与 `lessons/*.md` 中的 `## [id]` 对应，方便追溯。

## [Unreleased]

## [0.4.0] — 2026-12-11

对标同赛道项目后补齐覆盖面，并修掉一个安装后失效的指引。

### Added

- **五种新输出格式**，产物总数 4 → 9：`GEMINI.md`（Gemini CLI）、`.github/copilot-instructions.md`（GitHub Copilot）、`.windsurfrules`（Windsurf）、`.clinerules`（Cline / Roo Code）、`CONVENTIONS.md`（Aider）。新格式标为「仅产出文件」——文件名与格式按厂商文档，但未在本仓库 CI 里跑过那些客户端，状态列如实区分。
- `FORMATS` 常量成为格式清单的单一来源：`build.py` 按它输出、`_manifest.json` 记录它、`selftest.py` 断言磁盘与 manifest 一致、README 的支持矩阵以它为准，四者不会再分叉。
- `README.zh-CN.md`：中文版独立成文件，与英文版顶部互链。此前中英混排在同一份文件里，两种语言的读者都在跳读。
- 支持矩阵表：agent × 产物文件 × `tested` / `file only`。诚实标注边界，而不是笼统写「支持 N 个 agent」。
- `MIGRATE.md`：一段可复制的提示词，把已有的 `CLAUDE.md` / `LESSONS.md` / `.cursorrules` 转成条目格式。含九条硬性规则：单行字段、id 形状、禁止编造 evidence、平台判定、L0 上限、空话丢弃。
- `redact.py --path`：扫描仓库外的文件（可重复传多个文件或目录）。迁移流程需要先脱敏旧文件，而旧文件必然不在仓库里。默认的 git 跟踪扫描行为不变。
- 接入 skills CLI 分发：`npx skills add laoruintiktok-commits/agent-lessons` 一条命令覆盖 79 个 agent，实测通过（CLI 能发现本仓库的 skill 并复制生成物）。

### Changed

- `--check` 改用 `rglob` 按相对路径比对，支持 `.github/` 子目录产物；extra 检测同步改。
- 生成文件的使用规则补一条兜底：当 `lessons/` 目录不存在时（`npx skills add` 只复制生成物、不带源目录），改在同目录的 `llms-full.txt` 里按 `## [id]` 检索，索引看 `_index.json`。此前这条指引在 CLI 安装场景下是死链。

### Fixed

- `selftest.py` 的格式断言从「4 个指令文件」升级为「矩阵里每个格式都产出」+「manifest 的 formats 与磁盘一致」，共 20 条通过。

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
