# -*- coding: utf-8 -*-
"""繁体版补字：原版 565 图集 + 把 196 个缺失繁体字形写进页7尾部空白格（借空闲记录）"""
import sys, os, struct, math, json, re
sys.path.insert(0, r"D:\金手指")
os.environ.pop('ARCH_REF', None)
from _kit import OUT, write_png
from _g1t_decode import decode_tex, morton_reverse, deflate_bits
from _bc3 import _alpha_table, encode_bc3_block

BK = r"D:\金手指\_backup"
FB = r"D:\金手指\_build\FILE_NGP\LANG_JP"
CELL = 33
PITCH = 33
TH = 150

G = bytearray(open(os.path.join(BK, 'font565_g1t.bin'), 'rb').read())
B = open(os.path.join(BK, 'font565_bin.bin'), 'rb').read()
mo = struct.unpack_from('<I', B, 0x0C)[0]
cp = list(struct.unpack_from('%dH' % ((len(B) - mo) // 2), B, mo))
recs = [list(struct.unpack('<6B', B[0x20 + i * 8:0x26 + i * 8])) for i in range((mo - 0x20) // 8)]


def morton_forward(buf, wb, hb, k):
    bpe = len(buf) // (wb * hb)
    out = bytearray(len(buf))
    tw = 1 << k
    sz = tw * tw
    mask = sz - 1
    for i in range(len(buf) // bpe):
        z = i & mask
        x = deflate_bits(z >> 1)
        y = deflate_bits(z)
        x += ((i // sz) % (wb // tw)) * tw
        y += ((i // sz) // (wb // tw)) * tw
        j = y * wb + x
        out[i * bpe:(i + 1) * bpe] = buf[j * bpe:(j + 1) * bpe]
    return bytes(out)


_ps = {}
def page_state(i):
    if i in _ps:
        return _ps[i]
    t = decode_tex(bytes(G), i)
    w, h = t['width'], t['height']
    raw = bytes(G[t['data_pos']:t['data_pos'] + w * h])
    k = int(math.log2(min(w // 4, h // 4)))
    lin = bytearray(morton_reverse(raw, w // 4, h // 4, k))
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
    _ps[i] = [rows, lin, t['data_pos'], w, h, k]
    return _ps[i]


def main():
    chars = open(os.path.join(OUT, 'render_trad_chars.txt'), encoding='utf-8').read().strip()
    raw = open(os.path.join(OUT, 'glyphs_trad.raw'), 'rb').read()
    n = len(chars)
    print("待写字形 %d" % n)

    # 空闲记录（其引用码位都不在繁体需求集里）
    MAP = json.load(open(os.path.join(OUT, 's2t_out.json'), encoding='utf-8'))
    need = set()
    for t in MAP.values():
        need.update(t)
    refs = {}
    for o, v in enumerate(cp):
        if v != 0xFFFF:
            refs.setdefault(v, []).append(o)
    pool = [i for i, cps in refs.items() if all(chr(o) not in need for o in cps)]
    unused = [i for i in range(len(recs)) if i not in refs]
    pool = unused + pool
    print("可用记录 %d" % len(pool))

    # 目标格：页7 y=21..30
    cells = [(7, x, y) for y in range(21, 31) for x in range(31)]
    print("页7 空格 %d" % len(cells))
    if n > len(cells) or n > len(pool):
        print("容量不足!")
        return

    assign = []
    for k2, ch in enumerate(chars):
        ri = pool[k2]
        p, x, y = cells[k2]
        recs[ri] = [p, x, y, 25, 25, 25]
        cp[ord(ch)] = ri
        assign.append((ch, p, x, y, k2))

    # 写像素
    touched = set()
    for ch, p, x, y, k2 in assign:
        rows = page_state(p)[0]
        ox, oy = x * PITCH, y * PITCH
        base = k2 * CELL * CELL
        for yy in range(CELL):
            src = raw[base + yy * CELL: base + (yy + 1) * CELL]
            rows[oy + yy][ox:ox + CELL] = src
        touched.add(p)

    # 重编码
    for p in sorted(touched):
        rows, lin, dpos, w, h, k = page_state(p)
        BW = w // 4
        for by in range(h // 4):
            for bx in range(BW):
                a16 = [rows[by * 4 + (ki >> 2)][bx * 4 + (ki & 3)] for ki in range(16)]
                lin[(by * BW + bx) * 16:(by * BW + bx) * 16 + 16] = encode_bc3_block(a16, white=True)
        G[dpos:dpos + len(lin)] = morton_forward(bytes(lin), w // 4, h // 4, k)
        print("页%d 重编码" % p)

    nb = bytearray(B)
    for i in range(len(recs)):
        nb[0x20 + i * 8: 0x28 + i * 8] = bytes(recs[i]) + b'\x00\x00'
    nb[mo:mo + len(cp) * 2] = struct.pack('<%dH' % len(cp), *cp)
    open(os.path.join(FB, 'FONT_TSUKUBRDGOTHICSTD_D.G1T'), 'wb').write(G)
    open(os.path.join(FB, 'FONT_TSUKUBRDGOTHICSTD_D.BIN'), 'wb').write(nb)
    mapped = sum(1 for v in cp if v != 0xFFFF)
    print("写入 %d 字, 映射 %d" % (len(assign), mapped))

    # 校验图
    S = 3
    P2 = CELL * S + 2
    band = [[20] * (6 + 24 * P2) for _ in range(CELL * S + 4)]
    for k2, (ch, p, x, y, kk) in enumerate(assign[:24]):
        rows = page_state(p)[0]
        ox, oy = x * PITCH, y * PITCH
        for yy in range(CELL):
            for xx in range(CELL):
                val = rows[oy + yy][ox + xx]
                for dy in range(S):
                    for dx in range(S):
                        band[2 + yy * S + dy][4 + k2 * P2 + xx * S + dx] = val
    write_png(os.path.join(OUT, 'vis', 'trad_verify.png'), len(band[0]), len(band), [bytes(r) for r in band])
    print("校验图", os.path.join(OUT, 'vis', 'trad_verify.png'))


main()
