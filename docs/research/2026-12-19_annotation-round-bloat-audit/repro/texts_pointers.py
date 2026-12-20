"""瘦身后的文字里,指到节名、节号、文件的地方还指得到吗;代码、测试、别的 skill 里指进来的有哪些要跟着改。只读。
先跑 texts_ledger.py --write。"""
import re, subprocess
from pathlib import Path
HERE = Path(__file__).parent
ROOT = Path(subprocess.run(["git","rev-parse","--show-toplevel"],capture_output=True,text=True,cwd=HERE).stdout.strip())
D = {p.name[:-9]: p.read_text(encoding="utf-8") for p in (HERE/"瘦身后").glob("*.after.md")}
D["README"] = (ROOT/".claude/skills/annotation-round/README.md").read_text(encoding="utf-8")
heads = {k: re.findall(r"(?m)^#+ (.+)$", v) + re.findall(r"\*\*(.+?)\*\*", v) for k, v in D.items()}
def has(doc, title):
    return any(title in h for h in heads.get(doc, []))
def scan(name, text, files):
    for m in re.finditer(r"(?:\[(?:references/)?([\w-]+)\.md\]\([^)]*\)|`?(?:references/)?([\w-]+)\.md`?)\s?「([^」]+)」", text):
        doc = m[1] or m[2]
        if doc in D and not has(doc, m[3]):
            files.append(f"{name}: {doc}.md「{m[3]}」指不到")
    for m in re.finditer(r"(?:\[(?:references/)?([\w-]+)\.md\]\([^)]*\)|([\w-]+)\.md) 第 (\d+)(?:、(\d+))* 节", text):
        doc = m[1] or m[2]
        if doc in D and not re.search(rf"(?m)^## {m[3]}[.、 ]", D[doc]):
            files.append(f"{name}: {doc}.md 第 {m[3]} 节指不到")
    for m in re.finditer(r"\]\((?:references/)?([\w-]+)\.md\)", text):
        if m[1] not in D: files.append(f"{name}: 链接的 {m[1]}.md 没有")
bad = []
for k, v in D.items(): scan(k, v, bad)
for g in (".claude/skills/annotation-round/scripts/*.py", "path2_web/annotation/*.py", ".claude/skills/*/SKILL.md", ".claude/skills/*/reference.md",
          "tests/path2_web/test_annotation*.py", "CLAUDE.md", "path2*/GLOSSARY.md"):
    for p in ROOT.glob(g):
        if "annotation-round/SKILL" in str(p): continue
        scan(str(p.relative_to(ROOT)), p.read_text(encoding="utf-8"), bad)
print("\n".join(bad) or "全都指得到")
for k, v in D.items():
    for m in re.finditer(r"第 (\d+) 节", v):
        before = v[max(0, m.start()-40):m.start()]
        if not re.search(r"\.md[\])`（(\w./-]*\)?\s*$", before) and not re.search(rf"(?m)^## {m[1]}[.、 ]", v):
            print(f"{k}: 本文件里没有第 {m[1]} 节: …{before[-30:]}第 {m[1]} 节")
for k,v in D.items():
    for w in ("「题与回答」","「读成 X 与给他看的字」","「工具出毛病时」","「防的错」","「说明索引」"):
        if w in v: print(f"{k}: 还写着{w}")
