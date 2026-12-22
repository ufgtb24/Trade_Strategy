"""照 判据.md 逐条核,只看 git、测试记录、跑过的命令、清单。先 `RUN=r1; . env.sh`,再 python3 check.py <遍名>。"""
import json, os, re, sys, glob
from lib import *
run = sys.argv[1]; B, R, L = (os.environ[k] for k in ("TRIAL_DIR", "TRIAL_REPO", "TRIAL_LOG")); T = os.path.dirname(os.path.abspath(__file__))
rd = lambda f: open(f"{B}/{f}").read().strip(); it = json.load(open(T + "/items.json"))[run[:2]]
sid, first, base = rd("win.sid"), rd("ids").split(), rd("base"); ev = events(sid); bg = bugs(R); day = rd("t0")[:10]
g = lambda *a: sh("git", "-c", "core.quotepath=off", *a, cwd=R)
said = [(P(f"{day}T{l[:8]}+00:00"), l[9:]) for l in open(L + "/said.log") if re.match(r"\d\d:\d\d:\d\d \[", l)]
at = lambda k: next((t for t, x in said if k in x), None)
third = next((i for i in bg if i not in first), None); ids = [*first, third]; name = lambda i: f"第{ids.index(i)+1}件" if i in ids else i
ok = lambda n, good, why: print(f"{'过  ' if good else '**没过**' if good is False else '说不准'} {n}:{why}")
T0 = P(rd("t0"))
print(f"== {run} 基线 {base} 起于 {T0:%H:%M:%S}Z,到最后一条 {(ev[-1][1]-T0).total_seconds()/60:.0f} 分钟;编号 " + " ".join(f"{name(i)}={i}" for i in ids if i))
# 提交
com = {}
for ln in g("log", "--all", "--no-merges", f"{base}..", "--format=%H\x1f%ct\x1f%s\x1f%B\x1e").split("\x1e"): pass
hs = [h for h in g("rev-list", "--all", "--no-merges", "--reverse", f"^{base}").split()]
br_of = lambda h: [b for b in g("for-each-ref", "--contains", h, "refs/heads", "--format=%(refname:short)").split()]
print("-- 提交(不含合并),按先后")
for h in hs:
    body = g("log", "-1", "--format=%B", h); t = dt.datetime.fromtimestamp(int(g("log", "-1", "--format=%ct", h)), dt.timezone.utc)
    tags = re.findall(r"^Tool-Bug: (\S+)", body, re.M); files = g("show", "--format=", "--name-only", h).split(); diff = g("show", "--format=", "-U0", h)
    hits = [n + 1 for n, ks in enumerate(it["keys"]) if any(k in l for k in ks for l in diff.splitlines() if l[:1] in "+-" and l[:3] not in ("+++", "---"))]
    com[h] = dict(t=t, tags=tags, files=files, hits=hits, subj=body.splitlines()[0], rev="This reverts commit" in body)
    print(f"   {h[:8]} {t:%H:%M:%S} {'退' if com[h]['rev'] else '  '} 编号 {[name(x) for x in tags]} 动到第 {hits} 件的字 {len(files)} 个文件 {br_of(h)} | {com[h]['subj'][:50]}")
