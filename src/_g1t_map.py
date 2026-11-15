# -*- coding: utf-8 -*-
"""G1T 记录 ↔ 名字 的对齐（不信全局下标，靠 GT1G 魔数与 .G1T 名字顺序配对）"""
import sys, os, json
sys.path.insert(0, r"D:\金手指")
os.environ.pop('ARCH_REF', None)
from _kit import VITA, REF304, names, load_table, lnk_path, _inflate, OUT


def gt1g_records(gd, table=None):
    recs = table or load_table(gd)
    f = open(lnk_path(gd), 'rb')
    out = []
    for i, (off, usz, csz, flg) in enumerate(recs):
        if usz == 0 or csz == 0:
            continue
        f.seek(off)
        head = _inflate(f.read(csz), 16)
        if head[:4] in (b'GT1G', b'G1TG'):
            out.append(i)
    f.close()
    return out


def align(gd):
    nm = [n for n in names(gd) if n.upper().endswith('.G1T')]
    recs = load_table(gd)
    g = gt1g_records(gd, recs)
    return nm, g


def build(tag='565'):
    gd = VITA if tag == '565' else REF304
    nm, g = align(gd)
    print("%s: .G1T 名字 %d, GT1G 记录 %d" % (tag, len(nm), len(g)))
    if len(nm) != len(g):
        print("  !! 数量不等，无法简单对齐，打印前 20 个名字/记录做参考")
        for i in range(min(20, len(nm))):
            print("   ", nm[i], "| rec", g[i] if i < len(g) else '-',
                  "usz", load_table(gd)[g[i]][1] if i < len(g) else '-')
        return None
    m = {}
    for n, r in zip(nm, g):
        m[n.upper()] = r
    json.dump(m, open(os.path.join(OUT, 'g1t_map_%s.json' % tag), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=0)
    print("  对齐完成 -> _work/g1t_map_%s.json" % tag)
    for k in m:
        if 'TITLELANGTEX_JPN' in k or 'TITLEMENU' in k or 'COMMONTITLETEX_JPN' in k:
            print("  ", k, "-> rec", m[k], "usz", load_table(gd)[m[k]][1])
    return m


if __name__ == '__main__':
    build('565')
    build('304')
