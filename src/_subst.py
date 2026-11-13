import sys, os, struct, json
sys.path.insert(0, r"D:\金手指")
os.environ.pop("ARCH_REF", None)
W = r"D:\金手指\_work"; BK = r"D:\金手指\_backup"
b = open(os.path.join(BK,"font565_bin.bin"),"rb").read()
mo = struct.unpack_from("<I", b, 0x0C)[0]
cp = struct.unpack_from("%dH" % ((len(b)-mo)//2), b, mo)
MAP = json.load(open(os.path.join(W,"s2t_out.json"), encoding="utf-8"))
need = set()
for t in MAP.values(): need.update(t)
avail = lambda c: cp[ord(c)] != 0xFFFF
# 候选替身（日文异体/近义）
CAND = {
 u"份": u"分", u"每": u"毎", u"晚": u"晩", u"步": u"歩", u"內": u"内", u"說": u"説",
 u"你": u"汝", u"她": u"他", u"吧": u"罷", u"嗎": u"?", u"啊": u"呀", u"嗯": u"唔",
 u"嘿": u"哈", u"噗": u"呼", u"噢": u"哦", u"哎": u"唉", u"咦": u"噫", u"呢": u"乎",
 u"喲": u"唷", u"嘞": u"勒", u"啥": u"甚", u"咱": u"我", u"咱": u"我",
 u"夠": u"足", u"幫": u"助", u"檔": u"當", u"查": u"查", u"脫": u"脱", u"眾": u"衆",
 u"黃": u"黄", u"趕": u"趕", u"躲": u"避", u"咱": u"我", u"姬": u"姫", u"辦": u"辨",
 u"另": u"别", u"餵": u"喂", u"垃": u"拉", u"圾": u"圾", u"圣": u"聖", u"噩": u"愕",
 u"夠": u"足", u"奶": u"乳", u"爸": u"父", u"媽": u"母", u"仔": u"子", u"拼": u"拼",
 u"扭": u"捩", u"扯": u"拉", u"摔": u"倒", u"砸": u"打", u"碰": u"觸", u"砍": u"切",
 u"拔": u"拔", u"踢": u"蹴", u"跑": u"走", u"躺": u"臥", u"趴": u"伏", u"踩": u"踏",
}
sub = {}
left = []
for ch in sorted(need):
    if avail(ch) or ch in u"\r\n\t\x00 ":
        continue
    c = CAND.get(ch)
    if c and avail(c):
        sub[ch] = c
    else:
        left.append(ch)
json.dump(sub, open(os.path.join(W,"subst.json"),"w",encoding="utf-8"), ensure_ascii=False, indent=0)
rep = ["替换 %d 个: %s" % (len(sub), " ".join("%s→%s" % (k,v) for k,v in sorted(sub.items()))),
       "", "仍缺 %d: %s" % (len(left), "".join(left))]
open(os.path.join(W,"subst.txt"),"w",encoding="utf-8").write("\n".join(rep)+"\n")
print("subst %d left %d" % (len(sub), len(left)))
