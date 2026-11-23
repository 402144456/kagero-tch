# -*- coding: utf-8 -*-
"""影牢 565 汉化通用工具箱：K300 归档解包 + 纯 Python PNG 输出"""
import struct, zlib, os, re

VITA = (os.environ.get('VITA_NGP')
        or next((p for p in (r"C:\Users\qiu40\AppData\Roaming\Vita3K\Vita3K\ux0\app\PCSG00565",
                             r"D:\Vita3K\Vita3K\ux0\app\PCSG00565")
                 if os.path.isdir(p)),
                r"D:\Vita3K\Vita3K\ux0\app\PCSG00565"))
REF304 = r"D:\影牢\PCSG00304"
OUT = r"D:\金手指\_work"


def lnk_path(gd):
    """ARCH_REF 环境变量存在时，仅对 VITA 目标生效，优先读该参考归档
       （保证 565 的构建永远基于原始数据，避免读到自己改过的游戏归档造成自污染）"""
    ref = os.environ.get('ARCH_REF')
    if ref and os.path.exists(ref) and os.path.normcase(gd) == os.path.normcase(VITA):
        return ref
    return os.path.join(gd, "FILE_NGP", "archive00.lnk")


def load_table(gd):
    p = lnk_path(gd)
    f = open(p, 'rb')
    hdr = f.read(0x40)
    n = struct.unpack_from('<I', hdr, 8)[0]
    f.seek(0x40)
    tbl = f.read(n * 0x20)
    recs = [struct.unpack_from('<4Q', tbl, i * 0x20) for i in range(n)]
    f.close()
    return recs


def _inflate(b, usz):
    out = bytearray()
    i = 0
    n = len(b)
    while i < n - 1 and len(out) < usz:
        if b[i] == 0x78 and b[i + 1] in (0x9c, 0x01, 0xda):
            dd = zlib.decompressobj()
            try:
                ch = dd.decompress(b[i:]) + dd.flush()
            except Exception:
                break
            if not ch:
                break
            out += ch
            i += (n - i - len(dd.unused_data))
        else:
            i += 1
    return bytes(out)


def extract_all(gd, want=None, verbose=False):
    """解出归档全部（或 want 指定索引集合）文件，返回 {idx: bytes}"""
    recs = load_table(gd)
    f = open(lnk_path(gd), 'rb')
    res = {}
    ids = range(len(recs)) if want is None else want
    for k in ids:
        off, usz, csz, flg = recs[k]
        f.seek(off)
        b = f.read(csz)
        d = _inflate(b, usz)
        if len(d) != usz:
            if verbose:
                print("  !! rec %d size mismatch %d/%d" % (k, len(d), usz))
            d = d
        res[k] = d
    f.close()
    return res


def peek_magic(gd, k):
    """只解第一条 16KB 块拿魔数，快"""
    recs = load_table(gd)
    off, usz, csz, flg = recs[k]
    f = open(lnk_path(gd), 'rb')
    f.seek(off)
    b = f.read(csz)
    f.close()
    d = _inflate(b, 64)
    return d[:8]


def names(gd):
    d = open(os.path.join(gd, "FILE_NGP", "lfm_order.bin"), 'rb').read()
    return [m.group().decode('ascii', 'ignore') for m in re.finditer(rb'/[ -~]{3,200}', d)]


# ---------------- PNG ----------------
def _chunk(t, d):
    return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)


def write_png(path, w, h, rows, ctype=0):
    """rows: list[bytes] 每行像素（8bit）"""
    raw = bytearray()
    for r in rows:
        raw.append(0)
        raw += r
    png = b'\x89PNG\r\n\x1a\n'
    png += _chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, ctype, 0, 0, 0))
    png += _chunk(b'IDAT', zlib.compress(bytes(raw), 6))
    png += _chunk(b'IEND', b'')
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
    open(path, 'wb').write(png)
    return path


def write_gray(path, w, h, data, stride=None):
    if stride is None:
        stride = w
    rows = [data[y * stride:y * stride + w] for y in range(h)]
    return write_png(path, w, h, rows)


def downscale_gray(src, w, h, f):
    """按整数因子 f 做最大值降采样"""
    ow, oh = w // f, h // f
    rows = []
    for y in range(oh):
        row = bytearray(ow)
        for yy in range(f):
            base = (y * f + yy) * w
            seg = src[base:base + w]
            for x in range(ow):
                m = max(seg[x * f:x * f + f])
                if m > row[x]:
                    row[x] = m
        rows.append(bytes(row))
    return ow, oh, rows
