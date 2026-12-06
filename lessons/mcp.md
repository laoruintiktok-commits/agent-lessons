# MCP 客户端

## [mcp/session-state] MCP 每次调用可能是独立会话
- tags: mcp, state
- platform: any
- level: L0
- wrong: 假定前一次 open 的 target 在后一次调用里还开着
- right: 用一个进程按顺序跑整批调用，每步显式带上需要的 path
- evidence: 后续工具报 No target is open
- source: 2026-12-07

## [mcp/double-json] 双层 JSON 加尾部提示语要用 raw_decode
- tags: mcp, parsing
- platform: any
- level: L1
- wrong: 直接 json.loads(tool_result.content[0].text)
- right: 用 JSONDecoder().raw_decode(s.strip()) 取首个对象，再递归解各层
- evidence: text 是 JSON 字符串，其 result 字段又是 JSON 字符串，末尾还追加提示语
- source: 2026-12-07

## [mcp/stdio-parse] stdio MCP 客户端逐行解析并跳过非协议行
- tags: mcp, parsing
- platform: any
- level: L1
- wrong: 每一行都当 JSON-RPC 消息解析，遇到 CLI 日志就崩
- right: 逐行读 stdout，先 json.loads 成功再判断，失败行直接跳过
- evidence: CLI 会往 stdout 打非协议内容
- source: 2026-12-04

## [mcp/startup-args-control-tools] 工具集由启动参数决定，改完必须重启
- tags: mcp, configuration
- platform: any
- level: L1
- applies_to: 支持 enable_toolset / --all-tools 这类启动参数的 MCP 客户端
- wrong: 运行时调 enable_toolset 解锁工具，或改完配置就在当前会话调用新工具
- right: 改 MCP 配置的启动参数，再重启宿主应用或新开会话，工具列表在会话启动时确定
- evidence: enable_toolset 返回 enabled、mcp.json 改完，当前会话 tools/list 都不刷新，重启后才出现新工具
- source: 2026-12-04

## [mcp/dont-run-setup] 不要用 setup 命令修 MCP 配置
- tags: mcp, configuration
- platform: any
- level: L1
- applies_to: 带 setup/doctor 子命令且会重写 MCP 配置的 CLI
- wrong: doctor 建议跑 setup 就跑，把手工加的参数冲掉
- right: 手工编辑配置文件加参数，重启生效
- evidence: 某 CLI 的 setup 覆写 args 去掉 --all-tools，与 doctor 形成死循环
- source: 2026-12-04

