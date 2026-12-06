# Shell / Windows 脚本

## [shell/exit-code] 失败必须 exit 1
- tags: shell, error-handling
- platform: any
- level: L0
- wrong: 脚本无论成败都返回 0
- right: 错误分支显式 exit 1，解析 NDJSON 时单独收集 error 类型
- evidence: 旧脚本恒返回 0，失败看起来像成功
- source: 2026-12-04

## [shell/case-insensitive-var] PowerShell 变量名不区分大小写
- tags: powershell, windows, pitfalls
- platform: windows
- level: L1
- wrong: param($InputFile) 与局部 $inputFile 同时存在，默认值覆盖传入参数
- right: 参数名和局部变量名用不同单词，如 $InputFile / $inputPath
- evidence: -Patch 静默失效，排查很久才发现是同名变量
- source: 2026-12-04

## [shell/dryrun] 留 DryRun 自检入口
- tags: shell, debugging
- platform: any
- level: L0
- wrong: 参数链出问题时只能靠真实执行结果反推
- right: 加一个只打印解析后 argv 的 DryRun 开关，改参数后先零成本自检
- evidence: 参数顺序和静默覆盖类 bug 靠看输出才能发现
- source: 2026-12-04

## [shell/psscriptroot] PSScriptRoot 在 param 默认值里为空
- tags: powershell, windows, pitfalls
- platform: windows
- level: L1
- wrong: 在 param 默认值里用 $PSScriptRoot 拼路径
- right: 在脚本体内先解析 $PSScriptRoot 再赋值
- evidence: PS 5.1 实测 param 求值时该变量尚未初始化，静默 fallback 到 cwd
- source: 2026-12-04

## [shell/execution-policy] 执行策略禁止 ps1 时用 bat 包装
- tags: powershell, windows
- platform: windows
- level: L1
- wrong: 直接 & script.ps1，报 UnauthorizedAccess
- right: 建一个 bat 包装 powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0xxx.ps1" %*
- evidence: 本机策略下 .ps1 被拦，bat 包装后从任何 shell 都能调
- source: 2026-12-04
