# -*- coding: utf-8 -*-
"""原地改写式 MES 回填：完全保留原文件的偏移表 / 槽边界 / 文件长度
   - 每条字符串写入自己的位置；剩余空间补 0
   - 新串装不下则保留原文（并计数）
"""
import sys, os, struct
sys.path.insert(0, r"D:\金手指")


def parse_slots(d):
    """返回 [{ 'off':槽起点, 'strs':[(abs_pos, s)] }...]"""
    n = struct.unpack_from('<I', d, 0)[0]
    if n > 16:
        return None
    offs = list(struct.unpack_from('<%dI' % n, d, 4))
    slots = []
    for o in offs:
        if o + 4 > len(d):
            slots.append({'off': o, 'strs': [], 'cnt': 0})
            continue
        cnt = struct.unpack_from('<I', d, o)[0]
        if cnt == 0 or o + 8 + cnt * 4 > len(d):
            slots.append({'off': o, 'strs': [], 'cnt': 0})
            continue
        toff = list(struct.unpack_from('<%dI' % cnt, d, o + 4))
        strs = []
        for t in toff:
            p = o + t
            e = p
            while e + 1 < len(d) and d[e:e + 2] != b'\x00\x00':
                e += 2
            strs.append((p, d[p:e].decode('utf-16-le', 'ignore'), e + 2))
        slots.append({'off': o, 'strs': strs, 'cnt': cnt})
    return slots


def slot_limits(d, slots):
    """每个槽的可用结束位置 = 下一个槽起点（或文件末尾）"""
    offs = sorted(set(s['off'] for s in slots))
    limit = {}
    for i, o in enumerate(offs):
        limit[o] = offs[i + 1] if i + 1 < len(offs) else len(d)
    return limit


def patch_mes(d, replacements):
    """replacements: {slot_idx: [str|None,...]}；返回 (新bytes, 未放下条数)"""
    slots = parse_slots(d)
    if slots is None:
        return d, -1
    lim = slot_limits(d, slots)
    out = bytearray(d)
    overflow = 0
    for si, sl in enumerate(slots):
        rep = (replacements or {}).get(si)
        if not rep or not sl['strs']:
            continue
        n = len(sl['strs'])
        for i, (p, cur, nullend) in enumerate(sl['strs']):
            if i >= len(rep) or rep[i] is None:
                continue
            nxt = sl['strs'][i + 1][0] if i + 1 < n else lim[sl['off']]
            avail = nxt - p
            if avail <= 0:
                overflow += 1
                continue
            b = rep[i].encode('utf-16-le') + b'\x00\x00'
            if len(b) > avail:
                overflow += 1
                continue
            out[p:p + avail] = b + b'\x00' * (avail - len(b))
    return bytes(out), overflow


if __name__ == '__main__':
    # 自检：空回填必须与原文逐字节相同
    import sys
    sys.path.insert(0, r"D:\金手指")
    from _kit import VITA, names, load_table, lnk_path
    from _kit import _inflate
    nm = names(VITA)
    recs = load_table(VITA)
    f = open(lnk_path(VITA), 'rb')
    same = diff = 0
    for i, n in enumerate(nm):
        if '/STRING/MES_' not in n.upper():
            continue
        off, usz, csz, flg = recs[i - 1]
        f.seek(off)
        orig = _inflate(f.read(csz), usz)
        new, ov = patch_mes(orig, {})
        if new == orig:
            same += 1
        else:
            diff += 1
    f.close()
    print("原地改写自检：一致 %d / 不一致 %d" % (same, diff))
