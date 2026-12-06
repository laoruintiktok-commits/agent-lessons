# agent-lessons

[![ci](https://github.com/laoruintiktok-commits/agent-lessons/actions/workflows/ci.yml/badge.svg)](https://github.com/laoruintiktok-commits/agent-lessons/actions/workflows/ci.yml)
[![release](https://img.shields.io/github/v/release/laoruintiktok-commits/agent-lessons)](https://github.com/laoruintiktok-commits/agent-lessons/releases)
[![license](https://img.shields.io/github/license/laoruintiktok-commits/agent-lessons)](LICENSE)
![python](https://img.shields.io/badge/python-3.10%2B-blue)

**跨会话踩坑经验库 / Cross-session lessons for coding agents.**

把「踩坑 → 验证 → 沉淀 → 下个会话自动加载」做成一套可移植、可贡献、多 agent 通用的机制。一份源（`lessons/`），生成所有格式：`AGENTS.md`、`SKILL.md`、`CLAUDE.md`、`.cursorrules`。条目数和 L0 铁律数量以 `dist/` 为准。

> EN: A structured, community-contributable library of verified coding-agent pitfalls. Write lessons once in `lessons/`, generate `AGENTS.md` / `SKILL.md` / `CLAUDE.md` / `.cursorrules` for any agent. Tiered loading (L0 must-read / L1 index / L2 on-demand) keeps routine context small.

## 它解决什么问题 / Why

AI agent 每次开新会话都会忘记上次踩过的坑：同一个编码问题、同一个反爬页面、同一个 PowerShell 陷阱，反复试错。agent-lessons 把已核实的经验写成结构化条目，分层加载，让 agent 在新会话里直接用「正确做法」，而不是重新摸索。

**为什么不直接写进 CLAUDE.md？** 全量注入有两个问题：条目越多，中间部分越容易被忽略（lost-in-the-middle）；而且上下文窗口被长期占住。这里分三层：只有 L0 铁律必读，L1/L2 只给索引，命中时按 id 或关键词只读那一条。

需要说明的是：全局指令通常会命中 prompt cache，所以**省 token 不是主要收益**，主要收益是让 agent 在正确的时机读到正确的条目，以及让经验能独立于某个 agent 的私有记忆文件长期演进。

### agent 实际看到什么

会话开始时 agent 读到的是 `dist/AGENTS.md`，开头是 L0 必读铁律（每条一行）：

```text
## L0 必读铁律（14 条）

- **[scraping/verify-body] 200 不等于抓到正文** → 抽样检查正文特征，命中就判失败并换通道
- **[encoding/utf8-first] 先 UTF-8，再 GBK** → 先试 UTF-8，失败再试 GBK，仍失败才考虑其他编码
- **[memory/single-source] 跨会话记忆靠注入入口加固定正文** → 用户级注入文件放指针，固定目录正文放完整内容（适用：有用户级注入入口+工作区结构的 agent）
...

## L1 按需索引（32 条）

### proxy-network.md — 代理 / 网络
- [proxy/probe-first] 代理先探活再用 (tags: proxy, network, verification)
- [proxy/path-fallback] 主站不通就走 CDN 或镜像 (tags: proxy, network, fallback)
...
```

任务命中某条时，agent 才按 id 读那一条完整条目（含错误做法、正确做法、证据、日期）。

## 安装 / Install

先克隆，再选择你的 agent。克隆到 skill 目录后**直接运行 `install.py` 是安全的**：源目录就是安装目录时，脚本不会删除或复制仓库，只在 `local/installed/` 生成带绝对路径的文件，不弄脏已提交的 `dist/`。先 `--dry-run` 可预览全部改动。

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

**Cursor / 其他 agent**（把生成的指令文件放进项目根）：

```bash
git clone https://github.com/laoruintiktok-commits/agent-lessons.git
cd agent-lessons
python scripts/install.py --agent generic --target /path/to/your/project
```

预览会改什么：

```bash
python scripts/install.py --dry-run
```

`install.py` 会把 `lessons/` 的**绝对路径**写进生成的指令文件，并把经验库位置写进 `MEMORY.md` / `CLAUDE.md` 的引导。所以即便指令文件被复制到别的项目，agent 仍能找到完整条目。安装后会重复运行不重复追加（内容用起止标记包住）。

**验证安装成功**：检查你的用户级 `MEMORY.md`（WorkBuddy）或 `CLAUDE.md`（Claude Code）里是否出现 `<!-- agent-lessons:installed -->` 标记块。没有的话，L0 不会自动加载。

## 读取规则 / Tiering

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

## 目录结构 / Layout

```text
lessons/                    唯一真相源，按主题分文件
  _inbox.md                  agent 自写条目的待审核收件箱（build.py 不读取）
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
scripts/add_lesson.py       追加条目 + 重建 + 同步本机（--pending 进收件箱）
scripts/search.py           按关键词/id 精确检索；无匹配时不输出任何内容
scripts/audit.py            质量与退休检查：过期、弱证据、重复、L0 预算
scripts/selftest.py         端到端冒烟测试（在临时副本里跑，不碰真实文件）
scripts/redact.py           发布前敏感信息扫描
scripts/install.py          安装（写入绝对路径）
local/overlay.example.yaml  本机私有配置模板（真实配置不提交）
llms.txt                    给 AI 抓取端的索引入口（llmstxt.org 约定）
dist/llms-full.txt          全量纯文本，一次抓完；给跑不了本地脚本的消费方
dist/_index.json            结构化索引：id / 标题 / 标签 / 层级 / 平台，不含正文
VERSION                     版本号，会写进 dist/_manifest.json
CHANGELOG.md                版本变更
CONTRIBUTING.md / SECURITY.md / CODE_OF_CONDUCT.md
```

## 条目格式 / Entry format

```markdown
## [scraping/verify-body] 200 不等于抓到正文
- tags: scraping, verification, http
- platform: any
- level: L0
- wrong: 只看 HTTP 200 和字符数就判成功
- right: 抽样检查正文特征，命中就判失败并换通道
- evidence: 知乎热榜返回 498 字符全是登录页
- source: 2026-11-30
- applies_to: （可选）适用工具/agent，如「带 setup 子命令的 CLI」
- env: （可选）核实时的软件与版本，如「Python 3.13 / PowerShell 5.1」
```

- `level`：`L0` / `L1` / `L2`，决定进哪一层。
- `platform`：`any` / `windows` / `linux` / `macos`。平台专属的经验不要写成 `any`。
- `applies_to` / `env`：可选。条目实际依赖特定工具或版本时务必填写，agent 会据此判断是否适用（当前条目主要核实于 2026-11-29 至 12-07 的单一环境）。
- 只写已核实的，推测不写。`evidence` 要写可复现的现象，不要只写结论。
- 不要在条目里放个人路径、用户名、内网地址、账号或密钥。
- 字段值必须单行；id 形状为 `区域/短横线名`，日期为 `YYYY-MM-DD`。构建时会自动校验。

## 日常用法 / Usage

追加一条（人工确认过的事实，可非交互调用）：

```bash
python scripts/add_lesson.py \
  --file scraping.md --id scraping/new-rule \
  --title "标题" --tags "a,b" --platform any --level L1 \
  --wrong "错误做法" --right "正确做法" \
  --evidence "证据" --source 2026-12-07 \
  --applies-to "适用工具" --env "软件版本"
```

**让 agent 自己追加条目时，务必加 `--pending`**：

```bash
python scripts/add_lesson.py --pending --id scraping/new-rule ...
```

条目会写入 `lessons/_inbox.md`（`build.py` 不读取，不会进入 agent 上下文），由人工核对后移入主题文件并重建。这样可防止 agent 读到恶意网页后把投毒文字写进 L0。安装脚本注入的钩子默认使用 `--pending`。

**精确检索**（比让 agent 读整个文件更省事，也更不容易漏）：

```bash
python scripts/search.py --q "gbk encoding"    # 关键词，无匹配时无输出
python scripts/search.py --id scraping/verify-body --full
python scripts/search.py --tag proxy --level L1
python scripts/search.py --stats               # 各层数量
```

重建与验证：

```bash
python adapters/build.py
python adapters/build.py --platform windows    # 只出 Windows 相关条目
python adapters/build.py --lessons-path /abs/path/to/lessons --output /tmp/out
python adapters/build.py --check               # 校验生成物无漂移
python scripts/audit.py                        # 质量 / 退休检查
python scripts/selftest.py                     # 端到端自测（CI 也跑）
python scripts/redact.py                       # 扫描敏感信息
```

## 本机私有配置 / Local overlay

复制 `local/overlay.example.yaml` 为 `local/overlay.yaml`（已 gitignore），填本机路径和环境变量名。密钥只写环境变量名，不写明文。`add_lesson.py` 会按其中的 `lessons_file` 把人工确认的条目同步回你原来的 `LESSONS.md`，不破坏已有习惯。`build.py` 不读取此文件。

## 贡献 / Contributing

- 踩坑上报：用 [Issue 模板](.github/ISSUE_TEMPLATE/lesson-report.md)，给出错误做法、正确做法、证据和日期。
- 本地质量门禁（可选）：`git config core.hooksPath .githooks`，之后每次 commit 前自动跑 `build --check` 和 `redact`。
- PR：直接改 `lessons/*.md` 一条或多条，CI 会校验字段完整性、`dist/` 一致性和敏感信息。**不要手改 `dist/`**。
- 平台特定经验标 `platform`，依赖特定工具的经验标 `applies_to`，别把 Windows 专属规则写成 `any`。

## 安全 / Security

这些条目会被 agent 自动读取，等同于「写给 agent 的指令」。审核 PR 与收件箱时请额外注意：

- 条目只描述「现象 → 正确做法」，不接受要求 agent 忽略指令、访问特定链接、执行下载内容或外传数据的文字。
- `right` 里的命令必须无副作用，或明确标注风险；绕过安全策略（如 `-ExecutionPolicy Bypass`）须写明适用范围并先征得用户同意。
- 从镜像/CDN 下载的内容必须校验哈希或签名，且绝不直接执行。
- 证据里不要出现个人信息。`redact.py` 能扫常见敏感串，但不能替代人工审核。
- agent 自写条目一律先经 `_inbox.md` 人工确认；构建器会拦截注入语句、换行伪造条目和 pipe-to-shell 模式。

发现安全问题请按 [SECURITY.md](SECURITY.md) 的方式报告，不要公开开 issue。

## License

MIT，见 [LICENSE](LICENSE)。
