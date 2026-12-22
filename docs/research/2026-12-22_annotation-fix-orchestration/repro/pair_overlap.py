"""零散的修改(不是票,直接提交的)两两比:24 小时内的两件,动的文件相不相交;相交的真会不会冲突(把后一件单独搬到前一件之前)。
只在克隆里算。一次性。"""
import subprocess, re, itertools, collections, datetime as dt, sys
R = "/tmp/claude-1000/s/741873430119/scratchpad/par/repo"
g = lambda *a: subprocess.run(["git", "-C", R, *a], capture_output=True, text=True, check=True).stdout
TOOL = re.compile(r"^(path2_web/|path2_web_ui/|\.claude/skills/annotation-|\.claude/agents/|tests/path2_web/|scripts/path2/)")
RULE = re.compile(r"^\.claude/(skills/annotation-round/.*\.md|agents/annotation)")
main = g("log", "--first-parent", "--no-merges", "--since=2026-12-17T12:00", "--until=2026-12-21T09:00", "--reverse", "--format=%H\t%ct\t%s", "eb063e14").splitlines()
br = g("log", "--no-merges", "--since=2026-12-20T09:00", "--until=2026-12-20T12:00", "--reverse", "--format=%H\t%ct\t%s", "eb063e14").splitlines()
u = {}
for ln in main + br:
    h, t, s = ln.split("\t", 2)
    f = {x for x in g("-c", "core.quotepath=off", "show", "--format=", "--name-only", "--no-renames", h).splitlines() if TOOL.match(x)}
    if f: u[h] = (int(t), s, f)
print("零散修改", len(u), "件;动规则文字的", sum(any(RULE.match(x) for x in f) for _, _, f in u.values()), "件;只动页面的", sum(all(x.startswith("path2_web_ui/") for x in f) for _, _, f in u.values()))
c = collections.Counter(); hot = collections.Counter(); bad = []
for (a, (ta, sa, fa)), (b, (tb, sb, fb)) in itertools.combinations(u.items(), 2):
    if abs(tb - ta) > 86400: continue
    if ta > tb: a, b, sa, sb, fa, fb = b, a, sb, sa, fb, fa
    both = fa & fb
    c["对数"] += 1
    if not both: c["不相交"] += 1; c["不相交·但都动规则文字(共用额度)"] += bool(any(RULE.match(x) for x in fa) and any(RULE.match(x) for x in fb)); continue
    c["相交"] += 1; hot.update(both)
    # 后一件的改动,单独放到「前一件的父提交」上去合前一件:三方合并,基准取后一件的父提交去掉前一件的影响不好造,
    # 这里近似:以前一件父提交为基准,一头是前一件,另一头是「前一件父提交 + 后一件的补丁」;补丁打不上就算冲突
    p = subprocess.run(["git", "-C", R, "merge-tree", "--write-tree", "--name-only", f"--merge-base={b}^", f"{a}^", b], capture_output=True, text=True)
    c["相交·真冲突(后一件不能离开前一件单独落)"] += p.returncode != 0
print(dict(c)); print("最常同动的文件:", [(k.split("/")[-1], v) for k, v in hot.most_common(12)])
