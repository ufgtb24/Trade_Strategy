"""「还没评的日子」逐天材料里答案唯一的几格,由这里算,不交会话手填(决策票 17 结论 3 定的格子和字眼不动)。

一条反馈一块:先一行它译出、在 app 里的条件(会话账本 conditions 里 from 含它、开头词在 app 里的行的 where),
后面接「在你标的那几天」那一格;再逐天一行,其中「译出的条件这天」那一格,和每天下面附的一包事实,都在这里算:

- 在你标的那几天(range_cell):范围里每个交易日——这一版还买的写「还买」;不买的,看这天能买到它的候选(没成买点的
  候选,path2_web/app_run.py 的 candidate_events,买点 node 那段事件盖到这天的)里和这条反馈同一次形状的那几个
  (候选的基准 event 与这条反馈认同一次形状用的起止共用 K 线,match.reference_spans_with_cuts;这条没存起止的不筛,
  写明)——每个候选都被译出的条件里至少一条挡掉,写「卡在」哪几条、实测值与门槛;有一个候选译出的条件全过的,
  写「译出的条件没挡,卡在别的条件」;一个同一次形状的候选都没有的,写明。相邻、说法相同的几天并成一段写。
- 译出的条件这天(day_cell):这天买它、和这条反馈同一次形状的 hit 上(match.same_shape_hits),译出的每条条件
  的实测值与门槛;app 在买的日子它总是过了,所以这一格只摆读数,不当推荐的理由。
- 事实(facts):这天落在这个 hit 的哪几段(各 node 的事件盖到这天的;买点 node 和包着它的复合事件不列,每天都
  盖着买点)、离基准 node 那一段的终点几根、截到当天这段的涨幅被吃掉了几成(path2_web/annotation/giveback.py 的
  口径;收盘不低于段内实体顶的写没被吃掉,不报负数)、和他标的现象时段是之前、之中还是之后。

条件的名字用用户的说法:mapping notes 里这条 where 的说明取第一个括号前那半句(where_label),没写说明的退回
`node.条件名`;各片写「字段 实测值（要 规则）」,取反的比较写成反过来的比较,「任一」用「或」接(where_eval.plain_leaves)。
「按你原话的字面读」那一格不在这里:它只能由读原话的人判,改版报告里一律写「问到这几天的那一轮再判」
(用户 2026-12-12 定:延到下一轮问的日子不判读;这一轮要问的,出题前另派人判,见 annotation-round skill)。

where 按谓词自带的规则描述求值(path2_web/annotation/where_eval.py),不认任何具体走势、node、字段名:
条件写成 `<node>.<条件名>`,在 hit 或候选里取这个 node 的事件(候选、hit 绑的事件本身,或它们下一级子段里 node_id
对得上的,同 app_run.reference_events 只挖一级);找不到这个 node、或 app 里没有这条 where 的,写读不出。

数据:DayRun 是一只股票上跑一次现在的 app 的结果(run_app 的 res、win 和买点 node)。改版报告与摘要各自负责
拿哪一版的 app 跑(摘要里 app 改过就不算,见 revision 模块说明)。只读。
"""
from __future__ import annotations

import bisect
from dataclasses import dataclass, field
from typing import Iterable, Mapping, Optional

import pandas as pd

from path2_web.annotation import giveback as gb
from path2_web.annotation import match, where_eval
from path2_web.app_run import AppBuys, _by_node, app_buys, candidate_buys, candidate_events

UNREAD = "读不出"


@dataclass
class DayRun:
    """一只股票上跑一次现在的 app 的结果,连同由它取出的买点与候选(各下标对齐 res.hits / candidate_events)。"""
    res: object
    win: pd.DataFrame
    end_node: str
    reference: Optional[str]
    day: list = field(default_factory=list)          # 各行的日期串
    buys: Optional[AppBuys] = None                    # app_buys(res, win, end_node, reference):hits 与 res.hits 对齐
    cands: list = field(default_factory=list)         # candidate_events(res, end_node)
    cand_buys: Optional[AppBuys] = None               # candidate_buys(...):hits 与 cands 对齐

    @classmethod
    def of(cls, res, win, end_node: str, reference: Optional[str]) -> "DayRun":
        day = pd.to_datetime(win["date"]).dt.strftime("%Y-%m-%d").tolist() if len(win) else []
        return cls(res=res, win=win, end_node=end_node, reference=reference, day=day,
                   buys=app_buys(res, win, end_node, reference),
                   cands=candidate_events(res, end_node),
                   cand_buys=candidate_buys(res, win, end_node, reference))


