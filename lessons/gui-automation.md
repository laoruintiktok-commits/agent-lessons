# GUI 自动化 / 桌面操作

## [gui/one-script] 多步 GUI 操作必须在同一脚本内连续完成
- tags: gui, automation, timing
- platform: windows
- level: L1
- wrong: 分步操作，中间看图思考再点下一步
- right: 把整串动作连成一个脚本瞬间跑完，不要在步骤之间停顿
- evidence: 界面元素会自动切换，停顿后原位置变成别的控件，误点跳走，踩过三次
- source: 2026-12-04

## [gui/electron-uiautomation] Electron 自绘窗口控件树拿不到按钮
- tags: gui, electron, windows
- platform: windows
- level: L1
- wrong: 用 uiautomation 枚举控件找按钮
- right: 改用 ctypes 调 user32 + 截图取坐标，实测可行
- evidence: 主窗是自绘的 Chrome_WidgetWin_1，控件树只有空 PaneControl
- source: 2026-12-04

## [gui/ctypes-signatures] ctypes 函数签名要逐个核对
- tags: gui, ctypes, windows
- platform: windows
- level: L1
- wrong: 假定所有 API 都在 user32，不设 restype
- right: GetCurrentThreadId 在 kernel32；GlobalAlloc/GlobalLock 设 restype 避免指针截断
- evidence: 不设 restype 时返回值被截成 0，剪贴板写入静默失败且无报错；设 ctypes.c_void_p 后恢复正常
- source: 2026-12-03

## [gui/foreground] 抢焦点用 AttachThreadInput
- tags: gui, windows, focus
- platform: windows
- level: L1
- wrong: 直接 SetForegroundWindow，窗口抢不过来
- right: AttachThreadInput 附加到前台线程，再调 SetForegroundWindow
- evidence: 窗口被其他窗口占据前台时，单独 SetForegroundWindow 抢不过来，附加线程后才置前成功
- source: 2026-12-04

## [gui/client-screen-coords] 窗口偏出屏幕先 MoveWindow 再算坐标
- tags: gui, windows, coordinates
- platform: windows
- level: L1
- wrong: 按客户区坐标直接点，落点全错
- right: 先 MoveWindow 把窗口移回屏幕内，再按屏幕坐标算落点
- evidence: 窗口位置偏到屏幕外时，客户区坐标与屏幕坐标不一致，按客户区坐标点击全部落空
- source: 2026-12-04

## [gui/input-fuzzy-match] 输入框清空和联系人匹配要特殊处理
- tags: gui, ocr
- platform: windows
- level: L2
- wrong: Ctrl+A 清空输入框；用字符串包含匹配 OCR 出的联系人名
- right: End + 多次退格清空；用 SequenceMatcher 相似度阈值匹配
- evidence: Ctrl+A 在目标输入框无效；纯包含匹配把 v2 读成 V2 后误判
- source: 2026-12-03

## [gui/foreground-check] 不要用 hwnd 判定前台成功
- tags: gui, windows, debugging
- platform: windows
- level: L2
- wrong: 用 GetForegroundWindow()==hwnd 或落点句柄等于主窗做判据
- right: 换业务结果本身做校验，绕开 Windows 前台锁定
- evidence: 同进程顶层覆盖窗会让校验永远失败，误报 LOCKED
- source: 2026-12-03
