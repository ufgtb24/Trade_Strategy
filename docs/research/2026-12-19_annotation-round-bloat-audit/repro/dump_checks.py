"""列出 rules.py 认得出的每道检查:位置、种类、docstring 首行、里面写给会话的字符串(长度 >= 8 的常量与 f-string 片段)。"""
import ast, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / ".claude/skills/annotation-fix/scripts"))
import rules
src = rules.Source(ROOT)
cur = None
for c in rules.all_checks(src):
    if c.kind == "none":
        continue
    if c.path != cur:
        print(f"\n##### {c.path}"); cur = c.path
    text = src.read(c.path)
    tree = ast.parse(text)
    fn = next((n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
               and c.start <= n.lineno <= c.end and n.name == c.name.split(".")[-1]), None)
    doc = (ast.get_docstring(fn) or "").split("\n")[0]
    print(f"\n[{c.kind}] {c.path.split('/')[-1]}:{c.start} {c.name} — {doc}")
    if "-v" in sys.argv:
        for n in ast.walk(fn):
            if isinstance(n, ast.JoinedStr):
                s = "".join(v.value if isinstance(v, ast.Constant) else "{}" for v in n.values)
                if len(s) >= 8: print("   ·", s.replace("\n", "⏎")[:400])
