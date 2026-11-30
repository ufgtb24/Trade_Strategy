"""旧反馈的一次性标准化:用户认过那张表之后,把表里的旧写法反馈、正样本 note 换成一行一行的新写法,写成一批
(`.scratch/feedback-atom-concept/spec.md` 第 16 节;references/between-rounds.md 那一次性的一步)。

一次性:写完、写后核对通过,由做标准化的会话在同一次交付里删掉本脚本、它的测试,以及 SKILL.md 红线 4、项目
CLAUDE.md、path2_web/annotation/store.py 模块说明里这个写入例外。会话侧怎么算这一批(长期留着的)在
path2_web/annotation/standardized.py,不 import 本脚本。

用法:
    uv run python .claude/skills/annotation-round/scripts/standardize_feedback.py <表.json> [--write]

- 不带 --write 只预览:逐条打印改前改后(行首挂的 node 连同块里取到的段)和核对结果,一个字不写。
- 带 --write 才写:核对全过才经 store.append_batch 写成一批(和页面同一个校验,不另做撤回),写完用 read_annotations
  重放再核一遍。拒写打印「没写：<原因>」以 1 退出;写后核对没过打印「写后核对没过」以 1 退出(那一批已经写了:
  先别删脚本,告诉用户,照同一流程另写一批改正)。

表(D39:给用户看的 Markdown 一份、本脚本读的 JSON 一份,放这个 pattern 的轮次目录,不放 annotations/)
---------------------------------------------------------------------------------------------
    {"pattern": "<标注里的 pattern 名>",
     "records": [
       {"id": "f-pc-107",                     反馈(用户自己挑的)或正样本的编号
        "base": "<表做好时这条记录的版本>",     read_annotations 的 revs[kind][id]
        "lines": [                             换成的各行,按原来 note 的换行一行对一行
          {"body": ["字", {"atom": "原子的字"}, …],   原话:字串与原子交替(同存储的 body)
           "nodes": ["step", …],              行首挂的 node 名(按先后;不挂就不写或写 [])
           "why": "会话的理由"}],              这一行单列给用户看过(见下)时写
        "keep_off": ["plateau"],              原来点的、用户说不挂的 node
        "rewrite": [{"line": 2, "from": "阴跌", "to": "持续阴跌"}]}]}   用户答「统一成某个说法」改的字(D36)
表外的键一律拒:拨头、认可、否认、补认、切法记录、现象时段都不写(第 16 节「写什么、不写什么」)。

块里另外四样(见到的段、取它时的 app 版本、对应哪段基准 event 起止、见到的段从哪来)在写的当下、用当前版 app 取,
取法照搬页面加 node 时的那一份(path2_web_ui/src/annotate/lineHeads.ts 的 placeShapes / blockGroups / headBlock),
两边过同一份带答案的例子 tests/path2_web/fixtures/head_block_examples.json。反馈:这一处是它的 target、起止(整族带
族起点),存下的基准 event 起止取它的 reference(基准 node 是 mapping 现在声明的那个时),退路的「写反馈那一版存下的
段」取它的 app_ver 与 reference;正样本:这一处是样本日那一天,两样都没有。记录自己的 app_ver 不动。

写前逐条核(任何一条不过整批不写)
------------------------------
- 表:形状对、只有上面那几个键;pattern 对;编号不重;
- 只动表里列的记录;它是这个 pattern 的、用户自己挑的反馈(盲看标记不碰),或写了 note 的正样本;还是旧形状(没有
  lines);表做好以后没被改过(版本对得上现在的,存储上没有它的冲突或没同步到的修改——存储保存时不拦过期的版本,
  只在重放时记冲突,所以这里自己比;冲突里后改的那次就是现在这个版本的也拒,更早的冲突之后又改过的不拦);
- 原话:各行连起来和原来的 note 逐字相同(D36 那几处按表里改后的字比:每处要在那一行原话里恰好出现一次,别的字不动);
  原子是所在行原话里逐字有的一段;
- 原来点的 node 都在某一行的行首里,或写在 keep_off 里;keep_off 只能是原来点的、没挂上的 node;行首挂的 node 是
  当前版 app 里有的;
- 行首和缺省挂法不同的行(反馈缺省是原来点的全部 node,正样本缺省不挂)、改了字的行,都要带 why(用户在表的最前段
  看过、写了会话的理由);
- 共享同一个旧 issue 的各处都在这一批,拆出的行逐字相同;转成行上的共享标识(D38:note 只有一行沿用旧值,几行用
  「旧值/行号」),不再带顶层 issue;
- 带 answer off_pattern 的旧反馈,行首全空又没 dag 时拒(存储要求两样至少一样):不替用户去掉 answer;
- 除 lines、由它派生的 note 与 nodes、顶层 issue 以外逐键不变(由构造保证,写后再核)。
写后:read_annotations 重放,这一批恰好是表里那些记录、写之前的值就是表做好时的;各条重放出的值就是要写的值,
没有冲突;表外的一切对象逐键不变;上面各条再核一遍。
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Mapping, Optional, Sequence

REREAD = "规则：上下文压缩过或记不清时，重读 .claude/skills/annotation-round/SKILL.md 与 references/between-rounds.md"

_TABLE_KEYS = {"pattern", "records"}
_RECORD_KEYS = {"id", "base", "lines", "keep_off", "rewrite"}
_LINE_KEYS = {"body", "nodes", "why"}
_REWRITE_KEYS = {"line", "from", "to"}
_DERIVED = {"lines", "note", "nodes", "issue"}      # 换写法时会变的键,其余逐键不变


class Refused(Exception):
    """拒写:消息是原因。"""


# ───────────────────────── 块字段的取法(照搬 lineHeads.ts) ─────────────────────────
def _overlaps(a, b) -> bool:
    """两段日期有没有共用的 K 线(两端都含)。"""
    return a[0] <= b[1] and b[0] <= a[1]


def _sorted_spans(spans) -> list:
    """一组段升序去重(拷一份,每段 [起, 止])。"""
    return [list(x) for x in sorted({(a, b) for a, b in spans})]


def place_shapes(shapes: Sequence[Mapping], place: Mapping) -> list:
    """这一处的 hit(按 shapes 的先后):整族是起点等于族起点的,一天、一段是买点日落在 [start, end] 里的。"""
    if place["target"] == "family":
        return [h for h in shapes if place.get("family_start") and h["start"] == place["family_start"]]
    return [h for h in shapes if any(place["start"] <= d <= place["end"] for d in h["buys"])]


def place_candidates(cands: Sequence[Mapping], place: Mapping) -> list:
    """这一处的候选:买点日落在这一处范围 [start, end] 里的(整族也按范围认)。"""
    return [h for h in cands if any(place["start"] <= d <= place["end"] for d in h["buys"])]


def _same_shape(a: Mapping, b: Mapping) -> bool:
    """同一次形状:同一个 hit,或基准 event 起止共用 K 线;哪一边没有基准 event 时不拦。"""
    if a is b or not a["refs"] or not b["refs"]:
        return True
    return any(_overlaps(x, y) for x in a["refs"] for y in b["refs"])


def _has_stored(stored) -> bool:
    return bool(stored)


def _with_ref(g: dict, refs: Sequence, stored) -> dict:
    """组的 ref:存下的基准 event 起止里第一段与 refs 共用 K 线的(存了而对不上时不带);一段都没存时退到 refs 升序的第一段。"""
    if _has_stored(stored):
        ref = next((s for s in stored if any(_overlaps(s, r) for r in refs)), None)
    else:
        ref = (_sorted_spans(refs) or [None])[0]
    if ref:
        g["ref"] = [ref[0], ref[1]]
    return g


def _connect(hits: Sequence[Mapping], place: Mapping, node: str, stored) -> list:
    """一组 hit(或候选)里 node 的事件连成的组(同一次形状里共用 K 线的连起来),带 ref、组里在这一处范围里最早的
    买点日 first;不排序,组的先后照第一次碰到它的事件。"""
    items = [(hit, span) for hit in hits for span in hit["nodes"].get(node, ())]
    root = list(range(len(items)))

    def find(i: int) -> int:
        while root[i] != i:
            root[i] = root[root[i]]
            i = root[i]
        return i
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            if _overlaps(items[i][1], items[j][1]) and _same_shape(items[i][0], items[j][0]):
                root[find(i)] = find(j)
    comps: dict = {}
    for i, (hit, span) in enumerate(items):
        c = comps.setdefault(find(i), {"hits": [], "spans": []})
        if not any(h is hit for h in c["hits"]):
            c["hits"].append(hit)
        c["spans"].append(span)
    out = []
    for c in comps.values():
        in_place = [d for h in c["hits"] for d in h["buys"] if place["start"] <= d <= place["end"]]
        g = {"seen": _sorted_spans(c["spans"]), "first": min(in_place) if in_place else None}
        out.append(_with_ref(g, [r for h in c["hits"] for r in h["refs"]], stored))
    return out


def _by_first_buy(g: Mapping) -> tuple:
    """组的先后(D4):组里在这一处范围里最早的买点日先(没有的排最后),同一天按见到的段的起止。"""
    return (g["first"] is None, g["first"] or "", tuple(g["seen"][0]))


def _old_groups(old: Mapping, node: str, stored) -> list:
    """写反馈那一版存下的这个 node 的组:存下的块(各块的见到的段一组,去重,照先后),没有就取存下的基准 event 起止。"""
    out = []
    for b in old.get("blocks") or ():
        if b["node"] != node or not b["seen"]:
            continue
        seen = _sorted_spans(b["seen"])
        if any(g["seen"] == seen for g in out):
            continue
        g = {"seen": seen, "first": None, "ver": b["ver"]}
        if b.get("ref"):
            g["ref"] = [b["ref"][0], b["ref"][1]]
        out.append(g)
    if out:
        return out
    ref = old.get("reference")
    if not ref or ref["node"] != node or not ref["spans"]:
        return []
    shapes = [{"start": s[0], "buys": [], "refs": [list(s)], "nodes": {node: [list(s)]}} for s in ref["spans"]]
    groups = sorted(_connect(shapes, {"target": "range", "start": "", "end": ""}, node, stored),
                    key=lambda g: tuple(g["seen"][0]))
    out = []
    for g in groups:
        g = {**g, "ver": old["ver"]}
        if not _has_stored(stored):          # 这几段是写反馈那一版的、不是这里当前版的事件:一段都没存时 ref 不退
            g.pop("ref", None)
        out.append(g)
    return out


def block_groups(shapes: Sequence[Mapping], place: Mapping, node: str, stored, fallback: Optional[Mapping] = None) -> dict:
    """一处一个 node 的事件组与来源 {from, groups}:这一处有 hit 时只看 hit(from hit,hit 里没有这个 node 的事件时组为空、
    from 为 None);一个 hit 都没有时依次退到候选(candidate)、写反馈那一版存下的段(old)、空白(None、组为空)。"""
    fallback = fallback or {}
    here = place_shapes(shapes, place)
    if here:
        groups = sorted(_connect(here, place, node, stored), key=_by_first_buy)
        return {"from": "hit" if groups else None, "groups": groups}
    stored_here = _has_stored(stored)
    cands = sorted(_connect(place_candidates(fallback.get("candidates") or (), place), place, node, stored),
                   key=lambda g: ((0 if g.get("ref") else 1) if stored_here else 0, *_by_first_buy(g)))
    if cands:
        return {"from": "candidate", "groups": cands}
    old = _old_groups(fallback["old"], node, stored) if fallback.get("old") else []
    if old:
        return {"from": "old", "groups": old}
    return {"from": None, "groups": []}


def _blank_ref(shapes, place, stored, fallback: Mapping):
    """没有事件组的块的 ref:这一处存下的第一段基准 event 起止;一段都没存时退到这一处(hit 的,没有 hit 时候选的)
    基准 event 起止升序的第一段。"""
    if _has_stored(stored):
        return stored[0]
    here = place_shapes(shapes, place) or place_candidates(fallback.get("candidates") or (), place)
    return (_sorted_spans([r for h in here for r in h["refs"]]) or [None])[0]


def head_block(shapes: Sequence[Mapping], place: Mapping, node: str, stored, ver: str, k: int = 0,
               fallback: Optional[Mapping] = None) -> dict:
    """一个 node 加到行首时块里存的样子(键序同存储:node、seen、ver、ref、seen_from):绑第 k 组;没有组时是空白块。"""
    fallback = fallback or {}
    got = block_groups(shapes, place, node, stored, fallback)
    g = got["groups"][k] if k < len(got["groups"]) else None
    if g is None or got["from"] is None:
        ref = _blank_ref(shapes, place, stored, fallback)
        return {"node": node, "seen": [], "ver": ver, **({"ref": [ref[0], ref[1]]} if ref else {})}
    out = {"node": node, "seen": [list(s) for s in g["seen"]], "ver": g.get("ver", ver)}
    if g.get("ref"):
        out["ref"] = [g["ref"][0], g["ref"][1]]
    out["seen_from"] = got["from"]
    return out


# ───────────────────────── 当前版 app 在一只股票上的样子 ─────────────────────────
@dataclass(frozen=True)
class AppView:
    """当前版 app 在一只股票上:每个 hit、每个没成买点的候选的四样(起点、买点日、基准 event 起止、各 node 的事件),
    app 版本,app 的全部 node 名,mapping 声明的基准 node。"""
    hits: list
    cands: list
    ver: str
    nodes: tuple
    reference: Optional[str]


def _four(start: str, hb) -> dict:
    return {"start": start, "buys": list(hb.buy_days), "refs": [list(s) for s in hb.spans],
            "nodes": {k: [list(s) for s in v] for k, v in hb.nodes.items()}}


def shapes_of_run(res, win, end_node: str, reference: Optional[str]) -> tuple[list, list, tuple]:
    """跑出的结果 → (每个 hit 的四样, 每个候选的四样, app 的全部 node 名):经后端 app_buys(nodes=True)、candidate_buys,
    口径同页面的 hitShapes / candidateShapes(两边过同一份例子文件)。"""
    from path2_web.app_run import app_buys, candidate_buys, candidate_events
    b = app_buys(res, win, end_node, reference=reference, nodes=True)
    hits = [_four(b.dates[h.start_idx], hb) for h, hb in zip(res.hits, b.hits)]
    cb = candidate_buys(res, win, end_node, reference=reference)
    cands = [_four(cb.dates[e.start_idx], hb) for e, hb in zip(candidate_events(res, end_node), cb.hits)]
    return hits, [c for c in cands if c["buys"]], b.node_names


def app_views(cfg: dict, pattern: str) -> Callable[[str], AppView]:
    """按 pattern 找到它的 app(注册表里写了这个 pattern 的 mapping),返回「股票 → 当前版的样子」(跑 app 的区间同
    compare 与改版报告:全历史到训练段末日、label_horizon 20;每只只跑一次)。"""
    from path2_web.annotation.revision import FIRST_DAY, LABEL_HORIZON, _find_mapping, _registry
    from path2_web.app_run import run_app
    from path2_web.app_version import app_ver
    from path2_web.data import TRAIN_END
    found = _find_mapping(pattern, _registry())
    if found is None:
        raise Refused(f"没有哪个 app 的 mapping.yaml 写了 pattern {pattern!r}")
    m, mod = found
    load = getattr(mod, "load_params", None)
    params = load() if callable(load) else None
    ver, cache = app_ver(mod), {}

    def view(symbol: str) -> AppView:
        if symbol not in cache:
            res, win, meta = run_app(mod, cfg, symbol, FIRST_DAY, TRAIN_END, params, LABEL_HORIZON)
            hits, cands, names = shapes_of_run(res, win, meta["end_node"], m["reference"])
            cache[symbol] = AppView(hits, cands, ver, tuple(names), m["reference"])
        return cache[symbol]
    return view


# ───────────────────────── 表 → 要写的值 ─────────────────────────
@dataclass
class Plan:
    """一张表核出来的样子:ops 是要写的操作;rows 是 [(记录编号, 改前的值, 改后的值)];problems 是核对没过的(每条一句)。"""
    ops: list = field(default_factory=list)
    rows: list = field(default_factory=list)
    problems: list = field(default_factory=list)


def _line_text(body) -> str:
    return "".join(e if isinstance(e, str) else e["atom"] for e in body)


def _table_problems(table) -> list:
    """表本身的形状:只有约定的键,原话元素只有两种。"""
    if not isinstance(table, dict) or set(table) - _TABLE_KEYS or not isinstance(table.get("pattern"), str) \
            or not isinstance(table.get("records"), list) or not table["records"]:
        return ["表要写成 {pattern, records: [...]}(records 非空),不能有别的键"]
    out, seen = [], set()
    for n, rec in enumerate(table["records"], 1):
        where = f"表第 {n} 条"
        if not isinstance(rec, dict) or not {"id", "base", "lines"} <= set(rec):
            out.append(f"{where}:要有 id、base、lines")
            continue
        if set(rec) - _RECORD_KEYS:
            out.append(f"{where}({rec.get('id')}):有表外的键 {sorted(set(rec) - _RECORD_KEYS)}(只换写法,别的不写)")
        if rec["id"] in seen:
            out.append(f"{where}:{rec['id']} 在表里出现了两次")
        seen.add(rec["id"])
        if not isinstance(rec["lines"], list) or not rec["lines"]:
            out.append(f"{where}({rec['id']}):lines 要是非空数组")
            continue
        for k, line in enumerate(rec["lines"], 1):
            at = f"{rec['id']} 第 {k} 行"
            if not isinstance(line, dict) or "body" not in line or set(line) - _LINE_KEYS:
                out.append(f"{at}:只能有 body、nodes、why(拨头、切法、现象时段都不写)")
                continue
            body = line["body"]
            if not isinstance(body, list) or not all(
                    (isinstance(e, str) and e and "\n" not in e and "\r" not in e)
                    or (isinstance(e, dict) and set(e) == {"atom"} and isinstance(e["atom"], str) and e["atom"]
                        and "\n" not in e["atom"]) for e in body) \
                    or any(isinstance(a, str) and isinstance(b, str) for a, b in zip(body, body[1:])):
                out.append(f"{at}:body 要是字串与原子 {{atom}} 交替(相邻字串并成一个,不含换行)")
            nodes = line.get("nodes", [])
            if not isinstance(nodes, list) or not all(isinstance(x, str) and x for x in nodes) \
                    or len(set(nodes)) != len(nodes):
                out.append(f"{at}:nodes 要是不重复的 node 名数组")
            if "why" in line and (not isinstance(line["why"], str) or not line["why"].strip()):
                out.append(f"{at}:why 要是一句话")
        for key in ("keep_off", "rewrite"):
            if key in rec and not isinstance(rec[key], list):
                out.append(f"{where}({rec['id']}):{key} 要是数组")
        for r in rec.get("rewrite") or ():
            if not isinstance(r, dict) or set(r) != _REWRITE_KEYS or not isinstance(r["line"], int) \
                    or not all(isinstance(r[x], str) and r[x] and "\n" not in r[x] for x in ("from", "to")):
                out.append(f"{where}({rec['id']}):rewrite 每项写成 {{line, from, to}}")
    return out


def _records(state: Mapping, pattern: str) -> dict:
    """状态里这个 pattern 的反馈与样本:{编号: (kind, 记录带 symbol)}。"""
    out = {}
    for c in state["charts"]:
        for s in c["samples"]:
            if s["pattern"] == pattern:
                out[s["id"]] = ("sample", {**s, "symbol": c["symbol"]})
        for f in c.get("feedback", ()):
            if f["pattern"] == pattern:
                out[f["id"]] = ("feedback", {**f, "symbol": c["symbol"]})
    return out


def _expected_lines(note: str, rec: Mapping, problems: list) -> list:
    """原来的 note 按换行拆成的各行,套上表里改的字(D36);每处 from 要在那一行恰好出现一次。"""
    lines = note.split("\n")
    for r in rec.get("rewrite") or ():
        k = r["line"]
        if not 1 <= k <= len(lines):
            problems.append(f"{rec['id']}:改字写在第 {k} 行,原来的 note 只有 {len(lines)} 行")
            continue
        n = lines[k - 1].count(r["from"])
        if n != 1:
            problems.append(f"{rec['id']} 第 {k} 行:要改的「{r['from']}」在原话里出现了 {n} 次(要恰好一次)")
            continue
        lines[k - 1] = lines[k - 1].replace(r["from"], r["to"])
    return lines


def _place(kind: str, rec: Mapping) -> dict:
    if kind == "sample":
        return {"target": "point", "start": rec["date"], "end": rec["date"]}
    out = {"target": rec["target"], "start": rec["start"], "end": rec["end"]}
    if rec.get("family_start"):
        out["family_start"] = rec["family_start"]
    return out


def _issue_of(old_issue: Optional[str], n_lines: int, k: int) -> Optional[str]:
    """D38:共享的旧 issue 转成行上的共享标识——note 只有一行沿用旧值,几行用「旧值/行号」。"""
    if not old_issue:
        return None
    return old_issue if n_lines == 1 else f"{old_issue}/{k}"


def _new_value(kind: str, before: Mapping, lines: list) -> dict:
    """换成新写法之后的整条值:去掉顶层 issue,带上 lines 与由它派生的 note(反馈另带 nodes,有才带),别的键原样。"""
    from path2_web.annotation.store import lines_nodes, lines_note
    v = {k: x for k, x in before.items() if k not in _DERIVED}
    v["note"] = lines_note(lines)
    if kind == "feedback":
        nodes = lines_nodes(lines)
        if nodes:
            v["nodes"] = nodes
    v["lines"] = lines
    return v


def _record_problems(kind: str, before: Mapping, after: Mapping, rec: Mapping, app_nodes) -> list:
    """一条记录换写法前后要满足的(写前写后都核):原话逐字、原子是原话里的一段、原来点的 node 都有去处、和缺省挂法
    不同或改了字的行带 why、共享标识照 D38、别的键不变、off_pattern 的 nodes 与 dag 至少一样。"""
    out, rid = [], rec["id"]
    expected = _expected_lines(before.get("note") or "", rec, out)
    lines = after.get("lines") or []
    if len(lines) != len(expected):
        out.append(f"{rid}:换成 {len(lines)} 行,原来的 note 按换行是 {len(expected)} 行(只在已有换行处拆、不另加换行)")
    for k, (line, want) in enumerate(zip(lines, expected), 1):
        for e in line["body"]:
            if isinstance(e, dict) and e["atom"] not in want:
                out.append(f"{rid} 第 {k} 行:原子「{e['atom']}」不是这一行原话里的一段")
        if _line_text(line["body"]) != want:
            out.append(f"{rid} 第 {k} 行:连起来是「{_line_text(line['body'])}」,原话是「{want}」(原话逐字不变)")
    old_nodes = list(before.get("nodes") or []) if kind == "feedback" else []
    hung = {b["node"] for line in lines for b in line.get("nodes") or ()}
    keep_off = list(rec.get("keep_off") or [])
    for n in old_nodes:
        if n not in hung and n not in keep_off:
            out.append(f"{rid}:原来点的 node {n} 没挂到任何一行,表里也没写用户说不挂(keep_off)")
    for n in keep_off:
        if n not in old_nodes or n in hung:
            out.append(f"{rid}:keep_off 里的 {n} 要是原来点的、没挂上的 node")
    if app_nodes is not None:
        for n in sorted(hung - set(app_nodes)):
            out.append(f"{rid}:行首挂的 {n} 不是当前版 app 的 node")
    rewritten = {r["line"] for r in rec.get("rewrite") or ()}
    for k, (line, tline) in enumerate(zip(lines, rec["lines"]), 1):
        mine = {b["node"] for b in line.get("nodes") or ()}
        if (mine != set(old_nodes) or k in rewritten) and not tline.get("why"):
            out.append(f"{rid} 第 {k} 行:行首和缺省挂法不同或改了字,要在表的最前段单列给用户看过(带 why)")
    issue = before.get("issue")
    for k, line in enumerate(lines, 1):
        if line.get("issue") != _issue_of(issue, len(lines), k):
            out.append(f"{rid} 第 {k} 行:共享标识应为 {_issue_of(issue, len(lines), k)!r}(D38),实为 {line.get('issue')!r}")
    if "issue" in after:
        out.append(f"{rid}:换成新写法的不带顶层 issue")
    for key in sorted((set(before) | set(after)) - _DERIVED):
        if before.get(key) != after.get(key):
            out.append(f"{rid}:{key} 变了(只换写法,别的键逐键不变)")
    if kind == "feedback" and after.get("answer") == "off_pattern" and after.get("dag") is not True and not hung:
        out.append(f"{rid}:带 answer off_pattern 的旧反馈,行首全空又没 dag,存储要求两样至少一样:给某一行挂上 node,"
                   "或请用户定(不替他去掉 answer)")
    return out


def build(table: Mapping, read: Mapping, view_of: Callable[[str], AppView]) -> Plan:
    """照表和现在的标注(read_annotations 的结果)核对、算出要写的值。"""
    plan = Plan(problems=_table_problems(table))
    if plan.problems:
        return plan
    pattern, state = table["pattern"], read["state"]
    mine, revs = _records(state, pattern), read["revs"]
    # 冲突由文件决定、记过就一直在:只拦后改的那次就是现在这个版本的(还没人看过就盖掉了另一台的修改),以及还没同步到的
    pending = {(x["kind"], x["id"]) for x in read["unsynced"]}
    pending |= {(x["kind"], x["id"]) for x in read["conflicts"] if read["revs"][x["kind"]].get(x["id"]) == x["later"]["ref"]}
    ids = [rec["id"] for rec in table["records"]]
    for rec in table["records"]:
        rid = rec["id"]
        if rid not in mine:
            plan.problems.append(f"{rid}:不是标注里 pattern {pattern} 的反馈或样本(表外的记录不碰)")
            continue
        kind, before = mine[rid]
        if kind == "feedback" and before["source"] != "picked":
            plan.problems.append(f"{rid}:是盲看标记,创建后不能改,不换")
            continue
        if kind == "sample" and (before["judgment"] != "pos" or not before.get("note")):
            plan.problems.append(f"{rid}:只换写了 note 的正样本")
            continue
        if before.get("lines"):
            plan.problems.append(f"{rid}:已经是新写法了(表做好后用户在页面上改过?),不换")
            continue
        if not before.get("note"):
            plan.problems.append(f"{rid}:没有原话可换")
            continue
        if revs[kind].get(rid) != rec["base"] or (kind, rid) in pending:
            plan.problems.append(f"{rid}:表做好以后这条又被改过(版本 {rec['base']} → 现在 {revs[kind].get(rid)}),"
                                 "或存储上有它的冲突、没同步到的修改:重新出表给用户看")
            continue
        try:
            view = view_of(before["symbol"])
        except (FileNotFoundError, ValueError) as e:      # 读不到行情(app_run.BarsUnavailable 的几种)
            plan.problems.append(f"{rid}:{before['symbol']} 跑不了当前版 app,取不到块里的段:{e}")
            continue
        place = _place(kind, before)
        ref = before.get("reference") if kind == "feedback" else None
        stored = ref["spans"] if ref and ref["node"] == view.reference else None
        old = {"ver": before["app_ver"], "blocks": [], "reference": ref} if kind == "feedback" else None
        fallback = {"candidates": view.cands, "old": old}
        n = len(rec["lines"])
        lines = []
        for k, tline in enumerate(rec["lines"], 1):
            line = {"body": [e if isinstance(e, str) else {"atom": e["atom"]} for e in tline["body"]]}
            if tline.get("nodes"):
                line["nodes"] = [head_block(view.hits, place, node, stored, view.ver, 0, fallback)
                                 for node in tline["nodes"]]
            issue = _issue_of(before.get("issue"), n, k)
            if issue:
                line["issue"] = issue
            lines.append(line)
        after = _new_value(kind, before, lines)
        plan.problems += _record_problems(kind, before, after, rec, view.nodes)
        plan.rows.append((rid, before, after))
        plan.ops.append({"kind": kind, "id": rid, "base": rec["base"], "value": after})
    for fid, (kind, rec) in mine.items():                    # 同一个旧 issue 的各处要在同一批
        issue = rec.get("issue") if kind == "feedback" and not rec.get("lines") else None
        if issue and fid not in ids and any(mine.get(x, (None, {}))[1].get("issue") == issue for x in ids):
            plan.problems.append(f"{fid}:和表里的几处共享旧 issue {issue},却不在表里(同一个旧 issue 的各处一起转)")
    by_issue: dict = {}
    for rid, before, after in plan.rows:
        if before.get("issue"):
            by_issue.setdefault(before["issue"], []).append((rid, after))
    for issue, places in sorted(by_issue.items()):
        bodies = {json.dumps([l["body"] for l in a["lines"]], ensure_ascii=False) for _, a in places}
        if len(bodies) > 1:
            plan.problems.append(f"旧 issue {issue} 的各处({'、'.join(r for r, _ in places)})拆出的行不一样(要逐字相同)")
    return plan


# ───────────────────────── 预览、写、写后核对 ─────────────────────────
def _show_body(body) -> str:
    return "".join(e if isinstance(e, str) else f"【{e['atom']}】" for e in body)


def _show_block(b: Mapping) -> str:
    seen = "、".join(a if a == z else f"{a}→{z}" for a, z in b["seen"]) or "none"
    return f"{b['node']} {seen}" + (f"（{b['seen_from']}）" if b.get("seen_from") else "")


def print_plan(plan: Plan) -> None:
    for rid, before, after in plan.rows:
        print(f"== {rid}（{before['symbol']}）==")
        print(f"  改前：note「{before.get('note')}」；nodes {before.get('nodes') or []}"
              + (f"；issue {before['issue']}" if before.get("issue") else ""))
        for k, line in enumerate(after["lines"], 1):
            head = "、".join(_show_block(b) for b in line.get("nodes") or ()) or "（不挂）"
            share = f"；共享 {line['issue']}" if line.get("issue") else ""
            print(f"  第 {k} 行：行首 {head}{share}；原话「{_show_body(line['body'])}」")
    print("== 核对 ==")
    print("- 通过" if not plan.problems else f"- 没过 {len(plan.problems)} 处")
    for p in plan.problems:
        print(f"    · {p}")


def _without(state: Mapping, ids: set) -> dict:
    """状态里的词、pattern 与各图去掉这几条记录(比「表外的一切对象逐键不变」用;数据指纹随写的这一批变,不比)。"""
    charts = [{k: ([o for o in v if o.get("id") not in ids] if isinstance(v, list) else v) for k, v in c.items()}
              for c in state["charts"]]
    return {"features": state["features"], "patterns": state["patterns"], "charts": charts}


def after_problems(cfg: dict, table: Mapping, plan: Plan, read_before: Mapping, batch: str) -> list:
    """写后核对:重放出的标注和要写的一致、这一批恰好是表里那些记录、表外不变,再把各条核一遍。"""
    from path2_web.annotation.store import batch_changes, read_annotations
    out = []
    read = read_annotations(cfg)
    stem = batch[:-len(".json")]
    got = batch_changes(cfg, stem)
    if sorted(op["id"] for op in got["ops"]) != sorted(r for r, _, _ in plan.rows):
        out.append(f"这一批写了 {sorted(op['id'] for op in got['ops'])},表里是 {sorted(r for r, _, _ in plan.rows)}")
    mine = _records(read["state"], table["pattern"])
    befores = {rid: before for rid, before, _ in plan.rows}
    for op in got["ops"]:
        if op["before"] != befores.get(op["id"]):
            out.append(f"{op['id']}:这一批写之前的值不是表做好时的")
    for x in read["conflicts"]:
        if x["later"]["ref"].startswith(stem + "#"):
            out.append(f"{x['id']}:写进去记成了冲突")
    ids = {rid for rid, _, _ in plan.rows}
    if _without(read["state"], ids) != _without(read_before["state"], ids):
        out.append("表外的对象变了")
    by_id = {r["id"]: r for r in table["records"]}
    for rid, before, after in plan.rows:
        kind, now = mine.get(rid, (None, None))
        if now != after:
            out.append(f"{rid}:重放出的值和要写的不一样")
            continue
        out += _record_problems(kind, before, now, by_id[rid], None)
    return out


def run(a, cfg: Optional[dict] = None, view_of: Optional[Callable[[str], AppView]] = None) -> int:
    """预览或写入;拒写抛 Refused。返回退出码(写后核对没过为 1)。"""
    from path2_web.annotation.store import BatchRejected, append_batch, read_annotations
    from path2_web.config import load_config
    cfg = cfg if cfg is not None else load_config()
    try:
        table = json.loads(Path(a.table).read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise Refused(f"表读不出：{e}") from None
    read = read_annotations(cfg)
    if view_of is None and isinstance(table, dict) and isinstance(table.get("pattern"), str):
        view_of = app_views(cfg, table["pattern"])
    plan = build(table, read, view_of)
    print_plan(plan)
    if plan.problems:
        raise Refused("核对没过（见上），改表、给用户看过再来")
    if not a.write:
        print("（只是预览。用户对整张表同意后，加 --write 写入）")
        return 0
    try:
        batch = append_batch(cfg, plan.ops)
    except BatchRejected as e:
        raise Refused(f"存储拒收：{e}") from e
    print(f"已写入批次文件 {batch}（{len(plan.ops)} 条）；请用户刷新页面")
    problems = after_problems(cfg, table, plan, read, batch)
    if problems:
        print("写后核对没过（这一批已经写了：先别删脚本，告诉用户，照同一流程另写一批改正）：")
        for p in problems:
            print(f"    · {p}")
        return 1
    print("写后核对通过")
    print(f"账本接着写：ledger.py {table['pattern']} standardize --batch {batch[:-len('.json')]} --table {a.table} "
          "--answers <用户每道题的回答>")
    return 0


def main(argv=None, cfg: Optional[dict] = None, view_of: Optional[Callable[[str], AppView]] = None) -> int:
    """命令行入口;cfg 缺省读 configs/path2_web.yaml,view_of 缺省现跑 app(测试传临时标注目录与假的 app)。"""
    root = Path(__file__).resolve().parents[4]
    if str(root) not in sys.path:      # 从仓库根以外的目录调起时也找得到 path2_web
        sys.path.insert(0, str(root))
    ap = argparse.ArgumentParser(description="旧反馈的一次性标准化(默认只预览)")
    ap.add_argument("table", help="用户认过的那张表(JSON)")
    ap.add_argument("--write", action="store_true", help="真的写入;不带只预览")
    a = ap.parse_args(argv)
    try:
        code = run(a, cfg, view_of)
    except (Refused, OSError) as e:          # OSError:表读不出、标注目录不存在(AnnotationDirMissing)
        print(f"没写：{e}")
        code = 1
    print(REREAD)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
