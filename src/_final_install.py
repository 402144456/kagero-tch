# -*- coding: utf-8 -*-
"""最终安装器：按「内容特征」识别条目并替换，彻底绕开名字↔记录映射问题
   1) GT1G 8.4MB 图集 -> 304 的图集
   2) 189952 字节的字库 .BIN -> 合并字库
   3) 可解析的 MES -> 原地改写中文（304 民间汉化章节优先，其次机翻）
   三个归档（archive00 / ARCHIVE/archive001 / archive002）都处理
"""
import sys, os, struct, csv, shutil, collections, json
import re as _re
_KANA = _re.compile('[\u3040-\u30ff]')
sys.path.insert(0, r"D:\金手指")
os.environ.setdefault('ARCH_REF', r"D:\金手指\_backup\archive00_orig.lnk")
from _kit import VITA, REF304, load_table, lnk_path, names
from _kit import _inflate
from _k3rw import pack_entry
from _mespatch import parse_slots, patch_mes

NGP = os.environ.get('TARGET_NGP') or os.path.join(VITA, "FILE_NGP")
ARC = os.path.join(NGP, "ARCHIVE")
BAK = r"D:\金手指\_backup"
BUILD_FONT = os.path.join(r"D:\金手指\_build\FILE_NGP\LANG_JP")
ALIGN = 0x800
NOFONT = os.environ.get('NO_FONT_REPLACE') == '1'

FONT_G1T = os.path.join(BUILD_FONT, 'FONT_TSUKUBRDGOTHICSTD_D.G1T')
FONT_BIN = os.environ.get('FONT_BIN_OVERRIDE') or os.path.join(BUILD_FONT, 'FONT_TSUKUBRDGOTHICSTD_D.BIN')


# ---------- 繁体转换 ----------
TRAD = os.environ.get('TRAD') == '1'
_TRAD_MAP = {}
_TRAD_CHAR = {}
def _load_trad():
    global _TRAD_MAP, _TRAD_CHAR
    if _TRAD_MAP:
        return
    pth = os.path.join(r"D:\金手指\_work", 's2t_out.json')
    if os.path.exists(pth):
        _TRAD_MAP = json.load(open(pth, encoding='utf-8'))
        for k, v in _TRAD_MAP.items():
            if len(k) == len(v):
                for a, b in zip(k, v):
                    if a != b:
                        _TRAD_CHAR[a] = b
        print("繁体表: 整句 %d 条, 单字 %d 条" % (len(_TRAD_MAP), len(_TRAD_CHAR)))


SUBST = os.environ.get('SUBST') == '1'
_SUBST_MAP = {}
def _load_subst():
    global _SUBST_MAP
    if _SUBST_MAP:
        return
    pth = os.path.join(r"D:\金手指\_work", 'subst.json')
    if os.path.exists(pth):
        _SUBST_MAP = json.load(open(pth, encoding='utf-8'))
        print("替换表 %d 条" % len(_SUBST_MAP))


# 繁体用字精修（简转繁的常见错字：游→遊、里→裡、后→後、于→於…）
_WORD_FIX = []
_WORD_FIX_LOADED = [False]
def _load_wordfix():
    if _WORD_FIX_LOADED[0]:
        return
    _WORD_FIX_LOADED[0] = True
    global _WORD_FIX
    pth = os.path.join(r"D:\金手指\_work", 'trad_fix.json')
    if os.path.exists(pth):
        raw = json.load(open(pth, encoding='utf-8'))
        _WORD_FIX = [(_re.compile(p), r) for p, r in raw]
        print("用字修正规则 %d 条" % len(_WORD_FIX))


def apply_wordfix(t):
    _load_wordfix()
    if not _WORD_FIX or not t:
        return t
    for rx, rep in _WORD_FIX:
        t = rx.sub(rep, t)
    return t


def to_trad(t):
    if not TRAD or not t:
        return t
    _load_trad()
    v = _TRAD_MAP.get(t)
    if not v:
        v = ''.join(_TRAD_CHAR.get(c, c) for c in t)
    if SUBST:
        _load_subst()
        v = ''.join(_SUBST_MAP.get(c, c) for c in v)
    return apply_wordfix(v)


