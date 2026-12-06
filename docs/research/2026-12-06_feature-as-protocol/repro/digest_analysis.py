"""一次性:拆开量 digest_sections.py 存下的两份摘要(digest_A.md、digest_B.md,放在本目录)。

- 各节:总字数(Python len)、中文字数(CJK 统一表意文字)、其余字数(日期、链接、编号、标点、空白等);
- 两份的规模:issue 数、反馈处数、样本张数、带行的记录数与行数、原子出现次数;
- 几块单价:按原子分组每一条、逐行的行首每一行(拆成「行首里列见到的段」与其余)、样本一节里每个框那一行、
  issue 一节里按天列日子的部分。
用法:.venv/bin/python docs/research/2026-12-06_feature-as-protocol/repro/digest_analysis.py
"""
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
CJK = re.compile(r"[一-鿿]")


def split(text: str) -> list[tuple[str, str]]:
    out, name, buf = [], "(开头)", []
    for line in text.splitlines(keepends=True):
        m = re.match(r"^## (.+)$", line)
        if m:
            out.append((name, "".join(buf)))
            name, buf = m.group(1).strip(), []
        buf.append(line)
    out.append((name, "".join(buf)))
    return out


def cjk(s: str) -> int:
    return len(CJK.findall(s))


def table(title: str, secs: list[tuple[str, str]]) -> None:
    tot = sum(len(t) for _, t in secs)
    tot_c = sum(cjk(t) for _, t in secs)
    print(f"== {title}:总 {tot} 字(中文 {tot_c}、其余 {tot - tot_c}) ==")
    print(f"  {'总字':>7} {'占比':>6} {'中文':>6} {'中文占比':>7} {'其余':>6}  节")
    for name, t in secs:
        n, c = len(t), cjk(t)
        print(f"  {n:7d} {n / tot * 100:5.1f}% {c:6d} {c / tot_c * 100:6.1f}% {n - c:6d}  {name}")
    print()


def scale(title: str, text: str, secs: dict) -> None:
    m = re.search(r"共 (\d+) 个 issue、(\d+) 处", text)
    s = re.search(r"共 (\d+) 张", text)
    lines = secs.get("逐行的行首", "")
    recs = len(re.findall(r"^### ", lines, re.M))
    rows = len(re.findall(r"^- 第 \d+ 行", lines, re.M))
    atoms = secs.get("按原子分组", "")
    entries = len(re.findall(r"^- \[", atoms, re.M))
    print(f"-- {title} 规模:issue {m.group(1) if m else '?'} 个、反馈 {m.group(2) if m else '?'} 处;"
          f"样本 {s.group(1) if s else '?'} 张;带行的记录 {recs} 条、{rows} 行;按原子分组的条目 {entries} 条")


def unit_costs(secs: dict) -> None:
    lines = secs.get("逐行的行首", "")
    head = sum(len(x) for x in re.findall(r"^  - 行首：.*$", lines, re.M))
    seen = sum(len(x) for x in re.findall(r"见到的段 [^（]*", lines))
    rows = len(re.findall(r"^- 第 \d+ 行", lines, re.M))
    print(f"  逐行的行首:共 {len(lines)} 字;其中「行首：」那几行 {head} 字,里面列「见到的段」的部分 {seen} 字;"
          f"除去见到的段,每行约 {(len(lines) - seen) / max(rows, 1):.0f} 字({rows} 行)")
    atoms = secs.get("按原子分组", "")
    ent = re.findall(r"^- \[.*$", atoms, re.M)
    if ent:
        print(f"  按原子分组:{len(ent)} 条,每条平均 {sum(map(len, ent)) / len(ent):.0f} 字;"
              f"组头与说明另 {len(atoms) - sum(map(len, ent))} 字")
    samp = secs.get("样本", "")
    boxes = re.findall(r"^  - 框 .*$", samp, re.M)
    if boxes:
        print(f"  样本一节:框那一行 {len(boxes)} 行(同一个框被几张样本收就列几次),每行平均 "
              f"{sum(map(len, boxes)) / len(boxes):.0f} 字;带属性的 {sum('属性' in b for b in boxes)} 行")
    issue = secs.get("issue", "")
    days = sum(len(x) for x in re.findall(r"(?:范围里在买|你说过还算、还在买|同一次形状上还没评|你说过不算、不计|是你的正样本、按不算算) \d+ 天[^；（]*", issue))
    links = sum(len(x) for x in re.findall(r"\(http[^)]*\)", issue))
    print(f"  issue:共 {len(issue)} 字;按天列日子的部分 {days} 字,链接网址 {links} 字")


def main() -> None:
    for tag, title in (("A", "A. 2026-11-19-1 真摘要"), ("B", "B. 现在的标注模拟下一轮")):
        text = (HERE / f"digest_{tag}.md").read_text(encoding="utf-8")
        secs = split(text)
        table(title, secs)
        d = dict(secs)
        scale(title, text, d)
        unit_costs(d)
        print()


if __name__ == "__main__":
    main()


def issue_parts(text: str) -> None:
    """issue 一节按小块拆开:各组(组头、落在、note、账本与读法过时、各处那几行)与末尾「还没评的日子」「还算与
    正样本冲突的日子」。每块报总字、中文字;各处那几行另报其中链接网址、按天列日子的字。"""
    sec = dict(split(text)).get("issue", "")
    lines = sec.splitlines(keepends=True)
    tail_at = next((i for i, l in enumerate(lines) if l.startswith("还没评的日子")), len(lines))
    groups, tail = lines[:tail_at], lines[tail_at:]
    buckets = {"组头": [], "落在": [], "note": [], "账本与读法": [], "各处": [], "其余": []}
    cur = "其余"
    for l in groups:
        if l.startswith("### "):
            cur = "组头"
        elif l.startswith("- 落在"):
            cur = "落在"
        elif l.startswith("- note"):
            cur = "note"
        elif l.startswith("- 账本") or l.startswith("- 读法过时"):
            cur = "账本与读法"
        elif l.startswith("- 各处"):
            cur = "各处"
        buckets[cur].append(l)
        if cur == "组头":
            cur = "其余"
    conflict_at = next((i for i, l in enumerate(tail) if l.startswith("还算与正样本冲突")), len(tail))
    buckets["还没评的日子"] = tail[:conflict_at]
    buckets["还算与正样本冲突的日子"] = tail[conflict_at:]
    total = len(sec)
    print(f"-- issue 一节拆开(共 {total} 字)")
    for k, ls in buckets.items():
        t = "".join(ls)
        extra = ""
        if k in ("各处", "还没评的日子"):
            links = sum(len(x) for x in re.findall(r"\(http[^)]*\)", t))
            dates = sum(len(x) for x in re.findall(r"\d{4}-\d{2}-\d{2}", t))
            extra = f";其中链接网址 {links} 字,日期 {dates} 字"
        print(f"  {k}:{len(t)} 字({len(t) / total * 100:.1f}%),中文 {cjk(t)}{extra}")


if __name__ == "__main__":
    issue_parts((HERE / "digest_B.md").read_text(encoding="utf-8"))