# ───────────────────────── where 与事件 ─────────────────────────
def find_where(spec, where: str):
    """账本里的 where(`<node>.<条件名>`)对到 app 里的 (node, 谓词);对不上为 None。"""
    node, _, clause = (where or "").partition(".")
    for n in getattr(spec, "nodes", ()):
        if n.node_id == node:
            for cid, fn in n.where:
                if cid == clause:
                    return node, fn
    return None


def _event_of(node: str, events: Iterable):
    """一组事件(hit 绑的、或一个候选)里 node 的事件:事件本身的 node_id 对得上的,或它们下一级子段里对得上的;
    没有为 None。"""
    events = list(events)
    for e in events:
        if e.node_id == node:
            return e
    for e in events:
        for slot in e.child_slots().values():
            for c in (slot if isinstance(slot, tuple) else (slot,)):
                if c.node_id == node:
                    return c
    return None


def _hit_events(hit) -> list:
    """一个 hit 绑的事件(顶层)。hit 的 node_index 键才是它绑的 node(几个 node 共用一条流时事件的 node_id 记的是
    声明在前的兄弟),所以先按键取、再退到事件本身。"""
    return list((hit.node_index or {}).values())


def where_label(w: str, notes: Optional[Mapping] = None) -> str:
    """一条条件给用户看的名字:mapping notes 里这条 where 的说明取第一个括号之前那半句,用「」括;没写说明的退回
    `node.条件名`。"""
    note = str((notes or {}).get(w) or "").strip()
    for mark in ("（", "("):
        note = note.split(mark, 1)[0].strip()
    return f"「{note}」" if note else f"`{w}`"


def _resolved(spec, wheres: list[str]) -> list:
    """[(where, node, 谓词)]:对得上 app 的那几条(对不上的不在里面)。"""
    out = []
    for w in wheres:
        got = find_where(spec, w)
        if got is not None:
            out.append((w, *got))
    return out


def _missing(spec, wheres: list[str], notes: Optional[Mapping] = None) -> str:
    bad = [w for w in wheres if find_where(spec, w) is None]
    return f"；{'、'.join(where_label(w, notes) for w in bad)} 对不上 app 里的条件，读不出" if bad else ""


# ───────────────────────── 在你标的那几天 ─────────────────────────
def _span_text(days: list[str]) -> str:
    return days[0] if len(days) == 1 else f"{days[0]}～{days[-1]}（{len(days)} 天）"


def _range_of(texts: list[str]) -> str:
    """几天、几个候选上同一片的实测值:都是数就写最小～最大,否则去重后用顿号连。"""
    try:
        xs = sorted({float(t) for t in texts})
        if len(xs) == 1:
            return where_eval.fmt(xs[0])
        return f"{where_eval.fmt(xs[0])}～{where_eval.fmt(xs[-1])}"
    except ValueError:
        return "、".join(dict.fromkeys(texts))


def _blocked_text(found: Mapping, notes: Optional[Mapping] = None) -> str:
    """{where: {(字段, 要求, 接法): [实测值文字]}} → 「「名字」：字段 值～值（要 规则），或 …、「名字2」：…」。"""
    parts = []
    for w, pieces in found.items():
        inner = where_eval.plain_text([(f, req, _range_of(vals), True, join) for (f, req, join), vals in pieces.items()])
        parts.append(where_label(w, notes) + (f"：{inner}" if inner else ""))
    return "、".join(parts)