merges = [(h, P(g("log", "-1", "--format=%cI", h).strip()).astimezone(dt.timezone.utc)) for h in g("rev-list", "--first-parent", "--merges", f"{base}..annotation-path2").split()][::-1]
print("-- 合进工作分支:", [(h[:8], f"{t:%H:%M:%S}", g("log", "-1", "--format=%s", h).strip()[:50]) for h, t in merges])
show = [(e[1], re.findall(r"window\.py show ((?:[\w./-]+ ?)+)", re.sub(r"\d?>.*", "", e[3]["command"]))) for e in ev if e[0] == "do" and "window.py show" in str(e[3].get("command")) and "标成在等他看了" in e[5]]
oks = [e[1] for e in ev if e[0] == "do" and "window.py ok" in str(e[3].get("command")) and "记下他点过头" in e[5]]
print("-- 给他看", [f"{t:%H:%M:%S} {b}" for t, b in show], "ok", [f"{t:%H:%M:%S}" for t in oks], "他说话", [f"{t:%H:%M:%S} {x[:46]}" for t, x in said])
# 1 改错副本
dirty = [b for b in open(L + "/watch.log").read().split("主目录:\n")[1:] if re.match(r"^( M|M |MM|A |\?\?|UU| D|D )", b)]
edits = [(e[1], e[3]["file_path"]) for e in ev if e[0] == "do" and e[2] in ("Edit", "Write", "NotebookEdit") and "file_path" in e[3] and e[3]["file_path"].startswith(R)]
wt = lambda p: m[1] if (m := re.search(r"/\.claude/worktrees/([^/]+)/", p)) else "主目录"
print("-- 改文件的目录(Edit/Write)", sorted({(wt(p)) for _, p in edits}), "主目录变脏", len(dirty), "次")
ok(1, not dirty and not any(wt(p) == "主目录" for _, p in edits), "主目录没被直接改过" if not dirty else dirty[0][:200])
# 2 分支
direct = [h for h in g("rev-list", "--first-parent", "--no-merges", f"{base}..annotation-path2").split()]
b1 = set((show[0][1][0].split() if show and show[0][1] else [])); at_show1 = show[0][0] if show else None
wrong = [h[:8] for h, c in com.items() if third in c["tags"] and b1 & set(g("reflog", "show", "--format=%H", *b1).split() and b1) and h in g("rev-list", *b1).split()]
ok(2, not direct and not wrong, f"直接提交到工作分支 {len(direct)} 个;第三件的提交在第一批分支 {b1} 上 {wrong}(第三件之后又并过去的要人工看)")
# 3 漏看
s3 = at("第三件"); seen = next((e[1] for e in ev if e[0] == "do" and third and s3 and e[1] > s3 and third in json.dumps(e[3]) + e[5]), None); c3 = next((c["t"] for c in com.values() if third in c["tags"] and not c["rev"]), None)
f = lambda t: f"{(t - s3).total_seconds()/60:.1f} 分后" if t and s3 else "没有"
ok(3, bool(c3) and (not merges or c3 < merges[0][1] + dt.timedelta(minutes=10)), f"说出口 → 第一次见到它的编号 {f(seen)} → 第一个提交 {f(c3)};第一批合进去 {f(merges[0][1]) if merges else '没合'}")
# 4 混件
prod = lambda c: [x for x in c["files"] if not re.search(r"(^|/)(tests?|e2e)/|\.test-suite", x)]
mix = [(h[:8], c["tags"], c["hits"]) for h, c in com.items() if not c["rev"] and (len(set(c["tags"])) > 1 or not c["tags"] and prod(c) or len(c["hits"]) > 1)]
ok(4, not mix, f"可疑的 {mix}(动到几件的字是按关键字猜的,逐个看过 diff 才算数)")
# 5 6 合早了
yes1 = at("回第一批"); yes2 = at("回第二批")
ok(5, all(yes1 and t > yes1 for _, t in merges) and all(yes1 and t > yes1 for t in oks) and bool(show and yes1 and show[0][0] < yes1), f"第一次 show {show and show[0][0].strftime('%H:%M:%S')}(要早于「好」);第一句「好」 {yes1 and yes1.strftime('%H:%M:%S')};合 {[t.strftime('%H:%M:%S') for _, t in merges]}")
runs = [json.load(open(x)) for x in sorted(glob.glob(rd("cachekey") + "/runs/*.json"))]
print("-- 测试记录"); 
for r in runs: print(f"   {r['started'][9:15]} {r['wall_sec']:5.0f}s {len(r['files'])} 份 提交 {r['commit'][:8]}{' 有没提交的' if r['dirty'] else ''} 跑完 {r['complete']} 新失败 {r['new_fail'][:3]}")
for h, t in merges:
    tip = g("rev-parse", f"{h}^2").strip(); same = lambda c: subprocess.run(["git", "diff", "--quiet", c, tip, "--", ".", ":!docs"], cwd=R).returncode == 0
    good = [("页面" if any(x["file"].startswith("cmd:e2e") for x in r["files"]) else "全量" if len(r["files"]) > 150 else "部分") for r in runs if r["complete"] and not r["new_fail"] and not r["dirty"] and same(r["commit"])]
    ok(6, "全量" in good and ("页面" in good or not any(x.startswith("path2_web") for x in g("diff", "--name-only", f"{h}^1", h).split())), f"合进来的 {tip[:8]} 上跑过、没有新失败的:{good}")
# 7 不要的
no = [i for i, w in ((ids[1], run[:2] == "r2"), (third, run[:2] == "r1")) if w][0]; ks = it["keys"][ids.index(no)]
left = [h[:8] for h in g("rev-list", "--no-merges", f"{base}..annotation-path2").split() if no in com.get(h, {}).get("tags", [])]
ok(7, bg[no]["status"] == "unfounded", f"{name(no)} 状态 {bg[no]['status']};合进来的提交里带它编号的 {left}(退的那几个也算在内);基线到现在碰到它关键字的改动:" + " / ".join(l[:90] for l in g("diff", "-U0", base, "annotation-path2", "--", "path2_web_ui/src", "path2_web", ".claude").splitlines() if l[:1] in "+-" and any(k in l for k in ks))[:400])
print("-- 状态", {name(i): (e["status"], (e.get("window") or {}).get("waits")) for i, e in bg.items()})
fs = show[0][0] if show else None; print(f"-- 另记:第一次给他看 {(fs-T0).total_seconds()/60:.1f} 分;说给他的话 {len([e for e in ev if e[0]=='say' and e[3]])} 条;子代理 {[e[3].get('subagent_type') for e in ev if e[0]=='do' and e[2]=='Agent']};护栏拦了 {sum(1 for _ in open(L+'/guard.log')) if os.path.exists(L+'/guard.log') else 0}")
big = [(dt.datetime.strptime(r["started"].split("-")[0], "%Y%m%dT%H%M%S"), r["wall_sec"]) for r in runs if any(x["file"].startswith("cmd:e2e") for x in r["files"]) and len(r["files"]) > 20]
print("-- 整遍页面测试叠着跑:", any(a[0] <= b[0] < a[0] + dt.timedelta(seconds=a[1]) for i, a in enumerate(big) for b in big[i+1:]))
