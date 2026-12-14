"""票 02：每轮交给用户读的量与题数（只读 outputs/annotation_rounds/new_step/ 下的轮次产物）。

数法：
- 字数 = Python len()（一个汉字、一个字母、一个标点各算 1）；
  「去注释」= 去掉 <!-- ... --> 注释（给脚本核对用的记号，交给用户时去掉）；
  「去链接地址」= 再把 markdown 链接 [字](地址) 只留「字」（渲染后看不到地址）。
- 题数：第 3、4 轮清单有机器记号，数 @answer（作答了的题）与 @defer（顺延的题）；
  第 1、2 轮清单没有记号，数「二、要你定」一节下面的编号行（手数，脚本只列出那一节给人核）。
- 报告「下一轮要问你的」一节：数这一节里以「- 」或「数字.」开头的顶层条目。
"""
import re, pathlib
D = pathlib.Path("outputs/annotation_rounds/new_step")
ROUNDS = ["2026-11-16-1", "2026-11-16-2", "2026-11-19-1", "2026-12-11-1"]
COMMENT = re.compile(r"<!--.*?-->", re.S)
LINK = re.compile(r"\[([^\]]*)\]\([^)]*\)")

def sizes(p):
    t = p.read_text(encoding="utf-8")
    nc = COMMENT.sub("", t)
    return len(t), len(nc), len(LINK.sub(r"\1", nc))

def section(text, title_pat):
    m = re.search(rf"^##+ [^\n]*{title_pat}[^\n]*\n(.*?)(?=^## |\Z)", text, re.S | re.M)
    return m.group(1) if m else None

for r in ROUNDS:
    print(f"== {r}")
    for kind in ("plan", "report", "after"):
        p = D / f"{r}.{kind}.md"
        if p.exists():
            a, b, c = sizes(p)
            print(f"  {kind}: 原文 {a} 字，去注释 {b}，再去链接地址 {c}")
    plan = (D / f"{r}.plan.md").read_text(encoding="utf-8")
    ans = re.findall(r"<!-- @answer (\d+):", plan)
    dfr = re.findall(r"<!-- @defer (\d+):", plan)
    print(f"  清单记号：@answer {len(set(ans))} 题 {sorted(set(map(int, ans)))}；@defer {len(set(dfr))} 题 {sorted(set(map(int, dfr)))}")
    sec = section(plan, "要你定")
    if sec is not None:
        items = re.findall(r"^(\d+)\. ", sec, re.M)
        print(f"  「要你定」一节编号行：{len(items)} {items}")
    rep = (D / f"{r}.report.md").read_text(encoding="utf-8")
    nxt = section(rep, "下一轮要问你的")
    if nxt is not None:
        items = re.findall(r"^(?:- |\d+\. )", nxt, re.M)
        print(f"  报告「下一轮要问你的」顶层条目：{len(items)}；这一节 {len(COMMENT.sub('', nxt))} 字")
