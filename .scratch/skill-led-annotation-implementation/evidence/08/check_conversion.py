"""验收 2、3 的核对:新代码读旧格式真账本拷贝与旧 4 轮 mapping-before.yaml,和改前代码留底(baseline/)逐项比;
待迁移那一组对着决策期的逐句分类核「属于定义的他的话一条不少」;读前读后 sha256 不变;反馈状态和改前一致。
用法:cd <worktree> && uv run python <本文件> <留底目录> <输入目录> <输出 md>
(留底目录由同目录 baseline.py 在改前提交上跑出;输入目录放真账本与旧 4 轮 mapping-before.yaml 的拷贝)
"""
import hashlib
import json
import sys
from pathlib import Path

import yaml

from path2_web.annotation import ledger as L

BASE, INPUTS, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])

# 决策期逐句分类里住处为「定义」的句子(行、句都从 0 起;只对真账本 2026-12-14 那一份)
DEFINITION = [(0, 2), (5, 0), (6, 0), (7, 0), (8, 0), (9, 0), (9, 1), (10, 0), (10, 2), (12, 3), (17, 3), (18, 0),
              (19, 0), (19, 1), (19, 2), (19, 3), (19, 4), (23, 0)]


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def norm_verdicts(v):
    out = {}
    for f, d in (v or {}).items():
        out[f] = {k: sorted(str(x) for x in (d or {}).get(k) or []) for k in ("upheld", "cleared")}
    return dict(sorted(out.items()))


