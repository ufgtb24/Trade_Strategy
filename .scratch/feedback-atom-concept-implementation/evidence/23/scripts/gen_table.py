"""票 23 一次性:从现在的标注生成标准化的表(JSON 给脚本读、Markdown 给用户看),两份出自同一份数据。

用法: uv run python gen_table.py <输出目录> [answers.json]
answers.json: {组名: "unify" | "keep" | "no" | "unsure" | {"unify": "<X>"}} ,没给的组按「还没答」出(不改字)。
另可在 answers.json 里给 "keep_off": {记录编号: [node...]}, "hang": {记录编号: {行号: [node...]}}。
"""
import json
import sys
from pathlib import Path

from path2_web.annotation.revision import _link, _link_base
from path2_web.annotation.store import read_annotations
from path2_web.config import load_config

PATTERN = "new_step"
NODE_WORD = {"step": "阶跃", "new_plat": "新平台", "old_plat": "旧平台", "plateau": "站上新平台，整段：旧平台→阶跃→新平台",
             "today": "当天"}

# 逐字出现在两行以上的说法(D35),答题前就标;特征名、市场行为名、推断不标
BASE_ATOMS = ["阶跃阶段涨幅过大", "持续阴跌", "阶跃上涨耗时较久", "持续放量", "大幅拉升", "稳定"]

# 近似说法的组(每组一题,D37):每处 = (记录编号, 行号, 这一处的说法);X 缺省取用得最多的,一样多取先建的记录
GROUPS = {
    "阴跌": [("f-pc-109", 3, "持续阴跌"), ("f-pc-107", 3, "持续阴跌"), ("f-pc-108", 3, "持续阴跌"),
             ("f-pc-72", 1, "较长时间的阴跌"), ("f-pc-72", 1, "长期阴跌"),
             ("f-pc-111", 1, "阴跌"), ("f-pc-113", 2, "漫长阴跌")],
    "回吐": [("f-pc-107", 3, "回吐比例太大"), ("f-pc-109", 2, "回吐比例过大"), ("f-pc-111", 2, "大幅回撤"),
             ("f-pc-113", 1, "回撤太多")],
    "稳": [("s-pc-105", 1, "稳定"), ("s-pc-47", 1, "稳定"), ("f-pc-114", 1, "企稳"), ("f-pc-110", 1, "平稳")],
    "涨幅": [("f-pc-93", 1, "阶跃阶段涨幅过大"), ("f-pc-94", 1, "阶跃阶段涨幅过大"),
             ("f-pc-107", 2, "大幅拉升"), ("f-pc-108", 2, "大幅拉升")],
    "放量": [("f-pc-107", 2, "持续放量"), ("f-pc-108", 2, "持续放量"), ("f-pc-94", 1, "连续放量")],
    "大阴线": [("f-pc-109", 1, "大阴线"), ("f-pc-112", 2, "强势大阴线")],
}
GROUP_X = {"阴跌": "持续阴跌", "回吐": "回吐比例太大", "稳": "稳定", "涨幅": "阶跃阶段涨幅过大", "放量": "持续放量",
           "大阴线": "大阴线"}

