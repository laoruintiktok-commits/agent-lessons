# 网页抓取

## [scraping/verify-body] 200 不等于抓到正文
- tags: scraping, verification, http
- platform: any
- level: L0
- wrong: 只看 HTTP 200 和字符数就判抓取成功
- right: 抽样检查正文特征（验证码、登录墙、空壳页标志），命中就判失败并换通道
- evidence: 知乎热榜返回 498 字符全是登录页；某导购站 2006 字符全是备案页脚
- source: 2026-11-30

## [scraping/real-href] 从列表页 DOM 提真实链接
- tags: scraping, links
- platform: any
- level: L0
- wrong: 凭标题和站点规则拼 URL
- right: 从列表页 DOM 的 a[href] 提取真实地址，再逐条跟进
- evidence: 按标题拼出 4 条详情页链接，4/4 返回 404；改从列表页 a[href] 提取后全部可达
- source: 2026-11-29

## [scraping/api-first] 反爬死磕网页时先找官方 API
- tags: scraping, api, fallback
- platform: any
- level: L0
- wrong: 在登录墙和验证码上一层层加大 headless 参数
- right: 改查官方公开 API 或开放数据接口，通常稳定且返回结构化文本；遵守目标站 robots 与服务条款，不绕过权限限制
- evidence: PubMed 网页静态/浏览器两条路都被挡，NCBI E-utilities 与 Europe PMC 直连可用
- source: 2026-12-04

## [scraping/search-fallback] 中文机构类查询不要用搜索引擎
- tags: scraping, search, chinese
- platform: any
- level: L1
- wrong: 用 Bing 中文查询找医院、机构、排名，即使加 setlang 和 site: 限定
- right: 直接抓目标站原页；找不到入口就抓首页 DOM 提真实 href
- evidence: 中文查询被拆成"城市词/国名词"泛化结果，医学与机构类查询两次踩到
- source: 2026-12-04

## [scraping/body-attribute] 抓取库的正文属性要查文档
- tags: scraping, api
- platform: any
- level: L1
- wrong: 用根节点 .text 判断有没有内容
- right: 查库的正文属性（如 .body / .html_content / get_all_text），.text 常为空
- evidence: scrapling 的 Response.text 只是根节点文本，实测为空
- source: 2026-11-29

## [scraping/browser-mode] JS 渲染页用浏览器模式并装对内核
- tags: scraping, javascript, headless
- platform: any
- level: L1
- wrong: 静态 HTTP 抓 SPA 页面，只拿到空壳
- right: 用浏览器模式渲染；若底层是 patchright，必须装它自带的 chromium，不要装 playwright 的版本
- evidence: 静态 Fetcher 对若干站点报 curl 35 连接重置，浏览器模式正常
- source: 2026-11-29

## [scraping/select-hidden-option] 隐藏 option 用 select_option 而非 click
- tags: scraping, javascript, forms
- platform: any
- level: L1
- wrong: 用文本定位器点隐藏的 <option>，等待超时
- right: 用 select_option(value=...) 精确选择，再等渲染完成
- evidence: 文本命中的是隐藏 option，locator.click() 报 element is not visible
- source: 2026-12-04

## [scraping/user-agent] 401/403 先换 UA 再怀疑别的
- tags: scraping, http, headers
- platform: any
- level: L1
- wrong: urllib 默认 UA 被挡后直接判定接口不可用
- right: 补 Chrome UA + Accept + Accept-Language，观察状态码变化定位是不是 UA 问题
- evidence: 默认 UA 被 Cloudflare 挡成 403 code 1010，加头后变标准 401，证明链路对了
- source: 2026-12-04

## [scraping/official-data-over-marketing] 机构数据优先用论文和公开数据
- tags: scraping, data-quality
- platform: any
- level: L1
- wrong: 从机构官网宣传页抓运营数据当结论
- right: 优先查该机构自己发表的队列研究或公开统计，数据更可核对
- evidence: 多家医院官网 DNS 失败或只返回 4KB 壳页，科室级数据无法获取
- source: 2026-12-04

## [scraping/cross-check-prices] 比价站单价要交叉取区间
- tags: scraping, data-quality, price
- platform: any
- level: L1
- wrong: 拿单个商品页的券后价当结论
- right: 抓 5 至 6 个型号交叉比对，注意同规格不同页面的"最低券后价"可能不一致
- evidence: 同规格两页同时更新却显示两个不同最低价，差 480 元
- source: 2026-12-06

## [scraping/login-wall] 登录墙后抓不到就换可达正文页
- tags: scraping, fallback
- platform: any
- level: L2
- wrong: 在登录墙后反复调 headless 参数试图绕过
- right: 换第三方正文页或缓存页，认清"页面能打开"与"数据能拿到"是两件事；遵守目标站 robots 与服务条款，不规避登录墙
- evidence: 某短视频搜索页浏览器能打开，但结果在登录墙后，内嵌数据只有站点配置
- source: 2026-11-30