def range_cell(run: DayRun, fb: Mapping, wheres: list[str], cuts=None, notes: Optional[Mapping] = None) -> str:
    """「在你标的那几天」那一格(说法见模块说明)。fb 是反馈记录(用 start、end、reference);wheres 是它译出、在 app 里
    的条件;cuts 是这只股票上这个 pattern 的切法记录(并进认同一次形状用的起止);notes 是 mapping 的 notes(条件的
    名字用用户的说法,where_label)。"""
    spec = getattr(run.res, "spec", None)
    mine = _resolved(spec, wheres)
    if not mine:
        return f"{UNREAD}（译出的条件对不上 app 里的条件）"
    days = [d for d in run.day if fb["start"] <= d <= fb["end"]]
    if not days:
        return f"{UNREAD}（你标的那几天没有交易日）"
    shape = match.reference_spans_with_cuts(fb, run.buys, cuts)
    bought = set(run.buys.buy_days)
    pairs = list(zip(run.cands, run.cand_buys.hits))
    rows = []                         # [(日期, 种类, 卡在的条件 {where: {(片, 规则): [值]}})]
    for d in days:
        if d in bought:
            rows.append((d, "buy", None))
            continue
        here = [(e, hb) for e, hb in pairs if d in hb.buy_days]
        if shape:
            here = [(e, hb) for e, hb in here if any(match._overlaps(a, b) for a in hb.spans for b in shape)]
        if not here:
            rows.append((d, "none", None))
            continue
        blocked, free, read = {}, False, False
        for e, _ in here:
            fails = []
            for w, node, fn in mine:
                ev = _event_of(node, [e])
                if ev is None:
                    continue
                read = True
                if not fn(ev):
                    fails.append((w, fn, ev))
            if not fails:
                free = True
            for w, fn, ev in fails:
                pieces = blocked.setdefault(w, {})
                for field, req, val, ok, join in where_eval.plain_leaves(getattr(fn, "meta", None), ev):
                    if ok is None or not ok:
                        pieces.setdefault((field, req, join), []).append(val)
        if not read:
            rows.append((d, "unread", None))
        elif free:
            rows.append((d, "free", None))
        else:
            rows.append((d, "blocked", blocked))
    runs: list = []                   # 相邻、种类与卡在的条件名都相同的几天并成一段
    for d, kind, blocked in rows:
        key = (kind, tuple(blocked) if blocked else ())
        if runs and runs[-1][0] == key:
            runs[-1][1].append(d)
            for w, pieces in (blocked or {}).items():
                for k, vals in pieces.items():
                    runs[-1][2].setdefault(w, {}).setdefault(k, []).extend(vals)
        else:
            runs.append((key, [d], {w: {k: list(v) for k, v in p.items()} for w, p in (blocked or {}).items()}))
    words = {"buy": "还买", "none": "同一次形状上没有能买到这天的候选", "free": "译出的条件没挡（卡在别的条件）",
             "unread": f"候选里没有译出的条件读的那一段，{UNREAD}"}
    parts = []
    for (kind, _), ds, blocked in runs:
        if kind == "blocked":
            parts.append(f"{_span_text(ds)} 卡在 {_blocked_text(blocked, notes)}")
        elif kind == "buy":
            parts.append(f"{_span_text(ds)} 还买")
        else:
            parts.append(f"{_span_text(ds)} {words[kind]}")
    note = "" if shape else "（这条没存写反馈时那次形状的起止，候选没按同一次形状筛）"
    return "；".join(parts) + note + _missing(spec, wheres, notes)


# ───────────────────────── 这天 ─────────────────────────
def shape_hit(run: DayRun, fb: Mapping, day: str, cuts=None) -> Optional[int]:
    """这天买它、和这条反馈同一次形状的 hit(res.hits 的下标,取最先的那个);没有为 None。"""
    same = set(match.same_shape_hits(fb, run.buys, cuts))
    for i, h in enumerate(run.buys.hits):
        if i in same and day in h.buy_days:
            return i
    return None


def day_cell(run: DayRun, hit: Optional[int], wheres: list[str], notes: Optional[Mapping] = None) -> str:
    """「译出的条件这天」那一格:「过了（「名字」：字段 值（要 规则）；…）」。hit 是 shape_hit 的结果;notes 同 range_cell。"""
    if hit is None:
        return f"{UNREAD}（这天这一版没有同一次形状的 hit 在买）"
    spec = getattr(run.res, "spec", None)
    h = run.res.hits[hit]
    parts, all_pass, read = [], True, False
    for w, node, fn in _resolved(spec, wheres):
        ev = (h.node_index or {}).get(node) or _event_of(node, _hit_events(h))
        if ev is None:
            continue
        read = True
        all_pass = all_pass and bool(fn(ev))
        parts.append(where_label(w, notes) + "：" + where_eval.plain_text(where_eval.plain_leaves(getattr(fn, "meta", None), ev)))
    if not read:
        return f"{UNREAD}（这天的 hit 里没有译出的条件读的那一段）" + _missing(spec, wheres, notes)
    return ("过了" if all_pass else "没过") + f"（{'；'.join(parts)}）" + _missing(spec, wheres, notes)