lines = ["# 旧格式账本的读法核对(验收 2)", ""]
bad = 0
for f in sorted(INPUTS.glob("*.yaml")):
    before = sha(f)
    raw = yaml.safe_load(f.read_text(encoding="utf-8"))
    led = L.read_session((raw or {}).get("session"))
    after = sha(f)
    base = json.loads((BASE / (f.stem + ".json")).read_text())
    s = led.session
    lines.append(f"## {f.name}")
    lines.append(f"- sha256 读前 `{before[:16]}…` 读后 `{after[:16]}…`:{'一样' if before == after else '变了!'}")
    bad += before != after
    if not raw.get("session"):
        lines.append(f"- 没有会话段:读成空账本 {s}")
        lines.append("")
        continue
    ok = s.get("snapshot") == base["snapshot"]
    lines.append(f"- 快照:{'一样' if ok else '不一样!'}")
    bad += not ok
    ok = (s.get("by_session") or {}).get("tags", {}) == (base["tags"] or {})
    lines.append(f"- 原因标签 {len(base['tags'] or {})} 条:{'一样' if ok else '不一样!'}")
    bad += not ok
    got = L.user_verdicts(L.now(s))
    ok = got == norm_verdicts(base["verdicts"])
    lines.append(f"- 逐天判断:{'一样' if ok else '不一样!'} {got}")
    bad += not ok
    conds = (s.get("by_session") or {}).get("conditions") or {}
    places = (s.get("user") or {}).get("places") or {}
    todos = (s.get("user") or {}).get("todos") or []
    reads = (s.get("by_session") or {}).get("readings") or {}
    conv = led.conversion
    rn = base["renames"]

    def cur(w):
        node, dot, rest = w.partition(".")
        while node in rn:
            node = rn[node]
        return node + dot + rest
    lines.append("")
    lines.append("| 行 | where | 开头词 | 句数(改前 / 改后) | 去处 | 逐项 |")
    lines.append("|---|---|---|---|---|---|")
    for r in base["rows"]:
        n = r["i"] + 1
        mine = [x for x in conv.sentences if x.row == n and x.k >= 0]
        checks = []
        if len(mine) != len(r["sentences"]):
            checks.append("句数对不上!")
            bad += 1
        if r["head"] in ("from_definition", "from_choice", "by_session", "unmeasured", "for_tuning") and r["where"] != "none":
            c = conds.get(cur(r["where"]))
            if c is None:
                checks.append("条件不见了!")
                bad += 1
            else:
                miss = [x for x in r["from"] if x not in c.get("from", [])]
                miss += [f"{x['fid']} {x['role']} {x['number']}" for x in r["cites"]
                         if {"feature": x["fid"], "item": f"{x['role']} {x['number']}" + (f" / 口径 {x['measure']}" if x['measure'] else ""), "use": x["use"]} not in c.get("reads", [])]
                miss += [x["fid"] for x in r["feature_sources"] if x["fid"] not in c.get("sources", [])]
                miss += [i for x in r["cut_refs"] for i in x["ids"] if i not in c.get("cuts", [])]
                miss += [cur(nd) for x in r["reads"] for nd in x["nodes"] if cur(nd) not in c.get("segment", [])]
                miss += [f"{a}/{b}" for x in r["reads"] for a, b in x["lines"] if f"{a}/{b}" not in c.get("lines", [])]
                checks.append("条件:from、引条目、出自特征、切法记录、读哪一段都在" if not miss else f"缺 {miss}!")
                bad += bool(miss)
        if r["head"] == "pending":
            t = [x for x in conv.sentences if x.row == n and x.k == -1]
            checks.append(f"待办 {t[0].place}" if t else "待办不见了!")
            bad += not t
        for x in r["readings"]:
            k = f"{x['fid']}/{x['line']}"
            ok = k in reads
            checks.append(f"读法 {k}" + ("" if ok else " 不见了!"))
            bad += not ok
        for d in r["decisions"]:
            if d["kind"] == "escalation":
                keys = [f"escalation {d['ids'][0]}"] if d["ids"] else [f"escalation {x}" for x in r["from"] if x.startswith("f-")]
                ok = all(k in places for k in keys)
                checks.append(f"升级题 {'、'.join(keys)}" + ("" if ok else " 不见了!"))
                bad += not ok
            if d["kind"] == "consent":
                ok = all(f"counts {x}" in places for x in d["ids"])
                checks.append("不再作数" + ("" if ok else " 不见了!"))
                bad += not ok
        if r["renames"]:
            checks.append("改名照最后的名字换掉")
        if r["std"]:
            checks.append("标准化那一批不搬")
        dest = ";".join(f"{x.k}:{'、'.join(x.to)}" for x in mine)
        lines.append(f"| {n} | {r['where']} | {r['head']} | {len(r['sentences'])} / {len(mine)} | {dest} | "
                     f"{';'.join(checks) or '—'} |")
    lines.append("")
    lines.append(f"- 待迁移那一组 {len(conv.to_migrate)} 句;别的说明:{';'.join(conv.notes) or '无'}")
    if f.name == "ledger-real.yaml":
        tm = {(x["row"] - 1, next(s.k for s in conv.sentences if s.row == x["row"] and s.text == x["text"]))
              for x in conv.to_migrate}
        miss = [d for d in DEFINITION if d not in tm]
        lines.append(f"- 决策期逐句分类里住处为「定义」的 {len(DEFINITION)} 句,在待迁移那一组里的 "
                     f"{len(DEFINITION) - len(miss)} 句" + (f",缺 {miss}!" if miss else ",一条不少"))
        bad += bool(miss)
        extra = sorted(tm - set(DEFINITION))
        lines.append(f"- 待迁移那一组里另有 {len(extra)} 句不在「定义」那几行(宁多不少):{extra}")
    lines.append("")
# 转出的新形状整段写得进新格式(迁移在副本上的做法),写完读回一样
import shutil
import tempfile
with tempfile.TemporaryDirectory() as td:
    for f in sorted(INPUTS.glob("*.yaml")):
        raw = yaml.safe_load(f.read_text(encoding="utf-8"))
        if not (raw or {}).get("session"):
            continue
        cp = Path(td) / f.name
        shutil.copy(f, cp)
        conv = L.load(cp).session
        try:
            L.write_session(cp, conv, replace_legacy=True)
            ok = L.load(cp).session == conv and not L.load(cp).legacy
            lines.append(f"- {f.name} 转出的新形状在临时拷贝上整段写成新格式:{'写得进、读回一样' if ok else '读回不一样!'}")
        except L.LedgerError as e:
            ok = False
            lines.append(f"- {f.name} 转出的新形状写不进新格式:{e}!")
        bad += not ok
lines.insert(1, f"结论:{'全部对得上' if not bad else f'{bad} 处对不上'}")
OUT.write_text("\n".join(lines), encoding="utf-8")
print("bad", bad)
