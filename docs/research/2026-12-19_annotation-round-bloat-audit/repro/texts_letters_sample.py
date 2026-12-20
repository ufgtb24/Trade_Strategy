"""抽 36 处字母标记,看旁边那句自己写没写理由(人工看的,标注写死在 REASON 里)。只读。重跑给出同样的 36 处和合计。"""
import random, re, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from texts_ledger import FILES, STRIP, base
REASON = {"SKILL:20", "SKILL:117", "between-rounds:49", "between-rounds:81", "reading-feedback:49", "reading-feedback:84",
          "tool-bugs:23", "writing-app:21"}      # 句子里说了为什么的;其余是直接的做法或一条事实,没说为什么
items = []
for f in sorted(x for x in FILES if "/agents/" not in x):
    pass
fs = [FILES[0]] + sorted(x for x in FILES[1:] if "/agents/" not in x)
for f in fs:
    for i, l in enumerate(base(f).split("\n"), 1):
        for m in STRIP.finditer(l):
            s = STRIP.split(l[max(0, m.start() - 170):m.end()])
            items.append((f.split("/")[-1], i, m.group(), (s[-2] if len(s) > 1 else l).strip()[-150:]))
random.seed(1219)
n = 0
for name, i, g, s in sorted(random.sample(items, 36)):
    k = f"{name[:-3]}:{i}"
    n += k in REASON
    print(("写了理由" if k in REASON else "没写理由"), k, g, s)
print(f"共 {len(items)} 处标记;抽 36:写了理由 {n},没写 {36 - n}")
