# 代理 / 网络

## [proxy/probe-first] 代理先探活再用
- tags: proxy, network, verification
- platform: any
- level: L0
- wrong: 直接信任注入的 HTTP_PROXY/HTTPS_PROXY 环境变量，失败后怀疑凭据
- right: 用 `curl -x <proxy> https://example.com -o /dev/null -w "%{http_code}"` 先打一发，200 才继续
- evidence: 环境变量里的代理返回 000，实际可用的是另一个本地端口；死代理报错被误读成凭据问题
- source: 2026-11-30

## [proxy/sandbox-egress] 沙盒注入的出口代理可能是故障源
- tags: proxy, sandbox
- platform: any
- level: L1
- wrong: 抓取失败就归因于用户网络或目标站
- right: 先查沙盒是否注入了固定出口代理，用直连和代理各测一次对比
- evidence: 沙盒注入的代理对 GitHub 返回 502，直连换路径后正常
- source: 2026-11-30

## [proxy/path-fallback] 主站不通就走 CDN 或镜像
- tags: proxy, network, fallback
- platform: any
- level: L1
- wrong: github.com / api.github.com 被重置后放弃下载；或下载后直接执行
- right: 改走对象存储 CDN、公共镜像或云厂商软件源；下载后校验哈希或签名，绝不直接执行下载内容
- evidence: github.com 直连被重置，其 CDN 域名与公共镜像可达；镜像内容可能过期或被篡改，必须校验后才能用
- source: 2026-11-29
