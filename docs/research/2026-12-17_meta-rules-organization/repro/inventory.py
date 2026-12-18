"""盘点非 meta 规则文件的大小与 token 估算（一次性脚本，研究用）。

token 系数沿用上一项研究 repro/fit_token_coef.py 的拟合：
中文每字 1.15~1.30 token，其他字符每字 0.33~0.46 token（英文文档取 0.33 端更准）。
输出：每个文件的行数、字符数、中文字数、token 两端；skill / agent 的 description 长度；
CLAUDE.md 按节（## 标题）或按条（顶层 - 列表项）切分的大小。
"""
import re
import sys
from pathlib import Path

HOME = Path.home()
TS = HOME / "PycharmProjects/Trade_Strategy"
CJK = re.compile(r"[\u3000-\u303f\u4e00-\u9fff\uff00-\uffef]")


def tok(text):
    c = len(CJK.findall(text))
    o = len(text) - c
    return c, round((c * 1.15 + o * 0.33) / 1000, 2), round((c * 1.30 + o * 0.46) / 1000, 2)


def row(p, label=None):
    t = Path(p).read_text(encoding="utf-8")
    c, lo, hi = tok(t)
    print(f"{label or p}\t{t.count(chr(10))}\t{len(t)}\t{c}\t{lo}-{hi}k")


def frontmatter(t):
    m = re.match(r"^---\n(.*?)\n---\n", t, re.S)
    return m.group(1) if m else ""


def desc(p):
    t = Path(p).read_text(encoding="utf-8")
    fm = frontmatter(t)
    m = re.search(r"^description:\s*(.*?)(?=^\w[\w-]*:|\Z)", fm, re.S | re.M)
    d = m.group(1).strip() if m else ""
    dmi = "disable-model-invocation: true" in fm
    paths = "paths:" in fm
    c, lo, hi = tok(d)
    return len(d), lo, hi, dmi, paths


def sections(p, mode):
    lines = Path(p).read_text(encoding="utf-8").split("\n")
    starts = []
    for i, ln in enumerate(lines):
        if mode == "h2" and ln.startswith("## "):
            starts.append(i)
        if mode == "bullet" and ln.startswith("- "):
            starts.append(i)
    starts.append(len(lines))
    if mode == "h2" and starts[0] != 0:
        starts.insert(0, 0)
    for a, b in zip(starts, starts[1:]):
        seg = "\n".join(lines[a:b])
        c, lo, hi = tok(seg)
        print(f"  L{a+1}-{b}\t{len(seg)}\t{lo}-{hi}k\t{lines[a][:40]}")


def main():
    print("## 文件\t行\t字符\t中文字\ttoken")
    user_files = [HOME / ".claude/CLAUDE.md"] + sorted((HOME / ".claude/rules").glob("*.md")) + [HOME / ".claude/skills/CONVENTIONS.md"]
    for f in user_files:
        row(f, str(f).replace(str(HOME), "~"))
    us = ["agent-team", "clash-verge-add-isp", "customize-issue-tracker", "dlproxy", "env-note-keeper",
          "human-ticket", "page-screenshot", "parallel-tickets", "test-suite", "worktree-prep", "write-user-doc"]
    for s in us:
        for f in sorted((HOME / ".claude/skills" / s).rglob("*.md")):
            if "notes/" in str(f) and f.name != "INDEX.md":
                continue
            row(f, str(f).replace(str(HOME), "~"))
    for f in [TS / "CLAUDE.md", TS / "GLOSSARY-MAP.md"] + sorted((TS / ".claude/rules").glob("*.md")) + sorted((TS / "docs/agents").glob("*.md")) + sorted((TS / ".claude/agents").glob("*.md")):
        row(f, str(f.relative_to(TS)))
    for f in sorted((TS / ".claude/skills").rglob("*.md")):
        row(f, str(f.relative_to(TS)))

    print("\n## description（常驻清单）\t字符\ttoken\t仅手动\tpaths")
    tot = [0, 0, 0]
    for s in us:
        n, lo, hi, dmi, paths = desc(HOME / ".claude/skills" / s / "SKILL.md")
        print(f"user:{s}\t{n}\t{lo}-{hi}k\t{dmi}\t{paths}")
        if not dmi:
            tot[0] += n; tot[1] += lo; tot[2] += hi
    for f in sorted((TS / ".claude/skills").glob("*/SKILL.md")):
        n, lo, hi, dmi, paths = desc(f)
        print(f"proj:{f.parent.name}\t{n}\t{lo}-{hi}k\t{dmi}\t{paths}")
        if not dmi:
            tot[0] += n; tot[1] += lo; tot[2] += hi
    print(f"模型可调 skill description 合计\t{tot[0]}\t{round(tot[1],2)}-{round(tot[2],2)}k")
    at = [0, 0, 0]
    for f in sorted((TS / ".claude/agents").glob("*.md")):
        n, lo, hi, dmi, paths = desc(f)
        print(f"agent:{f.stem}\t{n}\t{lo}-{hi}k")
        at[0] += n; at[1] += lo; at[2] += hi
    print(f"agent description 合计\t{at[0]}\t{round(at[1],2)}-{round(at[2],2)}k")

    print("\n## 用户级 CLAUDE.md 按条")
    sections(HOME / ".claude/CLAUDE.md", "bullet")
    print("\n## 项目 CLAUDE.md 按节")
    sections(TS / "CLAUDE.md", "h2")


if __name__ == "__main__":
    main()