def _bars_between(day: list, a: str, b: str) -> int:
    """从 a 到 b 隔了几根(b 在 a 之后为正)。两个都要是交易日。"""
    return day.index(b) - day.index(a)


def facts(run: Optional[DayRun], hit: Optional[int], d: str, stretches: Iterable[Mapping] = (),
          dates: Iterable[str] = ()) -> str:
    """这天附的一包事实(说法见模块说明);hit 是 shape_hit 的结果。stretches 是这条反馈各行挂的现象时段
    ({start, end} 或 {start, to_day: true})。没有 run 或 hit 时只给现象时段那一样(根数按 dates 数:这只股票的
    全部交易日,升序)。"""
    out = []
    day = run.day if run is not None else list(dates)
    if run is not None and hit is not None and d in run.day:
        i = run.day.index(d)
        nodes, skip = [], _buy_nodes(getattr(run.res, "spec", None), run.end_node)
        for node, evs in _by_node((), keyed=run.res.hits[hit].node_index).items():
            if node in skip:
                continue
            for e in evs:
                if e.start_idx <= i <= e.end_idx:
                    a, b = run.day[e.start_idx], run.day[e.end_idx]
                    nodes.append(f"{node} {a if a == b else f'{a}～{b}'}")
        if nodes:
            out.append("落在 " + "、".join(dict.fromkeys(nodes)))
        spans = list(run.buys.hits[hit].spans)
        if spans and run.reference:
            done = [sp for sp in spans if sp[1] <= d]
            a, b = max(done, key=lambda sp: sp[1]) if done else spans[0]
            if a in run.day and b in run.day:
                out.append(f"离基准 {run.reference} 那一段（{a}～{b}）的终点 {_bars_between(run.day, b, d):+d} 根")
                g = gb.giveback(run.win, run.day, a, b, d)
                if g is not None and g.why is None:
                    top = f"段内实体顶最高 {g.peak_day} {where_eval.fmt(g.peak)}"
                    if g.price is not None and g.price <= 0:
                        out.append(f"截到当天，收盘 {where_eval.fmt(g.close)} 不低于这段的{top}，涨幅没被吃掉")
                    else:
                        out.append(f"截到当天，这段的涨幅被吃掉 {gb.ratio_text(g.price)}（按价格，按对数是 "
                                   f"{gb.ratio_text(g.log)}，{top}）")
    for st in stretches or ():
        a = st["start"]
        if st.get("to_day"):
            where = "之中（这段标到买点当天）" if d >= a else f"之前（离起点 {_count(day, d, a)} 根）"
            out.append(f"在你标的现象时段（{a} 起到当天）{where}")
            continue
        b = st["end"]
        where = ("之中" if a <= d <= b else f"之前（离起点 {_count(day, d, a)} 根）" if d < a
                 else f"之后（离终点 {_count(day, b, d)} 根）")
        out.append(f"在你标的现象时段（{a if a == b else f'{a}～{b}'}）{where}")
    return "；".join(out)


def _buy_nodes(spec, end_node: str) -> set:
    """「落在」里不列的 node:买点 node 本身,它是复合事件的子槽时连同那个复合事件(两者每天都盖着买点,说明不了
    什么)。end_node 写成 `复合 node.子槽` 时,子槽照 spec 里那个 node 的 children 对到子 node。"""
    parent, _, slot = (end_node or "").partition(".")
    out = {end_node, parent}
    for n in getattr(spec, "nodes", ()):
        if n.node_id == parent and slot:
            out.add((getattr(n, "children", None) or {}).get(slot, slot))
    return out


def _count(day: list, a: str, b: str) -> str:
    """a 到 b 隔了几根(a 早于 b);有一头不是交易日时按日期落在哪两根之间数。"""
    return str(bisect.bisect_left(day, b) - bisect.bisect_left(day, a))
