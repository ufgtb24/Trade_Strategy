"""真实到达时刻上比几种排法。一次性研究脚本;从上次的 policy_sim.py 改,差别:多组日子、重并重测、两份测试抢机器、几个窗口。
时刻、每件查改多久、撞不撞文件:量的见 取证.md(带 e 的是估的)。python3 policy_sim2.py [--sens]
重测的规矩 rule:strict 现在的(内容变了就整套重测) / hit 只补两边都碰得到的页面测试(照 page_hits.json,每件真动到的文件挑的) / best 往好里算,只补 1 分钟全量。
2026-12-23 改过一处错:原来别的批一合,没测完的那批就换成一份重测的时长,等于把没做完的审查和测试白送了;现在审查没完的照常往下走,测到一半的才从头来。"""
import sys, os, json, statistics as st
HITS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "page_hits.json"), encoding="utf-8"))
FULL, PAGE = 1.1, 8.6                                    # 全量、整套页面测试各多少分(量的)
M = lambda s: int(s[:2]) * 60 + int(s[3:])
# 件: (说了要改, 查改分钟, 和谁撞同一个源文件)
DAYS = {
 "12-18 上午 9 件": {"A1":("10:44",8,""),"P1":("10:49",8,""),"A2":("10:58",5,""),"A3":("10:58",5,"A2"),"P1b":("11:16",2,"P1"),"P3":("11:41",2,"P1 P1b"),"P3b":("11:50",3,"P1 P1b P3"),"P5":("11:55",6,""),"P4":("12:12",8,"A1")},
 "12-19 凌晨 5 件": {"P6":("00:21",10,""),"A5":("00:32",8,""),"P7":("00:34",15,"A5"),"A6":("02:25",7,"A5 P7"),"A7":("02:47",9,"A5 P7 A6")},
 "12-20 上午 6 件": {"B1":("09:52",8,""),"B2":("10:01",26,""),"B3":("10:20",3,"B2"),"B2'":("10:33",1,"B2"),"B4":("10:43",10,"B2 B3 B2'"),"B5":("11:24",10,"")},
 "12-22 一天 7 件": {"C1":("01:44",4,""),"B3":("05:05",3,""),"B4":("05:05",10,"B3"),"B9":("05:05",4,""),"W3":("07:31",7,""),"C2":("08:58",20,"B3 B4"),"C3":("10:45",13,"B3 B4 C2")},
 "12-23 凌晨 4 件": {"D1":("03:05",13,""),"D2":("04:24",5,"D1"),"D3":("04:24",2,"D1 D2"),"D4":("04:39",15,"")},
}
BASE = dict(GAP=1.0, L=24, SHOW=5, REV=5.3, TK=1.0, rule="strict", OV=0.5, N=3, WAIT=20, K=1.0, PAIR=1.163, DT=0.1)
class Test:                                              # 先审查补改 rev 分(不占机器),再测 left 分;同时测几份,合起来只有一份的 PAIR 倍快
    def __init__(s, rev, left): s.rev, s.left = rev, left
