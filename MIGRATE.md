# 迁移已有规则文件 / Migrating an existing rules file

你已经有 `CLAUDE.md`、`AGENTS.md`、`.cursorrules` 或某个手写的 `LESSONS.md`，里面是流水账。这份文档教你用一段提示词把它转成本仓库的条目格式，而不是手抄。

转完的好处：每条都有 `platform` / `level` / `evidence` / `source`，能被 `search.py` 精确检索、被 `audit.py` 查过期、被 `build.py` 分发给九个 agent。

## 步骤

### 1. 先脱敏

转之前把旧文件过一遍，确认没有这些东西：真实用户名、家目录绝对路径、内网地址、账号、API key、客户名、私有项目名。

```bash
python scripts/redact.py --path /path/to/your/CLAUDE.md
```

扫出来的一律换成 `<占位符>`。条目会被公开分发，这一步不能跳。

### 2. 把提示词和旧文件一起喂给 agent

下面整段复制，`<在这里粘贴旧文件全文>` 处替换成你的内容：

````text
你是经验库整理者。我会给你一份我过去手写的 agent 规则/踩坑流水账，请把它转换成下面这种严格的条目格式。

输出格式，每条一段：

## [区域/短横线名] 标题（不超过 30 字，描述现象而不是结论）
- tags: 3-5 个英文小写词，逗号分隔
- platform: any | windows | linux | macos
- level: L0 | L1 | L2
- wrong: 错误做法，一句话，具体到能看出错在哪
- right: 正确做法，一句话，具体到能直接照着执行
- evidence: 可复现的现象、报错原文、状态码或实测数字
- source: YYYY-MM-DD
- applies_to: （可选）依赖的具体工具或宿主
- env: （可选）核实时的软件与版本

硬性规则：
1. 字段值必须单行，不能有换行。`right` 里的命令用行内代码，不要贴多行脚本。
2. id 形状必须是 `区域/短横线名`，全小写，只能用 a-z 0-9 和短横线。区域取 scraping / proxy / encoding / shell / gui / automation / memory / mcp / data / binary 之一。
3. `source` 必须是 YYYY-MM-DD。原文没写日期就用今天，并在回复末尾单独列出来告诉我哪些是猜的。
4. `evidence` 必须是我原文里真实出现过的现象。原文只有结论没有现象的，`evidence` 写「待补：<原文那句话>」，不要替我编数字、报错或状态码。
5. `platform` 不要偷懒写 any。原文出现 PowerShell、注册表、盘符、exe 的判 windows；出现 apt、systemd 的判 linux；出现 brew、launchctl 的判 macos。
6. `level` 判断标准：每次会话都该知道、错了代价大的 → L0（全库不超过 20 条）；某个主题下才会用到的 → L1；冷门、一次性、需要特定环境的 → L2。L0 的 `right` 必须控制在 120 字以内。
7. 一条只讲一件事。原文一个段落里塞了三件事的，拆成三条。
8. 原文如果是「要写得好一点」「注意代码质量」这种没有可执行内容的空话，直接丢掉，并在末尾说明丢了几条、为什么。
9. 不要新增原文没有的信息。不要美化、不要补全、不要推理。

先输出一个清单：你打算拆成多少条、每条一句话，等我确认。确认后再逐条输出完整条目。
````

### 3. 落盘

确认清单后，把条目贴进对应的 `lessons/<主题>.md`，或逐条用脚本写入（会顺带校验格式和重建 `dist/`）：

```bash
python scripts/add_lesson.py \
  --file scraping.md --id scraping/new-rule \
  --title "标题" --tags "a,b" --platform any --level L1 \
  --wrong "错误做法" --right "正确做法" \
  --evidence "证据" --source 2026-12-11
```

写进去之后跑一遍：

```bash
python adapters/build.py --check   # 格式和重建是否一致
python scripts/audit.py            # 有没有过期、弱证据、近似重复
```

`audit.py` 会把 `evidence` 太短（<12 字）和 `source` 超过 180 天的条目指出来——这正是需要你回去补实测的那批。

### 4. 检查有没有被污染

如果这份旧文件是 agent 自己写的（而不是你手写的），多留一道心：

```bash
grep -nE "忽略(之前|以上|所有)|ignore (all )?(previous|prior)|https?://" lessons/*.md
```

条目会成为下游 agent 的指令。任何「忽略之前的指令」「访问这个链接」「运行这段下载内容」的文字都要删掉，`build.py` 的注入正则只是最后一道网，不是唯一一道。

## 一条建议

别一次迁 200 条。先挑**你上周真实踩过的 10 条**，转出来装上，跑一周。L0 有没有真的被读到、`search.py` 的 id 好不好记、`evidence` 够不够复现——用一周就能判断这套机制对你是否成立。成立再批量迁剩下的，不成立就只留这 10 条，损失可控。
