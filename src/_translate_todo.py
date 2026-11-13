# -*- coding: utf-8 -*-
"""把 _work/todo_jp.csv 里未翻译的日文用 DeepSeek API 批量翻译，结果写回同文件 zh 列
   需要环境变量 DEEPSEEK_API_KEY
"""
import os, sys, csv, json, time, urllib.request

API = "https://api.deepseek.com/chat/completions"
KEY = os.environ.get("DEEPSEEK_API_KEY", "").strip()
SRC = r"D:\金手指\_work\todo_jp.csv"
OUT = r"D:\金手指\_work\extra_zh.json"

SYS = ("你是专业游戏本地化译者，把日文翻译成简体中文。游戏是 PS Vita《影牢 ～另一位公主～》"
       "(Deception IV)，光荣特库摩的黑暗幻想动作游戏，玩家扮演魔神之女布置陷阱处刑勇者。"
       "要求：1) 原样保留占位符与控制符（^ ~ % [ ] { } \\n、数字、[RT] 这类标签、@[pad:xxx] 按键提示、※、…）；"
       "2) 不要加解释、不要加引号；3) 译文简洁，适合游戏 UI；4) 人名/陷阱名沿用常见译法；"
       "5) 只输出 JSON 数组，条数与顺序与输入完全一致。")


def ask(texts):
    body = json.dumps({"model": "deepseek-chat",
                       "messages": [{"role": "system", "content": SYS},
                                    {"role": "user", "content": json.dumps(texts, ensure_ascii=False)}],
                       "temperature": 0.2, "max_tokens": 8192}).encode()
    req = urllib.request.Request(API, data=body,
                                 headers={"Content-Type": "application/json",
                                          "Authorization": "Bearer " + KEY})
    with urllib.request.urlopen(req, timeout=300) as r:
        out = json.loads(r.read().decode())["choices"][0]["message"]["content"].strip()
    if out.startswith("```"):
        out = out.split("```")[1]
        if out.startswith("json"):
            out = out[4:]
    arr = json.loads(out.strip())
    if len(arr) != len(texts):
        raise ValueError("长度不符 %d != %d" % (len(arr), len(texts)))
    return arr


def main():
    if not KEY:
        print("缺少环境变量 DEEPSEEK_API_KEY")
        return 1
    rows = list(csv.DictReader(open(SRC, encoding='utf-8-sig')))
    done = {}
    if os.path.exists(OUT):
        done = json.load(open(OUT, encoding='utf-8'))
    todo = [(r['id'], r['jp']) for r in rows if r['jp'] and r['jp'] not in done]
    print("待翻 %d 条（已有 %d 条）" % (len(todo), len(done)), flush=True)
    B = 20
    ok = err = 0
    for i in range(0, len(todo), B):
        batch = todo[i:i + B]
        try:
            res = ask([t for _, t in batch])
            for (idx, jp), zh in zip(batch, res):
                if zh and zh.strip():
                    done[jp] = zh.strip()
                    ok += 1
        except Exception as e:
            print("  批次 %d 失败: %s" % (i // B, e), flush=True)
            for idx, jp in batch:
                try:
                    done[jp] = ask([jp])[0].strip()
                    ok += 1
                except Exception:
                    err += 1
        json.dump(done, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
        if (i // B) % 5 == 0:
            print("  进度 %d/%d" % (i + len(batch), len(todo)), flush=True)
        time.sleep(0.3)
    print("完成: 新增 %d, 失败 %d, 总计 %d -> %s" % (ok, err, len(done), OUT))
    return 0


if __name__ == '__main__':
    sys.exit(main())
