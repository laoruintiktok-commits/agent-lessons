# 跨会话记忆 / 工具存放

## [memory/single-source] 跨会话记忆靠自动注入入口加固定正文
- tags: memory, persistence
- platform: any
- level: L0
- applies_to: 有用户级注入入口+工作区结构的 agent；其他 agent 用原生记忆
- wrong: 把长期规则或重要结论只写在会话工作区日志里，指望下个会话还能读到
- right: 用户级自动注入文件放指针，固定目录正文放完整内容
- evidence: 工作区按时间戳隔离，换目录后新会话读不到旧日志；只有用户级文件每会话自动注入
- source: 2026-12-04

## [memory/tool-location] 工具脚本放用户级固定目录
- tags: memory, tooling, paths
- platform: any
- level: L0
- applies_to: 工作区按时间戳隔离的 agent；固定目录 agent 可放项目内
- wrong: 把可复用脚本建在当前会话工作区
- right: 统一装到用户级固定目录，仓库里只留模板和配置
- evidence: 按时间戳隔离的工作区换目录后脚本全部丢失，用户明确纠正过
- source: 2026-12-04

## [memory/record-immediately] 踩坑立刻沉淀，只写已核实
- tags: memory, contribution
- platform: any
- level: L0
- wrong: 先记在脑子里，等有空再整理
- right: 当场按"错误做法 → 正确做法 → 证据 → 日期"追加，推测一律不写
- evidence: 有次报错现象当场没记，下个会话再补时已想不起具体命令和回显，只能留一句空泛结论
- source: 2026-12-04

## [memory/search-may-fail] 历史对话检索不可靠时别依赖
- tags: memory, tooling
- platform: any
- level: L2
- wrong: 把"搜历史会话"当默认找回手段
- right: 先查本地日志和用户级文件，检索作为补充
- evidence: 同一查询在历史对话检索里返回 0 条，而本地日志里能搜到对应记录，说明检索不可依赖
- source: 2026-12-04
