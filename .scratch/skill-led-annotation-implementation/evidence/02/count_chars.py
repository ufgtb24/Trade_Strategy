"""按 D25 数 annotation-round 的 skill 文字：SKILL.md、references/*.md、它派的两份代理定义。
字数 = 去掉全部空白后的字符数（中文一字一个，英文、标点、符号各算一个）。
用法：python3 count_chars.py <仓库根> [<git 提交>]，给提交时读那一版的文件。"""
import subprocess, sys, re
root = sys.argv[1]; rev = sys.argv[2] if len(sys.argv) > 2 else None
def files():
    if rev:
        out = subprocess.run(["git", "-C", root, "ls-tree", "-r", "--name-only", rev, "--", ".claude/skills/annotation-round", ".claude/agents"], capture_output=True, text=True, check=True).stdout.split()
    else:
        out = subprocess.run(["git", "-C", root, "ls-files", "--", ".claude/skills/annotation-round", ".claude/agents"], capture_output=True, text=True, check=True).stdout.split()
    keep = []
    for p in out:
        if p == ".claude/skills/annotation-round/SKILL.md" or re.fullmatch(r"\.claude/skills/annotation-round/references/[^/]+\.md", p) or p in (".claude/agents/annotation-fact-check.md", ".claude/agents/annotation-unjudged-days.md"):
            keep.append(p)
    return sorted(keep)
def read(p):
    if rev:
        return subprocess.run(["git", "-C", root, "show", f"{rev}:{p}"], capture_output=True, text=True, check=True).stdout
    return open(f"{root}/{p}", encoding="utf-8").read()
tot = 0
for p in files():
    n = len(re.sub(r"\s", "", read(p))); tot += n
    print(f"{n:7d}  {p}")
print(f"{tot:7d}  合计")
