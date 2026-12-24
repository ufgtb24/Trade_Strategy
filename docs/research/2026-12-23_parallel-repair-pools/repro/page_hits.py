"""31 件各自真动到的文件,照页面测试清单挑得中哪几份;每一对「我这批已经测过、别的批先合进来」要补哪几份(两边都挑中的)。只挑不跑。
结果存 page_hits.json 给 policy_sim2.py 用。B1、D4 没有单独的提交,按会动的文件估(带 e)。"""
import subprocess, json, os, itertools
import items as I
R = I.R; SEL = os.path.expanduser("~/.claude/skills/test-suite/scripts/select_tests.py")
C = {"12-18 上午 9 件": {"A1": ["af04f441", "fec03f29", "2d3d016a"], "P1": ["9b211bed"], "A2": ["f1338edb"], "A3": ["14260fce"], "P1b": ["fed185a2"], "P3": ["05bf3b20"], "P3b": ["3a299eba"], "P5": ["24ef4367"], "P4": ["97ab764a"]},
     "12-19 凌晨 5 件": {"P6": ["02b503b4"], "A5": ["6bf28919"], "P7": ["2d5f9e5d"], "A6": ["72818398"], "A7": ["7bfc3526"]},
     "12-20 上午 6 件": {"B1": "e .claude/skills/annotation-round/SKILL.md path2_web/annotation/round_checks.py .claude/skills/annotation-round/scripts/round_step.py", "B2": ["d472590a^1..d472590a"], "B3": ["e599dd03", "bab69c8d"], "B2'": "e path2_web_ui/src/components/QuestionRow.vue", "B4": ["e08e3475", "dda3ab7f"], "B5": ["6cac05f8^1..6cac05f8"]},
     "12-22 一天 7 件": {"C1": ["9b1bf40f^1..9b1bf40f"], "B3": ["e599dd03", "bab69c8d"], "B4": ["e08e3475", "dda3ab7f"], "B9": ["36ba9a43", "83d237d0"], "W3": ["9d4cf4b0^1..9d4cf4b0"], "C2": I.I["C2"][7], "C3": ["c9a2772b^1..c9a2772b"]},
     "12-23 凌晨 4 件": {"D1": ["4c86e47b"], "D2": I.I["D2"][7], "D3": I.I["D3"][7], "D4": "e path2_web/annotation/fix_window.py path2_web/annotation/fix_launch.py .claude/skills/annotation-fix/scripts/window.py .claude/skills/annotation-round/scripts/tool_bug.py"}}
def picks(fs):
    fs = [f for f in fs if f != ".test-suite-e2e"]                     # 清单本身是生成的,合回时重跑脚本再写
    o = subprocess.run(["python3", SEL, "--root", R, "--manifest", ".test-suite-e2e", "--files", *fs], cwd=R, capture_output=True, text=True).stdout
    return sorted(l[6:] for l in o.splitlines() if l.startswith("pick: "))
out = {}
for day, xs in C.items():
    for k, c in xs.items():
        fs = c.split()[1:] if isinstance(c, str) else sorted(I.files(c)); p = picks(fs)
        code = any(not (f.endswith(".md") or f.startswith("docs/")) for f in fs)
        out.setdefault(day, {})[k] = dict(pages=p, code=code); print(day[:5], k, "挑中", len(p), "份", "(估)" if isinstance(c, str) else "", "" if code else "只有说明文字")
json.dump(out, open("page_hits.json", "w"), ensure_ascii=False)
uniq = {(d if k in ("A1", "D4") else "", k): v for d, x in out.items() for k, v in x.items()}
n = [len(v["pages"]) for v in uniq.values()]; print("去重后", len(n), "件; 挑中 60 份以上", sum(x >= 60 for x in n), "; 1~59 份", sum(0 < x < 60 for x in n), "; 0 份", sum(x == 0 for x in n))
pr = [len(set(a["pages"]) & set(b["pages"])) for d, x in out.items() for a, b in itertools.combinations(x.values(), 2)]
print("同一段日子里的对", len(pr), ": 要补 60 份以上", sum(x >= 60 for x in pr), "; 1~59", sum(0 < x < 60 for x in pr), "; 一份不补", sum(x == 0 for x in pr))
