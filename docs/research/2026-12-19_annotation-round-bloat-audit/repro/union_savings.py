"""把 texts 的片段账(texts_entries.py)和 checks 的候选(cuts_checks.py)叠在一起,算不重复计的省字。
按基准提交逐字标:哪几个字被 texts 删(搬去新文件的不算删)、被 checks 删、是字母标记。
合计 = 两边删掉的字的并集 − 两边补回的字(checks 的一条整个落在 texts 删掉的片段里时,它补回的字不计)。只读。"""
import re, sys, io, contextlib
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import cuts_checks as C
with contextlib.redirect_stdout(io.StringIO()):
    import texts_ledger as T
chars = C.rules.chars
mine = {}
for r, (i, f, k, old, new, *_rest) in zip(C.compute(), C.C):
    assert r["id"] == i
    mine.setdefault(f, []).append(r)
files = sorted(set(T.FILES) | set(mine))
tot_t = tot_c = tot_u = 0
inside, by_kind = [], {}
add_by_kind = {}
for f in files:
    t = T.base(f)
    n = len(t)
    sol = [not ch.isspace() for ch in t]
    td, cd = bytearray(n), bytearray(n)
    tnew = 0
    for x in T.E:
        if x["f"] != f or x["to"]:
            continue
        a, b = T.locate(t, x)
        td[a:b] = b"\1" * (b - a); tnew += chars(x["new"])
    for m in [*T.STRIP.finditer(t), *T.HEAD_LETTERS.finditer(t)]:
        td[m.start():m.end()] = b"\1" * (m.end() - m.start())
    tnew_letters = 0
    cnew = cnew_u = 0
    for r in mine.get(f, []):
        a, b = C.span(t, next(c[3] for c in C.C if c[0] == r["id"]))
        fresh = sum(sol[p] and not td[p] for p in range(a, b))
        nw = chars(T.STRIP.sub("", r["new"])) if fresh else 0
        if fresh <= 2: inside.append(r["id"]); nw = 0
        cd[a:b] = b"\1" * (b - a)
        cnew += chars(r["new"]); cnew_u += nw
        add_by_kind[r["kind"]] = add_by_kind.get(r["kind"], 0) + fresh - nw
    dt = sum(s and d for s, d in zip(sol, td)) - tnew
    dc = sum(s and d for s, d in zip(sol, cd)) - cnew
    du = sum(s and (x or y) for s, x, y in zip(sol, td, cd)) - tnew - cnew_u
    tot_t += dt; tot_c += dc; tot_u += du
    print(f"{Path(f).name:28s} texts {dt:6d}  checks {dc:6d}  合起来 {du:6d}  checks 另外多省 {du - dt:6d}")
print(f"{'合计':26s} texts {tot_t}  checks {tot_c}  合起来 {tot_u}  checks 另外多省 {tot_u - tot_t}")
print("按类(checks 另外多省):", add_by_kind)
print("checks 里整条已被 texts 删掉的:", inside)
