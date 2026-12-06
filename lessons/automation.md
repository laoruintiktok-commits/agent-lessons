# 定时任务 / 自动化

## [automation/tick-only-when-alive] 自动化只在宿主进程常驻时触发
- tags: automation, scheduling
- platform: any
- level: L0
- applies_to: 宿主内调度器定时任务
- wrong: 设完自动化就认为会准时跑
- right: 查调度器的真实 dispatch 日志计数，确认宿主进程常驻
- evidence: 应用没常驻时 dispatch=0，持续运行完全落空
- source: 2026-11-29

## [automation/absolute-paths] 自动化 prompt 内全写绝对路径
- tags: automation, paths
- platform: any
- level: L0
- applies_to: 宿主内自动化（cwds 等工作目录参数）；cron/计划任务同理
- wrong: 依赖宿主的工作目录参数（如 cwds）或相对路径定位脚本和解释器
- right: 把解释器和脚本路径写死成绝对路径
- evidence: 宿主把工作目录参数改写成空目录占位符，相对路径全部失效
- source: 2026-11-29

## [automation/schtasks-permission] 系统级计划任务可用性视会话权限
- tags: automation, windows
- platform: windows
- level: L1
- wrong: 预设 schtasks.exe 一定可用或一定不可用
- right: 按当前会话实测；可用时确认它由 python.exe 而非 pythonw.exe 启动
- evidence: 部分会话把 schtasks.exe 列入黑名单，另一会话成功用它做常驻
- source: 2026-11-30

## [automation/running-code] 计划任务返回码 267009 是仍在运行
- tags: automation, windows
- platform: windows
- level: L1
- wrong: 把 0x41301 当失败
- right: 识别为任务正常常驻状态
- evidence: 267009 = 0x41301 = 任务仍在运行
- source: 2026-12-04

## [automation/pythonw-fails] 计划任务里用 python.exe
- tags: automation, windows, python
- platform: windows
- level: L1
- wrong: 用 pythonw.exe 或 VBS 启动器起进程
- right: 直接用 python.exe 全路径
- evidence: pythonw 在计划任务下返回码 1，VBS/bat start 都起不来
- source: 2026-12-04
