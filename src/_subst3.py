import sys, os, struct, json, re
sys.path.insert(0, r"D:\金手指")
os.environ.pop("ARCH_REF", None)
W = r"D:\金手指\_work"; BK = r"D:\金手指\_backup"
b = open(os.path.join(BK,"font565_bin.bin"),"rb").read()
mo = struct.unpack_from("<I", b, 0x0C)[0]
cp = struct.unpack_from("%dH" % ((len(b)-mo)//2), b, mo)
avail = lambda c: cp[ord(c)] != 0xFFFF
JP2 = {
 u"值":u"値", u"擊":u"撃", u"歲":u"歳", u"查":u"査", u"歧":u"岐", u"戶":u"戸",
 u"揭":u"掲", u"剝":u"剥", u"凈":u"浄", u"瘦":u"痩", u"仿":u"倣", u"丟":u"丟",
 u"么":u"麼", u"墊":u"畳", u"孽":u"孽", u"姪":u"姪", u"妮":u"妮", u"妒":u"妬",
 u"搶":u"搶", u"撿":u"倹", u"擴":u"拡", u"擄":u"虜", u"擋":u"当", u"攢":u"攅",
 u"棵":u"棵", u"橫":u"横", u"槳":u"槳", u"涂":u"塗", u"焰":u"焔", u"燙":u"燙",
 u"盯":u"盯", u"盼":u"盼", u"睜":u"睜", u"瞄":u"瞄", u"瞪":u"瞠", u"砰":u"砰",
 u"祂":u"祂", u"糕":u"餻", u"糗":u"糗", u"耍":u"耍", u"捏":u"捏", u"拈":u"拈",
 u"哼":u"哼", u"唉":u"唉", u"哪":u"那", u"唬":u"嚇", u"啦":u"啦", u"啪":u"啪",
 u"喂":u"喂", u"喲":u"よう", u"嗦":u"嗦", u"嘰":u"嘰", u"嘻":u"嘻", u"噥":u"噥",
 u"噼":u"劈", u"囊":u"嚢", u"囪":u"窻", u"圾":u"圾", u"塌":u"塌", u"卡":u"卡",
 u"另":u"別", u"叻":u"叻", u"吞":u"呑", u"吱":u"吱", u"吵":u"吵", u"呃":u"呃",
 u"呋":u"呋", u"咕":u"姑", u"咿":u"咿", u"哎":u"哎", u"囉":u"囉", u"嘞":u"勒",
 u"擄":u"虜", u"掙":u"挣", u"搞":u"搞", u"撇":u"撇", u"撞":u"衝", u"捅":u"突",
 u"挖":u"掘", u"拴":u"縛", u"拼":u"拼", u"扔":u"投", u"扳":u"扳", u"拖":u"引",
 u"殺":u"殺", u"毯":u"毯", u"氟":u"氟", u"涯":u"涯", u"癢":u"痒", u"灑":u"洒",
 u"磚":u"磚", u"碴":u"碴", u"艙":u"艙", u"莽":u"莽", u"蘑菇":u"茸",
}
sub = json.load(open(os.path.join(W,"subst.json"), encoding="utf-8"))
added = 0
for ch, c in JP2.items():
    if len(ch) == 1 and not avail(ch) and ch not in sub:
        if c and len(c) == 1 and avail(c):
            sub[ch] = c; added += 1
# 特殊：中点、全角空格
if not avail(u"·"):
    sub[u"·"] = u"・" if avail(u"・") else u"・"
if not avail(u"\u3000"):
    sub[u"\u3000"] = u" "
json.dump(sub, open(os.path.join(W,"subst.json"),"w",encoding="utf-8"), ensure_ascii=False, indent=0)
MAP = json.load(open(os.path.join(W,"s2t_out.json"), encoding="utf-8"))
need = set()
for t in MAP.values(): need.update(t)
KANA = re.compile(u"[\u3040-\u30ff]")
left = [ch for ch in sorted(need) if not avail(ch) and ch not in u"\r\n\t\x00 " and not KANA.match(ch) and ch not in sub]
print("added %d total %d left %d" % (added, len(sub), len(left)))
open(os.path.join(W,"subst_left.txt"),"w",encoding="utf-8").write("".join(left)+"\n")
