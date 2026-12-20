"""重搭(8e020004)之后新写、重写的 8 份参考文件里,带命令 / 参数 / 文件名的段占多少字。按整段粗分:段里提到一个命令就整段算,
改过一个字的段也算新的。只当线索。用法: python3 critic_ticket_text.py"""
import re, subprocess
R = ".claude/skills/annotation-round/references/"
NAMES = "ledger questions remarks tool-bugs sentence-landing resume between-rounds agents".split()
CMD = re.compile(r"`[^`]*(?:\.py|--[a-z]|<[^`>]+>)[^`]*`|`(?:show|rows|add|end|put|brief|status|said|apply|list|answers|open)\b[^`]*`")
ch = lambda t: len(re.sub(r"\s", "", t))
def g(r, f): return subprocess.run(["git", "show", f"{r}:{f}"], capture_output=True, text=True).stdout
def paras(t):
    out, code, buf = [], False, []
    for l in t.split("\n"):
        if l.strip().startswith("```"):
            buf.append(l)
            if code: out.append("\n".join(buf)); buf = []
            code = not code
        elif code: buf.append(l)
        elif l.strip(): out.append(l)
    return out
A = B = 0
for n in NAMES:
    old, a, b = set(paras(g("8e020004", R + n + ".md"))), 0, 0
    for x in paras(g("6086f01b", R + n + ".md")):
        if x in old: continue
        if x.lstrip().startswith("```") or CMD.search(x): a += ch(x)
        else: b += ch(x)
    A += a; B += b; print(f"{n:18} 带命令 {a:5}  其余 {b:5}  {a/(a+b):.0%}")
print(f"合计 带命令 {A} 其余 {B} {A/(A+B):.0%}")
