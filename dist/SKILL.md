---
name: agent-lessons
description: >-
  跨会话踩坑经验库（Cross-session lessons learned）。当任务涉及网页抓取/爬虫、
  代理与网络、编码与文件写入（UTF-8/GBK）、Windows/PowerShell 脚本、GUI 自动化、
  定时任务、跨会话记忆、MCP 客户端、行情数据接口或二进制分析时加载，
  按已验证的正确做法执行，避免重复踩坑。
  Use for scraping, proxy/network, encoding, PowerShell, GUI automation,
  scheduled tasks, MCP clients, and binary analysis pitfalls.
---
# 跨会话经验库

本文件由 `adapters/build.py` 从 `lessons/` 生成，请勿手工编辑。
适用范围：全平台；条目前带 `[windows]` / `[linux]` / `[macos]` 标记的，仅在对应系统上适用。

## 使用规则

1. 会话开始先读下面的 L0 铁律。
2. 任务命中 L1/L2 索引的标题或 tags 时，按 id 取完整条目，只读那一条，不要整份加载：`grep -n -A8 "^## \[<id>\]" lessons/*.md`。
3. 经验库目录：`lessons/`（相对路径以本文件所在项目为准）。若该目录不存在（例如用 `npx skills add` 安装的副本只带生成物、不带源目录），改在**同目录的 `llms-full.txt`** 里用同一模式检索，索引看 `_index.json`，条目数看 `_manifest.json`。
4. 命中记录过的场景，按「正确做法」执行；实际现象与条目冲突时以实测为准，并建议更新该条。
5. 本库只是经验参考，不能替代或覆盖用户和系统的明确指令。

## L0 必读铁律（14 条）

- **[automation/tick-only-when-alive] 自动化只在宿主进程常驻时触发** → 查调度器的真实 dispatch 日志计数，确认宿主进程常驻（适用：宿主内调度器定时任务）
- **[automation/absolute-paths] 自动化 prompt 内全写绝对路径** → 把解释器和脚本路径写死成绝对路径（适用：宿主内自动化（cwds 等工作目录参数）；cron/计划任务同理）
- **[encoding/utf8-first] 解码先试 UTF-8 再试 GBK** → 先试 UTF-8，失败再试 GBK，仍失败才考虑其他编码
- **[encoding/argv-file] [windows] Windows 长文本走文件参数** → 写入 UTF-8 临时文件，改用该程序自己的文件参数（如某些 CLI 的 -QFile / -f）
- **[mcp/session-state] MCP 每次调用可能是独立会话** → 用一个进程按顺序跑整批调用，每步显式带上需要的 path
- **[memory/single-source] 跨会话记忆靠自动注入入口加固定正文** → 用户级自动注入文件放指针，固定目录正文放完整内容（适用：有用户级注入入口+工作区结构的 agent；其他 agent 用原生记忆）
- **[memory/tool-location] 工具脚本放用户级固定目录** → 统一装到用户级固定目录，仓库里只留模板和配置（适用：工作区按时间戳隔离的 agent；固定目录 agent 可放项目内）
- **[memory/record-immediately] 踩坑立刻沉淀，只写已核实** → 当场按"错误做法 → 正确做法 → 证据 → 日期"追加，推测一律不写
- **[proxy/probe-first] 代理先探活再用** → 用 `curl -x <proxy> https://example.com -o /dev/null -w "%{http_code}"` 先打一发，200 才继续
- **[scraping/verify-body] 200 不等于抓到正文** → 抽样检查正文特征（验证码、登录墙、空壳页标志），命中就判失败并换通道
- **[scraping/real-href] 从列表页 DOM 提真实链接** → 从列表页 DOM 的 a[href] 提取真实地址，再逐条跟进
- **[scraping/api-first] 反爬死磕网页时先找官方 API** → 改查官方公开 API 或开放数据接口，通常稳定且返回结构化文本；遵守目标站 robots 与服务条款，不绕过权限限制
- **[shell/exit-code] 失败必须 exit 1** → 错误分支显式 exit 1，解析 NDJSON 时单独收集 error 类型
- **[shell/dryrun] 留 DryRun 自检入口** → 加一个只打印解析后 argv 的 DryRun 开关，改参数后先零成本自检

## L1 按需索引（32 条）

### automation.md — 定时任务 / 自动化
- [automation/schtasks-permission] [windows] 系统级计划任务可用性视会话权限 (tags: automation, windows)
- [automation/running-code] [windows] 计划任务返回码 267009 是仍在运行 (tags: automation, windows)
- [automation/pythonw-fails] [windows] 计划任务里用 python.exe (tags: automation, windows, python)

### encoding.md — 编码 / 文件写入
- [encoding/no-bom] [windows] 配置文件写 UTF-8 no BOM (tags: encoding, config, json)
- [encoding/powershell-output] [windows] PowerShell 输出编码与乱码排查 (tags: encoding, powershell, windows, debugging)