# 几行的反馈逐行提议的行首与理由(第 16 节「行首怎么挂」;对着当前版的图核过)
MULTI = {
    "f-pc-109": [(["new_plat"], "「阶跃回落后」就是新平台的起点（app 的新平台从阶跃最高价回落那天起）；02-23 那根大阴线落在当前版这一次的新平台（02-22 起）里"),
                 (["plateau"], "回吐比例说的是新平台把阶跃的涨幅吐回去多少，跨阶跃和新平台两段，挂原来点的整段"),
                 (["new_plat"], "阶跃之后的一路阴跌，当前版这一次的新平台（02-22 起）整段在跌；你在几条「较长时间的阴跌」上点的也是新平台")],
    "f-pc-107": [(["step"], "这一行说的就是阶跃的终点"),
                 (["step"], "这一行说的是 07-25 到 08-01 这段阶跃；当前版的阶跃是 07-25～07-26（终点比你说的早，你的日期仍在原话里，照原话读）"),
                 (["plateau"], "这一行同时说阶跃之后的阴跌和回吐比例，跨阶跃和新平台两段，挂原来点的整段")],
    "f-pc-108": [(["old_plat"], "这一行点了名 old_plat；当前版这一次的旧平台 2022-12-12～2023-01-03 确实一路往下"),
                 (["step"], "这一行说的是 01-05→01-13 这段阶跃；当前版的阶跃是 01-04～01-11（差一两根，你的日期仍在原话里）"),
                 (["new_plat"], "阶跃之后的阴跌；当前版这一次的新平台从 01-12 起（你写的 01-13 后，差一根）")],
    "f-pc-111": [(["new_plat"], "原来点的就是新平台；当前版这一次的新平台 10-07 起一路阴跌，对得上"),
                 (["new_plat"], "原来点的就是新平台；从阶跃高点的回撤发生在新平台这段")],
    "f-pc-112": [(["new_plat"], "这一行点了名 new_plat，也是原来点的"),
                 (["new_plat"], "原来点的就是新平台；那根大阴线（08-26 前后）落在当前版这一次的新平台（07-29 起）里")],
    "f-pc-113": [([], "原来一个 node 都没点，不替你挂"),
                 ([], "原来一个 node 都没点，不替你挂")],
}


def mark(text: str, atoms) -> list:
    """把一行原话里出现的各个原子标出来(左到右、长的优先、不重叠),返回 body。"""
    atoms = sorted(set(atoms), key=len, reverse=True)
    out, i, buf = [], 0, ""
    while i < len(text):
        hit = next((a for a in atoms if text.startswith(a, i)), None)
        if hit:
            if buf:
                out.append(buf)
                buf = ""
            out.append({"atom": hit})
            i += len(hit)
        else:
            buf += text[i]
            i += 1
    if buf:
        out.append(buf)
    return out


def show(body) -> str:
    return "".join(e if isinstance(e, str) else f"【{e['atom']}】" for e in body)


def heads_text(nodes) -> str:
    return "、".join(f"`{n}`（{NODE_WORD.get(n, n)}）" for n in nodes) or "（不挂）"


