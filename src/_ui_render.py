# -*- coding: utf-8 -*-
"""把中文渲染成与原始 UI 贴图同风格（同字高、同配色、带柔影）的 RGBA
   关键点：
   - 尺寸以「字形主体框」为准：透明底用 alpha 覆盖率裁掉外发光；外发光过密时退回亮度法
   - 实心底板（章节卡黑底、名字条铜板）按亮度找字
   - 颜色取原图最亮的核心色（原图多为浅色字 + 深色描边）
"""
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FONT_BOLD = r"C:\Windows\Fonts\msjhbd.ttc"      # 微軟正黑體 Bold（繁体）
FONT_BOLD2 = r"C:\Windows\Fonts\msyhbd.ttc"     # 微軟雅黑 Bold
FONT_SERIF = r"C:\Windows\Fonts\mingliub.ttc"   # 細明體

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


def fit_size(text, target_h, target_w=None, path=FONT_BOLD, lo=8, hi=110):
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
    f = _font(size, path)
    x0, y0, x1, y1 = text_bbox(text, size, path)[2]
    pad = size // 2 + 4
    W = (x1 - x0) + pad * 2
    H = (y1 - y0) + pad * 2
    img = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(img)
    d.text((pad - x0, pad - y0), text, font=f, fill=255)
    return img, (pad, pad, pad + (x1 - x0), pad + (y1 - y0))


# ---------------- 像素分析 ----------------
def _lum(p):
    return (p[0] * 3 + p[1] * 6 + p[2]) / 10.0


def _mask_bbox(mask, w, h, cover):
    rows = [0] * h
    cols = [0] * w
    for y in range(h):
        base = y * w
        for x in range(w):
            if mask[base + x]:
                rows[y] += 1
                cols[x] += 1
    if not any(rows):
        return None
    rm = max(rows)
    cm = max(cols)
    ys = [y for y in range(h) if rows[y] >= rm * cover]
    xs = [x for x in range(w) if cols[x] >= cm * cover]
    if not ys or not xs:
        return None
    return (min(xs), min(ys), max(xs) + 1, max(ys) + 1)


def _cov_bbox(px, w, h, alpha_th=200, cover=0.35):
    return _mask_bbox([p[3] >= alpha_th for p in px], w, h, cover)


def _luma_bbox(px, w, h, ratio=0.45):
    sel = [p for p in px if p[3] >= 200]
    if not sel:
        return None
    th = max(_lum(p) for p in sel) * ratio
    mask = [p[3] >= 200 and _lum(p) >= th for p in px]
    return _mask_bbox(mask, w, h, 0.25)


def _opaque_bbox(px, w, h):
    ls = [_lum(p) for p in px]
    lo, hi = min(ls), max(ls)
    if hi - lo < 18:
        return None
    th = lo + (hi - lo) * 0.55
    return _mask_bbox([l > th for l in ls], w, h, 0.30)


def glyph_bbox(px, w, h, opaque=False):
    if opaque:
        return _opaque_bbox(px, w, h)
    bb = _cov_bbox(px, w, h, 200, 0.35)
    if bb and (bb[3] - bb[1]) < 0.65 * h:
        return bb
    bb2 = _luma_bbox(px, w, h, 0.45)
    if bb2:
        return bb2
    return bb or _cov_bbox(px, w, h, 40, 0.35)


