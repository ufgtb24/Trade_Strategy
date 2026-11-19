"""一次性：按 concepts.md 第 3 节的 A～E 分层对口径，从 atoms.py 的拆分算计数（只算反馈 note，不含正样本 note）。

A = 已有特征不成立或不够。分两种口径：
  严格：原子直接说出或否定一个已有特征（w-pc-*）的名字或它在 mapping 里对到的属性；
  宽：原子和某个已有特征定义里的某一句相反（如特征「站上新平台」定义里的「稳定到一个……更高的价位」）。
B = 其余观察。C = 推断。D = 切法。E = 建议。定位另记。
"""
from collections import defaultdict
from atoms import A as ATOMS, NOTES

STRICT_A = {"3.1": "平台交界放量 w-pc-26", "7.2": "底部平稳 w-pc-8", "7.1": "底部平稳 w-pc-8（定义「股价基本保持水平」）"}
BROAD_A_EXTRA = {k: "站上新平台 w-pc-11（定义「稳定到一个……更高的价位」）" for k in ("1.1", "6.8", "7.13", "8.5", "9.1")}
OVERDONE = {"4.3", "6.4", "7.7"}   # B 里和已有特征同一个量、但嫌过头（放量 w-pc-19 / 平台交界放量 w-pc-26）

def stocks(note):
    return {p.split()[1] for p in NOTES[note][0]}

def layer(a, broad):
    if a[3] != "观察":
        return {"推断": "C", "切法": "D", "建议": "E", "定位": "定位"}[a[3]]
    if a[0] in STRICT_A or (broad and a[0] in BROAD_A_EXTRA):
        return "A"
    return "B"

fb = [a for a in ATOMS if a[1].startswith("N")]
for broad in (False, True):
    by = defaultdict(lambda: {"atoms": [], "stocks": set(), "places": set()})
    for a in fb:
        L = layer(a, broad)
        by[L]["atoms"].append(a[0]); by[L]["stocks"] |= stocks(a[1]); by[L]["places"] |= set(NOTES[a[1]][0])
    print("口径", "宽" if broad else "严格")
    for L in ("A", "B", "C", "D", "E", "定位"):
        d = by[L]
        print(f"  {L}: 原子 {len(d['atoms'])} {d['atoms']}  股票 {len(d['stocks'])} {sorted(d['stocks'])}  处 {len(d['places'])}")
print("B 里嫌已有特征过头的:", sorted(OVERDONE))
print("每份 note / 每处反馈的原子数（按 A～E + 定位，严格口径）:")
for note, (places, pins, seq) in NOTES.items():
    if not note.startswith("N"):
        continue
    cnt = defaultdict(int)
    for a in fb:
        if a[1] == note:
            cnt[layer(a, False)] += 1
    print(f"  {note} 处 {len(places)} 共 {sum(cnt.values())} 个:", dict(cnt))
