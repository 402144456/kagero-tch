# -*- coding: utf-8 -*-
"""把多个 *TEX_JPN 资源拼成一张总览图，方便一次读完
   用法： python _ui_combo.py <输出名> <关键字1> [关键字2 ...]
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


def main():
    out_name = sys.argv[1]
    keys = [k.upper() for k in sys.argv[2:]]
    os.makedirs(OUTDIR, exist_ok=True)
    rows = []
    for tag, lnk, mp_path in LAYERS:
        if not (os.path.exists(lnk) and os.path.exists(mp_path)):
            continue
        mp = json.load(open(mp_path, encoding='utf-8'))
        for k, rec in sorted(mp.items()):
            base = os.path.basename(k)
            if not base.endswith('TEX_JPN.G1T'):
                continue
            if not any(kk in base.upper() for kk in keys):
                continue
            d = rec_of(lnk, rec)
            if d[:4] != b'GT1G':
                continue
            hh = E.g1t_header(d)
            rows.append((tag, base, rec, hh, d))
    total_h = sum(22 + 36 * hh['nb'] for _, _, _, hh, _ in rows) + 10
    sheet = Image.new('RGB', (600, total_h), (14, 12, 10))
    dr = ImageDraw.Draw(sheet)
    y = 4
    for tag, base, rec, hh, d in rows:
        dr.text((4, y), '%s %s rec%d nb=%d' % (tag, base, rec, hh['nb']), fill=(120, 220, 255))
        y += 18
        for i in range(hh['nb']):
            t, px = E.decode_tex(d, hh, i)
            if px is None:
                y += 36
                continue
            img = Image.new('RGBA', (t['w'], t['h']))
            img.putdata(px)
            if t['w'] > 470:
                img = img.resize((470, max(1, t['h'] * 470 // t['w'])), Image.LANCZOS)
            sheet.paste(img, (100, y), img)
            dr.text((4, y + 8), '%d %dx%d' % (i, t['w'], t['h']), fill=(255, 220, 120))
            y += 36
        y += 4
    p = os.path.join(OUTDIR, out_name + '.png')
    sheet.save(p)
    print(p, sheet.size, '资源数', len(rows))


main()
