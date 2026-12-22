"""真事两两看:改的源文件(不算测试)重不重叠、同时没修完过没有、同不同原因。只读。
文件取自修好它的提交(git diff-tree);没修的两件(B3、B4、B9)按 .bug 的 context 推,标 *。
原因与「该不该一起想」是人读出来的,写死在 CAUSE、TOGETHER 里。
跑法:python3 bug_pairs.py(仓库根或任意处)"""
import itertools, subprocess
R = "/home/yu/PycharmProjects/Trade_Strategy"
C = {  # 编号: (提交, 说出口, 能用上(合进来);没合的写现在)
 "A1": (["7c9662a9", "43969df5", "e2e548a6"], "12-18 10:22", "12-19 02:40"),
 "A2": (["1e1063cc"], "12-18 10:58", "12-19 02:40"),
 "A3": (["4f216886"], "12-18 10:58", "12-19 02:40"),
 "A4": (["182a81aa"], "12-18 11:06", "12-19 02:40"),
 "A5": (["19c83263"], "12-19 00:31", "12-19 02:40"),
 "A6": (["72818398"], "12-19 02:24", "12-19 02:38"),
 "A7": (["7bfc3526"], "12-19 02:46", "12-19 14:49"),
 "B1": ([], "12-20 09:51", "12-21 22:04"),
 "B2": (["0aea6a54", "74b75143", "f08c142b"], "12-20 09:59", "12-20 11:59"),
 "B2'": (["65409238"], "12-20 10:33", "12-20 11:59"),
 "B3": ([], "12-20 10:17", "12-22 01:30"),
 "B4": ([], "12-20 10:38", "12-22 01:30"),
 "B5": (["2e29dfea"], "12-20 10:56", "12-20 11:53"),
 "B6": (["76429d82"], "12-20 22:18", "12-22 01:30"),
 "B7": (["6d5d3efb"], "12-21 01:28", "12-22 01:30"),
 "B8": (["567d9178"], "12-21 01:45", "12-22 01:30"),
 "B9": ([], "12-20 22:01", "12-22 01:30"),
}
GUESS = {"B1": {"annotation-round/SKILL.md", "path2_web/annotation/round_checks.py", "annotation-round/references/resume.md"},
         "B3": {"annotation-round/references/questions.md", "path2_web/annotation/questions.py"},
         "B4": {"path2_web_ui/src/components/QuestionList.vue", "path2_web/annotation/questions.py", "annotation-round/references/questions.md"},
         "B9": {"annotation-round/references/writing-app.md"}}
def files(k):
    if not C[k][0]: return {"*" + f for f in GUESS[k]}, True
    s = set()
    for c in C[k][0]:
        s |= set(subprocess.run(["git", "-C", R, "diff-tree", "--no-commit-id", "--name-only", "-r", c], capture_output=True, text=True).stdout.split())
    return {f.replace(".claude/skills/", "") for f in s if "/tests/" not in f and "/e2e/" not in f and not f.startswith("tests/")}, False
F = {k: files(k) for k in C}
for k, (f, g) in F.items(): print(f"{k:4}", "推" if g else "  ", " ".join(sorted(x.split('/')[-1] for x in f)))
n = lambda s: {x.lstrip("*") for x in s}
pairs = list(itertools.combinations(C, 2))
co = [(a, b) for a, b in pairs if C[a][1] < C[b][2] and C[b][1] < C[a][2]]
same = [(a, b) for a, b in pairs if n(F[a][0]) & n(F[b][0])]
print(f"\n全部 {len(pairs)} 对;改同一个源文件的 {len(same)} 对;同时没修完过的 {len(co)} 对,其中改同一个源文件的 {len([p for p in co if p in same])} 对")
for a, b in co:
    s = n(F[a][0]) & n(F[b][0])
    print(f"{a:4}{b:4}", "同文件 " + " ".join(sorted(x.split('/')[-1] for x in s)) if s else "文件不重叠")

# 他当时在看哪一块(人读的;分法是看着结果定的,会偏乐观)
SURF = {**dict.fromkeys(["A2", "A3", "B5", "B6", "B7", "B8"], "反馈面板"), **dict.fromkeys(["A5", "A6", "A7", "B2", "B2'", "B3", "B4"], "答题与出题"),
        **dict.fromkeys(["A1", "A4", "B1"], "会话说话与走流程"), "B9": "改 app 的规矩"}
pred = [(a, b) for a, b in co if SURF[a] == SURF[b]]
hit = [p for p in pred if p in same]
print(f"\n按「在看哪一块」判相关 {len(pred)} 对;同时开着、改同一文件的 {len([p for p in co if p in same])} 对里认出 {len(hit)} 对;多判的 {[p for p in pred if p not in same]};漏的 {[p for p in co if p in same and p not in pred]}")