def style_colors(px, w=None, h=None):
    """核心色 = 最亮的核心像素；阴影色 = 暗部"""
    core = None
    best = -1.0
    darks = []
    for p in px:
        if p[3] >= 240:
            l = _lum(p)
            if l > best:
                best = l
                core = (p[0], p[1], p[2])
            darks.append((l, p))
    if core is None:
        core = (247, 247, 247)
    glow = (core[0] * 45 // 100, core[1] * 45 // 100, core[2] * 45 // 100)
    if darks:
        darks.sort(key=lambda t: t[0])
        mid = darks[min(len(darks) - 1, len(darks) // 6)][1]
        glow = (mid[0], mid[1], mid[2])
    return core, glow


# ---------------- 渲染 ----------------
def render_engraved(text, W, H, target_bbox=None, top_rgb=(255, 243, 214),
                    bottom_rgb=(200, 110, 40), outline_rgb=(40, 20, 6),
                    shadow_alpha=0.32, shadow_offset=(1, 1), shadow_blur=2,
                    path=FONT_BOLD, max_size=110):
    """仿游戏原生的「金色浮雕字」：上亮下暗的竖向渐变 + 深色描边 + 投影"""
    if target_bbox:
        tw = target_bbox[2] - target_bbox[0]
        th = target_bbox[3] - target_bbox[1]
        maxw = int(min(W * 0.96, max(tw * 1.30, 32)))
        size = fit_size(text, th, maxw, path, 8, max_size)
    else:
        size = fit_size(text, int(H * 0.62), int(W * 0.94), path, 8, max_size)
    sw = max(1, int(round(size / 22.0))) if size >= 40 else 0
    f = _font(size, path)
    probe = Image.new('L', (8, 8))
    pd = ImageDraw.Draw(probe)
    x0, y0, x1, y1 = pd.textbbox((0, 0), text, font=f, stroke_width=sw)
    pad = size // 2 + 4
    cw = (x1 - x0) + pad * 2
    ch = (y1 - y0) + pad * 2
    inner = Image.new('L', (cw, ch), 0)
    ImageDraw.Draw(inner).text((pad - x0, pad - y0), text, font=f, fill=255)
    ring = Image.new('L', (cw, ch), 0)
    ImageDraw.Draw(ring).text((pad - x0, pad - y0), text, font=f, fill=255,
                              stroke_width=sw, stroke_fill=255)
    ix0, iy0, ix1, iy1 = inner.getbbox() or (pad, pad, pad + 1, pad + 1)
    # 放到目标画布
    canvas = Image.new('L', (W, H), 0)
    ring_c = Image.new('L', (W, H), 0)
    if target_bbox:
        cx = (target_bbox[0] + target_bbox[2]) / 2.0
        cy = (target_bbox[1] + target_bbox[3]) / 2.0
    else:
        cx, cy = W / 2.0, H / 2.0
    dx = int(round(cx - (ix0 + ix1) / 2.0))
    dy = int(round(cy - (iy0 + iy1) / 2.0))
    canvas.paste(inner, (dx, dy))
    ring_c.paste(ring, (dx, dy))
    shadow = ring_c.filter(ImageFilter.GaussianBlur(max(2, shadow_blur)))
    if shadow_offset != (0, 0):
        sh = Image.new('L', (W, H), 0)
        sh.paste(shadow, shadow_offset)
        sh2 = shadow.filter(ImageFilter.GaussianBlur(1))
        fused = Image.new('L', (W, H), 0)
        fused.paste(sh2, (0, 0))
        fused.paste(sh, shadow_offset)
        shadow = fused
    a_in = canvas.load()
    a_ring = ring_c.load()
    a_sh = shadow.load()
    y_top = max(1, iy1 - iy0)
    glow_rgb = bottom_rgb
    out = []
    for y in range(H):
        t = min(1.0, max(0.0, (y - dy - iy0) / float(y_top))) ** 1.0
        fr = int(top_rgb[0] + (bottom_rgb[0] - top_rgb[0]) * t)
        fg = int(top_rgb[1] + (bottom_rgb[1] - top_rgb[1]) * t)
        fb = int(top_rgb[2] + (bottom_rgb[2] - top_rgb[2]) * t)
        for x in range(W):
            ai = a_in[x, y]
            ar = a_ring[x, y]
            ash = int(a_sh[x, y] * shadow_alpha)
            if ai >= ar and ai > 0:
                out.append((fr, fg, fb, ai))
            elif ar > 0:
                out.append((outline_rgb[0], outline_rgb[1], outline_rgb[2], ar))
            elif ash > 0:
                out.append((glow_rgb[0], glow_rgb[1], glow_rgb[2], ash))
            else:
                out.append((0, 0, 0, 0))
    return out


def render_label(text, W, H, target_bbox=None, core_rgb=(247, 247, 247),
                 glow_rgb=(100, 100, 100), glow_alpha=0.6, glow_blur=2,
                 glow_offset=(0, 1), path=FONT_BOLD, max_size=110):
    if target_bbox:
        tw = target_bbox[2] - target_bbox[0]
        th = target_bbox[3] - target_bbox[1]
        maxw = int(min(W * 0.96, max(tw * 1.25, 32)))
        size = fit_size(text, th, maxw, path, 8, max_size)
    else:
        size = fit_size(text, int(H * 0.62), int(W * 0.94), path, 8, max_size)
    mask, ink = render_mask(text, size, path)
    canvas = Image.new('L', (W, H), 0)
    if target_bbox:
        cx = (target_bbox[0] + target_bbox[2]) / 2.0
        cy = (target_bbox[1] + target_bbox[3]) / 2.0
    else:
        cx, cy = W / 2.0, H / 2.0
    ix = (ink[0] + ink[2]) / 2.0
    iy = (ink[1] + ink[3]) / 2.0
    canvas.paste(mask, (int(round(cx - ix)), int(round(cy - iy))))

    glow = canvas.filter(ImageFilter.GaussianBlur(glow_blur))
    if glow_offset != (0, 0):
        shifted = Image.new('L', (W, H), 0)
        shifted.paste(glow, glow_offset)
        glow = shifted
    a_core = canvas.load()
    a_glow = glow.load()
    out = []
    for y in range(H):
        for x in range(W):
            c = a_core[x, y]
            g = int(a_glow[x, y] * glow_alpha)
            if c >= g:
                out.append((core_rgb[0], core_rgb[1], core_rgb[2], c))
            else:
                out.append((glow_rgb[0], glow_rgb[1], glow_rgb[2], g))
    return out


def rgba_rows_to_image(rows, W, H):
    img = Image.new('RGBA', (W, H))
    img.putdata(rows)
    return img


# ---------------- 区域改写 ----------------
def fill_box_from_left(rows, w, h, box, cols=4):
    x0, y0, x1, y1 = [int(v) for v in box]
    x0 = max(0, x0); y0 = max(0, y0); x1 = min(w, x1); y1 = min(h, y1)
    out = list(rows)
    for y in range(y0, y1):
        acc = [0, 0, 0, 0]
        n = 0
        for x in range(max(0, x0 - cols), x0):
            p = rows[y * w + x]
            acc[0] += p[0]; acc[1] += p[1]; acc[2] += p[2]; acc[3] += p[3]
            n += 1
        if not n:
            continue
        col = (acc[0] // n, acc[1] // n, acc[2] // n, max(1, acc[3] // n))
        for x in range(x0, x1):
            out[y * w + x] = col
    return out


def fill_box_from_blur(rows, w, h, box, iters=10):
    x0, y0, x1, y1 = [int(v) for v in box]
    x0 = max(0, x0); y0 = max(0, y0); x1 = min(w, x1); y1 = min(h, y1)
    bw, bh = x1 - x0, y1 - y0
    if bw <= 0 or bh <= 0:
        return rows
    sub = [[rows[(y0 + y) * w + (x0 + x)] for x in range(bw)] for y in range(bh)]
    fixed = [[sub[y][x][3] <= 24 for x in range(bw)] for y in range(bh)]
    for _ in range(iters):
        todo = [(x, y) for y in range(bh) for x in range(bw) if not fixed[y][x]]
        if not todo:
            break
        for (x, y) in todo:
            acc = [0, 0, 0]
            n = 0
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < bw and 0 <= ny < bh and fixed[ny][nx]:
                    c = sub[ny][nx]
                    acc[0] += c[0]; acc[1] += c[1]; acc[2] += c[2]
                    n += 1
            if n:
                sub[y][x] = (acc[0] // n, acc[1] // n, acc[2] // n, 255)
                fixed[y][x] = True
    out = list(rows)
    for y in range(bh):
        for x in range(bw):
            out[(y0 + y) * w + (x0 + x)] = sub[y][x]
    return out


def engrave_colors(px):
    """从原图取「浮雕字」三色：上亮 / 下暗 / 描边
       —— 只在「亮部」里取样，避免把深色描边当成渐变的暗端"""
    core = [p for p in px if p[3] >= 240]
    if not core:
        return (247, 247, 247), (200, 200, 200), (40, 40, 40)
    hi = max(_lum(p) for p in core)
    bright = [p for p in core if _lum(p) >= hi * 0.55]
    if not bright:
        bright = core
    bright.sort(key=_lum)
    top = bright[-1]
    bottom = bright[min(len(bright) - 1, int(len(bright) * 0.50))]
    outline = (max(0, bottom[0] // 3), max(0, bottom[1] // 3), max(0, bottom[2] // 3))
    return (top[0], top[1], top[2]), (bottom[0], bottom[1], bottom[2]), outline


def draw_box(rows, w, h, box, text, path=FONT_BOLD, opaque=None, cols=4, gh=None):
    """在 box 内改字。gh = 手工指定字高（名字条这种自动检测容易失手的地方用）"""
    x0, y0, x1, y1 = [int(v) for v in box]
    x0 = max(0, x0); y0 = max(0, y0); x1 = min(w, x1); y1 = min(h, y1)
    if x1 <= x0 or y1 <= y0:
        return rows
    bw, bh = x1 - x0, y1 - y0
    old = [rows[y * w + x] for y in range(y0, y1) for x in range(x0, x1)]
    if opaque is None:
        opaque = all(p[3] >= 250 for p in old)
    if gh:
        cy = bh // 2
        local_bb = (2, max(0, cy - gh // 2), bw - 2, min(bh, cy + gh // 2))
    else:
        local_bb = glyph_bbox(old, bw, bh, opaque=opaque)
        if local_bb is None:
            return rows
    core, glow = classic_colors(old)
    if opaque:
        base = fill_box_from_left(rows, w, h, (x0, y0, x1, y1), cols)
    else:
        base = fill_box_from_blur(rows, w, h, (x0, y0, x1, y1))
    canvas = render_label(text, bw, bh, target_bbox=local_bb, core_rgb=core, glow_rgb=glow,
                          glow_alpha=0.7, glow_blur=3, glow_offset=(0, 2), path=path)
    out = list(base)
    for y in range(bh):
        for x in range(bw):
            r, g, b, a = canvas[y * bw + x]
            if a == 0:
                continue
            dr, dg, db, da = out[(y0 + y) * w + (x0 + x)]
            k = 255 - a
            na = 255 if opaque else max(a, da)
            out[(y0 + y) * w + (x0 + x)] = (
                (r * a + dr * k) // 255, (g * a + dg * k) // 255,
                (b * a + db * k) // 255, na)
    return out


def _median_bg(rows, w, h, bb, pad=6):
    x0, y0, x1, y1 = bb
    vals = []
    for y in range(h):
        for x in range(w):
            if x0 - pad <= x < x1 + pad and y0 - pad <= y < y1 + pad:
                continue
            p = rows[y * w + x]
            if p[3] >= 250:
                vals.append(p)
    if not vals:
        return (0, 0, 0, 255)
    vals.sort(key=_lum)
    return vals[len(vals) // 2]


def classic_colors(px):
    """v1.4 的取色：核心取 alpha>=240 的平均，柔光取 24..96 的平均"""
    cr = cg = cb = cn = 0
    gr = gg = gb = gn = 0
    for (r, g, b, a) in px:
        if a >= 240:
            cr += r; cg += g; cb += b; cn += 1
        elif 24 <= a < 96:
            gr += r; gg += g; gb += b; gn += 1
    core = (cr // cn, cg // cn, cb // cn) if cn else (247, 247, 247)
    glow = (gr // gn, gg // gn, gb // gn) if gn else (122, 122, 122)
    return core, glow


def _mode_bg(rows):
    """不透明底板上最常见的底色（黑底卡就是纯黑）"""
    from collections import Counter
    c = Counter((p[0] // 8, p[1] // 8, p[2] // 8) for p in rows if p[3] >= 250)
    if not c:
        return (0, 0, 0, 255)
    (r, g, b), _ = c.most_common(1)[0]
    return (r * 8 + 4, g * 8 + 4, b * 8 + 4, 255)


def render_whole(rows, w, h, text, path=FONT_BOLD):
    """整张贴图就一个字：
       - 纯透明底（只有字）：直接重画整张
       - 带不透明底（黑底卡 / 底板）：保留原图，只把旧字的像素抹成底色后再画"""
    n_op = sum(1 for p in rows if p[3] >= 250)
    opaque_frac = n_op / float(w * h)
    opaque = opaque_frac > 0.15
    bb = glyph_bbox(rows, w, h, opaque=False)
    if bb is None:
        return None
    core, glow = classic_colors(rows)
    canvas = render_label(text, w, h, target_bbox=bb, core_rgb=core, glow_rgb=glow,
                          glow_alpha=0.7, glow_blur=3, glow_offset=(0, 2), path=path)
    if not opaque:
        return canvas
    bg = _mode_bg(rows)
    out = list(rows)
    pad = 14
    for y in range(max(0, bb[1] - pad), min(h, bb[3] + pad)):
        for x in range(max(0, bb[0] - pad), min(w, bb[2] + pad)):
            out[y * w + x] = bg
    for y in range(h):
        for x in range(w):
            r, g, b, a = canvas[y * w + x]
            if a == 0:
                continue
            dr, dg, db, _ = out[y * w + x]
            k = 255 - a
            out[y * w + x] = ((r * a + dr * k) // 255, (g * a + dg * k) // 255,
                              (b * a + db * k) // 255, 255)
    return out
