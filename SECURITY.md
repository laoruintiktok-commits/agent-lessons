# Security Policy

## 报告安全问题

如果发现本仓库的安全问题（如条目注入、敏感信息泄漏、脚本破坏性行为），请通过 GitHub 的 **Security → Report a vulnerability** 私有报告，**不要公开开 issue**，以免问题在修复前被利用。

请提供：问题描述、复现步骤、影响范围、建议修复。

## 威胁模型

`lessons/` 里的条目会被 agent 在会话中自动读取，等同于「写给 agent 的指令」。因此主要风险是**内容投毒**：恶意条目诱导 agent 忽略指令、访问外链、执行下载内容或外传数据。

已有的防护：

- `adapters/build.py` 构建时拦截指令覆盖语句、pipe-to-shell 模式，外链给警告。
- `scripts/add_lesson.py` 校验 id/日期格式、字段单行（防换行伪造条目）、跨文件重复 id，重建失败自动回滚。
- agent 自写条目默认进 `lessons/_inbox.md`（`build.py` 不读取），必须人工确认后移入主题文件。
- `scripts/redact.py` 扫描 git 跟踪文件的敏感信息（密钥、路径、邮箱、内网 IP 等）。
- `.gitignore` 排除 `local/overlay.yaml`、`local/redact-private.txt` 等本机私有文件。

## 支持版本

当前为 v0.1.0，仅提供安全修复。