def run(items, kind, **kw):
    hits = kw.get("hits") or next((HITS[d] for d, x in DAYS.items() if x is items), {}); page = lambda xs: any(hits.get(x["n"], {"pages": 1})["pages"] for x in xs); code = lambda xs: any(hits.get(x["n"], {"code": 1})["code"] for x in xs)
    """kind: line 一条线 / fan 一个窗口派代理并行、合成一批 / fanq 同 fan 但撞文件的等前一件换上 / each 各测各合 / wins 几个窗口;show1=改好一件就给他看一件"""
    p = {**BASE, **kw}; show1 = p.get("show1"); t0 = min(M(a) for a, *_ in items.values())
    it = {n: dict(n=n, a=(M(a) - t0) * p["GAP"], w=w * p["K"], c=set(c.split()), start=None, code=None, show=None, use=None, win=None) for n, (a, w, c) in items.items()}
    todo = sorted(it.values(), key=lambda x: x["a"]); t = 0.0; bs = []; calls = merges = tests = 0; wins = 1; pend = {}
    whole = lambda b: (FULL + PAGE * page(b["xs"])) * p["TK"]
    def fin(x): return x["code"] is not None and x["code"] <= t
    while any(x["use"] is None for x in todo) and t < 3000:
        for x in todo:                                   # 开工
            if x["start"] is not None or x["a"] > t: continue
            act = [y for y in todo if y["start"] is not None and not fin(y)]
            hit = [y for y in act if y["n"] in x["c"] or x["n"] in y["c"]]
            if kind == "line": ok, w = not act, 0
            elif kind == "fanq": ok, w = len(act) < p["N"] and not [y for y in todo if y["start"] is not None and y["use"] is None and (y["n"] in x["c"] or x["n"] in y["c"])], 0
            elif kind in ("fan", "each"): ok, w = not hit and len(act) < p["N"], 0
            else:
                if x["win"] is None:                     # 撞得上哪个还没合完的窗口就去哪个;都不撞,三个以内就新开
                    live = {}
                    for y in todo:
                        if y["win"] is not None and y["use"] is None: live.setdefault(y["win"], []).append(y)
                    same = [k for k, v in live.items() if any(y["n"] in x["c"] or x["n"] in y["c"] for y in v)]
                    if same: x["win"] = same[-1]
                    elif len(live) < p["N"]: x["win"] = next(i for i in range(9) if i not in live)
                    else: x["win"] = min(live, key=lambda k: len(live[k]))
                    wins = max(wins, len(set(live) | {x["win"]}))
                ok, w = not [y for y in act if y["win"] == x["win"]], x["win"]
            if ok: x["start"], x["win"] = t, w; x["code"] = t + x["w"] + (p["OV"] if kind in ("fanq", "each") or kind == "fan" and (act or not p.get("self1")) else 0)
        for w in {x["win"] for x in todo if x["win"] is not None}:       # 收批
            done = [x for x in todo if x["win"] == w and fin(x) and not any(x in b["xs"] for b in bs)]
            if show1:
                for x in done:
                    if x["show"] is None: x["show"] = max(t, x["code"]) + p["SHOW"]; calls += 1
            if not done: continue
            if kind == "each": groups = [[x] for x in done]
            else:
                busy = any(b["win"] == w and (b["test"] is None or b["test"].left > 0) for b in bs)
                more = any(x["a"] <= t and not fin(x) and (kind != "wins" or x["win"] in (None, w)) for x in todo)
                groups = [done] if not busy and (not more or t - min(x["code"] for x in done) >= p["WAIT"]) else []
            for g in groups:
                b = dict(xs=g, win=w, at=t + p["SHOW"], test=None, merged=None,
                         after=[c for c in bs if c["merged"] is None and (kind != "each" and c["win"] == w or kind == "each" and any(y["n"] in x["c"] or x["n"] in y["c"] for x in g for y in c["xs"]))])
                bs.append(b)
                if not show1:
                    calls += 1
                    for x in g: x["show"] = b["at"]
        for b in bs:                                     # 测;别的分支合过以后要重并重测
            if b["test"] is None and t >= b["at"]: b["test"] = Test(p["REV"], whole(b)); tests += page(b["xs"])
        for b in bs:
            if b["test"] and b["test"].rev > 0: b["test"].rev -= p["DT"]
        live = [b["test"] for b in bs if b["test"] and b["test"].rev <= 0 and b["test"].left > 0]
        for x in live: x.left -= p["DT"] * (1 if len(live) == 1 else p["PAIR"] / len(live))
        for b in bs:                                     # 合
            if b["merged"] is None and b["test"] and b["test"].left <= 0 and all(c["merged"] is not None for c in b["after"]) and t >= max(x["show"] for x in b["xs"]) + p["L"]:
                b["merged"] = t; merges += 1
                for x in b["xs"]: x["use"] = t
                for c in bs:
                    if c["merged"] is not None or b in c["after"] or not c["test"] or c["test"].rev > 0: continue        # 还没开测的,并进来一起测
                    if p["rule"] == "strict" or p["rule"] == "hit" and page(b["xs"]) and page(c["xs"]): c["test"].left = whole(c); tests += page(c["xs"])
                    elif p["rule"] == "best" or code(b["xs"]): c["test"].left = max(c["test"].left, 0) + FULL * p["TK"]
        t += p["DT"]
    avg = lambda k: sum(x[k] - x["a"] for x in todo) / len(todo)
    return dict(看=avg("show"), 用=avg("use"), 等开工=avg("start"), 最久等开工=max(x["start"] - x["a"] for x in todo), 等过5分=sum(x["start"] - x["a"] > 5 for x in todo), 叫=calls, 合=merges, 测=tests, 窗=wins, n=len(todo), batches=" | ".join("+".join(x["n"] for x in b["xs"]) for b in bs))
