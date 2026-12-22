"""从测试运行记录(~/.cache/test-suite)里看:多大的一遍要多久、几遍撞在一起时慢多少、有没有假失败。只读,一次性。"""
import json, glob, os, datetime as dt, statistics as st
D = glob.glob(os.path.expanduser("~/.cache/test-suite/Trade_Strategy-*"))[0]
rs = []
for f in sorted(glob.glob(D + "/runs/*.json")):
    d = json.load(open(f)); s = dt.datetime.strptime(d["started"].split("-")[0], "%Y%m%dT%H%M%S")
    e2e = any(x["file"].startswith("cmd:e2e") for x in d["files"])
    rs.append(dict(s=s, e=s + dt.timedelta(seconds=d["wall_sec"]), w=d["wall_sec"], n=len(d["files"]), e2e=e2e, root=os.path.basename(d["root"]),
                   st=d["statuses"], new=d["new_fail"], ok=d["complete"], sum=sum(x.get("sec") or 0 for x in d["files"]), load=d["load_at_start"][0],
                   bad=[(x["file"], x["status"]) for x in d["files"] if x["status"] not in ("ok", "known")]))
def show(t, xs):
    if xs: print(f"{t}: {len(xs)} 遍, 秒数中位 {st.median(x['w'] for x in xs):.0f} (最短 {min(x['w'] for x in xs):.0f}, 最长 {max(x['w'] for x in xs):.0f})")
show("全量(>150 份)", [r for r in rs if not r["e2e"] and r["n"] > 150]); 
print("页面测试按份数:")
for lo, hi in ((1, 5), (6, 20), (21, 50), (51, 99)): show(f"  {lo}~{hi} 份", [r for r in rs if r["e2e"] and lo <= r["n"] <= hi])
print("\n页面测试 >=40 份的每一遍,和它同时在跑的别的几遍:")
for r in rs:
    if not (r["e2e"] and r["n"] >= 40): continue
    o = [(q, (min(q["e"], r["e"]) - max(q["s"], r["s"])).total_seconds()) for q in rs if q is not r and q["s"] < r["e"] and q["e"] > r["s"]]
    print(f"{r['s']:%m-%d %H:%M} {r['w']:5.0f}s n={r['n']} {r['root'][:22]:22} 负载{r['load']:4.0f} 同时:" + ("; ".join(f"{'页面' if q['e2e'] else '全量'}{q['n']}份@{q['root'][:14]} 重叠{int(v)}s" for q, v in o) or "无") + f" | 异常 {r['bad']}")