# ---------- 资源 ----------
def load_tables():
    jp = list(csv.DictReader(open(r"D:\金手指\565_text_jp.csv", encoding='utf-8-sig')))
    zh = list(csv.DictReader(open(r"D:\金手指\565_text_zh_jp.csv", encoding='utf-8-sig')))
    zm = {(r['file'], r['id']): r['text'] for r in zh}
    m = {}
    for a in jp:
        t = zm.get((a['file'], a['id']), '').strip()
        if t:
            m[a['text']] = t
    extra = os.path.join(r"D:\金手指\_work", 'extra_zh.json')
    if os.path.exists(extra):
        ex = json.load(open(extra, encoding='utf-8'))
        n = 0
        for k, v in ex.items():
            if v and k not in m:
                m[k] = v
                n += 1
        print("补译词条: %d" % n)
    return m


def official_map():
    """304 民間漢化簡體：把 304 章節串與 565 章節串按序號配對，得到 日文->304 漢化中文
    （函式名 official_map 為歷史命名，PCSG00304 並非官方中文，而是民間漢化版）"""
    def get(gd, nmsub):
        nm = names(gd)
        for i, n in enumerate(nm):
            if n.upper().endswith(nmsub):
                off, usz, csz, flg = load_table(gd)[i - 1]
                f = open(lnk_path(gd), 'rb')
                f.seek(off)
                d = _inflate(f.read(csz), usz)
                f.close()
                return d
        return None

    m = {}
    for k in range(1, 14):
        a = get(REF304, '/MES_CHAPTER%d_JPN.BIN' % k)
        b = get(VITA, '/MES_CHAPTER%d_JPN.BIN' % k)
        if not a or not b:
            continue
        sa, sb = parse_slots(a), parse_slots(b)
        if sa is None or sb is None:
            continue
        la = next((s['strs'] for s in sa if s['strs']), [])
        lb = next((s['strs'] for s in sb if s['strs']), [])
        if len(la) != len(lb):
            continue
        for (_, zh_t, _), (_, jp_t, _) in zip(la, lb):
            if jp_t and zh_t and jp_t != zh_t:
                m.setdefault(jp_t, zh_t)
    return m


def load_avail():
    s = set()
    for fn in ('FONT_TSUKUBRDGOTHICSTD_D.BIN', 'FONT_KAKUREISTD_M.BIN'):
        p = os.path.join(BUILD_FONT, fn)
        if not os.path.exists(p):
            continue
        d = open(p, 'rb').read()
        mo = struct.unpack_from('<I', d, 0x0C)[0]
        n = (len(d) - mo) // 2
        cp = struct.unpack_from('<%dH' % n, d, mo)
        s |= set(c for c, v in enumerate(cp) if v != 0xFFFF)
    return s


def sanitize(s, avail):
    out = []
    for ch in s:
        o = ord(ch)
        if o < 0x20 or ch == ' ' or o in avail:
            out.append(ch)
        else:
            out.append('\u25a1')
    return ''.join(out)


# ---------- 丢失符号回填（? -> ・ / ⇔ / ™）----------
# 翻译源（304 简体 / 机翻表）会把「・」「⇔」「™」写成半角「?」，
# 结果游戏里显示成「戰鬥?垂直」「【職業順序】?登場順序」「YouTube?」。
# 这三个符号原版字库都有（U+30FB=0x189 / U+21D4=0x103 / U+2122=0x1CB9），
# 所以不需要异体字替换，按日文原文把它们补回去即可。
# 判定用 JP 原串：JP 有符号、CN 里该符号变少、且 CN 有「?」才动手 —— 不会误伤正常问号。
GLYPH_SYMS = '\u30fb\u21d4\u2122'         # ・ ⇔ ™
_qstats = collections.Counter()


