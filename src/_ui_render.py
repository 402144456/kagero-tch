# -*- coding: utf-8 -*-
"""把一句中文渲染成与原始标题贴图同风格（白字 + 灰软影）的 RGBA 画布
   - 自动按原图墨迹高度定字号，并对齐原图墨迹中心
   - 输出 512x64 之类的整张贴图尺寸
"""
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FONT_BOLD = r"C:\Windows\Fonts\msjhbd.ttc"      # 微軟正黑體 Bold（繁体）
FONT_BOLD2 = r"C:\Windows\Fonts\msyhbd.ttc"     # 微軟雅黑 Bold（备用）
FONT_SERIF = r"C:\Windows\Fonts\mingliub.ttc"   # 細明體（衬线备用）

_FONT_CACHE = {}


def _font(size, path=FONT_BOLD):
    key = (path, size)
    f = _FONT_CACHE.get(key)
    if f is None:
        f = ImageFont.truetype(path, size)
        _FONT_CACHE[key] = f
    return f


def text_bbox(text, size, path=FONT_BOLD):
    f = _font(size, path)
    img = Image.new('L', (8, 8))
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = d.textbbox((0, 0), text, font=f)
    return x1 - x0, y1 - y0, (x0, y0, x1, y1)


def fit_size(text, target_h, target_w=None, path=FONT_BOLD, lo=8, hi=96):
    """找最接近 target_h 墨迹高度的字号（不超过 target_w 宽度）"""
    best = lo
    for size in range(lo, hi + 1):
        w, h, _ = text_bbox(text, size, path)
        if target_w and w > target_w:
            break
        if h <= target_h:
            best = size
        else:
            break
    return best


def render_mask(text, size, path=FONT_BOLD):
    """返回 (L 掩码图, 墨迹 bbox 相对图左上角)"""
    f = _font(size, path)
    x0, y0, x1, y1 = text_bbox(text, size, path)[2]
    pad = size // 2 + 4
    W = (x1 - x0) + pad * 2
    H = (y1 - y0) + pad * 2
    img = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(img)
    d.text((pad - x0, pad - y0), text, font=f, fill=255)
    return img, (pad, pad, pad + (x1 - x0), pad + (y1 - y0))


def render_label(text, W, H, target_bbox=None, core_rgb=(247, 247, 247),
                 glow_rgb=(122, 122, 122), glow_alpha=0.55, glow_blur=2,
                 glow_offset=(0, 1), path=FONT_BOLD, max_size=96):
    """把文字渲染成 W×H 的 RGBA 行优先列表；target_bbox=(x0,y0,x1,y1) 为原图墨迹框"""
    if target_bbox:
        tw = target_bbox[2] - target_bbox[0]
        th = target_bbox[3] - target_bbox[1]
        maxw = int(min(W * 0.96, tw * 2.6))
        size = fit_size(text, th, maxw, path, 8, max_size)
    else:
        size = fit_size(text, int(H * 0.62), int(W * 0.94), path, 8, max_size)
    mask, ink = render_mask(text, size, path)
    mw, mh = mask.size
    canvas = Image.new('L', (W, H), 0)
    if target_bbox:
        cx = (target_bbox[0] + target_bbox[2]) / 2.0
        cy = (target_bbox[1] + target_bbox[3]) / 2.0
    else:
        cx, cy = W / 2.0, H / 2.0
    # 掩码里的墨迹中心
    ix = (ink[0] + ink[2]) / 2.0
    iy = (ink[1] + ink[3]) / 2.0
    canvas.paste(mask, (int(round(cx - ix)), int(round(cy - iy))))

    core = canvas
    glow = canvas.filter(ImageFilter.GaussianBlur(glow_blur))
    if glow_offset != (0, 0):
        shifted = Image.new('L', (W, H), 0)
        shifted.paste(glow, glow_offset)
        glow = shifted
    a_core = core.load()
    a_glow = glow.load()
    out = []
    for y in range(H):
        row = []
        for x in range(W):
            c = a_core[x, y]
            g = int(a_glow[x, y] * glow_alpha)
            if c >= g:
                a = c
                rgb = core_rgb
            else:
                a = g
                rgb = glow_rgb
            row.append((rgb[0], rgb[1], rgb[2], a))
        out.extend(row)
    return out


def rgba_rows_to_image(rows, W, H):
    img = Image.new('RGBA', (W, H))
    img.putdata(rows)
    return img


def preview(rows, W, H, path, bg=(16, 14, 12), scale=1):
    img = rgba_rows_to_image(rows, W, H)
    base = Image.new('RGBA', img.size, bg + (255,))
    base.alpha_composite(img)
    if scale != 1:
        base = base.resize((W * scale, H * scale), Image.NEAREST)
    base.convert('RGB').save(path)
    return path
