"""回算:近几周真的两头同时在改、后来合到一起的,动的文件相不相交、git 报没报冲突、合的时候有没有另外手改。只读,一次性。
merge_overlap.py [起始日期]   判「标注工具」看路径 TOOL;文档、票、清单生成段不算。"""
import subprocess, sys, re
R = "/tmp/claude-1000/s/741873430119/scratchpad/par/repo"      # 克隆里算,不碰主目录
since = sys.argv[1] if len(sys.argv) > 1 else "2026-12-01"
g = lambda *a, ok=True: subprocess.run(["git", "-C", R, *a], capture_output=True, text=True, check=ok).stdout
TOOL = re.compile(r"^(path2_web/|path2_web_ui/|\.claude/skills/annotation-|\.claude/agents/|tests/path2_web/|scripts/path2/)")
SKIP = re.compile(r"^(docs/|\.scratch/)|^GLOSSARY|\.md$(?<!SKILL\.md)")
files = lambda a, b: {f for f in g("-c", "core.quotepath=off", "diff", "--name-only", "--no-renames", a, b).splitlines() if TOOL.match(f)}
rows = []
for ln in g("log", "--all", "--merges", f"--since={since}", "--reverse", "--format=%H %P\t%ci\t%s").splitlines():
    ids, when, subj = ln.split("\t"); m, p1, *rest = ids.split(); p2 = rest[0]
    base = g("merge-base", p1, p2).strip()
    f1, f2 = files(base, p1), files(base, p2)
    if not f1 or not f2: continue                              # 只有一头动了工具:不算并行
    both = f1 & f2
    r = subprocess.run(["git", "-C", R, "merge-tree", "--write-tree", "--name-only", p1, p2], capture_output=True, text=True)
    conf = [x for x in r.stdout.split("\n\n")[0].splitlines()[1:] if x] if r.returncode else []
    evil = [f for f in g("-c", "core.quotepath=off", "show", "--remerge-diff", "--name-only", "--format=", m).splitlines() if f]
    rows.append((m, when, subj, f1, f2, both, conf, evil))
    print(f"{m[:8]} {when[5:16]} 两头各动 {len(f1)}/{len(f2)} 个,同动 {len(both)},冲突 {len([c for c in conf if TOOL.match(c)])}{'+别处' if any(not TOOL.match(c) for c in conf) else ''},合时另改 {[e.split('/')[-1] for e in evil if e not in conf and TOOL.match(e)]} | {subj[:46]}")
    if both: print("        同动:", ", ".join(sorted(x.split("/")[-1] for x in both))[:200]); print("        冲突:", ", ".join(x.split("/")[-1] for x in conf)[:200]) if conf else None
d = [r for r in rows if not r[5]]; s = [r for r in rows if r[5]]
print(f"\n两头都动了工具的合并 {len(rows)} 次:文件不相交 {len(d)} 次(冲突 {sum(any(TOOL.match(c) for c in r[6]) for r in d)}),有同动的 {len(s)} 次(冲突 {sum(any(TOOL.match(c) for c in r[6]) for r in s)})")