def backfill_lost_symbols(jp, cn):
    """把译文里被写成 '?' 的 ・/⇔/™ 按日文原串补回；长度不变（1 字符换 1 字符）"""
    if not jp or not cn or '?' not in cn:
        return cn
    seq = [c for c in jp if c in GLYPH_SYMS]
    if not seq:
        return cn
    have = collections.Counter(c for c in cn if c in GLYPH_SYMS)
    todo = []
    for c in seq:                      # 按 JP 出现顺序，扣掉译文里已经有的
        if have[c] > 0:
            have[c] -= 1
        else:
            todo.append(c)
    if not todo:
        return cn
    out = []
    k = 0
    for ch in cn:                      # 从左到右填进 '?' 的位置
        if ch == '?' and k < len(todo):
            out.append(todo[k])
            k += 1
        else:
            out.append(ch)
    _qstats['filled'] += k
    if k < len(todo):
        _qstats['unplaced'] += len(todo) - k
    return ''.join(out)


# ---------- 归档 ----------
def arch_table(path):
    h = open(path, 'rb').read(0x40)
    n = struct.unpack_from('<I', h, 8)[0]
    f = open(path, 'rb')
    f.seek(0x40)
    t = f.read(n * 0x20)
    f.close()
    return h, n, [struct.unpack_from('<4Q', t, i * 0x20) for i in range(n)]


def rebuild(path, recs, repl):
    h = open(path, 'rb').read(0x40)
    n = len(recs)
    tbl = bytearray(open(path, 'rb').read()[0x40:0x40 + n * 0x20])
    src = open(path, 'rb')
    table_end = 0x40 + n * 0x20
    data_start = min((r[0] for r in recs if r[2]), default=table_end)
    prefix = b''
    if data_start > table_end:
        src.seek(table_end)
        prefix = src.read(data_start - table_end)
    tmp = path + '.new'
    out = open(tmp, 'wb')
    out.write(h)
    out.write(bytes(tbl))
    out.write(prefix)
    pos = max(data_start, table_end + len(prefix))
    for idx in range(n):
        off, usz, csz, flg = recs[idx]
        if idx in repl:
            data = repl[idx]
            blob = pack_entry(data)
            usz2, csz2, flg2 = len(data), len(blob), 1
        elif usz == 0 or csz == 0:
            blob = b''
            usz2, csz2, flg2 = 0, 0, 0
        else:
            src.seek(off)
            blob = src.read(csz)
            usz2, csz2, flg2 = usz, csz, flg
        pad = 0
        while (pos + pad) % ALIGN:
            pad += 1
        if pad:
            out.write(b'\x00' * pad)
            pos += pad
        if blob:
            out.write(blob)
        struct.pack_into('<4Q', tbl, idx * 0x20, pos, usz2, csz2, flg2)
        pos += len(blob)
    size = pos
    while size % ALIGN:
        size += 1
    out.seek(0x40)
    out.write(bytes(tbl))
    out.seek(0x10)
    out.write(struct.pack('<I', size))
    out.truncate(size)
    out.close()
    src.close()
    shutil.move(tmp, path)
    return size


_out_fix = {}
def _load_outfix():
    global _out_fix
    if _out_fix: return
    pth = os.path.join(r"D:\金手指\_work", 'out_fix.json')
    if os.path.exists(pth):
        _out_fix = json.load(open(pth, encoding='utf-8'))
        print("输出修正表 %d 条" % len(_out_fix))


# ---------- UI 语言贴图汉化 ----------
FONT_UI = os.environ.get('FONT_UI') or r"C:\Windows\Fonts\msjhbd.ttc"
_ui_layers = {}
_ui_loaded = [False]
_UI_MAPS = {'a00': 'g1t_map_565.json', 'a01': 'g1t_map__001.json', 'a02': 'g1t_map__002.json'}
def _load_ui():
    if _ui_loaded[0]:
        return
    _ui_loaded[0] = True
    spec_p = os.path.join(r"D:\金手指\_work", 'ui_text.json')
    if not os.path.exists(spec_p):
        return
    spec = json.load(open(spec_p, encoding='utf-8'))
    for tag, fn in _UI_MAPS.items():
        mp = os.path.join(r"D:\金手指\_work", fn)
        if not os.path.exists(mp):
            continue
        m = json.load(open(mp, encoding='utf-8'))
        lut = {}
        for k, v in m.items():
            lut[os.path.basename(k).upper()] = v
        d = {}
        for name, sp in spec.items():
            rec = m.get(name.upper())
            if rec is None:
                rec = lut.get(os.path.basename(name).upper())
            if rec is None:
                continue
            d[rec] = {int(k): v for k, v in sp.items()}
        if d:
            _ui_layers[tag] = d
    print("UI 贴图规格: %s" % ", ".join("%s %d 个资源" % (k, len(v)) for k, v in sorted(_ui_layers.items())))


