import sys, os, struct, json
sys.path.insert(0, r"D:\金手指")
os.environ.pop("ARCH_REF", None)
W = r"D:\金手指\_work"; BK = r"D:\金手指\_backup"
b = open(os.path.join(BK,"font565_bin.bin"),"rb").read()
mo = struct.unpack_from("<I", b, 0x0C)[0]
cp = struct.unpack_from("%dH" % ((len(b)-mo)//2), b, mo)
avail = lambda c: cp[ord(c)] != 0xFFFF
MAP = json.load(open(os.path.join(W,"s2t_out.json"), encoding="utf-8"))
need = set()
for t in MAP.values(): need.update(t)
import re
KANA = re.compile(u"[\u3040-\u30ff]")
# 繁体 -> 日文新字体 对照（覆盖常用差异字）
JP = {
 u"歷":u"歴", u"產":u"産", u"溫":u"温", u"淚":u"涙", u"渴":u"渇", u"涉":u"渉", u"污":u"汚",
 u"沉":u"沈", u"洼":u"窪", u"絕":u"絶", u"綁":u"縛", u"緣":u"縁", u"腳":u"脚", u"貓":u"猫",
 u"雞":u"鶏", u"狀":u"状", u"銳":u"鋭", u"錄":u"録", u"閱":u"閲", u"軀":u"躯", u"鄉":u"郷",
 u"虛":u"虚", u"薰":u"薫", u"蠅":u"蝿", u"豔":u"艶", u"蹟":u"跡", u"齋":u"斎", u"齡":u"齢",
 u"鬥":u"闘", u"鬪":u"闘", u"顛":u"顚", u"頻":u"頻", u"姬":u"姫", u"朵":u"朶",
 u"帳":u"帳", u"賬":u"帳", u"磚":u"磚", u"磚":u"硲", u"鉆":u"釬", u"鉻":u"銘", u"鏟":u"剗",
 u"鐮":u"鎌", u"阱":u"穽", u"霉":u"黴", u"頰":u"頬", u"頹":u"頽", u"骯":u"骯",
 u"鱷":u"鰐", u"獠":u"獠", u"誒":u"欸", u"謊":u"誑", u"趕":u"趕", u"趟":u"趟",
 u"蹭":u"蹭", u"蹺":u"蹻", u"詡":u"詡", u"茍":u"苟", u"茬":u"茌", u"萊":u"莱",
 u"啟":u"啓", u"彥":u"彦", u"妳":u"姉", u"婭":u"婭", u"屢":u"屡", u"巔":u"巓",
 u"巢":u"巣", u"帕":u"帕", u"拋":u"抛", u"撐":u"撑", u"攢":u"攅", u"曬":u"晒",
 u"棱":u"稜", u"榨":u"搾", u"槳":u"槳", u"漩":u"漩", u"烤":u"烤", u"焰":u"焔",
 u"燙":u"燙", u"獠":u"獠", u"甩":u"甩", u"痹":u"痺", u"癥":u"症", u"盔":u"盔",
 u"盯":u"盯", u"盼":u"盼", u"睜":u"睜", u"瞄":u"瞄", u"瞌":u"瞌", u"瞪":u"瞪",
 u"砰":u"砰", u"祂":u"祂", u"禱":u"祷", u"糕":u"糕", u"糗":u"糗", u"耍":u"耍",
 u"茍":u"苟", u"鉆":u"釬", u"銳":u"鋭",
}
sub = json.load(open(os.path.join(W,"subst.json"), encoding="utf-8")) if os.path.exists(os.path.join(W,"subst.json")) else {}
added = 0
for ch in sorted(need):
    if avail(ch) or ch in u"\r\n\t\x00 " or KANA.match(ch) or ch in sub:
        continue
    c = JP.get(ch)
    if c and avail(c):
        sub[ch] = c; added += 1
left = [ch for ch in sorted(need) if not avail(ch) and ch not in u"\r\n\t\x00 " and not KANA.match(ch) and ch not in sub]
json.dump(sub, open(os.path.join(W,"subst.json"),"w",encoding="utf-8"), ensure_ascii=False, indent=0)
rep = ["新增 %d, 总替换 %d" % (added, len(sub)), "仍缺 %d: %s" % (len(left), "".join(left))]
open(os.path.join(W,"subst.txt"),"w",encoding="utf-8").write("\n".join(rep)+"\n")
print("added %d total %d left %d" % (added, len(sub), len(left)))
