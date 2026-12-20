"""两份提议合起来之后,「他某日定」的标记还剩哪几处。每处标记:原句、被谁删、两边补回的字里有没有同一天的标记。只读。
用法: uv run python docs/research/2026-12-19_annotation-round-bloat-audit/repro/critic_marks.py"""
import contextlib, io, re, sys
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
with contextlib.redirect_stdout(io.StringIO()):
    import cuts_checks as C
    import texts_ledger as T
    C.compute()
MARK = re.compile(r"他 (20\d\d-\d\d-\d\d)(?:、\d\d-\d\d)*[^（）。；]{0,14}?(?:定|认过|选)|用户定了[^）]*|用户[^（）。；]{0,6}定")
left, lost = [], []
for f in sorted(set(T.FILES) | {c[1] for c in C.C}):
    t = T.base(f)
    td = [(*T.locate(t, x), x["new"], "搬" if x["to"] else "texts") for x in T.E if x["f"] == f]
    cd = [(*C.span(t, c[3]), c[4], "checks " + c[0]) for c in C.C if c[1] == f]
    for m in MARK.finditer(t):
        hits = [(w, n) for a, b, n, w in td + cd if a < m.end() and m.start() < b and w != "搬"]
        day = m.group(1) or ""
        kept = [w for w, n in hits if day and day in n]
        s = t[max(0, m.start() - 34):m.end()].replace("\n", " ")
        row = (Path(f).name, m.group(0)[:30], s[-64:], [w for w, _ in hits], kept)
        (lost if hits and len(kept) < len(hits) else left).append(row)
print("原有", len(left) + len(lost), "处;原样或补回留着", len(left), "处")
for r in lost: print("- 被删:", *r, sep=" | ")
days = {}
for r in left: days.setdefault(re.sub(r"[^0-9-]", "", r[1])[:10], []).append((r[0], r[2][-40:]))
print("\n留着的,按日期:")
for d, v in sorted(days.items()): print(d or "(没写日期)", len(v), v if len(v) < 4 else v[:6])