def _core_bbox(rows, w, h):
    xs = []
    ys = []
    for y in range(h):
        base = y * w
        for x in range(w):
            if rows[base + x][3] > 200:
                xs.append(x)
                ys.append(y)
    if not xs:
        return None
    return (min(xs), min(ys), max(xs), max(ys))


def _style_colors(rows, w, h):
    """从原图取主色：核心(高alpha)与影子(低alpha)各自的平均 RGB"""
    cr = cg = cb = cn = 0
    gr = gg = gb = gn = 0
    for i, (r, g, b, a) in enumerate(rows):
        if a >= 240:
            cr += r; cg += g; cb += b; cn += 1
        elif 24 <= a < 96:
            gr += r; gg += g; gb += b; gn += 1
    core = (cr // cn, cg // cn, cb // cn) if cn else (247, 247, 247)
    glow = (gr // gn, gg // gn, gb // gn) if gn else (122, 122, 122)
    return core, glow


def rewrite_ui_tex(data, spec, rec=0):
    from _g1t_edit import g1t_header, decode_tex, replace_texture_pixels
    import _ui_render as R
    h = g1t_header(data)
    out = data
    done = 0
    for i, item in sorted(spec.items()):
        if not item or i < 0 or i >= h['nb']:
            continue
        t, rows = decode_tex(data, h, i)
        if rows is None:
            print("  !! rec%d tex%d 数据不足，跳过" % (rec, i))
            continue
        if isinstance(item, dict):
            text = item.get('text')
            box = item.get('box')
            if not text or not box:
                continue
            new = R.draw_box(rows, t['w'], t['h'], box, text, path=FONT_UI,
                             opaque=item.get('opaque'), cols=item.get('cols', 4),
                             gh=item.get('gh'))
        else:
            new = R.render_whole(rows, t['w'], t['h'], item, path=FONT_UI)
            if new is None:
                print("  !! rec%d tex%d 原图全透明，跳过" % (rec, i))
                continue
        out = replace_texture_pixels(out, t, new)
        done += 1
    if done:
        print("    UI 贴图 rec%d: 重绘 %d 张 (%s)" % (
            rec, done, ", ".join(str(k) for k in sorted(spec))))
    return out if done else None


def apply_watermark(data, spec, rec=0, tag=''):
    """把授权水印烙到指定贴图角上；spec={"tex":3,"xy":[x,y],"size":30,"alpha":175,"text":...}"""
    from _g1t_edit import g1t_header, decode_tex, replace_texture_pixels
    import _watermark as WM
    h = g1t_header(data)
    i = int(spec.get('tex', 0))
    if i < 0 or i >= h['nb'] or not spec.get('text'):
        return None
    t, rows = decode_tex(data, h, i)
    if rows is None:
        return None
    new = WM.stamp(rows, t['w'], t['h'], spec['text'], spec.get('xy', [t['w'] - 10, t['h'] - 10]),
                   size=int(spec.get('size', 30)), alpha=int(spec.get('alpha', 170)),
                   stroke=int(spec.get('stroke', 2)),
                   color=tuple(spec.get('color', [255, 255, 255])),
                   path=FONT_UI)
    print("    水印 rec%d %s tex%d: %r" % (rec, os.path.basename(tag), i, spec['text']))
    return replace_texture_pixels(data, t, new)


_wm_layers = {}
_wm_loaded = [False]
def _load_watermark():
    if _wm_loaded[0]:
        return
    _wm_loaded[0] = True
    p = os.path.join(r"D:\金手指\_work", 'watermark.json')
    if not os.path.exists(p):
        return
    spec = json.load(open(p, encoding='utf-8'))
    for tag, fn in _UI_MAPS.items():
        mp = os.path.join(r"D:\金手指\_work", fn)
        if not os.path.exists(mp):
            continue
        m = json.load(open(mp, encoding='utf-8'))
        lut = {}
        for k, v in m.items():
            lut[os.path.basename(k).upper()] = v
        d = {}
        for name, sp in spec.items():
            rec = m.get(name.upper()) or lut.get(os.path.basename(name).upper())
            if rec is not None:
                d[rec] = sp
        if d:
            _wm_layers[tag] = d
    print("水印规格: %s" % ", ".join("%s %d 处" % (k, len(v)) for k, v in sorted(_wm_layers.items())))


_raw_layers = {}
_raw_loaded = [False]
def _load_raw():
    """原样直出：某些贴图必须逐位元组用指定文件（例如已经确认好的 v1.4 标题贴图），不再重绘"""
    if _raw_loaded[0]:
        return
    _raw_loaded[0] = True
    p = os.path.join(r"D:\金手指\_work", 'raw_tex.json')
    if not os.path.exists(p):
        return
    spec = json.load(open(p, encoding='utf-8'))
    for tag, fn in _UI_MAPS.items():
        mp = os.path.join(r"D:\金手指\_work", fn)
        if not os.path.exists(mp):
            continue
        m = json.load(open(mp, encoding='utf-8'))
        lut = {}
        for k, v in m.items():
            lut[os.path.basename(k).upper()] = v
        d = {}
        for name, src in spec.items():
            rec = m.get(name.upper()) or lut.get(os.path.basename(name).upper())
            fp = os.path.join(r"D:\金手指\_work", src)
            if rec is not None and os.path.exists(fp):
                d[rec] = open(fp, 'rb').read()
        if d:
            _raw_layers[tag] = d
    print("原样直出: %s" % ", ".join("%s %d 处" % (k, len(v)) for k, v in sorted(_raw_layers.items())))


_short_zh = {}
def _load_short():
    global _short_zh
    if _short_zh: return
    pth = os.path.join(r"D:\金手指\_work", 'short_zh.json')
    if os.path.exists(pth):
        _short_zh = json.load(open(pth, encoding='utf-8'))
        print("短译表 %d 条" % len(_short_zh))


def translate_mes(data, jp2zh, official, avail, stats):
    slots = parse_slots(data)
    if slots is None:
        return None
    _tot = 0
    _hit = 0
    for _sl in slots:
        for _t in _sl['strs']:
            _s = _t[1]
            if _s.strip():
                _tot += 1
                if _KANA.search(_s):
                    _hit += 1
    # 只处理「含假名」的条目：纯 ASCII/多语言英文表、BE 表（解出来是乱码，不含假名）都跳过
    # 说明：以前用「假名占比≥10%」当闸门，导致 credits 这类以人名为主的文件被整包跳过；改成只看有没有假名
    if _tot == 0 or _hit == 0:
        stats['nontext_skipped'] += 1
        return None
    reps = {}
    for si, sl in enumerate(slots):
        if not sl['strs']:
            continue
        lst = []
        any_ = False
        for (p, s, e) in sl['strs']:
            t = official.get(s) or jp2zh.get(s)
            if t:
                _load_short()
                if s in _short_zh:
                    t = _short_zh[s]
                t = to_trad(t)
                t = t.replace('\u3000', ' ').replace('\u00a0', ' ')
                _load_outfix()
                for _k, _v in _out_fix.items():
                    if _k in t:
                        t = t.replace(_k, _v)
                lst.append(sanitize(backfill_lost_symbols(s, t), avail))
                any_ = True
                stats['hits'] += 1
            else:
                lst.append(None)
        if any_:
            reps[si] = lst
    if not reps:
        return None
    nd, ov = patch_mes(data, reps)
    stats['overflow'] += max(ov, 0)
    stats['files'] += 1
    return nd


def main():
    jp2zh = load_tables()
    official = official_map()
    avail = load_avail()
    print("机翻词条 %d, 304汉化章节词条 %d, 可用字形 %d" % (len(jp2zh), len(official), len(avail)))
    g1t = open(FONT_G1T, 'rb').read()
    fbin = open(FONT_BIN, 'rb').read()
    print("字体: G1T %d 字节, BIN %d 字节" % (len(g1t), len(fbin)))

    # 先把三个归档还原成原始状态，再各自原地打补丁（避免自污染）
    ref00 = os.environ.get('ARCH_REF') or os.path.join(BAK, 'archive00_orig.lnk')
    game00 = os.path.join(NGP, 'archive00.lnk')
    shutil.copy2(ref00, game00)
    print("archive00 已从原始参考复位:", os.path.getsize(game00))
    for nmv in ('archive001.lnk', 'archive002.lnk'):
        src = os.path.join(BAK, nmv)
        if os.path.exists(src):
            shutil.copy2(src, os.path.join(ARC, nmv))
            print("%s 已从备份复位: %d" % (nmv, os.path.getsize(os.path.join(ARC, nmv))))

    for layer, path in (('a00', game00),
                        ('a01', os.path.join(ARC, 'archive001.lnk')),
                        ('a02', os.path.join(ARC, 'archive002.lnk'))):
        if not os.path.exists(path):
            continue
        h, n, recs = arch_table(path)
        f = open(path, 'rb')
        repl = {}
        stats = collections.Counter()
        kinds = collections.Counter()
        for idx in range(n):
            off, usz, csz, flg = recs[idx]
            if usz == 0 or csz == 0:
                continue
            f.seek(off)
            data = _inflate(f.read(csz), usz)
            if len(data) != usz:
                continue
            if NOFONT:
                pass
            elif data[:4] == b'GT1G' and len(data) == 8388860:
                repl[idx] = g1t
                kinds['G1T'] += 1
                continue
            if os.environ.get('WHITE_KAKU') == '1' and len(data) == 262200 and data[:4] == b'GT1G':
                import struct as _st
                nb = _st.unpack_from('<I', data, 0x10)[0]
                hdr = _st.unpack_from('<I', data, 0x0C)[0]
                d2 = bytearray(data)
                offs = _st.unpack_from('<%dI' % nb, d2, hdr)
                for i2 in range(nb):
                    pos = hdr + offs[i2]
                    b = d2[pos]
                    w = 1 << (d2[pos + 2] & 0x0F)
                    h2 = 1 << (d2[pos + 2] >> 4)
                    ds = _st.unpack_from('<I', d2, pos + 8)[0]
                    hs = 8 + (ds if ds in (0x0c, 0x10, 0x14) else 0)
                    st2 = pos + hs
                    d2[st2:st2 + w * h2] = b'\xff' * (w * h2)
                repl[idx] = bytes(d2)
                kinds['KAKU'] += 1
                continue
            if (not NOFONT) and len(data) == 189952 and data[:8] == b'\x03\x00\x00\x00\x10\x00\x00\x00':
                repl[idx] = fbin
                kinds['FONTBIN'] += 1
                continue
            _load_ui()
            _load_watermark()
            _load_raw()
            raw_here = _raw_layers.get(layer, {})
            if idx in raw_here and data[:4] == b'GT1G':
                repl[idx] = raw_here[idx]
                kinds['RAWTEX'] += 1
                continue
            spec_here = _ui_layers.get(layer, {})
            wm_here = _wm_layers.get(layer, {})
            if data[:4] == b'GT1G' and (idx in spec_here or idx in wm_here):
                nd = data
                if idx in spec_here:
                    nd = rewrite_ui_tex(nd, spec_here[idx], idx) or nd
                if idx in wm_here:
                    nd2 = apply_watermark(nd, wm_here[idx], idx, tag=path)
                    if nd2:
                        nd = nd2
                if nd != data:
                    repl[idx] = nd
                    kinds['UITEX'] += 1
                    continue
            if data[:4] in (b'\x03\x00\x00\x00', b'\x06\x00\x00\x00'):
                nd = translate_mes(data, jp2zh, official, avail, stats)
                if nd and nd != data:
                    repl[idx] = nd
                    kinds['MES'] += 1
        f.close()
        print("== %s: 条目 %d -> 替换 %s, 文本 %d 条, 装不下 %d"
              % (os.path.basename(path), n, dict(kinds), stats['hits'], stats['overflow']), flush=True)
        if repl:
            size = rebuild(path, recs, repl)
            print("   重建 -> %d 字节" % size, flush=True)

    if _qstats['filled'] or _qstats['unplaced']:
        print("丢失符号回填: 补回 %d 处 (・/⇔/™), 无处可填 %d 处"
              % (_qstats['filled'], _qstats['unplaced']), flush=True)


if __name__ == '__main__':
    main()
