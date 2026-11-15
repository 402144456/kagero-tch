# -*- coding: utf-8 -*-
"""v1.5 清单：三层归档里所有 *TEX_JPN.G1T，列出记录号/贴图数/尺寸，可导出对照图
   用法：
     python _ui_scan.py list
     python _ui_scan.py sheet <资源名关键字> [每页张数]
"""
import sys, os, json, glob
sys.path.insert(0, r"D:\金手指")
os.environ.pop('ARCH_REF', None)
import _final_install as F
import _g1t_edit as E
from _kit import OUT
from PIL import Image, ImageDraw

W = r"D:\金手指\_work"
SHOTS = os.path.join(OUT, 'uitex', 'v15')

LAYERS = [('a00', None), ('a01', 'ARCHIVE'), ('a02', 'ARCHIVE')]


def layers():
    out = []
    for tag, sub in LAYERS:
        if tag == 'a00':
            lnk = os.path.join(F.NGP, 'archive00.lnk')
            mp = os.path.join(W, 'g1t_map_565.json')
        else:
            lnk = os.path.join(F.ARC, 'archive00%s.lnk' % ('1' if tag == 'a01' else '2'))
            lnk = os.path.join(F.ARC, 'archive00%s.lnk' % ('1' if tag == 'a01' else '2'))
            lnk = os.path.join(F.ARC, 'archive0%s.lnk' % ('01' if tag == 'a01' else '02'))
            mp = os.path.join(W, 'g1t_map__%s.json' % tag[1:])
        if os.path.exists(lnk) and os.path.exists(mp):
            out.append((tag, lnk, json.load(open(mp, encoding='utf-8'))))
    return out


def rec_of(lnk, rec):
    h, n, recs = F.arch_table(lnk)
    off, usz, csz, flg = recs[rec]
    f = open(lnk, 'rb')
    f.seek(off)
    d = F._inflate(f.read(csz), usz)
    f.close()
    return d


def cmd_list():
    for tag, lnk, mp in layers():
        print("== %s (%s)" % (tag, os.path.basename(lnk)))
        items = sorted([(k, v) for k, v in mp.items() if k.endswith('TEX_JPN.G1T')])
        for k, rec in items:
            d = rec_of(lnk, rec)
            if d[:4] != b'GT1G':
                print("   %-62s rec%-5d 非G1T" % (os.path.basename(k), rec))
                continue
            hh = E.g1t_header(d)
            dims = []
            for i in range(min(hh['nb'], 3)):
                t = E.tex_info(d, hh, i)
                dims.append('%dx%d' % (t['w'], t['h']))
            print("   %-62s rec%-5d nb=%-4d %s%s" % (
                os.path.basename(k), rec, hh['nb'], ','.join(dims), ' ...' if hh['nb'] > 3 else ''))
        print()


def cmd_sheet(key, per=20):
    os.makedirs(SHOTS, exist_ok=True)
    key = key.upper()
    for tag, lnk, mp in layers():
        for k, rec in sorted(mp.items()):
            if not k.endswith('TEX_JPN.G1T') or key not in k:
                continue
            d = rec_of(lnk, rec)
            if d[:4] != b'GT1G':
                continue
            hh = E.g1t_header(d)
            print("%s %s rec%d nb=%d" % (tag, os.path.basename(k), rec, hh['nb']))
            for s in range(0, hh['nb'], per):
                grp = range(s, min(s + per, hh['nb']))
                sheet = Image.new('RGB', (580, len(list(grp)) * 36 + 4), (14, 12, 10))
                dr = ImageDraw.Draw(sheet)
                for row, i in enumerate(grp):
                    t, rows = E.decode_tex(d, hh, i)
                    if rows is None:
                        continue
                    img = Image.new('RGBA', (t['w'], t['h']))
                    img.putdata(rows)
                    if t['w'] > 480:
                        img = img.resize((480, max(1, t['h'] * 480 // t['w'])), Image.LANCZOS)
                    sheet.paste(img, (96, row * 36), img)
                    dr.text((4, row * 36 + 12), '%d %dx%d' % (i, t['w'], t['h']), fill=(255, 220, 120))
                p = os.path.join(SHOTS, '%s_%s_%s_%02d.png' % (
                    tag, os.path.basename(k).replace('.G1T', ''), 'x', s))
                sheet.save(p)
                print("   ->", p)


if __name__ == '__main__':
    a = sys.argv[1:]
    if a and a[0] == 'sheet':
        cmd_sheet(a[1], int(a[2]) if len(a) > 2 else 20)
    else:
        cmd_list()
