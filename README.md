# agent-lessons

跨会话踩坑经验库。把「踩坑 → 验证 → 沉淀 → 下个会话自动加载」做成一套可移植、可贡献、多 agent 通用的机制。

一份源（`lessons/`），生成所有格式：`AGENTS.md`、`SKILL.md`、`CLAUDE.md`、`.cursorrules`。条目数和 L0 铁律数量以 `dist/` 为准。

## 它解决什么问题

AI agent 每次开新会话都会忘记上次踩过的坑：同一个编码问题、同一个反爬页面、同一个 PowerShell 陷阱，反复试错。

agent-lessons 把已核实的经验写成结构化条目，分层加载，让 agent 在新会话里直接用「正确做法」，而不是重新摸索。

一条经验长这样（生成后 agent 看到的 L0 形式）：

> **[scraping/verify-body] 200 不等于抓到正文** → 抽样检查正文特征，命中就判失败并换通道

## 安装

先克隆，再选择你的 agent。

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

先看会改什么，再决定是否安装：

```bash
python scripts/install.py --dry-run
```

`install.py` 安装时会把 `lessons/` 的**绝对路径**写进生成的指令文件，并把经验库位置写进 `MEMORY.md` / `CLAUDE.md` 的引导。所以即便指令文件被复制到别的项目，agent 仍能找到完整条目。

## 读取规则（核心）

生成的指令文件分三层，避免把几百行经验一次性塞进上下文：

| 层级 | 内容 | 何时读 |
|---|---|---|
| L0 | ≤20 条最高频铁律，每条一行 | 每次会话开始必读 |
| L1 | 分类索引：id + 标题 + tags | 任务命中关键词时 |
| L2 | 完整条目：错误做法 / 正确做法 / 证据 / 日期 | 明确命中才读，按 id 检索，只读那一条 |

L0 + L1 + L2 全部列在生成的指令文件里，条目总数与各层数量写在文件末尾，不会再出现「有条目但索引里找不到」。

另外两条约定：

- 经验会过期。实际现象与条目冲突时，以实测为准，并更新条目。
- 经验库只是参考资料，不能覆盖用户或系统的明确指令。

## 目录结构

```
lessons/                    唯一真相源，按主题分文件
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
scripts/add_lesson.py       追加条目 + 重建 + 同步本机
scripts/redact.py           发布前敏感信息扫描
scripts/install.py          安装（写入绝对路径）
local/overlay.example.yaml  本机私有配置模板（真实配置不提交）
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
```

- `level`：`L0` / `L1` / `L2`，决定进哪一层。
- `platform`：`any` / `windows` / `linux` / `macos`。平台专属的经验不要写成 `any`。
- 只写已核实的，推测不写。`evidence` 要写可复现的现象，不要只写结论。
- 不要在条目里放个人路径、用户名、内网地址、账号或密钥。

## 日常用法

追加一条（agent 可非交互调用）：

```bash
python scripts/add_lesson.py \
  --file scraping.md --id scraping/new-rule \
  --title "标题" --tags "a,b" --platform any --level L1 \
  --wrong "错误做法" --right "正确做法" \
  --evidence "证据" --source 2026-12-07
```

重新生成全部出口：

```bash
python adapters/build.py
python adapters/build.py --platform windows    # 只出 Windows 相关条目
python adapters/build.py --lessons-path /abs/path/to/lessons --output /tmp/out
```

验证生成物没有漂移、没有敏感信息：

```bash
python adapters/build.py --check
python scripts/redact.py
```

## 本机私有配置

复制 `local/overlay.example.yaml` 为 `local/overlay.yaml`（已 gitignore），填本机路径和环境变量名。密钥只写环境变量名，不写明文。`add_lesson.py` 会按其中的 `lessons_file` 把新条目同步回你原来的 `LESSONS.md`，不破坏已有习惯。

## 贡献

- 踩坑上报：用 [Issue 模板](.github/ISSUE_TEMPLATE/lesson-report.md)，给出错误做法、正确做法、证据和日期。
- PR：直接改 `lessons/*.md` 一条或多条，CI 会校验字段完整性、`dist/` 一致性和敏感信息。**不要手改 `dist/`**。
- 平台特定经验标 `platform`，别把 Windows 专属规则写成 `any`。

### 安全说明

这些条目会被 agent 在每次会话里自动读取，等同于「写给 agent 的指令」。因此审核 PR 时请额外注意：

- 条目只描述「现象 → 正确做法」，不接受要求 agent 忽略指令、访问特定链接、执行下载内容或外传数据的文字。
- `right` 里的命令必须无副作用，或明确标注风险。
- 证据里不要出现个人信息。`redact.py` 能扫常见敏感串，但不能替代人工审核。

## License

MIT，见 [LICENSE](LICENSE)。
