"""逐个主线提交(first-parent)量 annotation-round 的规则总量与总量之外的东西,只读 git。
用法: uv run python docs/research/2026-12-19_annotation-round-bloat-audit/repro/critic_growth.py > <输出.tsv>"""
import importlib.util, subprocess, sys, re, ast
from pathlib import Path
TIP = sys.argv[1] if len(sys.argv)>1 else "6086f01b"
SINCE = sys.argv[2] if len(sys.argv)>2 else "2026-11-09"
ROOT = Path(subprocess.run(["git","rev-parse","--show-toplevel"],capture_output=True,text=True).stdout.strip())
s = importlib.util.spec_from_file_location("r", ROOT/".claude/skills/annotation-fix/scripts/rules.py")
r = importlib.util.module_from_spec(s); sys.modules["r"] = r; s.loader.exec_module(r)
PATHS = [".claude/skills/annotation-round", ".claude/skills/annotation-fix", ".claude/agents", "path2_web/annotation"]
log = subprocess.run(["git","log","--first-parent","--reverse","--format=%h\t%ad\t%p\t%s","--date=format:%m-%d %H:%M",
                      f"--since={SINCE}",TIP,"--",*PATHS],capture_output=True,text=True,cwd=ROOT).stdout.splitlines()
REF = ".claude/skills/annotation-round/references/"
def cn(t): return len(re.findall(r"[\u4e00-\u9fff]", t or ""))
def printed(text):
    """脚本里会打印/拒绝时说的话:字符串常量(去掉 docstring)里的汉字数,粗量。"""
    try: tree = ast.parse(text)
    except SyntaxError: return 0
    doc=set()
    for n in ast.walk(tree):
        if isinstance(n,(ast.Module,ast.FunctionDef,ast.ClassDef,ast.AsyncFunctionDef)) and n.body and isinstance(n.body[0],ast.Expr) and isinstance(n.body[0].value,ast.Constant):
            doc.add(id(n.body[0].value))
    return sum(cn(n.value) for n in ast.walk(tree) if isinstance(n,ast.Constant) and isinstance(n.value,str) and id(n) not in doc)
print("\t".join("commit date total chars form verdict skill refs agents readme fixskill code_chars script_chars said_cn subject".split()))
for ln in log:
    h,d,p,subj = ln.split("\t",3)
    src = r.Source(ROOT,h)
    c = r.count(src)
    g = {f: r.chars(src.read(f) or "") for f in c.files}
    skill = g.get(".claude/skills/annotation-round/SKILL.md",0)
    refs = sum(v for k,v in g.items() if k.startswith(REF)); ag = c.chars-skill-refs
    rd = r.chars(src.read(".claude/skills/annotation-round/README.md") or "")
    fx = r.chars(src.read(".claude/skills/annotation-fix/SKILL.md") or "")
    tf = r.tool_files(src); tx = {f: src.read(f) or "" for f in tf}
    code = sum(r.chars(t) for t in tx.values()); scr = sum(r.chars(t) for f,t in tx.items() if "skills" in f)
    said = sum(printed(t) for t in tx.values())
    print("\t".join(map(str,[h,d,c.total,c.chars,c.form,c.verdict,skill,refs,ag,rd,fx,code,scr,said,subj[:90]])),flush=True)
