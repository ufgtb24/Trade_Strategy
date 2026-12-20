"""scripts/*.py 与 path2_web/annotation/*.py 的清单级盘点:被谁提到 / import。只按名字 grep,不判断用途。"""
import re, subprocess
from pathlib import Path
R = Path(__file__).resolve().parents[4]
S = ".claude/skills/annotation-round/scripts"
def grep(pat, *paths):
    out = subprocess.run(["grep", "-rlE", pat, *paths, "--include=*.py", "--include=*.md", "--include=*.yaml", "--include=*.ts", "--include=*.vue", "--include=*.sh"],
                         cwd=R, capture_output=True, text=True).stdout.split()
    return sorted(out)
SK = ".claude/skills/annotation-round"
print("## 会话侧命令:脚本 | 行数 | SKILL+references 提到 | 两个代理 | 别的 skill/代理 | 别的脚本与后端 | 测试")
for p in sorted((R / S).glob("*.py")):
    n = p.stem; pat = rf"\b{n}\.py\b"
    skill = [Path(x).name for x in grep(pat, f"{SK}/SKILL.md", f"{SK}/references")]
    ag = [Path(x).stem for x in grep(pat, ".claude/agents")]
    other = [x for x in grep(pat, ".claude/skills") if not x.startswith(SK)]
    code = [x for x in grep(pat, S, "path2_web") if not x.endswith(f"/{n}.py")]
    tests = grep(rf"\b{n}\b", "tests")
    print(f"{n}.py | {len(p.read_text().splitlines())} | {', '.join(skill) or '没有'} | {', '.join(ag) or '-'} | {', '.join(other) or '-'} | {len(code)} 处: {', '.join(Path(x).name for x in code[:6])} | {len(tests)}")
print("\n## path2_web/annotation:模块 | 行数 | 谁 import(后端 / 会话侧脚本 / 测试数)")
for p in sorted((R / "path2_web/annotation").glob("*.py")):
    n = p.stem
    if n == "__init__": continue
    pat = rf"(from path2_web\.annotation import [^#]*\b{n}\b|from path2_web\.annotation\.{n} import|import path2_web\.annotation\.{n}\b|from \.{n} import|from \. import [^#]*\b{n}\b)"
    b = [Path(x).name for x in grep(pat, "path2_web") if not x.endswith(f"/{n}.py")]
    s = [Path(x).name for x in grep(pat, S, ".claude/skills/annotation-fix")]
    t = grep(pat, "tests")
    print(f"{n} | {len(p.read_text().splitlines())} | {', '.join(b) or '-'} | {', '.join(s) or '-'} | {len(t)}")
