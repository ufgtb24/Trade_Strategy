"""真实各批从说了要改到换上,每一分钟花在哪。一批算一次。只读,一次性。"""
from items import I, T
B = [("B2", "B2"), ("B5", "B5"), ("B6-8", "B6-8"), ("C1", "C1"), ("B3,4,9", "B3,4,9"), ("W3", "W3"), ("C2", "C2"), ("C3", "C3"), ("D1", "D1"), ("D2+D3", "D2")]
K = ["等开工", "查和改", "审、试读、拍图", "测着、他也还没回", "只等测试", "只等他", "重并重测、等别的批"]
tot = dict.fromkeys(K, 0.0); g = lambda a, b: max(0.0, (b - a).total_seconds() / 60)
print("批 | " + " | ".join(K) + " | 合计")
for name, k in B:
    o, s, c, sh, te, ok, me, _ = I[k]; o, s, c, sh, te, ok, me = map(T, (o, s, c, sh, te, ok, me))
    if k == "D2": c = T("12-23 04:33:39")
    if k == "W3": sh, ok = te, te                       # 没有要看的,他先答应过
    if k == "B3,4,9": me = ok = T("12-22 07:50:45")   # 他 07:50 回的是要换样子,这批没单独换上;之后谈新样子、重做算 C2
    te2 = max(te, sh)
    v = [g(o, s), g(s, c), g(c, sh), g(sh, min(te2, ok)), g(ok, te2), g(te2, ok), g(max(ok, te2), me)]
    for a, b in zip(K, v): tot[a] += b
    print(name, "|", " | ".join(f"{x:.0f}" for x in v), "|", f"{sum(v):.0f}")
S = sum(tot.values()); print("合计", {k: f"{v:.0f} 分 {v/S*100:.0f}%" for k, v in tot.items()}, round(S))
M = S - tot["只等他"]; print("去掉只等他的,剩下", round(M), {k: f"{v/M*100:.0f}%" for k, v in tot.items() if k != "只等他"})
