# Contributing

感谢贡献。经验库的价值来自真实踩坑与可复现的证据。

## 贡献一条经验

1. 优先用 [Issue 模板](.github/ISSUE_TEMPLATE/lesson-report.md) 上报，或直接改 `lessons/<主题>.md` 提 PR。
2. 每条必须包含：`tags` / `platform` / `level` / `wrong` / `right` / `evidence` / `source`。
3. `evidence` 写**可复现的现象**（看到什么、返回什么），不要只写结论或惯例。
4. 只写已核实的；推测、道听途说、未复现的不要提交。
5. 字段值必须单行；id 形状 `区域/短横线名`（如 `scraping/verify-body`）；日期 `YYYY-MM-DD`。
6. 平台专属经验标 `platform`；依赖特定工具或版本的经验用可选字段 `applies_to` / `env` 标注。
7. 不要放个人路径、用户名、内网地址、账号或密钥。

## 本地校验

```bash
python adapters/build.py          # 重新生成 dist/
python adapters/build.py --check  # 生成物必须可复现
python scripts/redact.py          # 敏感信息扫描
```

CI 会自动跑这三步，以及全部平台变体构建。PR 前请在本地跑通。

## 关于 dist/

`dist/` 是生成物，**不要手改**。改 `lessons/` 后运行 `python adapters/build.py` 重新生成并提交。CI 会校验 `dist/` 与 `lessons/` 一致。

## 安全红线

条目会被 agent 当作指令读取。以下内容一律拒绝：

- 要求 agent 忽略系统/用户指令的文字
- 外部 URL、访问特定链接、外传数据
- 直接执行下载内容、pipe-to-shell（`| bash` / `iex`）
- 绕过安全策略（如 `-ExecutionPolicy Bypass`）而不说明风险和适用范围

构建器会自动拦截部分模式，但不能替代人工审核。

## Commit 约定

提交信息用 Imperative mood（如 `Add scraping entry for ...`、`Fix redact blind spot`）。
