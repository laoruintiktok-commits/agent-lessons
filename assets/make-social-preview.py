#!/usr/bin/env python3
"""Render assets/social-preview.png (1280x640) for the GitHub social preview slot.

GitHub does not expose the social preview image through its API, so this file is
generated locally and uploaded once via Settings -> Social preview.

    python assets/make-social-preview.py
"""
from __future__ import annotations

import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H = 1280, 640
BG = (11, 15, 20)
PANEL = (16, 22, 30)
BORDER = (32, 41, 54)
FG = (230, 237, 243)
MUTED = (139, 152, 168)
GREEN = (74, 222, 128)
BLUE = (88, 166, 255)
YELLOW = (240, 198, 116)

OUT = Path(__file__).resolve().parent / "social-preview.png"


def _candidates() -> tuple[list[str], list[str]]:
    """Font locations by platform, derived from the environment (no hard-coded drive paths)."""
    cjk: list[str] = []
    mono: list[str] = []
    win = os.environ.get("WINDIR")
    if win:
        cjk += [os.path.join(win, "Fonts", name) for name in ("msyh.ttc", "msyhbd.ttc", "simhei.ttf")]
        mono += [os.path.join(win, "Fonts", name) for name in ("consola.ttf", "consolab.ttf")]
    cjk += ["/System/Library/Fonts/PingFang.ttc", "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc"]
    mono += ["/System/Library/Fonts/Menlo.ttc", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"]
    return cjk, mono


FONTS, MONO = _candidates()


def font(size: int, bold: bool = False, mono: bool = False):
    for path in (MONO if mono else FONTS):
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size, index=1 if bold and path.endswith(".ttc") else 0)
            except OSError:
                continue
    return ImageFont.load_default()


def main() -> None:
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    # subtle grid backdrop
    for x in range(0, W, 40):
        d.line([(x, 0), (x, H)], fill=(19, 26, 34))
    for y in range(0, H, 40):
        d.line([(0, y), (W, y)], fill=(19, 26, 34))

    # left column: title block
    d.rectangle([56, 92, 64, 404], fill=GREEN)
    d.text((88, 84), "agent-lessons", font=font(58, bold=True), fill=FG)
    d.text((90, 160), "跨会话踩坑经验库", font=font(30), fill=GREEN)
    d.text((90, 202), "Cross-session lessons for coding agents", font=font(22), fill=MUTED)

    bullets = [
        ("一份源", "lessons/*.md，唯一真相源"),
        ("四份产物", "AGENTS / CLAUDE / SKILL / cursorrules"),
        ("三层加载", "L0 必读 → L1 索引 → L2 按需"),
        ("零依赖", "标准库，CI 锁住产物不漂移"),
    ]
    y = 262
    for head, body in bullets:
        d.ellipse([92, y + 8, 102, y + 18], fill=BLUE)
        d.text((114, y), head, font=font(20), fill=FG)
        d.text((224, y + 2), body, font=font(19), fill=MUTED)
        y += 38

    # right column: terminal card
    card = [660, 84, 1224, 500]
    d.rounded_rectangle(card, radius=12, fill=PANEL, outline=BORDER, width=2)
    d.ellipse([684, 104, 696, 116], fill=(255, 95, 86))
    d.ellipse([706, 104, 718, 116], fill=(255, 189, 46))
    d.ellipse([728, 104, 740, 116], fill=(39, 201, 63))
    d.text((760, 100), "AGENTS.md  ·  L0", font=font(16, mono=True), fill=MUTED)

    d.line([(660, 136), (1224, 136)], fill=BORDER, width=1)

    lines = [
        ("#[1] ", "200 不等于抓到正文", GREEN),
        ("#[2] ", "先探活代理，再发请求", GREEN),
        ("#[3] ", "长文本走文件参数", GREEN),
        ("#[4] ", "宿主持活才有定时任务", GREEN),
        ("#[5] ", "先 UTF-8，再 GBK", GREEN),
    ]
    y = 158
    for idx, text, color in lines:
        d.text((690, y), idx, font=font(17, mono=True), fill=MUTED)
        d.text((736, y), text, font=font(19), fill=FG)
        y += 40

    d.text((690, y + 16), "… 53 条，全部附实测证据", font=font(17), fill=MUTED)
    d.text((690, y + 46), "命中再按 id 取单条，不整库注入", font=font(17), fill=MUTED)
    d.text((690, y + 84), "sha256-locked · --check reproducible", font=font(15, mono=True), fill=BLUE)

    # bottom strip
    d.line([(0, H - 62), (W, H - 62)], fill=BORDER, width=1)
    d.text((56, H - 44), "git clone · python adapters/build.py --check · python scripts/install.py",
           font=font(17, mono=True), fill=MUTED)
    d.text((W - 200, H - 44), "MIT", font=font(17, mono=True), fill=YELLOW)

    img.save(OUT, optimize=True)
    print(f"wrote {OUT} ({OUT.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
