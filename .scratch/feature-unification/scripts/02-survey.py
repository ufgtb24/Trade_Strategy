"""票「现有原子逐个归类、自动匹配会多认多少」的清点脚本（只读）。

在仓库根目录跑：
    uv run python .scratch/feature-unification/scripts/02-survey.py

做三件事，全部只读标注（只经 read_annotations），不读行情：
1. 现状重数：每个原子用在哪、每个特征的框、属性、mapping 对应。
2. 把每个原子的用例原话列出来（归类是人读原话判的，判定写在结论文件里，不在脚本里）。
3. 自动匹配：直接用后端 path2_web/annotation/feature_checks.py 的 find_names，先只拿特征名扫，再把原子的字
   也放进名字表扫，按（来源, 位置, 名字）做集合差。

人工标记（一眼看得出不是在说它的、拿不准的）放在同目录 02-judgments.json，键是「来源|位置|名字」。
脚本重跑时把没标过的新命中列在输出末尾。

产出（同目录）：
    02-raw-inventory.json   现状重数的原始数据
    02-raw-matches.json     每一处命中（两套名字表各一份）
    02-output.md            拼好的表，结论文件里的数字表从这里抄
"""
from __future__ import annotations

import datetime as dt
import glob
import json
from collections import Counter, defaultdict
from pathlib import Path

import yaml

from path2_web import config
from path2_web.annotation.feature_checks import find_names, name_index
from path2_web.annotation.store import lines_note, read_annotations

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CTX = 12  # 命中前后各带多少个字当上下文


# ───────────────────────── 读 ─────────────────────────
def load():
    r = read_annotations(config.load_config())
    return r, r["state"]


def atom_spans(lines):
    """一条记录的 note 里，每个原子占的位置：[(起, 止, 字, 行号)]。位置按 lines_note 的拼法算。"""
    out, pos = [], 0
    for k, line in enumerate(lines or []):
        if k:
            pos += 1  # 行与行之间一个换行
        for e in line["body"]:
            if isinstance(e, str):
                pos += len(e)
            else:
                out.append((pos, pos + len(e["atom"]), e["atom"], k))
                pos += len(e["atom"])
    return out


def line_marked(line):
    return "".join(e if isinstance(e, str) else "{" + e["atom"] + "}" for e in line["body"])


def record_kind(kind, rec):
    """这条记录算哪一种用处：feedback（用户自己挑的反馈）/ blind（盲看标记）/ pos / neg（样本）。"""
    if kind == "sample":
        return rec.get("judgment") or "?"
    return "feedback" if rec.get("source") == "picked" else "blind"


def records(state):
    """所有带原话的记录：(种类, 股票, 记录)。"""
    for c in state["charts"]:
        for fb in c.get("feedback") or []:
            yield "feedback", c["symbol"], fb
        for s in c.get("samples") or []:
            yield "sample", c["symbol"], s


