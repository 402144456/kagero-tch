# -*- coding: utf-8 -*-
"""GT1G 纹理：BC3(DXT5) 解码 / 编码（纯 Python）"""
import struct

# ---------- 解码 ----------
def _c565(v):
    r = (v >> 11) & 0x1F
    g = (v >> 5) & 0x3F
    b = v & 0x1F
    return ((r << 3) | (r >> 2), (g << 2) | (g >> 4), (b << 3) | (b >> 2))


def _alpha_table(a0, a1):
    if a0 > a1:
        return [a0, a1] + [((7 - i) * a0 + i * a1) // 7 for i in range(1, 7)]
    return [a0, a1] + [((5 - i) * a0 + i * a1) // 5 for i in range(1, 5)] + [0, 255]


def _color_table(c0, c1):
    r0, g0, b0 = _c565(c0)
    r1, g1, b1 = _c565(c1)
    t = [(r0, g0, b0), (r1, g1, b1)]
    if c0 > c1:
        t += [((2 * r0 + r1) // 3, (2 * g0 + g1) // 3, (2 * b0 + b1) // 3),
              ((r0 + 2 * r1) // 3, (g0 + 2 * g1) // 3, (b0 + 2 * b1) // 3)]
    else:
        t += [((r0 + r1) // 2, (g0 + g1) // 2, (b0 + b1) // 2), (0, 0, 0)]
    return t


# 一次性建好 2 位索引字节 → 4 个 2bit 值
_2BIT = [[(b >> (2 * k)) & 3 for k in range(4)] for b in range(256)]


def decode_bc3(data, w, h):
    """返回 (rgb_rows, alpha_rows)；行是 bytes 列表（长度 w）"""
    bw, bh = (w + 3) // 4, (h + 3) // 4
    rgba = [[0] * (w * h) for _ in range(2)]  # 0: r, 1: a （字体只用灰度，取 r 与 a 同值）
    ai = 0
    rows_a = []
    rows_r = []
    off = 0
    for by in range(bh):
        # 逐块行处理
        band_a = [bytearray(w) for _ in range(4)]
        band_r = [bytearray(w) for _ in range(4)]
        for bx in range(bw):
            blk = data[off:off + 16]
            off += 16
            a0, a1 = blk[0], blk[1]
            atab = _alpha_table(a0, a1)
            aval = int.from_bytes(blk[2:8], 'little')
            c0, c1 = struct.unpack_from('<HH', blk, 8)
            ctab = _color_table(c0, c1)
            cbits = int.from_bytes(blk[12:16], 'little')
            x0 = bx * 4
            for i in range(16):
                px = x0 + (i & 3)
                py = i >> 2
                if px >= w:
                    continue
                a = atab[(aval >> (3 * i)) & 7]
                r = ctab[(cbits >> (2 * i)) & 3][0]
                if a:
                    band_a[py][px] = a
                    band_r[py][px] = r
        for k in range(4):
            if by * 4 + k < h:
                rows_a.append(bytes(band_a[k]))
                rows_r.append(bytes(band_r[k]))
    return rows_r, rows_a


def decode_bc3_gray(data, w, h):
    """字体用：取 (颜色亮度 * alpha)/255 作为灰度（白字 + alpha）"""
    rows_r, rows_a = decode_bc3(data, w, h)
    out = []
    for rr, ra in zip(rows_r, rows_a):
        out.append(bytes((r * a) // 255 for r, a in zip(rr, ra)))
    return out


# ---------- 编码 ----------
def encode_bc3_block(alpha16, white=True):
    """alpha16: 16 个 0..255 的 alpha 值（4x4，行优先）
    颜色块固定白/透明，用 a0>a1 的 8 级表拟合"""
    amax = max(alpha16)
    amin = min(alpha16)
    if amax == 0:
        # 全透明
        return b'\x00\x00' + b'\x00' * 6 + b'\xff\xff\x00\x00' + b'\x00' * 4
    if amax == amin:
        a0 = amax
        a1 = max(0, amax - 1)
        return bytes((a0, a1)) + b'\x00' * 6 + b'\xff\xff\x00\x00' + b'\x00' * 4
    a0, a1 = amax, amin
    tab = _alpha_table(a0, a1)  # 8 级（a0>a1 时）
    # 8 级表里前 8 项即调色板
    pal = tab[:8]
    bits = 0
    for i, a in enumerate(alpha16):
        best = 0
        bd = 999
        for k, p in enumerate(pal):
            d = abs(p - a)
            if d < bd:
                bd = d
                best = k
        bits |= best << (3 * i)
    return bytes((a0, a1)) + bits.to_bytes(6, 'little') + b'\xff\xff\x00\x00' + b'\x00' * 4
