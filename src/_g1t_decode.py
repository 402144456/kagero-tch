# -*- coding: utf-8 -*-
"""按 gust_tools 的算法解码 G1T 纹理：DXT5 + Morton(Z-order) 反变换（PS Vita）
   并导出 PNG 供目视确认"""
import sys, os, struct, math
sys.path.insert(0, r"D:\金手指")
os.environ.pop('ARCH_REF', None)
from _kit import VITA, load_table, lnk_path, write_png, OUT
from _kit import _inflate
from _bc3 import _alpha_table

BPP = {0x06: 4, 0x08: 8, 0x12: 8, 0x10: 4, 0x5B: 8, 0x62: 8, 0x60: 4}
BWH = {          # blocks (in pixels) per element
    0x06: 4, 0x08: 4, 0x10: 4, 0x12: 4, 0x5B: 4, 0x60: 4, 0x62: 4,
}


def inflate_bits(x):
    x &= 0xFFFF
    x = (x | (x << 8)) & 0x00FF00FF
    x = (x | (x << 4)) & 0x0F0F0F0F
    x = (x | (x << 2)) & 0x33333333
    x = (x | (x << 1)) & 0x55555555
    return x


def deflate_bits(x):
    x &= 0x55555555
    x = (x | (x >> 1)) & 0x33333333
    x = (x | (x >> 2)) & 0x0F0F0F0F
    x = (x | (x >> 4)) & 0x00FF00FF
    x = (x | (x >> 8)) & 0x0000FFFF
    return x


def morton_reverse(buf, w_blocks, h_blocks, k):
    """把 Z 序排列的块还原为行优先（对应 gust_tools 的 mortonize(mo<0)）"""
    bpe = len(buf) // (w_blocks * h_blocks)
    out = bytearray(len(buf))
    tile_w = 1 << k
    tile_size = tile_w * tile_w
    mask = tile_size - 1
    n = (len(buf) // bpe)
    for i in range(n):
        z = i & mask
        x = deflate_bits(z >> 1)
        y = deflate_bits(z)
        x += ((i // tile_size) % (w_blocks // tile_w)) * tile_w
        y += ((i // tile_size) // (w_blocks // tile_w)) * tile_w
        j = y * w_blocks + x
        out[j * bpe:(j + 1) * bpe] = buf[i * bpe:(i + 1) * bpe]
    return bytes(out)


def parse_g1t(d):
    magic = d[0:4]
    e = '<' if magic == b'GT1G' else '>'
    version, total, hdr_size, nb, platform, extra = struct.unpack_from(e + '6I', d, 4)
    offs = list(struct.unpack_from(e + '%dI' % nb, d, hdr_size))
    texs = []
    for i, o in enumerate(offs):
        pos = hdr_size + o
        zmip, mips, ttype, dxdy, f0, f1, f2, f3, f4 = struct.unpack_from(e + '9B', d, pos)
        mips = mips if isinstance(mips, int) else mips
        # 上面的解包把 mip/z_mip 合成了一个字节，这里按位拆
        b = d[pos]
        z_mipmaps = b & 0x0F
        mipmaps = (b >> 4) & 0x0F
        width = 1 << (dxdy & 0x0F)
        height = 1 << (dxdy >> 4)
        flags = bytes([f0, f1, f2, f3, f4])
        data_pos = pos + 8
        data_size = 0
        # flags[0] 的最低位 = EXTENDED_DATA（见 gust_tools 的 flags 拼接方式）
        # 按 gust_tools：flags[0] = global_flags[i]<<... 简化处理：读 pos+8 处 u32 试探
        return dict(version=version, total=total, hdr_size=hdr_size, nb=nb,
                    platform=platform, extra=extra, offs=offs, raw=d)
    return None


def decode_tex(d, i):
    magic = d[0:4]
    e = '<' if magic == b'GT1G' else '>'
    version, total, hdr_size, nb, platform, extra = struct.unpack_from(e + '6I', d, 4)
    offs = list(struct.unpack_from(e + '%dI' % nb, d, hdr_size))
    pos = hdr_size + offs[i]
    b = d[pos]
    mipmaps = (b >> 4) & 0x0F
    ttype = d[pos + 1]
    dxdy = d[pos + 2]
    width = 1 << (dxdy & 0x0F)
    height = 1 << (dxdy >> 4)
    # 扩展头：gust_tools 用 data_size 判定
    data_size = struct.unpack_from(e + 'I', d, pos + 8)[0]
    hsz = 8
    if data_size in (0x0c, 0x10, 0x14):
        hsz += data_size
        if data_size >= 0x10:
            width = struct.unpack_from(e + 'I', d, pos + 8 + 0x0c)[0]
        if data_size >= 0x14:
            height = struct.unpack_from(e + 'I', d, pos + 8 + 0x10)[0]
    data_pos = pos + hsz
    return dict(type=ttype, mipmaps=mipmaps, width=width, height=height,
                data_pos=data_pos, platform=platform)


def render_dxt5(data, w, h):
    BW, BH = w // 4, h // 4
    rows = []
    for by in range(BH):
        band = [bytearray(w) for _ in range(4)]
        for bx in range(BW):
            i = by * BW + bx
            blk = data[i * 16:i * 16 + 16]
            if len(blk) < 16:
                continue
            tab = _alpha_table(blk[0], blk[1])
            v = int.from_bytes(blk[2:8], 'little')
            for k in range(16):
                band[k >> 2][bx * 4 + (k & 3)] = tab[(v >> (3 * k)) & 7]
        for r in range(4):
            rows.append(bytes(band[r]))
    return rows


def main():
    off, usz, csz, flg = load_table(VITA)[12]
    f = open(lnk_path(VITA), 'rb')
    f.seek(off)
    d = _inflate(f.read(csz), usz)
    f.close()
    print("G1T %d 字节" % len(d))
    for i in range(3):
        t = decode_tex(d, i)
        print("  纹理%d type=0x%02X mips=%d %dx%d data@0x%X platform=%d" %
              (i, t['type'], t['mipmaps'], t['width'], t['height'], t['data_pos'], t['platform']))
    t = decode_tex(d, 3)
    w, h = t['width'], t['height']
    nbytes = w * h  # 1 byte/px for DXT5
    raw = d[t['data_pos']:t['data_pos'] + nbytes]
    bwh = BWH.get(t['type'], 4)
    wb, hb = w // bwh, h // bwh
    k = int(math.log2(min(wb, hb)))
    print("页3: 块网格 %dx%d, morton 阶 k=%d" % (wb, hb, k))
    lin = morton_reverse(raw, wb, hb, k)
    rows = render_dxt5(lin, w, h)
    p = os.path.join(OUT, 'vis', 'decode_p3_morton.png')
    write_png(p, w, h, rows)
    ink = sum(1 for r in rows for v in r if v > 128)
    print("输出:", p, "墨点 %.2f%%" % (100.0 * ink / (w * h)))
    rows2 = [bytes(max(r[x * 2], r[x * 2 + 1]) for x in range(w // 2)) for r in rows[::2]]
    p2 = os.path.join(OUT, 'vis', 'decode_p3_morton_half.png')
    write_png(p2, w // 2, h // 2, rows2)
    print("缩小:", p2)


main()
