# -*- coding: utf-8 -*-
"""为三层归档各自生成「G1T 名字 ↔ 记录号」映射（不能跨层复用下标）
   输出：_work/g1t_map_565.json / _001.json / _002.json
"""
import sys, os, re, json
sys.path.insert(0, r"D:\金手指")
os.environ.pop('ARCH_REF', None)
from _kit import VITA, REF304, lnk_path, _inflate

NGP = os.path.join(VITA, "FILE_NGP")
OUT = r"D:\金手指\_work"

LAYERS = [
    ("565", os.path.join(NGP, "lfm_order.bin"), os.path.join(NGP, "archive00.lnk")),
    ("_001", os.path.join(NGP, "ARCHIVE", "lfm_order_001.bin"), os.path.join(NGP, "ARCHIVE", "archive001.lnk")),
    ("_002", os.path.join(NGP, "ARCHIVE", "lfm_order_002.bin"), os.path.join(NGP, "ARCHIVE", "archive002.lnk")),
]


def table(lnk):
    f = open(lnk, 'rb')
    h = f.read(0x40)
    import struct
    n = struct.unpack_from('<I', h, 8)[0]
    f.seek(0x40)
    t = f.read(n * 0x20)
    f.close()
    return [struct.unpack_from('<4Q', t, i * 0x20) for i in range(n)]


def names_of(lfm):
    d = open(lfm, 'rb').read()
    return [m.group().decode('ascii', 'ignore') for m in re.finditer(rb'/[ -~]{3,200}', d)]


def build(tag, lfm, lnk):
    nm = [n for n in names_of(lfm) if n.upper().endswith('.G1T')]
    recs = table(lnk)
    f = open(lnk, 'rb')
    gt = []
    for i, (off, usz, csz, flg) in enumerate(recs):
        if usz == 0 or csz == 0:
            continue
        f.seek(off)
        if _inflate(f.read(csz), 16)[:4] == b'GT1G':
            gt.append(i)
    f.close()
    print("%-5s .G1T 名字 %d, GT1G 记录 %d" % (tag, len(nm), len(gt)), end='')
    if len(nm) != len(gt):
        print("  !! 数量不等，跳过")
        return None
    m = {n.upper(): r for n, r in zip(nm, gt)}
    p = os.path.join(OUT, 'g1t_map_%s.json' % tag)
    json.dump(m, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print("  -> %s" % os.path.basename(p))
    for k in m:
        if k.endswith('QUESTNAMELANGTEX_JPN.G1T') or k.endswith('TITLELANGTEX_JPN.G1T') or k.endswith('NEWQUEST.G1T'):
            print("     %-60s rec %d" % (k, m[k]))
    return m


if __name__ == '__main__':
    for tag, lfm, lnk in LAYERS:
        if os.path.exists(lfm) and os.path.exists(lnk):
            build(tag, lfm, lnk)
