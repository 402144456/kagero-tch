import sys, os, struct, json, re
sys.path.insert(0, r"D:\金手指")
os.environ.pop("ARCH_REF", None)
W = r"D:\金手指\_work"; BK = r"D:\金手指\_backup"
b = open(os.path.join(BK,"font565_bin.bin"),"rb").read()
mo = struct.unpack_from("<I", b, 0x0C)[0]
cp = struct.unpack_from("%dH" % ((len(b)-mo)//2), b, mo)
avail = lambda c: cp[ord(c)] != 0xFFFF
W4 = {u"僨":u"憤", u"剮":u"割", u"吱":u"咀", u"呃":u"噎", u"呋":u"咈", u"唉":u"噯",
      u"啰":u"囉", u"喲":u"唷", u"嘰":u"幾", u"噥":u"濃", u"囪":u"窓", u"掙":u"挣",
      u"槳":u"櫂", u"漩":u"旋", u"瞄":u"睨", u"糕":u"餻", u"茬":u"茌", u"蹺":u"蹻",
      u"鉆":u"釬", u"鏟":u"剗"}
sub = json.load(open(os.path.join(W,"subst.json"), encoding="utf-8"))
added = 0
for ch, c in W4.items():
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
