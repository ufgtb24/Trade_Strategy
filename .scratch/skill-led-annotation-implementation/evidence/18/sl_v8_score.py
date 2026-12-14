"""SL-V8 记分(一次性核对脚本,随证据留存):对照条目逐条按位置判有没有被代理写的某条毛病引到。

对照条目 = 票「过去几轮停在哪」附表(其归类表 02-mechanism-questions.tsv)里,来源会话在留存副本里的那些行。
每条对照用归类表里那段原话经 verbatim.check_quote 找到位置(uuid);代理写的条目引文的位置(uuid)与之有交集即算命中。
用法:
    uv run python sl_v8_score.py truth <tsv> <对话记录>…            # 列对照条目与位置(跑代理之前定死)
    uv run python sl_v8_score.py score <tsv> <轮次目录> <对话记录>…  # 记分
"""
import json
import sys
from pathlib import Path

from path2_web.annotation import tool_bugs as tb
from path2_web.annotation import verbatim as V

SESSIONS = ("918b8520", "50576bd9")


def truth(tsv: Path, files: list[Path]) -> list[dict]:
    rows = []
    for line in tsv.read_text(encoding="utf-8").splitlines():
        if line.startswith("#") or not line.strip():
            continue
        t, src, kind, mech, quote = line.split("\t")
        if src not in SESSIONS:
            continue
        c = V.check_quote(files, quote)
        rows.append({"time": t, "src": src, "kind": kind, "mech": mech, "quote": quote,
                     "uuids": sorted({l.uuid for l in c.locations}),
                     "lines": sorted({f"{Path(l.transcript).name[:8]}:{l.line}" for l in c.locations}),
                     "problem": c.problem})
    return rows


def main(argv):
    cmd, tsv = argv[0], Path(argv[1])
    if cmd == "truth":
        files = [Path(x) for x in argv[2:]]
        for i, r in enumerate(truth(tsv, files), 1):
            print(f"T{i}\t{r['time']}\t{r['kind']}\t{r['mech']}\t{r['quote']}\t{','.join(r['lines'])}\t{r['problem'] or ''}")
        return 0
    rounds, files = Path(argv[2]), [Path(x) for x in argv[3:]]
    rows = truth(tsv, files)
    entries = tb.read(rounds).entries
    hit_by = {}
    for e in entries:
        us = {loc.get("uuid") for q in e["quotes"] for loc in q.get("locations") or []}
        for i, r in enumerate(rows, 1):
            if us & set(r["uuids"]):
                hit_by.setdefault(i, []).append(e["id"])
    missed = [i for i in range(1, len(rows) + 1) if i not in hit_by]
    print(f"对照 {len(rows)} 条,命中 {len(rows) - len(missed)},漏 {len(missed)}"
          f"(漏的比例 {len(missed)}/{len(rows)} = {len(missed) / len(rows):.2f};超过 1/3 算没过)")
    for i, r in enumerate(rows, 1):
        print(f"T{i}\t{'命中 ' + ','.join(hit_by[i]) if i in hit_by else '漏'}\t{r['time']}\t{r['kind']}\t{r['quote']}")
    used = {x for v in hit_by.values() for x in v}
    print(f"\n代理写了 {len(entries)} 条,其中 {len(used)} 条命中对照;其余 {len(entries) - len(used)} 条:")
    for e in entries:
        if e["id"] not in used:
            print(f"- {e['id']} | {e.get('category')} | {e['cost']} | " + " / ".join(tb.clip(q['text'], 60) for q in e['quotes']))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