POL = [("一条线(现行规矩)", "line", {}), ("一条线,改好一件看一件", "line", dict(show1=1)), ("一个窗口派代理并行,合成一批测", "fan", {}), ("同上,改好一件看一件", "fan", dict(show1=1)), ("窗口自己改,手上有活才派代理", "fan", dict(self1=1)),
       ("并行,撞文件的等前一件换上", "fanq", {}), ("一个窗口并行,各自测各自合", "each", {}), ("几个窗口,各管一堆", "wins", {})]
def table(**kw):
    out = {}
    for name, k, x in POL:
        rs = [run(d, k, **{**x, **kw}) for d in DAYS.values()]; n = sum(r["n"] for r in rs)
        out[name] = {k2: sum(r[k2] * (r["n"] if k2 in ("看", "用", "等开工") else 1) for r in rs) / (n if k2 in ("看", "用", "等开工") else 1) for k2 in ("看", "用", "等开工", "叫", "合", "测")} | {"窗": max(r["窗"] for r in rs)}
    return out
if __name__ == "__main__":
    show = lambda r: f"能看 {r['看']:4.0f}  能用 {r['用']:4.0f}  其中等开工 {r['等开工']:4.1f}  叫他 {r['叫']:2.0f}  换上 {r['合']:2.0f}  大测试 {r['测']:2.0f}  窗口 {r['窗']}"
    for d, xs in DAYS.items():
        print("\n" + d)
        for name, k, x in POL: r = run(xs, k, **x); print(f"  {name:18}{show(r)}  {r['batches']}")
    n = sum(map(len, DAYS.values())); print(f"\n五段合计 {n} 件")
    for name, r in table().items(): print(f"  {name:18}{show(r)}")
    if "--sens" in sys.argv:
        print("\n改参数(能看/能用/叫/换上)")
        for lab, kw in [("他 2 分就回", dict(L=2)), ("他 150 分才回", dict(L=150)), ("查改快一倍", dict(K=.5)), ("查改慢一倍", dict(K=2)), ("查改慢三倍", dict(K=3)), ("测试快一倍", dict(TK=.5)), ("测试慢一倍", dict(TK=2)),
                        ("派代理不花时间", dict(OV=0)), ("派代理每件花 5 分", dict(OV=5)), ("给他看前 2 分", dict(SHOW=2)), ("给他看前 10 分", dict(SHOW=10)), ("同时最多 2 件", dict(N=2)), ("来得密一倍", dict(GAP=.5)), ("全攒着一起说", dict(GAP=0)), ("全攒着一起说、查改慢三倍", dict(GAP=0, K=3)), ("测试互不拖慢", dict(PAIR=99)), ("查改慢一倍、2 分就回", dict(K=2, L=2)), ("查改慢三倍、2 分就回、测试快一倍", dict(K=3, L=2, TK=.5))]:
            print(f"  {lab}: " + " ; ".join(f"{k[:12]} {r['看']:.0f}/{r['用']:.0f}/{r['叫']:.0f}/{r['合']:.0f}" for k, r in table(**kw).items()))
