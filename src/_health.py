# -*- coding: utf-8 -*-
"""体检：繁体正文字符 → 映射 → 图集格子，找出「有映射但格子空白」的字"""
import sys, os, struct, math, json, re
sys.path.insert(0, r"D:\金手指")
os.environ.pop('ARCH_REF', None)
from _g1t_decode import decode_tex, morton_reverse
from _bc3 import _alpha_table

BK = r"D:\金手指\_backup"
CELL = 33
PITCH = 33
TH = 150
G = open(os.path.join(BK, 'font565_g1t.bin'), 'rb').read()
B = open(os.path.join(BK, 'font565_bin.bin'), 'rb').read()
mo = struct.unpack_from('<I', B, 0x0C)[0]
cp = struct.unpack_from('%dH' % ((len(B) - mo) // 2), B, mo)
recs = [struct.unpack('<6B', B[0x20 + i * 8:0x26 + i * 8]) for i in range((mo - 0x20) // 8)]

_ps = {}
def page_rows(i):
    if i in _ps:
        return _ps[i]
    t = decode_tex(G, i)
    w, h = t['width'], t['height']
    raw = G[t['data_pos']:t['data_pos'] + w * h]
    k = int(math.log2(min(w // 4, h // 4)))
    lin = morton_reverse(raw, w // 4, h // 4, k)
    BW = w // 4
    rows = [bytearray(w) for _ in range(h)]
    for by in range(h // 4):
        for bx in range(BW):
            blk = lin[(by * BW + bx) * 16:(by * BW + bx) * 16 + 16]
            tab = _alpha_table(blk[0], blk[1])
            v = int.from_bytes(blk[2:8], 'little')
            base = by * 4
            for ki in range(16):
                rows[base + (ki >> 2)][bx * 4 + (ki & 3)] = tab[(v >> (3 * ki)) & 7]
    _ps[i] = rows
    return rows


INK = {}
def ink(idx):
    if idx in INK:
        return INK[idx]
    p, x, y = recs[idx][0], recs[idx][1], recs[idx][2]
    rows = page_rows(p)
    ox, oy = x * PITCH, y * PITCH
    tot = 0
    for yy in range(CELL):
        tot += sum(rows[oy + yy][ox:ox + CELL])
    INK[idx] = tot
    return tot


MAP = json.load(open(os.path.join(r"D:\金手指\_work", 's2t_out.json'), encoding='utf-8'))
need = set()
for t in MAP.values():
    need.update(t)
KANA = re.compile(u'[\u3040-\u30ff]')
blank = []
unmapped = []
for ch in sorted(need):
    if ch in u'\r\n\t\x00 ':
        continue
    v = cp[ord(ch)]
    if v == 0xFFFF:
        if not KANA.match(ch):
            unmapped.append(ch)
        continue
    if ink(v) <= TH:
        blank.append((ch, v))
rep = []
rep.append("需求字符 %d" % len(need))
rep.append("未映射(非假名) %d: %s" % (len(unmapped), "".join(unmapped)))
rep.append("有映射但格子空白 %d: %s" % (len(blank), "".join(c for c, v in blank)))
open(os.path.join(r"D:\金手指\_work", 'health.txt'), 'w', encoding='utf-8').write("\n".join(rep) + "\n")
print("unmapped %d blank %d" % (len(unmapped), len(blank)))
