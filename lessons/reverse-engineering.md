# 二进制分析

## [re/go-symbol-first] Go 二进制先查符号表
- tags: reverse-engineering, binary
- platform: any
- level: L1
- wrong: 直接反汇编猜函数边界
- right: 先用 Go 符号相关工具读 pclntab，stripped 二进制通常仍保留函数名和包路径
- evidence: 一次拿到主模块、Go 版本、构建设置、依赖版本和函数入口
- source: 2026-12-07

## [re/strings-find] 常量池误报时改搜原始字节
- tags: reverse-engineering, binary
- platform: any
- level: L2
- wrong: 字符串落在合并常量池时，把列出的所有引用都当真实引用
- right: 直接在文件字节里搜目标串并读周边上下文
- evidence: 某工具把全程序函数都列为 references
- source: 2026-12-07
