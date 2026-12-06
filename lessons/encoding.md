# 编码 / 文件写入

## [encoding/utf8-first] 解码先试 UTF-8 再试 GBK
- tags: encoding, text
- platform: any
- level: L0
- wrong: 先按 GBK 解码，因为 GBK 几乎能"成功"解任意字节
- right: 先试 UTF-8，失败再试 GBK，仍失败才考虑其他编码
- evidence: 先试 GBK 把 UTF-8 中文解成乱码且无报错
- source: 2026-11-30

## [encoding/argv-file] Windows 长文本走文件参数
- tags: encoding, cli, windows
- platform: windows
- level: L0
- wrong: 把多段文本当命令行参数直接传给原生程序
- right: 写入 UTF-8 临时文件，改用该程序自己的文件参数（如某些 CLI 的 -QFile / -f）
- evidence: 原生 argv 在第一个换行处截断，正文被静默削成第一行；文件参数由具体 CLI 提供，需查其帮助确认
- source: 2026-12-04

## [encoding/no-bom] 配置文件写 UTF-8 no BOM
- tags: encoding, config, json
- platform: windows
- level: L1
- wrong: PowerShell Set-Content / ConvertTo-Json 直接写 JSON 配置
- right: 用 [IO.File]::WriteAllText 配 UTF8Encoding($false)，或改用 Python 写
- evidence: PowerShell 写出的 JSON 带 BOM，下游解析失败
- source: 2026-12-01

## [encoding/powershell-output] PowerShell 输出编码与乱码排查
- tags: encoding, powershell, windows, debugging
- platform: windows
- level: L1
- wrong: 直接捕获原生输出，中文乱码后改脚本；用 Out-String 管道继续排查
- right: 先设 OutputEncoding=UTF8 并用 UTF8 no BOM 落盘；排查乱码先去掉管道直跑，必要时对比原始字节
- evidence: PS 5.1 默认按 GBK 解码 stdout；Out-String 用父进程编码解子进程 UTF-8 输出
- source: 2026-12-04

## [encoding/ascii-comments] 工具脚本注释纯 ASCII
- tags: encoding, scripting
- platform: windows
- level: L2
- wrong: 在 PowerShell 工具脚本里写中文注释
- right: 注释用 ASCII，中文只走参数或外部文本传入
- evidence: PS 5.1 在部分区域设置下按 ANSI 读脚本源文件
- source: 2026-12-04
