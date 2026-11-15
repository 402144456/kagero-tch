# -*- coding: utf-8 -*-
"""UI 语言贴图（*TEX_JPN.G1T）抽取 / 解码 / 预览（IO 层，算法在 _g1t_edit）"""
import sys, os
sys.path.insert(0, r"D:\金手指")
from _kit import VITA, REF304, names, load_table, lnk_path, _inflate, write_png, OUT
import _g1t_edit as E

UITEX = os.path.join(OUT, 'uitex')


def rec_data(gd, rec, ref=None):
    """读归档里某条记录并解压；gd 为目标游戏目录，ref 可指定只读参考归档"""
    off, usz, csz, flg = load_table(gd)[rec]
    p = ref or lnk_path(gd)
    f = open(p, 'rb')
    f.seek(off)
    d = _inflate(f.read(csz), usz) if csz else b''
    f.close()
    return d


def decode_all(d):
    h = E.g1t_header(d)
    out = []
    for i in range(h['nb']):
        t, rows = E.decode_tex(d, h, i)
        out.append((t, rows))
    return h, out


def bbox(rows, w, h, th=200):
    xs = []
    ys = []
    for y in range(h):
        base = y * w
        for x in range(w):
            if rows[base + x][3] > th:
                xs.append(x)
                ys.append(y)
    if not xs:
        return None
    return (min(xs), min(ys), max(xs), max(ys))


def dump(tag, rec, th=8):
    gd = VITA if tag == '565' else REF304
    d = rec_data(gd, rec)
    h, texs = decode_all(d)
    os.makedirs(UITEX, exist_ok=True)
    print("%s rec%d: %d 字节 nb=%d" % (tag, rec, len(d), h['nb']))
    for i, (t, rows) in enumerate(texs):
        if rows is None:
            print("   tex%d %dx%d 数据不足" % (i, t['w'], t['h']))
            continue
        p = os.path.join(UITEX, '%s_r%d_%d_%dx%d.png' % (tag, rec, i, t['w'], t['h']))
        write_png(p, t['w'], t['h'], [bytes([c for px in rows[y * t['w']:(y + 1) * t['w']] for c in px])
                                      for y in range(t['h'])], ctype=6)
        bb = bbox(rows, t['w'], t['h'], th)
        print("   tex%d %dx%d type=0x%02X -> %s  bbox=%s" % (
            i, t['w'], t['h'], t['type'], os.path.basename(p), bb))


def find(gd, sub):
    for i, n in enumerate(names(gd)):
        if n.upper().endswith(sub.upper()):
            return i, n
    return None, None


if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) >= 3 and a[0] in ('565', '304'):
        dump(a[0], int(a[1]), int(a[2]) if len(a) > 2 else 8)
    else:
        print(__doc__)