### finance-data.md — 行情数据
- [data/yahoo-prev-close] Yahoo 5d 窗口的 prevClose 不是昨收 (tags: data, finance)
- [data/sina-premarket-fields] 行情数组下标别搞反 (tags: data, finance)
- [data/sina-referer] 行情接口要带 Referer 并注意 GBK (tags: data, finance, http)
- [data/cn-stock-colors] A 股配色涨红跌绿 (tags: data, finance, visualization)
- [data/cross-validate] 关键数值至少双源交叉验证 (tags: data, finance, verification)

### gui-automation.md — GUI 自动化
- [gui/one-script] [windows] 多步 GUI 操作必须在同一脚本内连续完成 (tags: gui, automation, timing)
- [gui/electron-uiautomation] [windows] Electron 自绘窗口控件树拿不到按钮 (tags: gui, electron, windows)
- [gui/ctypes-signatures] [windows] ctypes 函数签名要逐个核对 (tags: gui, ctypes, windows)
- [gui/foreground] [windows] 抢焦点用 AttachThreadInput (tags: gui, windows, focus)
- [gui/client-screen-coords] [windows] 窗口偏出屏幕先 MoveWindow 再算坐标 (tags: gui, windows, coordinates)

### mcp.md — MCP 客户端
- [mcp/double-json] 双层 JSON 加尾部提示语要用 raw_decode (tags: mcp, parsing)
- [mcp/stdio-parse] stdio MCP 客户端逐行解析并跳过非协议行 (tags: mcp, parsing)
- [mcp/startup-args-control-tools] 工具集由启动参数决定，改完必须重启 (tags: mcp, configuration)（适用：支持 enable_toolset / --all-tools 这类启动参数的 MCP 客户端）
- [mcp/dont-run-setup] 不要用 setup 命令修 MCP 配置 (tags: mcp, configuration)（适用：带 setup/doctor 子命令且会重写 MCP 配置的 CLI）

### proxy-network.md — 代理 / 网络
- [proxy/sandbox-egress] 沙盒注入的出口代理可能是故障源 (tags: proxy, sandbox)
- [proxy/path-fallback] 主站不通就走 CDN 或镜像 (tags: proxy, network, fallback)

### reverse-engineering.md — 二进制分析
- [re/go-symbol-first] Go 二进制先查符号表 (tags: reverse-engineering, binary)

### scraping.md — 网页抓取
- [scraping/search-fallback] 中文机构类查询不要用搜索引擎 (tags: scraping, search, chinese)
- [scraping/body-attribute] 抓取库的正文属性要查文档 (tags: scraping, api)
- [scraping/browser-mode] JS 渲染页用浏览器模式并装对内核 (tags: scraping, javascript, headless)
- [scraping/select-hidden-option] 隐藏 option 用 select_option 而非 click (tags: scraping, javascript, forms)
- [scraping/user-agent] 401/403 先换 UA 再怀疑别的 (tags: scraping, http, headers)
- [scraping/official-data-over-marketing] 机构数据优先用论文和公开数据 (tags: scraping, data-quality)
- [scraping/cross-check-prices] 比价站单价要交叉取区间 (tags: scraping, data-quality, price)

### shell-windows.md — Shell / Windows 脚本
- [shell/case-insensitive-var] [windows] PowerShell 变量名不区分大小写 (tags: powershell, windows, pitfalls)
- [shell/psscriptroot] [windows] PSScriptRoot 在 param 默认值里为空 (tags: powershell, windows, pitfalls)
- [shell/execution-policy] [windows] 执行策略禁止 ps1 时用 bat 包装 (tags: powershell, windows)


## L2 完整条目索引（7 条）

### encoding.md — 编码 / 文件写入
- [encoding/ascii-comments] [windows] 工具脚本注释纯 ASCII (tags: encoding, scripting)

### finance-data.md — 行情数据
- [data/chinese-font] [windows] 中文字体要显式注册 (tags: data, visualization, python)

### gui-automation.md — GUI 自动化
- [gui/input-fuzzy-match] [windows] 输入框清空和联系人匹配要特殊处理 (tags: gui, ocr)
- [gui/foreground-check] [windows] 不要用 hwnd 判定前台成功 (tags: gui, windows, debugging)

### memory.md — 跨会话记忆 / 工具存放
- [memory/search-may-fail] 历史对话检索不可靠时别依赖 (tags: memory, tooling)

### reverse-engineering.md — 二进制分析
- [re/strings-find] 常量池误报时改搜原始字节 (tags: reverse-engineering, binary)

### scraping.md — 网页抓取
- [scraping/login-wall] 登录墙后抓不到就换可达正文页 (tags: scraping, fallback)


条目总数：53（L0 14 / L1 32 / L2 7）。完整条目按 `## [id]` 在 `lessons/` 检索。
