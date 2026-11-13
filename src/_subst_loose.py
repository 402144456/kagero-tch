import sys, os, glob, json
sys.path.insert(0, r"D:\金手指")
os.environ.pop("ARCH_REF", None)
from _mespatch import parse_slots, patch_mes
SUB = json.load(open(os.path.join(r"D:\金手指\_work","subst.json"), encoding="utf-8"))
root = r"C:\Users\qiu40\AppData\Roaming\Vita3K\Vita3K\ux0\app\PCSG00565\FILE_NGP\LANG_JP\STRING"
ch = 0
for p in sorted(glob.glob(os.path.join(root, "*.BIN"))):
    d = open(p, "rb").read()
    slots = parse_slots(d)
    if slots is None: continue
    reps = {}; any_ = False
    for si, sl in enumerate(slots):
        if not sl["strs"]: continue
        lst = []; c = False
        for (a, s, b) in sl["strs"]:
            t = "".join(SUB.get(x, x) for x in s)
            if t != s: lst.append(t); c = True
            else: lst.append(None)
        if c: reps[si] = lst; any_ = True
    if any_:
        nd, ov = patch_mes(d, reps)
        if nd and nd != d:
            open(p, "wb").write(nd); ch += 1
print("散装替换文件数", ch)
