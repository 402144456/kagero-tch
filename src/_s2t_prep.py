# -*- coding: utf-8 -*-
"""收集所有中文字符串，供 Windows 简→繁转换，并统计字库覆盖"""
import sys, os, csv, json
sys.path.insert(0, r"D:\金手指")
os.environ.pop('ARCH_REF', None)
import _final_install as F

jp2zh = F.load_tables()
official = F.official_map()
vals = set(jp2zh.values()) | set(official.values())
vals = {v for v in vals if v and v.strip()}
print("唯一中文字符串 %d" % len(vals))
json.dump(sorted(vals), open(os.path.join(r"D:\金手指\_work", 's2t_in.json'), 'w', encoding='utf-8'),
          ensure_ascii=False)
# 字符集
chars = set()
for v in vals:
    chars.update(v)
print("不同字符 %d" % len(chars))
json.dump(sorted(chars), open(os.path.join(r"D:\金手指\_work", 's2t_chars.json'), 'w', encoding='utf-8'),
          ensure_ascii=False)
