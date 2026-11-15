# -*- coding: utf-8 -*-
"""离线预览 v1.5 重绘：原图 / 新图 上下对照（不动归档）
   用法： python _ui_preview.py <资源名关键字> [...]
"""
import sys, os, json
sys.path.insert(0, r"D:\金手指")
import _final_install as F
import _g1t_edit as E
from _kit import OUT
from PIL import Image, ImageDraw

W = r"D:\金手指\_work"
BAK = r"D:\金手指\_backup\archive00_orig.lnk"
ARC2 = r"D:\金手指\_backup\archive002.lnk"
OUTDIR = os.path.join(OUT, 'uitex', 'v15')


def read(lnk, rec):
    h, n, recs = F.arch_table(lnk)
    off, usz, csz, flg = recs[rec]
    f = open(lnk, 'rb')
    f.seek(off)
    d = F._inflate(f.read(csz), usz)
    f.close()
    return d


def main():
    spec = json.load(open(os.path.join(W, 'ui_text.json'), encoding='utf-8'))
    keys = [k.upper() for k in sys.argv[1:]]
    os.makedirs(OUTDIR, exist_ok=True)
    for tag, lnk, mp_path in (('a00', BAK, 'g1t_map_565.json'), ('a02', ARC2, 'g1t_map__002.json')):
        if not os.path.exists(lnk):
            continue
        mp = json.load(open(os.path.join(W, mp_path), encoding='utf-8'))
        for k, rec in sorted(mp.items()):
            base = os.path.basename(k)
            if not any(kk in base.upper() for kk in keys) or base not in spec:
                continue
            orig = read(lnk, rec)
            if orig[:4] != b'GT1G':
                continue
            sp = {int(a): b for a, b in spec[base].items()}
            new = F.rewrite_ui_tex(orig, sp, rec)
            hh = E.g1t_header(orig)
            rows_img = []
            for i in range(hh['nb']):
                t1, p1 = E.decode_tex(orig, hh, i)
                t2, p2 = E.decode_tex(new, hh, i)
                i1 = Image.new('RGBA', (t1['w'], t1['h'])); i1.putdata(p1)
                i2 = Image.new('RGBA', (t2['w'], t2['h'])); i2.putdata(p2)
                rows_img.append((i, i1, i2))
            H = sum(a.height + b.height + 14 for _, a, b in rows_img) + 8
            Wd = max(max(a.width, b.width) for _, a, b in rows_img) + 110
            sheet = Image.new('RGB', (min(Wd, 900), H), (14, 12, 10))
            dr = ImageDraw.Draw(sheet)
            y = 4
            for i, a, b in rows_img:
                dr.text((4, y + 4), 'tex%d 原' % i, fill=(200, 200, 200))
                sheet.paste(a, (70, y), a)
                y += a.height + 2
                dr.text((4, y + 4), 'tex%d 新' % i, fill=(120, 255, 160))
                sheet.paste(b, (70, y), b)
                y += b.height + 12
            p = os.path.join(OUTDIR, 'preview_%s_%s.png' % (tag, base.replace('.G1T', '')))
            sheet.save(p)
            print("->", p, sheet.size)


main()