# ───────────────────────── 1. 现状重数 ─────────────────────────
def inventory(state):
    atoms: dict = {}
    line_stats = Counter()
    all_lines = []
    for kind, sym, rec in records(state):
        rk = record_kind(kind, rec)
        lines = rec.get("lines") or []
        if lines:
            assert lines_note(lines) == (rec.get("note") or ""), rec["id"]
        for k, line in enumerate(lines):
            in_line = [e["atom"] for e in line["body"] if not isinstance(e, str)]
            heads = [b["node"] for b in line.get("nodes") or []]
            has_stretch = bool(line.get("stretch"))
            row = {
                "record": rec["id"], "kind": rk, "symbol": sym, "pattern": rec.get("pattern"),
                "line": k, "text": line_marked(line), "atoms": in_line, "head_nodes": heads,
                "stretch": line.get("stretch"), "issue": line.get("issue"),
                "span": [rec.get("start") or rec.get("date"), rec.get("end") or rec.get("date")],
                "target": rec.get("target"),
            }
            all_lines.append(row)
            line_stats["lines"] += 1
            if in_line:
                line_stats["lines_with_atom"] += 1
                line_stats["lines_with_atom_and_head" if heads else "lines_with_atom_no_head"] += 1
                line_stats["lines_with_atom_and_stretch"] += has_stretch
            else:
                line_stats["lines_without_atom"] += 1
            for a in dict.fromkeys(in_line):
                d = atoms.setdefault(a, {"text": a, "uses": []})
                d["uses"].append({**row, "times_in_line": in_line.count(a)})
    for a, d in atoms.items():
        uses = d["uses"]
        d["records"] = len({u["record"] for u in uses})
        d["lines"] = len(uses)
        d["occurrences"] = sum(u["times_in_line"] for u in uses)
        d["symbols"] = sorted({u["symbol"] for u in uses})
        by = defaultdict(lambda: {"records": set(), "lines": 0, "occurrences": 0})
        for u in uses:
            b = by[(u["pattern"], u["kind"])]
            b["records"].add(u["record"])
            b["lines"] += 1
            b["occurrences"] += u["times_in_line"]
        d["by_pattern_kind"] = {f"{p}|{k}": {"records": len(v["records"]), "lines": v["lines"],
                                             "occurrences": v["occurrences"]} for (p, k), v in by.items()}
        d["head_nodes"] = dict(Counter(n for u in uses for n in u["head_nodes"]))
        d["lines_no_head"] = sum(1 for u in uses if not u["head_nodes"])
        d["lines_with_stretch"] = sum(1 for u in uses if u["stretch"])
        d["issues"] = sorted({u["issue"] for u in uses if u["issue"]})

    # 特征
    mappings = {}
    for p in sorted(glob.glob(str(ROOT / "path2_apps" / "*" / "mapping.yaml"))):
        m = yaml.safe_load(Path(p).read_text(encoding="utf-8")) or {}
        mappings[Path(p).parent.name] = {"pattern": m.get("pattern"), "features": m.get("features") or {}}
    feats = []
    for f in state["features"]:
        fid = f["id"]
        boxes = [(c["symbol"], b) for c in state["charts"] for b in c.get("boxes") or []]
        as_box = [(s, b["id"]) for s, b in boxes if b["feature"] == fid]
        as_attr = [(s, b["id"], b["attrs"][fid]) for s, b in boxes if fid in (b.get("attrs") or {})]
        d = f.get("definition")
        feats.append({
            "id": fid, "name": f["name"], "has_definition": bool(d), "definition_chars": len(d or ""),
            "definition_structured": bool(d) and any(h in d for h in ("都要有：", "有一种就算：")),
            "boxes": len(as_box), "box_symbols": sorted({s for s, _ in as_box}),
            "attr_total": len(as_attr), "attr_true": sum(1 for *_, v in as_attr if v is True),
            "attr_false": sum(1 for *_, v in as_attr if v is False),
            "mapping": {app: m["features"][fid] for app, m in mappings.items() if fid in m["features"]},
        })
    counts = {
        "patterns": [p["name"] for p in state["patterns"]],
        "charts": len(state["charts"]),
        "feedback_by_source": dict(Counter(r.get("source") for k, _, r in records(state) if k == "feedback")),
        "samples_by_judgment": dict(Counter(r.get("judgment") for k, _, r in records(state) if k == "sample")),
        "records_with_note": sum(1 for *_, r in records(state) if r.get("note")),
        "boxes": sum(len(c.get("boxes") or []) for c in state["charts"]),
        **line_stats,
    }
    return {"counts": counts, "atoms": atoms, "features": feats, "lines": all_lines,
            "mappings": {a: m for a, m in mappings.items()}}


# ───────────────────────── 3. 自动匹配 ─────────────────────────
def sources(state):
    """要扫的文字：[(来源种类, 来源编号, 说明, 文字, 原子位置)]。"""
    out = []
    for kind, sym, rec in records(state):
        if not rec.get("note"):
            continue
        rk = record_kind(kind, rec)
        typ = "反馈 note" if kind == "feedback" else "样本 note"
        out.append((typ, rec["id"], f"{sym} {rec['id']}（{rk}）", rec["note"], atom_spans(rec.get("lines"))))
    for p in state["patterns"]:
        if p.get("definition"):
            out.append(("pattern 定义", "pattern:" + p["name"], f"pattern {p['name']} 的定义", p["definition"], []))
    for f in state["features"]:
        if f.get("definition"):
            out.append(("特征定义", "def:" + f["id"], f"特征「{f['name']}」的定义", f["definition"], []))
    return out


