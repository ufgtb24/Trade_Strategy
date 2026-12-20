"""哪些顶层函数从非测试代码到不了(静态:按名字连边,入口 = 会话侧脚本、后端 api、annotation-fix、scripts/)。按模块报函数数、行数、其中算进 217 的检查数。
名字撞车会漏报(报少不报多);动态取属性认不出,报出来的仍要人看一眼。"""
import ast, re, subprocess, sys
from collections import defaultdict
from pathlib import Path
R = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(R / ".claude/skills/annotation-fix/scripts"))
import rules
mods = sorted((R / "path2_web/annotation").glob("*.py"))
roots = [*(R / ".claude/skills/annotation-round/scripts").glob("*.py"), *(R / ".claude/skills/annotation-fix/scripts").glob("*.py"),
         *(p for p in (R / "path2_web").glob("*.py")), *(R / "scripts").rglob("*.py")]
words = lambda s: set(re.findall(r"[A-Za-z_]\w*", s))
defs, seeds = {}, set()
for p in roots: seeds |= words(p.read_text(encoding="utf-8"))
for p in mods:
    src = p.read_text(encoding="utf-8"); t = ast.parse(src); lines = src.splitlines()
    covered = set()
    for n in t.body:
        if isinstance(n, (ast.FunctionDef, ast.ClassDef)):
            body = "\n".join(lines[n.lineno - 1:n.end_lineno])
            doc = ast.get_docstring(n) or ""
            names = {m.id for m in ast.walk(n) if isinstance(m, ast.Name)} | {m.attr for m in ast.walk(n) if isinstance(m, ast.Attribute)}
            defs[(p.stem, n.name)] = (names, n.end_lineno - n.lineno + 1, isinstance(n, ast.FunctionDef))
        else:
            seeds |= {m.id for m in ast.walk(n) if isinstance(m, ast.Name)} | {m.attr for m in ast.walk(n) if isinstance(m, ast.Attribute)}
live, todo = set(), {k for k in defs if k[1] in seeds}
while todo:
    k = todo.pop()
    if k in live: continue
    live.add(k)
    todo |= {d for d in defs if d[1] in defs[k][0] and d not in live}
checks = defaultdict(set)
src = rules.Source(R)
for c in rules.all_checks(src):
    if c.kind in ("form", "verdict"): checks[Path(c.path).stem if "path2_web/annotation" in c.path else c.path].add(c.name.split(".")[0])
dead = defaultdict(list)
for k, (_, n, isf) in defs.items():
    if k not in live: dead[k[0]].append((k[1], n))
for m, xs in sorted(dead.items(), key=lambda x: -sum(n for _, n in x[1])):
    print(f"{m}: 到不了 {len(xs)} 个,{sum(n for _, n in xs)} 行,其中检查 {sum(x in checks[m] for x, _ in xs)} 道 — {', '.join(x for x, _ in xs[:8])}{' …' if len(xs) > 8 else ''}")
print("\n217 道检查按文件:", {k: len(v) for k, v in checks.items()})
