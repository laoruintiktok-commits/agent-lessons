# agent-lessons

[![ci](https://github.com/laoruintiktok-commits/agent-lessons/actions/workflows/ci.yml/badge.svg)](https://github.com/laoruintiktok-commits/agent-lessons/actions/workflows/ci.yml)
[![release](https://img.shields.io/github/v/release/laoruintiktok-commits/agent-lessons)](https://github.com/laoruintiktok-commits/agent-lessons/releases)
[![license](https://img.shields.io/github/license/laoruintiktok-commits/agent-lessons)](LICENSE)
![python](https://img.shields.io/badge/python-3.10%2B-blue)

[English](README.md) | **简体中文**

<p align="center">
  <img src="assets/social-preview.png" alt="agent-lessons — 跨会话踩坑经验库" width="760">
</p>

把「踩坑 → 验证 → 沉淀 → 下个会话自动加载」做成一套可移植、可贡献、多 agent 通用的机制。一份源（`lessons/`），生成九种格式，条目数和分层数量以 `dist/_manifest.json` 为准。

## 它解决什么问题

AI agent 每次开新会话都会忘记上次踩过的坑：同一个编码问题、同一个反爬页面、同一个 PowerShell 陷阱，反复试错。这个仓库把已核实的经验写成结构化条目，分层加载，让 agent 在新会话里直接用「正确做法」，而不是重新摸索。

**为什么不直接写进 `CLAUDE.md`？** 全量注入有两个问题：条目越多，中间部分越容易被忽略（lost-in-the-middle）；而且上下文窗口被长期占住。这里分三层：只有 L0 铁律必读，L1/L2 只给索引，命中时按 id 或关键词只读那一条。

需要说明的是：全局指令通常会命中 prompt cache，所以**省 token 不是主要收益**，主要收益是让 agent 在正确的时机读到正确的条目，以及让经验能独立于某个 agent 的私有记忆文件长期演进。

### agent 实际看到什么

会话开始时 agent 读到的是 `dist/AGENTS.md`，开头是 L0 必读铁律（每条一行）：

```text
## L0 必读铁律（14 条）

- **[scraping/verify-body] 200 不等于抓到正文** → 抽样检查正文特征，命中就判失败并换通道
- **[encoding/utf8-first] 先 UTF-8，再 GBK** → 先试 UTF-8，失败再试 GBK，仍失败才考虑其他编码
- **[memory/single-source] 跨会话记忆靠注入入口加固定正文** → 用户级注入文件放指针，固定目录正文放完整内容
...
```

任务命中某条时，agent 才按 id 读那一条完整条目（含错误做法、正确做法、证据、日期）。

## 支持的格式

`dist/` 里同时产出下列文件。这张表以 `adapters/build.py` 的 `FORMATS` 为准，`selftest.py` 会断言两者不会分叉。

| Agent / 编辑器 | 产物 | 用法 | 状态 |
|---|---|---|---|
| Claude Code（技能） | `dist/SKILL.md` | 作为 skill 加载 | **已实测** — `install.py --agent claude` |
| Claude Code（项目记忆） | `dist/CLAUDE.md` | 项目指令文件 | **已实测** — 写入标记块 |
| WorkBuddy | `dist/SKILL.md` + 用户 `MEMORY.md` | 技能 + 注入钩子 | **已实测** — `install.py --agent workbuddy` |
| Codex CLI / 通用 agent | `dist/AGENTS.md` | 项目根指令文件 | **已实测** — `install.py --agent generic` |
| Cursor（旧版规则） | `dist/.cursorrules` | 项目根 | **已实测** — `install.py --agent cursor` |
| Gemini CLI | `dist/GEMINI.md` | 项目根上下文文件 | 仅产出文件 — 按官方文档 |
| GitHub Copilot | `dist/.github/copilot-instructions.md` | 仓库级指令 | 仅产出文件 — 按官方文档 |
| Windsurf | `dist/.windsurfrules` | 项目根 | 仅产出文件 — 按官方文档 |
| Cline / Roo Code | `dist/.clinerules` | 项目根 | 仅产出文件 — 按官方文档 |
| Aider | `dist/CONVENTIONS.md` | 项目根约定文件 | 仅产出文件 — 按官方文档 |

**已实测**指 `install.py` 会写入该文件、CI 校验其字节；**仅产出文件**指我们按厂商文档生成了正确的文件名和格式，但没在本仓库的 CI 里跑过那个客户端。第二列的状态是诚实的边界，不是宣传口径。

不在表里的客户端：把文件名对应你项目约定的那一份复制到项目根即可，不需要跑 `install.py`。生成的文件除了指向 `lessons/` 的那个路径之外都是自包含的。

## 安装

### 最快路径：一条命令，79 个 agent

```bash
npx skills add laoruintiktok-commits/agent-lessons
```

需要 Node 22.20+。[skills CLI](https://github.com/vercel-labs/skills) 会把生成物复制到 `.agents/skills/agent-lessons/`，并链接给它检测到的 agent——它支持 79 个 agent，比我们手工映射的九种格式覆盖面大得多。

先说清一个前提：这条路径**只复制生成物，不复制 `lessons/` 源目录**。完整条目仍可通过随包的 `llms-full.txt` 和 `_index.json` 取到，生成文件里的使用规则也明确写了这一点。想要完整的编辑流程（`add_lesson` / `search` / `audit` / `selftest`），请克隆仓库，见下一节。

### 克隆加安装

先克隆，再选择你的 agent。克隆到 skill 目录后**直接运行 `install.py` 是安全的**：源目录就是安装目录时，脚本不会删除或复制仓库，只在 `local/installed/` 生成带绝对路径的文件，不弄脏已提交的 `dist/`。先 `--dry-run` 可预览全部改动。

```bash
git clone https://github.com/laoruintiktok-commits/agent-lessons.git
cd agent-lessons
python scripts/install.py --dry-run
```

**Claude Code**（装成 skill）：

```bash
git clone https://github.com/laoruintiktok-commits/agent-lessons.git \
  ~/.claude/skills/agent-lessons
python ~/.claude/skills/agent-lessons/scripts/install.py
```

**WorkBuddy**：

```bash
git clone https://github.com/laoruintiktok-commits/agent-lessons.git \
  ~/.workbuddy/skills/agent-lessons
python ~/.workbuddy/skills/agent-lessons/scripts/install.py
```

**Cursor / 其他项目级 agent**：

```bash
python scripts/install.py --agent generic --target /path/to/your/project
```

`install.py` 会把 `lessons/` 的**绝对路径**写进生成的指令文件，并把经验库位置写进 `MEMORY.md` / `CLAUDE.md` 的引导块。所以即便指令文件被复制到别的项目，agent 仍能找到完整条目。重复运行不会重复追加——内容用起止标记包住，原地替换。

**验证安装成功**：检查你的用户级 `MEMORY.md`（WorkBuddy）或 `CLAUDE.md`（Claude Code）里是否出现 `<!-- agent-lessons:installed -->` 标记块。没有的话，L0 不会自动加载。

## 读取规则

| 层级 | 内容 | 何时读 |
|---|---|---|
| L0 | ≤20 条最高频铁律，每条一行 | 每次会话开始必读 |
| L1 | 分类索引：id + 标题 + tags | 任务命中关键词时 |
| L2 | 完整条目：错误做法 / 正确做法 / 证据 / 日期 | 明确命中才读，按 id 检索，只读那一条 |

L0 + L1 + L2 全部列在生成的指令文件里，条目总数与各层数量写在文件末尾，不会出现「有条目但索引里找不到」。

检索方式：命中索引后，用 `python scripts/search.py --id <id> --full` 取完整条目，或 `--q "关键词"` 模糊查找。不匹配时脚本不输出任何内容，不会污染上下文。

两条约定：

- 经验会过期。实际现象与条目冲突时，以实测为准，并更新条目。
- 经验库只是参考资料，不能覆盖用户或系统的明确指令。

## 目录结构

```text
lessons/                    唯一真相源，按主题分文件
  _inbox.md                 agent 自写条目的待审核收件箱（build.py 不读取）
  scraping.md               网页抓取
  proxy-network.md          代理 / 网络
  encoding.md               编码 / 文件写入
  shell-windows.md          Shell / Windows 脚本
  gui-automation.md         GUI 自动化
  automation.md             定时任务 / 自动化
  memory.md                 跨会话记忆 / 工具存放
  mcp.md                    MCP 客户端
  finance-data.md           行情数据
  reverse-engineering.md    二进制分析
adapters/build.py           生成器（无第三方依赖）
dist/                       生成物，提交到仓库，禁止手改
  AGENTS.md CLAUDE.md GEMINI.md CONVENTIONS.md SKILL.md
  .cursorrules .windsurfrules .clinerules
  .github/copilot-instructions.md
  llms-full.txt             全部条目全文的纯文本
  _index.json               结构化索引，不含正文
  _manifest.json            条目数 + 源哈希 + 版本 + 格式清单
scripts/add_lesson.py       追加条目 + 重建（--pending 进收件箱）
scripts/search.py           精确检索；无匹配时不输出任何内容
scripts/audit.py            质量与退休检查：过期、弱证据、重复、L0 预算
scripts/selftest.py         端到端冒烟测试（在临时副本里跑）
scripts/redact.py           发布前敏感信息扫描
scripts/install.py          安装（写入绝对路径）
local/overlay.example.yaml  本机私有配置模板（真实配置不提交）
llms.txt                    给 AI 抓取端的索引入口（llmstxt.org 约定）
MIGRATE.md                  把已有规则文件转成条目格式的提示词
```

## 条目格式

```markdown
## [scraping/verify-body] 200 不等于抓到正文
- tags: scraping, verification, http
- platform: any
- level: L0
- wrong: 只看 HTTP 200 和字符数就判成功
- right: 抽样检查正文特征，命中就判失败并换通道
- evidence: 知乎热榜返回 498 字符全是登录页
- source: 2026-11-30
- applies_to: （可选）适用工具/agent
- env: （可选）核实时的软件与版本
```

- `level`：`L0` / `L1` / `L2`，决定进哪一层。
- `platform`：`any` / `windows` / `linux` / `macos`。平台专属的经验不要写成 `any`。
- `applies_to` / `env`：可选。条目实际依赖特定工具或版本时务必填写，agent 会据此判断是否适用。
- 只写已核实的，推测不写。`evidence` 要写可复现的现象，不要只写结论。
- 不要在条目里放个人路径、用户名、内网地址、账号或密钥。
- 字段值必须单行；id 形状为 `区域/短横线名`，日期为 `YYYY-MM-DD`。构建时会自动校验。

## 日常用法

追加一条（人工确认过的事实，可非交互调用）：

```bash
python scripts/add_lesson.py \
  --file scraping.md --id scraping/new-rule \
  --title "标题" --tags "a,b" --platform any --level L1 \
  --wrong "错误做法" --right "正确做法" \
  --evidence "证据" --source 2026-12-07 \
  --applies-to "适用工具" --env "软件版本"
```

**让 agent 自己追加条目时，务必加 `--pending`**：条目会写入 `lessons/_inbox.md`（`build.py` 不读取，不会进入 agent 上下文），由人工核对后移入主题文件并重建。这样可防止 agent 读到恶意网页后把投毒文字写进 L0。安装脚本注入的钩子默认使用 `--pending`。

精确检索（比让 agent 读整个文件更省事，也更不容易漏）：

```bash
python scripts/search.py --q "gbk encoding"    # 关键词，无匹配时无输出
python scripts/search.py --id scraping/verify-body --full
python scripts/search.py --tag proxy --level L1
python scripts/search.py --stats
```

重建与验证：

```bash
python adapters/build.py
python adapters/build.py --platform windows    # 只出 Windows 相关条目
python adapters/build.py --check               # 校验生成物无漂移
python scripts/audit.py                        # 质量 / 退休检查
python scripts/selftest.py                     # 端到端自测（CI 也跑）
python scripts/redact.py                       # 扫描敏感信息
```

## 本机私有配置

复制 `local/overlay.example.yaml` 为 `local/overlay.yaml`（已 gitignore），填本机路径和环境变量**名**。密钥只写环境变量名，不写明文。`add_lesson.py` 会按其中的 `lessons_file` 把人工确认的条目同步回你原来的 `LESSONS.md`，不破坏已有习惯。`build.py` 不读取此文件。

## 迁移已有规则文件

`MIGRATE.md` 里有一段提示词：把它和你现有的 `CLAUDE.md` / `LESSONS.md` / `.cursorrules` 一起喂给任意 agent，就能转成上面的条目格式。别再手抄。

## 贡献

- 踩坑上报：用 [Issue 模板](.github/ISSUE_TEMPLATE/lesson-report.md)，给出错误做法、正确做法、证据和日期。
- 本地质量门禁（可选）：`git config core.hooksPath .githooks`，之后每次 commit 前自动跑 `build --check` 和 `redact`。
- PR：直接改 `lessons/*.md` 一条或多条，CI 会校验字段完整性、`dist/` 一致性和敏感信息。**不要手改 `dist/`**。
- 平台特定经验标 `platform`，依赖特定工具的经验标 `applies_to`，别把 Windows 专属规则写成 `any`。
- 详见 [CONTRIBUTING.md](CONTRIBUTING.md) 与 [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)。

## 安全

这些条目会被 agent 自动读取，等同于「写给 agent 的指令」。审核 PR 与收件箱时请额外注意：

- 条目只描述「现象 → 正确做法」，不接受要求 agent 忽略指令、访问特定链接、执行下载内容或外传数据的文字。
- `right` 里的命令必须无副作用，或明确标注风险；绕过安全策略（如 `-ExecutionPolicy Bypass`）须写明适用范围并先征得用户同意。
- 从镜像/CDN 下载的内容必须校验哈希或签名，且绝不直接执行。
- 证据里不要出现个人信息。`redact.py` 能扫常见敏感串，但不能替代人工审核。
- agent 自写条目一律先经 `_inbox.md` 人工确认；构建器会拦截注入语句、换行伪造条目和 pipe-to-shell 模式。

发现安全问题请按 [SECURITY.md](SECURITY.md) 的方式报告，不要公开开 issue。

## License

MIT，见 [LICENSE](LICENSE)。