def scan(text, index):
    """find_names 的结果配上位置：[(位置, 名字, 编号集合)]。find_names 每处取最左的命中，所以按它返回的顺序
    逐个从上一处末尾往后找，位置就是它当时对上的位置；末尾断言确认。"""
    out, cur = [], 0
    for name, ids in find_names(text, index):
        p = text.find(name, cur)
        assert p >= 0
        out.append((p, name, sorted(ids)))
        cur = p + len(name)
    assert [(n, sorted(i)) for n, i in find_names(text, index)] == [(n, i) for _, n, i in out]
    return out


def where_in_atoms(p, name, spans):
    """这处命中和用户已标的原子是什么关系。"""
    q = p + len(name)
    for a, b, atom, _ in spans:
        if p == a and q == b:
            return "正好是已标的原子", atom
        if a <= p and q <= b:
            return "在已标的原子里面", atom
        if p < b and a < q:
            return "跨过已标原子的边界", atom
    return "在没标的字里", None


def line_of(text, p):
    a = text.rfind("\n", 0, p) + 1
    b = text.find("\n", p)
    return text[a: b if b >= 0 else len(text)]


def context(text, p, n):
    a, b = max(0, p - CTX), min(len(text), p + n + CTX)
    return (text[a:p] + "【" + text[p:p + n] + "】" + text[p + n:b]).replace("\n", "⏎")


def matches(state):
    feats = state["features"]
    idx_f = name_index(feats)
    atoms = list(dict.fromkeys(e["atom"] for *_, r in records(state) for ln in r.get("lines") or []
                               for e in ln["body"] if not isinstance(e, str)))
    clash = sorted(set(atoms) & set(idx_f))
    idx_fa = dict(idx_f)
    for a in atoms:
        idx_fa.setdefault(a, set())
        idx_fa[a] = set(idx_fa[a]) | {"atom:" + a}
    fname = {f["id"]: f["name"] for f in feats}
    rows = {"features_only": [], "features_and_atoms": []}
    for typ, sid, label, text, spans in sources(state):
        # 用户标成原子的每一回，放进原子的字之后都要按字面原样认回（没有被更长的名字盖住或错位）
        hit = {(p, n) for p, n, _ in scan(text, idx_fa)}
        assert all((a, atom) in hit for a, _, atom, _ in spans), sid
        for key, index in (("features_only", idx_f), ("features_and_atoms", idx_fa)):
            for p, name, ids in scan(text, index):
                rel, atom = where_in_atoms(p, name, spans)
                own = typ == "特征定义" and any(i == sid[4:] for i in ids)
                ln = line_of(text, p)
                rows[key].append({
                    "key": f"{sid}|{p}|{name}", "source_type": typ, "source": sid, "label": label, "pos": p,
                    "name": name, "ids": ids,
                    "is_atom_name": any(i.startswith("atom:") for i in ids),
                    "is_feature_name": any(not i.startswith("atom:") for i in ids),
                    "atom_relation": rel, "atom": atom,
                    "own_definition": own,
                    "quote_line": typ == "特征定义" and ln.lstrip().startswith("出处："),
                    "line": ln, "context": context(text, p, len(name)),
                })
    return {"atoms": atoms, "feature_names": fname, "name_clash": clash, **rows}


# ───────────────────────── 拼输出 ─────────────────────────
DEFAULT_MARK = "用户自己标的"


def judged(x, judg):
    """这处命中的人工标记；正好落在用户已标原子上的，没另写就记「用户自己标的」。"""
    j = judg.get(x["key"])
    if j is None and x["atom_relation"] == "正好是已标的原子" and x["is_atom_name"]:
        return {"mark": DEFAULT_MARK, "why": "", "flags": []}
    return j


TYPES = ["反馈 note", "样本 note", "pattern 定义", "特征定义"]


def table(header, rows):
    out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def by_type(rows):
    c = Counter(r["source_type"] for r in rows)
    return [c.get(t, 0) for t in TYPES] + [len(rows)]


