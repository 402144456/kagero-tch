# -*- coding: utf-8 -*-
"""G1T 贴图编解码（纯算法，不碰归档 IO，供 _uitex 与 _final_install 共用）
   - BC3(DXT5) 解码 / 编码
   - Morton(Z 序) 正向与反向交换（PSV GXM swizzle）
   - 就地替换某张贴图的像素
"""
import struct, math


# ---------------- Morton ----------------
def deflate_bits(x):
    x &= 0x55555555
    x = (x | (x >> 1)) & 0x33333333
    x = (x | (x >> 2)) & 0x0F0F0F0F
    x = (x | (x >> 4)) & 0x00FF00FF
    x = (x | (x >> 8)) & 0x0000FFFF
    return x


def _morton_map(w_blocks, h_blocks, k):
    """返回 i -> j 的对应表（i 为 Z 序序号，j 为行优先块号）"""
    tile_w = 1 << k
    tile_size = tile_w * tile_w
    mask = tile_size - 1
    n = w_blocks * h_blocks
    out = [0] * n
    for i in range(n):
        z = i & mask
        x = deflate_bits(z >> 1) + ((i // tile_size) % (w_blocks // tile_w)) * tile_w
        y = deflate_bits(z) + ((i // tile_size) // (w_blocks // tile_w)) * tile_w
        out[i] = y * w_blocks + x
    return out


def morton_reverse(buf, w_blocks, h_blocks, k):
    """Z 序 -> 行优先"""
    bpe = len(buf) // (w_blocks * h_blocks)
    m = _morton_map(w_blocks, h_blocks, k)
    out = bytearray(len(buf))
    for i in range(len(buf) // bpe):
        j = m[i]
        out[j * bpe:(j + 1) * bpe] = buf[i * bpe:(i + 1) * bpe]
    return bytes(out)


def morton_forward(linear, w_blocks, h_blocks, k):
    """行优先 -> Z 序（游戏要的排列）"""
    bpe = len(linear) // (w_blocks * h_blocks)
    m = _morton_map(w_blocks, h_blocks, k)
    out = bytearray(len(linear))
    for i in range(len(linear) // bpe):
        j = m[i]
        out[i * bpe:(i + 1) * bpe] = linear[j * bpe:(j + 1) * bpe]
    return bytes(out)


# ---------------- 565 色彩 ----------------
def _to565(r, g, b):
    return ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)


def _from565(v):
    r = (v >> 11) & 0x1F
    g = (v >> 5) & 0x3F
    b = v & 0x1F
    return ((r << 3) | (r >> 2), (g << 2) | (g >> 4), (b << 3) | (b >> 2))


# ---------------- BC3 解码 ----------------
def _alpha_table(a0, a1):
    if a0 > a1:
        return [a0, a1] + [((7 - i) * a0 + i * a1) // 7 for i in range(1, 7)]
    return [a0, a1] + [((5 - i) * a0 + i * a1) // 5 for i in range(1, 5)] + [0, 255]


def _color_table(c0, c1):
    t = [_from565(c0), _from565(c1)]
    if c0 > c1:
        t += [tuple((2 * a + b) // 3 for a, b in zip(t[0], t[1])),
              tuple((a + 2 * b) // 3 for a, b in zip(t[0], t[1]))]
    else:
        t += [tuple((a + b) // 2 for a, b in zip(t[0], t[1])), (0, 0, 0)]
    return t


def decode_bc3_rgba(data, w, h):
    """返回 w*h 的 (r,g,b,a) 行优先列表"""
    bw, bh = (w + 3) // 4, (h + 3) // 4
    out = [(0, 0, 0, 0)] * (w * h)
    off = 0
    for by in range(bh):
        for bx in range(bw):
            blk = data[off:off + 16]
            off += 16
            if len(blk) < 16:
                continue
            atab = _alpha_table(blk[0], blk[1])
            aval = int.from_bytes(blk[2:8], 'little')
            c0, c1 = struct.unpack_from('<HH', blk, 8)
            ctab = _color_table(c0, c1)
            cbits = int.from_bytes(blk[12:16], 'little')
            for i in range(16):
                px = bx * 4 + (i & 3)
                py = by * 4 + (i >> 2)
                if px >= w or py >= h:
                    continue
                a = atab[(aval >> (3 * i)) & 7]
                c = ctab[(cbits >> (2 * i)) & 3]
                out[py * w + px] = (c[0], c[1], c[2], a)
    return out


# ---------------- BC3 编码 ----------------
_ALPHA_TAB = {}
def _alpha_table_fast(a0, a1):
    key = (a0, a1)
    t = _ALPHA_TAB.get(key)
    if t is None:
        t = _alpha_table(a0, a1)
        _ALPHA_TAB[key] = t
    return t


def _encode_alpha_block(a16):
    amin = min(a16)
    amax = max(a16)
    if amax == amin:
        return bytes((amax, amax)) + b'\x00' * 6
    tab = _alpha_table_fast(amax, amin)[:8]
    bits = 0
    for i, a in enumerate(a16):
        best = 0
        bd = 1 << 30
        for k, p in enumerate(tab):
            d = abs(p - a)
            if d < bd:
                bd = d
                best = k
        bits |= best << (3 * i)
    return bytes((amax, amin)) + bits.to_bytes(6, 'little')


def _encode_color_block(px):
    lo = min(px, key=lambda c: c[0] * 3 + c[1] * 6 + c[2])
    hi = max(px, key=lambda c: c[0] * 3 + c[1] * 6 + c[2])
    c0 = _to565(*hi)
    c1 = _to565(*lo)
    if c0 == c1:
        return struct.pack('<HH', c0, c1) + b'\x00' * 4
    if c0 < c1:
        c0, c1 = c1, c0
        hi, lo = lo, hi
    pal = _color_table(c0, c1)
    bits = 0
    for i, c in enumerate(px):
        best = 0
        bd = 1 << 30
        for k, p in enumerate(pal):
            d = (c[0] - p[0]) ** 2 + (c[1] - p[1]) ** 2 + (c[2] - p[2]) ** 2
            if d < bd:
                bd = d
                best = k
        bits |= best << (2 * i)
    return struct.pack('<HH', c0, c1) + bits.to_bytes(4, 'little')


def encode_bc3(rows, w, h):
    """rows: w*h 的 (r,g,b,a) 行优先列表 -> BC3 字节（行优先块序）"""
    bw, bh = w // 4, h // 4
    out = bytearray(bw * bh * 16)
    o = 0
    for by in range(bh):
        for bx in range(bw):
            a16 = []
            c16 = []
            for py in range(4):
                base = (by * 4 + py) * w + bx * 4
                for px in range(4):
                    r, g, b, a = rows[base + px]
                    a16.append(a)
                    c16.append((r, g, b))
            out[o:o + 8] = _encode_alpha_block(a16)
            out[o + 8:o + 16] = _encode_color_block(c16)
            o += 16
    return bytes(out)


def encode_blocks(rows, w, h):
    """编码并按平台要求做 Morton 交换，得到可直接写进归档的字节"""
    lin = encode_bc3(rows, w, h)
    bw, bh = w // 4, h // 4
    if bw > 1 and bh > 1:
        return morton_forward(lin, bw, bh, int(math.log2(min(bw, bh))))
    return lin


# ---------------- G1T 结构 ----------------
BWH = {0x12: 4, 0x5B: 4, 0x62: 4, 0x06: 4, 0x08: 4, 0x10: 4, 0x60: 4}


def g1t_header(d):
    e = '<' if d[0:4] == b'GT1G' else '>'
    version, total, hdr_size, nb, platform, extra = struct.unpack_from(e + '6I', d, 4)
    offs = list(struct.unpack_from(e + '%dI' % nb, d, hdr_size))
    return dict(e=e, version=version, total=total, hdr_size=hdr_size, nb=nb,
                platform=platform, extra=extra, offs=offs)


def tex_info(d, h, i):
    e = h['e']
    pos = h['hdr_size'] + h['offs'][i]
    b0 = d[pos]
    ttype = d[pos + 1]
    dxdy = d[pos + 2]
    w = 1 << (dxdy & 0x0F)
    hh = 1 << (dxdy >> 4)
    data_size = struct.unpack_from(e + 'I', d, pos + 8)[0]
    hsz = 8
    if data_size in (0x0c, 0x10, 0x14):
        hsz += data_size
        if data_size >= 0x10:
            w = struct.unpack_from(e + 'I', d, pos + 8 + 0x0c)[0]
        if data_size >= 0x14:
            hh = struct.unpack_from(e + 'I', d, pos + 8 + 0x10)[0]
    return dict(index=i, pos=pos, z_mips=b0 & 0x0F, mips=(b0 >> 4) & 0x0F,
                type=ttype, w=w, h=hh, data_pos=pos + hsz)


def decode_tex(d, h, i):
    t = tex_info(d, h, i)
    w, hh = t['w'], t['h']
    nbytes = (w // 4) * (hh // 4) * 16
    raw = d[t['data_pos']:t['data_pos'] + nbytes]
    if len(raw) < nbytes:
        return t, None
    if w // 4 > 1 and hh // 4 > 1:
        raw = morton_reverse(raw, w // 4, hh // 4, int(math.log2(min(w // 4, hh // 4))))
    return t, decode_bc3_rgba(raw, w, hh)


def replace_texture_pixels(d, t, rows):
    """把 t 这张纹理的像素换成 rows（行优先 RGBA），返回新字节（长度不变）"""
    w, h = t['w'], t['h']
    data = encode_blocks(rows, w, h)
    out = bytearray(d)
    dp = t['data_pos']
    if dp + len(data) <= len(out):
        out[dp:dp + len(data)] = data
    return bytes(out)
