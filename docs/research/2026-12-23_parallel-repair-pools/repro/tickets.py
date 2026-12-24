"""parallel-tickets 真实几次调度:每张票几时开出、几时认领、几时记完成;哪些是跑起来以后才加的;同时在做几张;合进调度分支几次。只读 git,一次性。"""
import subprocess, re, glob, os, statistics as st, datetime as dt, json
R = "/home/yu/PycharmProjects/Trade_Strategy"; TZ = dt.timezone(dt.timedelta(hours=-5))
g = lambda *a: subprocess.run(["git", "-C", R, *a], capture_output=True, text=True).stdout
EFF = ["annotation-path2-implementation", "feedback-atom-concept-implementation", "feature-unification-implementation", "e2e-suite", "feature-edit-complete", "skill-led-annotation-implementation", "page-header-redesign", "def-nearby-gray-disabled"]
f = lambda t: t and t.strftime("%m-%d %H:%M")
D = lambda c: dt.datetime.fromtimestamp(int(c), TZ)
ALL = {}
for e in EFF:
    out = []
    for p in sorted(glob.glob(f"{R}/.scratch/{e}/issues/*.md")):
        rel = os.path.relpath(p, R); nn = os.path.basename(p)[:2]; add = cl = done = None
        for l in g("log", "--reverse", "--date-order", "--format=%H %ct", "annotation-path2", "--", rel).splitlines():
            h, c = l.split(); s = g("show", f"{h}:{rel}")
            if not s: continue
            add = add or D(c)
            if not cl and re.search(r"^Claimed: 20", s, re.M): cl = D(c)
            if not done and re.search(r"^Progress: done", s, re.M): done = D(c)
        s = open(p, encoding="utf-8").read(); by = re.search(r"^Blocked by:(.*)", s, re.M)
        out.append(dict(nn=nn, name=os.path.basename(p)[3:-3][:34], add=add, claim=cl, done=done, by=by and by.group(1).strip()[:40]))
    ALL[e] = out
if __name__ == "__main__":
    late_all = []; dur = []
    for e, ts in ALL.items():
        c = [t for t in ts if t["claim"] and t["done"]]
        if not c: print("==", e, "没有认领记录", len(ts)); continue
        t0 = min(t["claim"] for t in c); t1 = max(t["done"] for t in c)
        late = [t for t in ts if t["add"] > t0]; late_all += [(e, t) for t in late]
        ev = sorted([(t["claim"], 1) for t in c] + [(t["done"], -1) for t in c]); n = m = 0; at = {}; last = None
        for x, k in ev:
            if last: at[n] = at.get(n, 0) + (x - last).total_seconds() / 60
            n += k; m = max(m, n); last = x
        d = [(t["done"] - t["claim"]).total_seconds() / 60 for t in c]; dur += d
        print(f"== {e}: {len(ts)} 张, {f(t0)} → {f(t1)}; 跑起来以后加的 {len(late)} 张; 最多同时 {m} 张; 各档时长(分) { {k: round(v) for k, v in sorted(at.items())} }; 认领→完成 中位 {st.median(d):.0f} 最短 {min(d):.0f} 最长 {max(d):.0f}")
        for t in late: 
            run = [y["nn"] for y in c if y["claim"] <= t["add"] < y["done"]]
            print(f"   加 {t['nn']} {t['name']} {f(t['add'])} → 认领 {f(t['claim'])} ({(t['claim']-t['add']).total_seconds()/60 if t['claim'] else float('nan'):.0f} 分) → 完成 {f(t['done'])}; 加时在跑 {run}; 前置 {t['by']}")
    print("\n最短的十张:", sorted((round((t['done']-t['claim']).total_seconds()/60), e[:14], t['nn'], t['name']) for e, ts in ALL.items() for t in ts if t['claim'] and t['done'])[:12])
