# 行情数据

## [data/yahoo-prev-close] Yahoo 5d 窗口的 prevClose 不是昨收
- tags: data, finance
- platform: any
- level: L1
- wrong: 把 chartPreviousClose 当昨日收盘算涨跌
- right: 用 regularMarketChangePercent 反推 prev = price / (1 + pct/100)
- evidence: range=5d 时该字段是窗口起点之前的收盘
- source: 2026-11-30

## [data/sina-premarket-fields] 行情数组下标别搞反
- tags: data, finance
- platform: any
- level: L1
- wrong: 把盘前涨跌幅和盘前涨跌额的下标弄混
- right: 新浪美股数组 [22] 是盘前涨跌幅(%)、[23] 是盘前涨跌额，按字段定义取值
- evidence: 实抓返回里 [22] 是百分比、[23] 是金额，两者对调会造出数量级错误的假行情
- source: 2026-11-30

## [data/sina-referer] 行情接口要带 Referer 并注意 GBK
- tags: data, finance, http
- platform: any
- level: L1
- wrong: 无头请求实时行情接口，403 后放弃
- right: 加 Referer 指向站点主域，按 GBK 解码返回内容
- evidence: 同一接口不带 Referer 返回 403，补上主域 Referer 后 200；返回体是 GBK，按 UTF-8 解会全是乱码
- source: 2026-11-30

## [data/cn-stock-colors] A 股配色涨红跌绿
- tags: data, finance, visualization
- platform: any
- level: L1
- wrong: 套用欧美市场的涨绿跌红
- right: 涨用红色 #d32f2f，跌用绿色 #2e7d32
- evidence: 同一组涨跌数据按欧美配色渲染的 A 股图被中国用户读反方向，国内行情客户端均为涨红跌绿
- source: 2026-11-30

## [data/cross-validate] 关键数值至少双源交叉验证
- tags: data, finance, verification
- platform: any
- level: L1
- wrong: 单源数据直接当结论
- right: 新浪与东财两个独立来源的同一指标比对一致后才采信
- evidence: 同一批指标在新浪和东财各取一次，四次比对 4/4 一致，才排除单源口径错误
- source: 2026-11-30

## [data/chinese-font] 中文字体要显式注册
- tags: data, visualization, python
- platform: windows
- level: L2
- wrong: 直接画图，负号变方块、中文缺字
- right: 注册系统中文字体文件并设置 sans-serif，同时关闭 unicode_minus
- evidence: matplotlib 默认字体渲染中文全是方块、负号也变方块，注册中文字体并关 unicode_minus 后才正常
- source: 2026-11-30