def main():
    out_dir = Path(sys.argv[1])
    answers = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8")) if len(sys.argv) > 2 else {}
    stem = sys.argv[3] if len(sys.argv) > 3 else "table"
    cfg = load_config()
    read = read_annotations(cfg)
    base = _link_base(cfg, None)
    recs = {}
    for c in read["state"]["charts"]:
        for s in c["samples"]:
            if s["pattern"] == PATTERN and s.get("judgment") == "pos" and s.get("note") and not s.get("lines"):
                recs[s["id"]] = ("sample", {**s, "symbol": c["symbol"]})
        for f in c.get("feedback", ()):
            if f["pattern"] == PATTERN and f["source"] == "picked" and f.get("note") and not f.get("lines"):
                recs[f["id"]] = ("feedback", {**f, "symbol": c["symbol"]})

    def link(rid):
        kind, r = recs[rid]
        return _link(base, PATTERN, r["symbol"], r["date"] if kind == "sample" else r["start"])

    def where(rid):
        kind, r = recs[rid]
        if kind == "sample":
            return f"{r['symbol']} {r['date']}（正样本）"
        span = r["start"] if r["start"] == r["end"] else f"{r['start']}～{r['end']}"
        return f"{r['symbol']} {span}"

    # 共享同一个旧 issue 的各处:同一行原话,改字要一模一样
    issue_peers = {}
    for rid, (kind, r) in recs.items():
        if r.get("issue"):
            issue_peers.setdefault(r["issue"], []).append(rid)

    def peers(rid):
        iss = recs[rid][1].get("issue")
        return issue_peers[iss] if iss else [rid]

    # 答题 → 改字与原子
    rewrites = {}            # rid -> [{line, from, to}]
    extra_atoms = set()
    answer_text = {}
    for g, places in GROUPS.items():
        a = answers.get(g)
        if a is None:
            continue
        if isinstance(a, dict) and "unify" in a or a == "unify":
            x = a["unify"] if isinstance(a, dict) else GROUP_X[g]
            extra_atoms.add(x)
            for rid, k, phrase in places:
                if phrase == x:
                    continue
                for p in peers(rid):
                    rewrites.setdefault(p, []).append({"line": k, "from": phrase, "to": x})
    keep_off = answers.get("keep_off", {})
    hang = answers.get("hang", {})

    atoms_all = set(BASE_ATOMS) | extra_atoms
    records, rows = [], []
    for rid, (kind, r) in sorted(recs.items(), key=lambda kv: (kv[1][1]["symbol"], kv[0])):
        lines = r["note"].split("\n")
        rw = rewrites.get(rid, [])
        for x in rw:
            n = lines[x["line"] - 1].count(x["from"])
            assert n == 1, (rid, x, n)
            lines[x["line"] - 1] = lines[x["line"] - 1].replace(x["from"], x["to"])
        old_nodes = list(r.get("nodes") or []) if kind == "feedback" else []
        tlines, show_lines, front_reasons = [], [], []
        for k, text in enumerate(lines, 1):
            body = mark(text, atoms_all)
            if rid in MULTI:
                nodes, why = MULTI[rid][k - 1]
            elif kind == "sample":
                nodes, why = [], None
            else:
                nodes, why = old_nodes, None
            if str(k) in hang.get(rid, {}):
                nodes = hang[rid][str(k)]
                why = (why + "；" if why else "") + "你在表里定的"
            rwk = [x for x in rw if x["line"] == k]
            if rwk:
                why = (why + "；" if why else "") + "改字：" + "，".join(f"「{x['from']}」→「{x['to']}」" for x in rwk) + "（你答题时选了统一说法）"
            tl = {"body": body}
            if nodes:
                tl["nodes"] = nodes
            if why:
                tl["why"] = why
            tlines.append(tl)
            show_lines.append((k, nodes, body, why))
        rec = {"id": rid, "base": read["revs"][kind][rid], "lines": tlines}
        if rid in keep_off:
            rec["keep_off"] = keep_off[rid]
        if rw:
            rec["rewrite"] = rw
        records.append(rec)
        hung = {n for _, ns, _, _ in show_lines for n in ns}
        unhung = [n for n in old_nodes if n not in hung and n not in keep_off.get(rid, [])]
        front = rid in MULTI or bool(rw) or bool(unhung) or rid in hang
        rows.append({"rid": rid, "kind": kind, "r": r, "lines": show_lines, "unhung": unhung,
                     "keep_off": keep_off.get(rid, []), "front": front, "old_nodes": old_nodes})

    # D35 自检:每个原子要在两行以上(共享的一行算一行)
    seen_lines = {}
    for row in rows:
        iss = row["r"].get("issue")
        for k, _, body, _ in row["lines"]:
            key = (iss, k) if iss else (row["rid"], k)
            for e in body:
                if isinstance(e, dict):
                    seen_lines.setdefault(e["atom"], set()).add(key)
    lonely = {a: len(v) for a, v in seen_lines.items() if len(v) < 2}
    assert not lonely, lonely

    table = {"pattern": PATTERN, "records": records}
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{stem}.json").write_text(json.dumps(table, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    # ── 用脚本自己的取法算出各行首块里的段,并用存储的校验核一遍要写的值 ──
    import importlib.util
    from path2_web.annotation.store import _value_problems
    spec = importlib.util.spec_from_file_location(
        "standardize_feedback", Path.cwd() / ".claude/skills/annotation-round/scripts/standardize_feedback.py")
    sf = importlib.util.module_from_spec(spec)
    sys.modules["standardize_feedback"] = sf
    spec.loader.exec_module(sf)
    plan = sf.build(table, read, sf.app_views(cfg, PATTERN))
    blocks = {rid: after["lines"] for rid, _, after in plan.rows}
    vp = [p for op in plan.ops for p in _value_problems(op["kind"], op["id"], op["value"])]
    (out_dir / f"{stem}.check.txt").write_text("脚本核对:\n" + "\n".join(plan.problems or ["通过"]) + "\n存储校验:\n"
                                       + "\n".join(vp or ["通过"]) + "\n", encoding="utf-8")

    FROM = {"hit": "当前版在这里买", "candidate": "当前版这里不买，取的是这里没成买点的候选",
            "old": "当前版这里连候选都没有，取的是你写反馈那一版存下的段"}

    def block_text(rid, k):
        kind, r = recs[rid]
        stored = (r.get("reference") or {}).get("spans") if kind == "feedback" else None
        out = []
        for b in blocks[rid][k - 1].get("nodes") or ():
            if not b["seen"]:
                out.append(f"`{b['node']}` 取不到段：当前版这里连候选都没有，你写反馈那一版也没存这一段（行首只挂名字，页面上显示空白；"
                           "面板上加这个 node 也是这样）")
                continue
            starts = sorted({a for a, _ in b["seen"]})
            ends = sorted({z for _, z in b["seen"]})
            span = f"{starts[0]}～{ends[0]}" if len(starts) == 1 and len(ends) == 1 else \
                f"{'、'.join(starts)} 起，到 {ends[0]}～{ends[-1]}（随买点日延长）"
            note = ""
            if stored and "ref" not in b:
                note = f"；**和你写反馈时那一次（阶跃 {'、'.join(a if a == z else a + '～' + z for a, z in stored)}）不是同一次**"
            if note:
                note += "（这是页面上加这个 node 时也会取到的那一段：取法同一份）"
            out.append(f"`{b['node']}` {span}（{FROM.get(b.get('seen_from'), b.get('seen_from'))}）{note}")
        return out

    for row in rows:
        for k, *_ in row["lines"]:
            if any("不是同一次" in t or "取不到段" in t for t in block_text(row["rid"], k)):
                row["front"] = True
                row.setdefault("flags", []).append(k)

    # ── Markdown ──
    md = ["# 旧反馈换成新写法：给你过目的表（new_step）", "",
          "每条记录写：在哪（点开落在 compare 那天）、原来的写法、换成的各行（行首 + 原话，【】里是原子）。"
          "原话一个字不改，只有你答题时选了「统一成某个说法」的那几处改字，单独写明。", ""]

    def emit(row):
        r = row["r"]
        md.append(f"### [{where(row['rid'])}]({link(row['rid'])})")
        if row["front"]:
            md.append("- 要看的：" + "；".join(reasons(row)))
        orig_nodes = heads_text(row["old_nodes"]) if row["kind"] == "feedback" else "（正样本，原来没有挂 node 这回事）"
        share = ""
        if r.get("issue"):
            others = [where(p) for p in issue_peers[r["issue"]] if p != row["rid"]]
            share = f"；和 {'、'.join(others)} 共用同一段原话，一起换、换完仍共用"
        md.append(f"- 原来点的 node：{orig_nodes}{share}")
        md.append("- 原来的原话：" + " ⏎ ".join(f"「{t}」" for t in r["note"].split("\n")))
        for k, nodes, body, why in row["lines"]:
            md.append(f"- 第 {k} 行：行首 {heads_text(nodes)}；「{show(body)}」")
            for t in block_text(row["rid"], k):
                md.append(f"  - 见到的段：{t}")
            if why:
                md.append(f"  - 理由：{why}")
        if row["unhung"]:
            md.append(f"- **原来点的 {heads_text(row['unhung'])} 没挂到任何一行：要你定挂到哪一行，还是不挂**")
        if row["keep_off"]:
            md.append(f"- 原来点的 {heads_text(row['keep_off'])}：你定了不挂")
        md.append("")

    def reasons(row):
        out = []
        if row["rid"] in MULTI:
            out.append("几行拆开、逐行挂（每行写了理由）")
        if any(set(ns) != set(row["old_nodes"]) for _, ns, _, _ in row["lines"]) and row["rid"] in MULTI:
            out.append("有的行行首和原来点的不同")
        if row["unhung"]:
            out.append("原来点的 node 没挂上，要你定")
        if row["keep_off"]:
            out.append("原来点的 node 你定了不挂")
        if row.get("flags"):
            out.append("行首取到的段和写反馈时那一次对不上或取不到")
        if any(w and "改字" in w for *_, w in row["lines"]):
            out.append("改字（你答题时选了统一说法）")
        return out

    def prio(row):
        return 0 if (row["rid"] in MULTI or row["unhung"] or row["keep_off"] or row.get("flags")) else 1

    atom_places = {}
    for row in rows:
        for k, _, body, _ in row["lines"]:
            for e in body:
                if isinstance(e, dict):
                    lst = atom_places.setdefault(e["atom"], [])
                    if where(row["rid"]) not in lst:
                        lst.append(where(row["rid"]))

    md += ["## 一、要你看的（行首和原来点的不同、拿不准、要改字、有 node 没挂上的）", ""]
    for row in sorted([x for x in rows if x["front"]], key=prio):
        emit(row)
    md += ["## 二、其余（行首就是原来点的 node，只多了原子标记，或什么都没加）", ""]
    for row in [x for x in rows if not x["front"]]:
        emit(row)
    said = answers.get("said", {})
    md += ["## 原子一览（换完以后，每个原子在哪几处）", ""]
    for a, ps in atom_places.items():
        md.append(f"- 【{a}】：{'、'.join(ps)}")
    md += [""]
    md += ["## 三、你答的题", ""]
    for g, places in GROUPS.items():
        phrases = []
        for _, _, ph in places:
            if ph not in phrases:
                phrases.append(ph)
        md.append(f"- {'、'.join(f'「{x}」' for x in phrases)}：{said.get(g, '（还没答）')}")
    for rid, ns in keep_off.items():
        md.append(f"- {where(rid)} 原来点的 {heads_text(ns)}：{said.get('keep_off:' + rid, '不挂')}")
    md += ["", "## 四、会话补的做法（D41 等，做之前列给你看）", "",
           "- 只在原话已有的换行处拆行，不另加换行；原话里的序号、空格照留。",
           "- 只有一行的反馈：行首挂原来点的全部 node，和旧写法意思一样。",
           "- 几行的反馈：照每一行的字面挂（这一行点了名的段，或原来点的 node 里这一行讲到的），用当前版 app 对着图核过；"
           "拿不准就留空。原来点的 node 没挂到任何一行的，由你定挂哪一行或不挂。",
           "- 原来一个 node 都没点的：行首全空，不替你挂。",
           "- 正样本：只在一行的字面点了某个 node 的名时挂它；这两张都没点名，都不挂。",
           "- 行首里另外存的「见到的段」等几样，用和页面加 node 时同一份取法、在当前版上取（上面每行列出了取到的段）；"
           "当前版在那里不买的，退到那里没成买点的候选，再退到你写反馈那一版存下的段。",
           "- 原子的标法（D35）：一个说法逐字出现在两行以上（几处共用的一行算一行），或你答「统一成某个说法」后逐字相同了，才标；"
           "只出现一次的不标，你以后自己标。原子按你写的整个说法标（连同「持续」「较长时间的」这类修饰），近似的出题问你。",
           "- 两处逐字相同却没标的：「机构已经派发获利」（带市场行为名「派发」，又是推断）、"
           "「而不是上涨前的机构资金注入充值」（推断）；「底部平稳」是特征名，也不标。",
           "- 字面完全相同的说法默认是同一个原子、不出题；看图没发现哪几处是两种样子，所以没出反方向的题。",
           "- 共用同一段原话的几处（3 组）一起换、换完仍共用一行；不拆开。",
           "- 不写切法记录、不写现象时段、不拨任何一头：原话里的日期照旧是原话，你想拨就去页面上拨。",
           "- 整张表都给你看，要你看的排最前。",
           "- 写之前逐条核（只动表里的、表做好后你没再改过、原话逐字不变、原来点的 node 都有去处、原子是原话里的一段、"
           "共用的几处一起换、别的键一个不动、不碰盲看记录与框和样本日期），任何一条不过整批不写；写完重读一遍再核。",
           "- 不另做撤回：写入只追加一批，换之前的样子留在旧批次里，挂错的行你在页面上照常改。",
           "- 账本记一条「旧反馈换成新写法」，下一轮「上一轮以来的变化」把这一批归成一项，不当成你改了意见。",
           "- 写完、核对通过后，同一次交付里删掉这个一次性写入脚本、它的测试和几处临时写入例外的文字。",
           "- 表放在这个 pattern 的轮次目录下的 standardize 子目录里（直接放轮次目录会被当成一轮的文件，让下一轮的检查读不出）。",
           ""]
    (out_dir / f"{stem}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"records {len(records)}; front {sum(r['front'] for r in rows)}; atoms {sorted(seen_lines)}")


if __name__ == "__main__":
    main()
