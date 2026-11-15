# -*- coding: utf-8 -*-
"""把一批贴图的「墨迹框」裁出来放大拼成总览图（看清小字用）
   用法： python _ui_crop.py <输出名> <关键字...> [--tex N] [--scale S]
"""
import sys, os, json
sys.path.insert(0, r"D:\金手指")
os.environ.pop('ARCH_REF', None)
import _final_install as F
import _g1t_edit as E
from _kit import OUT
from PIL import Image, ImageDraw

W = r"D:\金手指\_work"
OUTDIR = os.path.join(OUT, 'uitex', 'v15')
LAYERS = [('a00', os.path.join(F.NGP, 'archive00.lnk'), os.path.join(W, 'g1t_map_565.json')),
          ('a02', os.path.join(F.ARC, 'archive002.lnk'), os.path.join(W, 'g1t_map__002.json'))]


def rec_of(lnk, rec):
    h, n, recs = F.arch_table(lnk)
    off, usz, csz, flg = recs[rec]
    f = open(lnk, 'rb')
    f.seek(off)
    d = F._inflate(f.read(csz), usz)
    f.close()
    return d


def bbox(rows, w, h, th=24):
    xs = []
    ys = []
    for y in range(h):
        for x in range(w):
            if rows[y * w + x][3] > th:
                xs.append(x)
                ys.append(y)
    if not xs:
        return None
    return (min(xs), min(ys), max(xs) + 1, max(ys) + 1)


def main():
    a = sys.argv[1:]
    out_name = a[0]
    keys = []
    tex_only = None
    scale = None
    i = 1
    while i < len(a):
        if a[i] == '--tex':
            tex_only = int(a[i + 1]); i += 2
        elif a[i] == '--scale':
            scale = float(a[i + 1]); i += 2
        else:
            keys.append(a[i].upper()); i += 1
    os.makedirs(OUTDIR, exist_ok=True)
    items = []
    for tag, lnk, mp_path in LAYERS:
        if not (os.path.exists(lnk) and os.path.exists(mp_path)):
            continue
        mp = json.load(open(mp_path, encoding='utf-8'))
        for k, rec in sorted(mp.items()):
            base = os.path.basename(k)
            if not base.endswith('TEX_JPN.G1T') or not any(kk in base.upper() for kk in keys):
                continue
            d = rec_of(lnk, rec)
            if d[:4] != b'GT1G':
                continue
            hh = E.g1t_header(d)
            idxs = [tex_only] if tex_only is not None else range(hh['nb'])
            for ti in idxs:
                if ti >= hh['nb']:
                    continue
                t, px = E.decode_tex(d, hh, ti)
                if px is None:
                    continue
                bb = bbox(px, t['w'], t['h'])
                if not bb:
                    continue
                img = Image.new('RGBA', (t['w'], t['h']))
                img.putdata(px)
                crop = img.crop(bb)
                items.append((tag, base, rec, ti, crop))
    sc = scale or 1.0
    row_h = max(int(it[4].height * sc) for it in items) + 8
    sheet = Image.new('RGB', (900, len(items) * row_h + 8), (14, 12, 10))
    dr = ImageDraw.Draw(sheet)
    y = 4
    for tag, base, rec, ti, crop in items:
        c = crop.resize((int(crop.width * sc), int(crop.height * sc)), Image.LANCZOS)
        if c.width > 620:
            c = c.resize((620, max(1, c.height * 620 // c.width)), Image.LANCZOS)
        sheet.paste(c, (250, y), c)
        dr.text((4, y + 6), '%s %s t%d' % (tag, base.replace('_JPN.G1T', ''), ti), fill=(120, 220, 255))
        y += row_h
    p = os.path.join(OUTDIR, out_name + '.png')
    sheet.save(p)
    print(p, sheet.size, '条目数', len(items))


main()
