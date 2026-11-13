import sys, os, struct, json, re
sys.path.insert(0, r"D:\金手指")
os.environ.pop("ARCH_REF", None)
W = r"D:\金手指\_work"; BK = r"D:\金手指\_backup"
b = open(os.path.join(BK,"font565_bin.bin"),"rb").read()
mo = struct.unpack_from("<I", b, 0x0C)[0]
cp = struct.unpack_from("%dH" % ((len(b)-mo)//2), b, mo)
avail = lambda c: cp[ord(c)] != 0xFFFF
W3 = {
 u"偷":u"盗", u"傻":u"愚", u"您":u"汝", u"懂":u"解", u"搞":u"作", u"撐":u"支",
 u"棵":u"株", u"烤":u"焼", u"燙":u"熱", u"盯":u"視", u"盼":u"望", u"睜":u"開",
 u"瞌":u"眠", u"砰":u"轟", u"耍":u"弄", u"趕":u"追", u"趟":u"度", u"蹭":u"擦",
 u"骯":u"汚", u"孽":u"罪", u"帕":u"巾", u"拼":u"併", u"扳":u"引", u"甩":u"振",
 u"卡":u"札", u"妮":u"嬢", u"婭":u"亞", u"獠":u"猟", u"盔":u"具", u"糕":u"餻",
 u"糗":u"醜", u"茬":u"茌", u"詡":u"誇", u"鉆":u"釬", u"鏟":u"剗", u"蹺":u"蹻",
 u"囪":u"窻", u"祂":u"神", u"叻":u"助", u"吱":u"吱", u"吵":u"騒", u"呃":u"噁",
 u"呋":u"咈", u"咿":u"咀", u"哎":u"欸", u"哼":u"呟", u"唉":u"噯", u"啦":u"了",
 u"啪":u"拍", u"啰":u"囉", u"喂":u"呼", u"喲":u"唷", u"嗦":u"唆", u"嘰":u"嘰",
 u"嘻":u"喜", u"噥":u"噥", u"丟":u"失", u"丫":u"亞", u"乒":u"兵", u"乓":u"兵",
 u"伙":u"伴", u"僨":u"僨", u"剁":u"刻", u"剮":u"剮", u"圾":u"芥", u"塌":u"崩",
 u"撇":u"捨", u"柜":u"櫃",
}
sub = json.load(open(os.path.join(W,"subst.json"), encoding="utf-8"))
added = 0
for ch, c in W3.items():
    if not avail(ch) and ch not in sub and avail(c):
        sub[ch] = c; added += 1
json.dump(sub, open(os.path.join(W,"subst.json"),"w",encoding="utf-8"), ensure_ascii=False, indent=0)
MAP = json.load(open(os.path.join(W,"s2t_out.json"), encoding="utf-8"))
need = set()
for t in MAP.values(): need.update(t)
KANA = re.compile(u"[\u3040-\u30ff]")
left = [ch for ch in sorted(need) if not avail(ch) and ch not in u"\r\n\t\x00 " and not KANA.match(ch) and ch not in sub]
print("added %d total %d left %d" % (added, len(sub), len(left)))
open(os.path.join(W,"subst_left.txt"),"w",encoding="utf-8").write("".join(left)+"\n")