def render(r, inv, m, judg):
    o = []
    w = o.append
    w(f"# 02-survey 原始输出\n\n跑于 {dt.datetime.now():%Y-%m-%d %H:%M}；标注读到：machines={json.dumps(r['machines'])}，"
      f"next_seq={r['next_seq']}，conflicts={len(r['conflicts'])}，unsynced={len(r['unsynced'])}，"
      f"violations={len(r['violations'])}。\n")
    w("## 计数\n\n```json\n" + json.dumps(inv["counts"], ensure_ascii=False, indent=1) + "\n```\n")

    w("## 原子\n")
    rows = []
    for a, d in sorted(inv["atoms"].items(), key=lambda kv: -kv[1]["lines"]):
        bk = "；".join(f"{k}: {v['records']} 条记录 / {v['lines']} 行 / {v['occurrences']} 次" for k, v in d["by_pattern_kind"].items())
        heads = "、".join(f"{n}×{c}" for n, c in d["head_nodes"].items()) or "无"
        rows.append([a, d["records"], d["lines"], d["occurrences"], len(d["symbols"]), bk, heads, d["lines_no_head"],
                     d["lines_with_stretch"], "、".join(d["issues"]) or "无"])
    w(table(["原子", "记录数", "行数", "出现次数", "股票数", "按 pattern|种类", "行首 node（行数）", "没挂 node 的行", "声明现象时段的行", "issue"], rows) + "\n")
    for a, d in sorted(inv["atoms"].items(), key=lambda kv: -kv[1]["lines"]):
        w(f"### 原子「{a}」的用例\n")
        for u in d["uses"]:
            heads = "、".join(u["head_nodes"]) or "没挂 node"
            w(f"- {u['symbol']} {u['record']}（{u['kind']}，{u['span'][0]}～{u['span'][1]}）第 {u['line'] + 1} 行，行首 {heads}：{u['text']}")
        w("")

    w("## 不含原子的行\n")
    for u in inv["lines"]:
        if not u["atoms"]:
            heads = "、".join(u["head_nodes"]) or "没挂 node"
            w(f"- {u['symbol']} {u['record']}（{u['kind']}）第 {u['line'] + 1} 行，行首 {heads}：{u['text']}")
    w("")

    w("## 特征\n")
    w(table(["编号", "名字", "有定义", "定义字数", "分段写法", "框数", "当属性（是/否）", "mapping"],
            [[f["id"], f["name"], f["has_definition"], f["definition_chars"], f["definition_structured"], f["boxes"],
              f"{f['attr_total']}（{f['attr_true']}/{f['attr_false']}）",
              "、".join(f"{a}: {n}" for a, n in f["mapping"].items()) or "没对到"] for f in inv["features"]]) + "\n")

    A, B = m["features_only"], m["features_and_atoms"]
    ka, kb = {x["key"] for x in A}, {x["key"] for x in B}
    gained = [x for x in B if x["key"] not in ka]
    assert all(x["is_atom_name"] and not x["is_feature_name"] for x in gained)  # 多对上的只可能是原子的字
    lost = [x for x in A if x["key"] not in kb]
    w("## 自动匹配\n")
    w(f"原子的字和特征名相同的：{m['name_clash'] or '没有'}\n")
    w("### 第一组：只拿特征名扫\n")
    names = [f["name"] for f in inv["features"]]
    w(table(["特征名"] + TYPES + ["合计"], [[n] + by_type([x for x in A if x["name"] == n]) for n in names]
            + [["合计"] + by_type(A)]) + "\n")
    w("其中落在用户已标的原子里面的：" + str(sum(1 for x in A if x["atom_relation"] != "在没标的字里"))
      + "；在自己定义里的：" + str(sum(1 for x in A if x["own_definition"])) + "\n")
    w("### 第二组：原子的字也放进名字表\n")
    w(table(["名字", "是"] + TYPES + ["合计"],
            [[n, "原子" if n in m["atoms"] else "特征"] + by_type([x for x in B if x["name"] == n])
             for n in names + m["atoms"]] + [["合计", ""] + by_type(B)]) + "\n")
    w("### 第三组：多对上、少对上（按 来源|位置|名字 做集合差）\n")
    w(table([""] + TYPES + ["合计"], [["多对上"] + by_type(gained), ["少对上"] + by_type(lost)]) + "\n")
    w("多对上的，按和已标原子的关系分：\n")
    rels = ["正好是已标的原子", "在已标的原子里面", "跨过已标原子的边界", "在没标的字里"]
    w(table(["名字"] + rels + ["合计"],
            [[n] + [sum(1 for x in gained if x["name"] == n and x["atom_relation"] == rel) for rel in rels]
             + [sum(1 for x in gained if x["name"] == n)] for n in m["atoms"]]
            + [["合计"] + [sum(1 for x in gained if x["atom_relation"] == rel) for rel in rels] + [len(gained)]]) + "\n")
    w("少对上的：\n")
    for x in lost:
        cover = next((y for y in B if y["source"] == x["source"] and y["pos"] <= x["pos"] < y["pos"] + len(y["name"])), None)
        w(f"- {x['label']}：{x['context']}（「{x['name']}」被「{cover['name'] if cover else '?'}」盖住）")
    w("")

    def listing(title, rows):
        w(f"### {title}\n")
        missing = []
        for t in TYPES:
            sub = [x for x in rows if x["source_type"] == t]
            if not sub:
                continue
            w(f"**{t}**（{len(sub)} 处）\n")
            for x in sub:
                j = judged(x, judg)
                if j is None:
                    missing.append(x["key"])
                flags = [x["atom_relation"]] if t in ("反馈 note", "样本 note") else []
                if x["own_definition"]:
                    flags.append("自己的定义里")
                if x["quote_line"]:
                    flags.append("出处行（引的原话）")
                if j and j.get("flags"):
                    flags += j["flags"]
                mark = f"〔{j['mark']}〕{j.get('why', '')}" if j else "〔没标〕"
                w(f"- `{x['key']}` {x['label']}｜{'；'.join(flags) or '—'}｜{x['context']}｜{mark}")
            w("")
        return missing

    miss = listing("逐处清单 A：只拿特征名扫对上的", A)
    miss += listing("逐处清单 B：放进原子的字之后多对上的", gained)
    w("### 人工标记汇总\n")
    marks = sorted({j["mark"] for j in judg.values()} | {DEFAULT_MARK})
    groups = [("只拿特征名扫", A)]
    groups += [(f"只拿特征名扫 · {t}", [x for x in A if x["source_type"] == t]) for t in TYPES]
    groups += [("多对上的", gained), ("多对上、正好是已标的原子", [x for x in gained if x["atom_relation"] == "正好是已标的原子"]),
               ("多对上、在没标的字里", [x for x in gained if x["atom_relation"] == "在没标的字里"]),
               ("少对上的", lost)]
    for title, rows in groups:
        js = [judged(x, judg) or {"mark": "没标"} for x in rows]
        c = Counter(j["mark"] for j in js)
        fl = Counter(f for j in js for f in j.get("flags", []))
        w(f"- {title}（{len(rows)} 处）：" + "；".join(f"{k} {c[k]}" for k in marks + ["没标"] if c.get(k))
          + ("｜标签：" + "；".join(f"{k} {v}" for k, v in fl.items()) if fl else "")
          + (f"｜自己的定义里 {sum(x['own_definition'] for x in rows)}，出处行 {sum(x['quote_line'] for x in rows)}"
             if any(x["source_type"] == "特征定义" for x in rows) else ""))
    w("")
    stale = sorted(set(judg) - {x["key"] for x in A} - {x["key"] for x in gained})
    w("### 核对\n")
    w(f"- 没标过的命中：{sorted(set(miss)) or '没有'}")
    w(f"- 标记文件里已不存在的键：{stale or '没有'}")
    return "\n".join(o) + "\n"


def main():
    r, state = load()
    inv = inventory(state)
    m = matches(state)
    jp = HERE / "02-judgments.json"
    judg = json.loads(jp.read_text(encoding="utf-8")) if jp.exists() else {}
    judg = {k: v for k, v in judg.items() if not k.startswith("_")}
    (HERE / "02-raw-inventory.json").write_text(json.dumps(inv, ensure_ascii=False, indent=1), encoding="utf-8")
    (HERE / "02-raw-matches.json").write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")
    text = render(r, inv, m, judg)
    (HERE / "02-output.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
