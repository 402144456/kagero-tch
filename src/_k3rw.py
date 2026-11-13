# -*- coding: utf-8 -*-
"""K300 归档（archive00.lnk）读写：验证块格式 + 追加式回写"""
import sys, os, struct, zlib
sys.path.insert(0, r"D:\金手指")
from _kit import VITA, lnk_path, load_table

CHUNK = 16384


def parse_entry(f, off, csz):
    """按 [u32 0x8000|clen][zlib][4字节对齐填充] 解析，返回 (解压数据, 块数)"""
    f.seek(off)
    b = f.read(csz)
    out = bytearray()
    i = 0
    n = 0
    while i + 4 <= len(b):
        m = struct.unpack_from('<I', b, i)[0]
        clen = m & 0x7FFF
        if (m & 0x8000) == 0 or clen == 0 or i + 4 + clen > len(b):
            return None, n
        d = zlib.decompressobj()
        chunk = d.decompress(b[i + 4:i + 4 + clen]) + d.flush()
        out += chunk
        n += 1
        i += 4 + clen
        while i % 16:         # 16 字节对齐
            i += 1
    return bytes(out), n


def verify(count=60):
    recs = load_table(VITA)
    f = open(lnk_path(VITA), 'rb')
    ok = bad = 0
    tested = 0
    for i, (off, usz, csz, flg) in enumerate(recs):
        if flg != 1 or usz == 0 or usz > 3_000_000 or csz == 0:
            continue
        if tested >= count:
            break
        tested += 1
        data, n = parse_entry(f, off, csz)
        if data is None:
            bad += 1
            continue
        if len(data) != usz:
            bad += 1
            print("  长度不符 rec%d: %d != %d (块数 %d)" % (i, len(data), usz, n))
            continue
        if n != (usz + CHUNK - 1) // CHUNK:
            bad += 1
            print("  块数不符 rec%d: %d != %d" % (i, n, (usz + CHUNK - 1) // CHUNK))
            continue
        ok += 1
    f.close()
    print("格式验证: 通过 %d, 失败 %d (共试 %d)" % (ok, bad, tested))
    return bad == 0


def pack_entry(data, level=6):
    """生成归档存储字节：分块压缩 + 4 字节对齐"""
    out = bytearray()
    for k in range(0, len(data), CHUNK):
        chunk = data[k:k + CHUNK]
        comp = zlib.compress(chunk, level)
        assert len(comp) < 0x8000, "压缩块过大"
        out += struct.pack('<I', 0x8000 | len(comp))
        out += comp
        while len(out) % 16:
            out += b'\x00'
    return bytes(out)


if __name__ == '__main__':
    verify()
