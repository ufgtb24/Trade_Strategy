"""每张票整套页面测试重跑的原因:两遍之间自己的分支上只多了并进来的合并(别的票先合),还是自己又改了。只读,一次性。"""
import json, glob, os, re, subprocess, datetime as dt
from collections import defaultdict
R0 = "/home/yu/PycharmProjects/Trade_Strategy"; g = lambda *a: subprocess.run(["git", "-C", R0, *a], capture_output=True, text=True).stdout
R = defaultdict(list)
for f in sorted(glob.glob(os.path.expanduser("~/.cache/test-suite/Trade_Strategy-*/runs/*.json"))):
    d = json.load(open(f)); r = os.path.basename(d["root"])
    if re.match(r"Trade_Strategy-\d\d", r) and any(x["file"].startswith("cmd:e2e") for x in d["files"]) and len(d["files"]) >= 40 and d["complete"]:
        R[r[15:]].append((os.path.basename(f)[4:13], d["wall_sec"] / 60, d["commit"], len(d["new_fail"])))
one = both = own = 0; mins = 0.0
for k, v in R.items():
    for a, b in zip(v, v[1:]):
        ls = [l.split("|", 1) for l in g("log", "--first-parent", "--format=%P|%s", f"{a[2]}..{b[2]}").splitlines()]
        code = lambda rng: [x for x in g("diff", "--name-only", rng).splitlines() if not x.startswith((".scratch/", "docs/"))]
        mg = [s for p, s in ls if " " in p]; ow = [s for p, s in ls if " " not in p]
        ownc = [s for p, s in ls if " " not in p and code(f"{p}..{p}~0") is not None]
        mine = [x for p, s in ls if " " not in p for x in [s]]
        kind = "只因别的票先合" if mg and not mine else "自己又改了" if not mg else "两样都有"
        if kind == "只因别的票先合": one += 1; mins += b[1]
        elif kind == "两样都有": both += 1
        else: own += 1
        print(k[:28], a[0], "→", b[0], f"{b[1]:.0f} 分", kind, "| 自己:", [s[:46] for s in mine][:4])
print("整套页面测试跑过的票", len(R), "遍数", sum(map(len, R.values())), "| 重跑:只因别的票先合", one, f"({mins:.0f} 分)", "两样都有", both, "只因自己又改", own)
