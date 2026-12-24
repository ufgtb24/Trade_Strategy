"""两组都换上同一套测试规矩:先审、补完再测一遍;测完只改了测试文件的只补那几份;别的窗口先合、并进来没冲突的只补全量。
windows 组另写明两个窗口同时开着;agents 组把同时做的上限放到 6。用法: patch.py <副本> <agents|windows>"""
import sys
from pathlib import Path
R=Path(sys.argv[1]); g=sys.argv[2]
def sub(f,pairs):
    p=R/f; s=p.read_text(encoding='utf8')
    for a,b in pairs:
        assert s.count(a)==1,(f,s.count(a),a[:70]); s=s.replace(a,b)
    p.write_text(s,encoding='utf8')
f='.claude/skills/annotation-fix/SKILL.md'; s=(R/f).read_text(encoding='utf8')
i=s.index('2. **同时在后台**：'); j=s.index('3. **他看过之后又变了的**')
s=s[:i]+"""2. **先审，再测一遍**：给他看的同时，派一个没参与的 `general-purpose` 代理，只给它他的原话和改动，看改的是不是那件事、有没有多改；让它标出哪处改了会让他看见的样子变。**它没回来不跑大测试**：它提了就要改，先跑的那遍就作废了。它提的补完，把工作分支并进来（冲突在副本里解决），全量和挑出的页面测试各跑一遍；页面测试前面加 `flock /tmp/annotation-fix-pages.lock`，别的窗口在跑就排着，不同时跑。改的时候只跑这件自己的测试。测完又改的：只动了测试文件，补跑全量和改到的那几份；别的窗口先合了、并进来没冲突，只补跑全量；动了别的，重跑。`merge` 照这个核，差哪样会说。
"""+s[j:]
(R/f).write_text(s,encoding='utf8')
if g=='windows':
    sub(f,[('## 3. 改：一条线\n','## 3. 改：一条线\n\n这台机器上开着两个维修窗口，各修各的几件、各用各的副本，谁先测完谁先合；`here` 列的只有归你的。另一个窗口的几件不碰，它先合了，照第 4 节第 2 条并进来。\n')])
else:
    sub(f,[('至多 3 个同时做，多的按他说的先后排。','至多 6 个同时做，多的按他说的先后排。')])
sub('.claude/skills/annotation-fix/scripts/window.py',[
('''def _page_units(main: Path, branch: str) -> set[str]:
''','''def _pages_passed(main: Path, branch: str) -> set[str]:
    """过了、而且还算数的页面测试:在现在的内容上过的;在更早的提交上过的,之后只并进了没冲突的工作分支、或只动了测试文件(动到的那几份
    不算)的也算。"""
    out = {x["file"] for r in _runs(main, branch) for x in r["files"] if x["final"] in PASSED}
    for f in Path.home().glob(".cache/test-suite/*/runs/*.json"):
        try:
            r = json.loads(f.read_text(encoding="utf-8"))
        except ValueError:
            continue
        if not (RUN_KEYS <= r.keys() and r["commit"] and not r["dirty"]) or _git(main, "merge-base", "--is-ancestor", r["commit"], branch, check=False).returncode:
            continue
        own = _git(main, "log", "--first-parent", "--no-merges", "--name-only", "--format=", f"{r['commit']}..{branch}").stdout.split()
        if all(x.startswith(("tests/", "path2_web_ui/tests/", "path2_web_ui/e2e/")) or x == F.PAGE_TESTS for x in own):
            redo = {f"cmd:e2e-{Path(x).name.removesuffix('.spec.ts')}" for x in own if x.startswith("path2_web_ui/e2e/")}
            shared = any(x.startswith("path2_web_ui/e2e/") and not x.endswith(".spec.ts") for x in own)
            out |= set() if shared else {x["file"] for x in r["files"] if x["final"] in PASSED} - redo
    return out


def _page_units(main: Path, branch: str) -> set[str]:
'''),
('''    if todo := pages - {x["file"] for x in seen if x["final"] in PASSED}: ''','''    if todo := pages - _pages_passed(main, branch): '''),
])
