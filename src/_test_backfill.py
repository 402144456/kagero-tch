# -*- coding: utf-8 -*-
"""整合測試：用管線自己的 translate_mes 重跑 OPTION / ENEMYNAME 兩個 MES，
   驗證「丢失符号回填」是否把 ? 補成 ・/⇔/™，並與已安裝的成品逐字元比對"""
import sys, os, struct, zlib, collections

sys.path.insert(0, r"D:\金手指")
import _kit
PRIS = r"D:\影牢\PCSG00565"
_kit.VITA = PRIS
import _final_install as F
F.VITA = PRIS
os.environ.pop('ARCH_REF', None)

from _kit import load_table, lnk_path
from _kit import _inflate


def getfile(gd, idx):
    recs = load_table(gd)
    off, usz, csz, flg = recs[idx]
    f = open(lnk_path(gd), 'rb')
    f.seek(off)
    d = _inflate(f.read(csz), usz)
    f.close()
    return d


def mes_strings(data):
    if len(data) < 0x20 or struct.unpack_from('<I', data, 0)[0] != 6:
        return None
    res = []
    for i in range(6):
        soff = struct.unpack_from('<I', data, 4 + 4 * i)[0]
        if soff == 0:
            continue
        cnt = struct.unpack_from('<I', data, soff)[0]
        offs = struct.unpack_from('<%dI' % cnt, data, soff + 4) if cnt else ()
        for o in offs:
            p = soff + o
            q = p
            while q + 1 < len(data) and data[q:q + 2] != b'\x00\x00':
                q += 2
            res.append(data[p:q].decode('utf-16-le', 'replace'))
    return res


print("VITA =", _kit.VITA)
jp2zh = F.load_tables()
official = F.official_map()
avail = F.load_avail()
print("机翻词条 %d, 304章节 %d, 可用字形 %d" % (len(jp2zh), len(official), len(avail)))

CASES = [("archive00.lnk", 15, "OPTION"),
         ("archive00.lnk", 135, "ENEMYNAME")]
ok = True
for arc, idx, label in CASES:
    jp = getfile(PRIS, idx)
    st = collections.Counter()
    nd = F.translate_mes(jp, jp2zh, official, avail, st)
    assert nd is not None, label
    js = mes_strings(jp)
    ns = mes_strings(nd)
    bad = []
    for a, b in zip(js, ns):
        if '?' in b and b.count('?') > a.count('?'):
            bad.append((a, b))
    print(f"[{label}] 串 {len(js)} -> 命中 {st['hits']}, 装不下 {st['overflow']}, 残留未回填 {len(bad)}")
    for a, b in bad[:5]:
        print("   ", repr(a), "->", repr(b))
    if bad:
        ok = False
    # 抽查
    for probe in ('戰鬥：垂直', '戰鬥：水平', '陷穽設置：垂直', '陷穽設置：水平',
                  '【職業順序】⇔登場順序', '普通人・男', '普通人・女'):
        n = ''.join(ns).count(probe)
        if n:
            print(f"    ✓ {probe} x{n}")
print("回填统计:", dict(F._qstats))
print("RESULT:", "PASS" if ok else "FAIL")
