"""文字对文字的片段账：每条是一处改法(原文片段 → 换成什么)，省几个字由 rules.py 的 chars() 算。只读，不改正式文件。

    uv run python docs/research/2026-12-19_annotation-round-bloat-audit/repro/texts_ledger.py          # 打印逐簇、逐文件的数
    uv run python …/texts_ledger.py --write                                                            # 另把瘦身后的样子写进 repro/瘦身后/

原文一律取 BASE 那个提交里的。片段用「起头几个字 … 收尾几个字」定位，起头必须在文件里只出现一次，片段之间不许重叠。
字母标记在别的改法都做完之后再去(STRIP)，所以它省的数不和别的簇重复计。
"""
from __future__ import annotations

import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True,
                           cwd=Path(__file__).parent).stdout.strip())
sys.path.insert(0, str(ROOT / ".claude/skills/annotation-fix/scripts"))
from rules import chars  # noqa: E402

BASE = "6086f01b"
SK = ".claude/skills/annotation-round/"
R = SK + "references/"
AG = ".claude/agents/"
FILES = [SK + "SKILL.md"] + [R + n + ".md" for n in (
    "agents", "between-rounds", "cutoff-chart", "digest", "ledger", "line-heads", "market-behavior", "questions",
    "reading-feedback", "remarks", "resume", "sentence-landing", "tool-bugs", "writing-app")] + [
    AG + "annotation-fact-check.md", AG + "annotation-unjudged-days.md"]
STRIP = re.compile(r"（[A-T]2?(?:、[A-T]2?)*）")
HEAD_LETTERS = re.compile(r"每条后面括号里的字母是它防的那类错，见 SKILL\.md「防的错」。")

E: list[dict] = []       # 片段账
NEW: dict[str, list] = {}   # 新文件:开头 + 从哪些片段搬来


def e(cluster, f, a, b, new="", mark="", to=None):
    """cluster 簇号；f 文件；a 起头、b 收尾(含)，b 为 None 时片段就是 a；new 换成什么；mark 有没有「他定」；to 搬去哪份新文件。"""
    E.append(dict(c=cluster, f=f, a=a, b=b, new=new, mark=mark, to=to))


exec((Path(__file__).parent / "texts_entries.py").read_text(encoding="utf-8"))


def base(f):
    r = subprocess.run(["git", "show", f"{BASE}:{f}"], capture_output=True, text=True, cwd=ROOT)
    assert r.returncode == 0, f
    return r.stdout


def locate(t, x):
    n = t.count(x["a"])
    assert n == 1, f"{x['f']}：起头出现 {n} 次：{x['a'][:60]}"
    i = t.index(x["a"])
    if x["b"] is None:
        return i, i + len(x["a"])
    j = t.find(x["b"], i)
    assert j >= 0, f"{x['f']}：找不到收尾：{x['b'][:60]}（起头 {x['a'][:40]}）"
    return i, j + len(x["b"])


def build():
    out, rows, moved = {}, [], defaultdict(dict)
    for f in FILES:
        t = base(f)
        spans = sorted((*locate(t, x), k) for k, x in enumerate(E) if x["f"] == f)
        for (a, b, k), (c, d, m) in zip(spans, spans[1:]):
            assert b <= c, f"{f}：片段重叠：{E[k]['a'][:40]} / {E[m]['a'][:40]}"
        new, at = [], 0
        for a, b, k in spans:
            x = E[k]
            old = t[a:b]
            rows.append(dict(x, old=old, line=t[:a].count("\n") + 1, end=t[:b].count("\n") + 1,
                             save=chars(old) - chars(x["new"])))
            if x["to"]:
                moved[x["to"]][k] = old
            new += [t[at:a], x["new"]]
            at = b
        out[f] = "".join(new) + t[at:]
    for f, (head, fix) in NEW.items():
        body = head + "\n\n".join(v.strip() for _, v in sorted(moved[f].items())) + "\n"
        for a, b in fix:
            assert body.count(a) >= 1, f"{f}：新文件里找不到：{a[:50]}"
            body = body.replace(a, b)
        out[f] = body
    letters = {}
    for f in list(out):
        t = HEAD_LETTERS.sub("", STRIP.sub("", out[f]))
        letters[f] = chars(out[f]) - chars(t)
        out[f] = t
    return out, rows, letters


def main():
    out, rows, letters = build()
    by = defaultdict(lambda: [0, 0, 0])
    for r in rows:
        by[r["c"]][0] += 1
        by[r["c"]][1] += r["save"]
        by[r["c"]][2] += r["save"] if r["f"].endswith("SKILL.md") else 0
    print("## 逐簇：处数、省字(搬走的也算在原文件省下)、其中 SKILL.md")
    for c in sorted(by):
        print(f"{c}\t{by[c][0]}\t{by[c][1]}\t{by[c][2]}")
    print("\n## 逐处")
    for r in rows:
        print(f"{r['c']}\t{r['f'].split('/')[-1]}:{r['line']}-{r['end']}\t{r['save']}\t{r['mark']}\t"
              f"{'搬到 ' + r['to'].split('/')[-1] if r['to'] else ''}\t{r['old'][:36]!r}")
    print("\n## 逐文件：现在、改后(去字母前)、去掉的字母、改后")
    a = b = 0
    for f in [*FILES, *NEW]:
        was = chars(base(f)) if f in FILES else 0
        now = chars(out[f])
        a, b = a + was, b + now
        print(f"{f.split('/')[-1]}\t{was}\t{now + letters[f]}\t{letters[f]}\t{now}")
    print(f"合计\t{a}\t\t{sum(letters.values())}\t{b}\t省 {a - b}")
    if "--write" in sys.argv:
        d = Path(__file__).parent / "瘦身后"
        d.mkdir(exist_ok=True)
        for f, t in out.items():
            (d / (("SKILL" if f.endswith("SKILL.md") else Path(f).stem) + ".after.md")).write_text(t, encoding="utf-8")
        print("写进", d)


if __name__ == "__main__":
    main()
