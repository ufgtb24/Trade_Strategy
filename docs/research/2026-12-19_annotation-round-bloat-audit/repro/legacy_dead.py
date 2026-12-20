"""旧格式账本模块 ledger_legacy.py 里,非测试代码到不了的函数(按模块限定名认:legacy.X / LL.X / from … import X)。"""
import ast, re, subprocess, sys
from pathlib import Path
R = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(R / ".claude/skills/annotation-fix/scripts")); import rules
L = R / "path2_web/annotation/ledger_legacy.py"
src = L.read_text(encoding="utf-8"); t = ast.parse(src)
fns = {n.name: n for n in t.body if isinstance(n, ast.FunctionDef)}
other = [R / p for p in subprocess.run(["git", "ls-files", "*.py"], cwd=R, capture_output=True, text=True).stdout.split()
         if not p.startswith(("tests/", ".scratch/")) and not p.endswith("ledger_legacy.py")]
ext = set()
for p in other:
    s = p.read_text(encoding="utf-8")
    if "ledger_legacy" not in s: continue
    ext |= {m for m in re.findall(r"\b(?:legacy|LL|ledger_legacy)\.(\w+)", s)}
    for m in re.findall(r"ledger_legacy import ([^\n(]+|\([^)]*\))", s): ext |= set(re.findall(r"\w+", m))
for n in t.body:                       # 模块级的用法、类里的方法也算入口
    if not isinstance(n, ast.FunctionDef): ext |= {m.id for m in ast.walk(n) if isinstance(m, ast.Name)}
live, todo = set(), [x for x in ext if x in fns]
while todo:
    x = todo.pop()
    if x in live: continue
    live.add(x); todo += [m.id for m in ast.walk(fns[x]) if isinstance(m, ast.Name) and m.id in fns]
dead = [n for k, n in fns.items() if k not in live]
ch = [c for c in rules.find_checks(src, "x") if c.kind in ("form", "verdict")]
names = {n.name for n in dead}
print(f"{len(src.splitlines())} 行、{len(fns)} 个函数、{len(ch)} 道检查;到不了 {len(dead)} 个函数、{sum(n.end_lineno - n.lineno + 1 for n in dead)} 行、"
      f"{sum(c.name.split('.')[0] in names for c in ch)} 道检查")
print("还在用的:", sorted(live)); print("到不了的:", sorted(names))
