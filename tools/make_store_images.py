#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成 Edge 商店上架素材（PNG，仅依赖 Pillow）。

产物写到 store/edge/：
- logo_300.png                 商店 Logo 300x300
- promo_440x280.png            小型促销图
- screenshot_1_panel_1280x800.png   插件面板截图（带说明）
- screenshot_2_admin_1280x800.png   管理端连接卡片截图（带说明）

截图源图来自 docs/ 下由真实界面截取的预览图，只做排版，不改界面内容。
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "store" / "edge"

INK = (17, 40, 36)
MUTED = (86, 110, 104)
BRAND = (18, 160, 139)
BRAND_DARK = (10, 106, 92)

FONT_REG = r"C:\Windows\Fonts\msyh.ttc"
FONT_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"


def font(size, bold=False):
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size)


def gradient(size, top, bottom):
    w, h = size
    img = Image.new("RGB", size, top)
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / max(h - 1, 1)
        d.line(
            [(0, y), (w, y)],
            fill=(
                int(top[0] + (bottom[0] - top[0]) * t),
                int(top[1] + (bottom[1] - top[1]) * t),
                int(top[2] + (bottom[2] - top[2]) * t),
            ),
        )
    return img


def rounded_card(size, radius=24):
    card = Image.new("RGBA", size, (0, 0, 0, 0))
    ImageDraw.Draw(card).rounded_rectangle(
        (0, 0, size[0] - 1, size[1] - 1), radius=radius, fill=(255, 255, 255, 255)
    )
    return card


def shadow(canvas, box, radius=24, spread=26, alpha=42):
    layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    x0, y0, x1, y1 = box
    d.rounded_rectangle(
        (x0 + spread // 2, y0 + spread // 2, x1 + spread // 2, y1 + spread // 2),
        radius=radius,
        fill=(16, 70, 62, alpha),
    )
    canvas.alpha_composite(layer.filter(__import__("PIL.ImageFilter", fromlist=["GaussianBlur"]).GaussianBlur(12)))


def wrap(draw, text, fnt, max_w):
    """按像素宽度逐字折行（中文无空格，按字符切）。"""
    lines, cur = [], ""
    for ch in text:
        if draw.textlength(cur + ch, font=fnt) <= max_w:
            cur += ch
        else:
            lines.append(cur)
            cur = ch
    if cur:
        lines.append(cur)
    return lines


def screenshot_canvas(shot_path, title, bullets, out_path):
    W, H = 1280, 800
    canvas = gradient((W, H), (245, 251, 249), (222, 238, 233)).convert("RGBA")

    d = ImageDraw.Draw(canvas)
    d.text((64, 54), "Fn收藏夹同步", font=font(30, True), fill=BRAND)
    d.text((64, 100), title, font=font(40, True), fill=INK)

    card = (64, 186, 1216, 742)
    shadow(canvas, card)
    canvas.alpha_composite(rounded_card((card[2] - card[0], card[3] - card[1]), 22), (card[0], card[1]))

    shot = Image.open(shot_path).convert("RGB")
    max_w, max_h = 800, 480
    scale = min(max_w / shot.width, max_h / shot.height)
    shot = shot.resize((int(shot.width * scale), int(shot.height * scale)), Image.LANCZOS)
    sx = card[0] + 40
    sy = card[1] + (card[3] - card[1] - shot.height) // 2
    canvas.paste(shot, (sx, sy))

    d = ImageDraw.Draw(canvas)
    tx = sx + shot.width + 46
    ty = card[1] + 70
    bf = font(23)
    for b in bullets:
        d.ellipse((tx, ty + 9, tx + 12, ty + 21), fill=BRAND)
        lines = wrap(d, b, bf, card[2] - tx - 64)
        for ln in lines:
            d.text((tx + 28, ty), ln, font=bf, fill=INK)
            ty += 34
        ty += 38

    canvas.convert("RGB").save(out_path, "PNG")
    print("生成", Path(out_path).name, "%dx%d" % (W, H))


def make_logo():
    import importlib.util

    spec = importlib.util.spec_from_file_location("make_icons", ROOT / "tools" / "make_icons.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    master = mod.make_master()
    master.resize((300, 300), Image.LANCZOS).save(OUT / "logo_300.png", "PNG")
    print("生成 logo_300.png 300x300")
    return master


def make_promo(master):
    W, H = 440, 280
    canvas = gradient((W, H), BRAND, BRAND_DARK).convert("RGBA")
    logo = master.resize((92, 92), Image.LANCZOS)
    canvas.alpha_composite(logo, (34, 40))
    d = ImageDraw.Draw(canvas)
    d.text((34, 150), "Fn收藏夹同步", font=font(34, True), fill=(255, 255, 255))
    d.text((34, 202), "Chromium 收藏夹 → 飞牛 fnOS NAS", font=font(19), fill=(216, 240, 234))
    d.text((34, 232), "v1.0.0 · oldkevin", font=font(17), fill=(178, 214, 206))
    canvas.convert("RGB").save(OUT / "promo_440x280.png", "PNG")
    print("生成 promo_440x280.png 440x280")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    master = make_logo()
    make_promo(master)
    screenshot_canvas(
        ROOT / "docs" / "插件面板预览.png",
        "插件面板：一屏完成全部设置",
        ["内外网地址自动切换", "默认不自动同步", "变动后 3 秒内上传"],
        OUT / "screenshot_1_panel_1280x800.png",
    )
    screenshot_canvas(
        ROOT / "docs" / "连接卡片预览.png",
        "管理端：内网地址自动填好",
        ["内网地址自动填好", "外网填域名 + 端口", "设备认回不多一台"],
        OUT / "screenshot_2_admin_1280x800.png",
    )


if __name__ == "__main__":
    main()
