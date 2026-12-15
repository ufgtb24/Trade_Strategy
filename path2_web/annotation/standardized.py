"""旧反馈标准化那一批在会话侧怎么算(`.scratch/feedback-atom-concept/spec.md` 第 16 节「账本与会话侧」,agent 默认 D40)。

旧反馈一次换成新写法的那一批只加结构(拆行、挂行首、标原子、共享的旧 issue 转成共享的一行),原话逐字不变。这一批
已经落进标注,账本不再记它(spec §2.7):配置 standardized_batches 点名它是标注里的哪一批(批次文件名去掉 .json)、
用户认的是哪张表、哪天认的,读的时候直接拿标注的这一批比(store.batch_changes)。下一轮拿上一轮定格的标注和这一轮
的比时,这一批的结构改动不能读成用户改了意见——否则会话重新翻译、重问已经答过的题。

只有一个归一化点
----------------
- prior_state:前一次定格的标注,先过下面的 as_standardized(拿前一次定格的标注比反馈、样本的地方都经它读);
- batches_between:配置点名的、写在前后两次定格之间的那几批(批次在后一次定格里、不在前一次里,按 store 的
  as_of 口径:这台机器的序号不超过定格值),各带这一批写之前、之后各条记录的值(store.batch_changes,读标注只经 store);
- as_standardized:把前一次定格的状态里这一批换过的记录,换成这一批写之后的值——只在前一次的值等于这一批写之前的
  值时才换。前一次定格以后、这一批之前用户在页面上又改过的那一条不换,整条照常报(只多报、不漏报);这一批之后
  用户又改的,和换过的值比,照常报出来。拿前一次定格的标注比反馈、样本的地方(「上一轮以来的变化」与 GET /annotations/changes、摘要 issue
  一节的「改过」、version_diff 的旧标注)都先过它;
- change_items:「上一轮以来的变化」里这一批另起一项(kind standardize,和 changes.pattern_changes 的每条变化同一个形状,
  GET /annotations/changes 把它排在最前),写哪一批、哪天认的表、换了哪几条。

配置的写法(configs/path2_web.yaml):
    standardized_batches:
    - {batch: pc-20261201T080615.692Z-322, table: outputs/annotation_rounds/new_step/standardize/2026-12-01.json,
       date: '2026-12-01'}
没写时当作没有这样的批次(那几批的结构改动照常逐条报,只多报)。

纯计算,除 batches_between 经 store 读批次外不读文件;只比记录的值,不认事件类型。
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Mapping, Optional, Sequence

KINDS = ("feedback", "sample")          # 这一批只换这两种记录
_CHART_KEY = {"feedback": "feedback", "sample": "samples"}


@dataclass(frozen=True)
class Batch:
    """配置点名的一次旧反馈标准化,连同它写之前、之后的值。date 是用户认那张表、写进标注的那天;batch 是批次文件名去掉
    .json;table 是那张表;records 是 {(kind, 编号): (写之前的值, 写之后的值)},值的形状同批次文件(带 symbol),只含
    反馈与样本。"""
    date: str
    batch: str
    table: str
    records: Mapping


def _in(seen: Mapping, machine: str, seq: int) -> bool:
    """这一批在不在这次定格里(as_of 口径:这台机器的序号不超过定格值)。"""
    return seq <= seen.get(machine, 0)


_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


def configured(cfg: Mapping) -> list:
    """配置 standardized_batches 点名的批次 [(date, batch, table)],按写的先后;写法不对 → ValueError。"""
    items = cfg.get("standardized_batches") or []
    if not isinstance(items, list):
        raise ValueError(f"配置 standardized_batches 要写成数组,实为 {items!r}")
    out = []
    for x in items:
        if (not isinstance(x, dict) or set(x) != {"batch", "table", "date"}
                or not all(isinstance(x[k], str) and x[k].strip() for k in x) or not _DATE.fullmatch(x["date"])):
            raise ValueError(f"配置 standardized_batches 每一项要写成 {{batch, table, date: YYYY-MM-DD}},实为 {x!r}")
        out.append((x["date"], x["batch"], x["table"]))
    return out


def batches_between(cfg: dict, before_seen: Optional[Mapping], after_seen: Optional[Mapping]) -> list:
    """配置点名的标准化批次中,写在两次定格之间的(在 after_seen 里、不在 before_seen 里;before_seen 为 None 表示从头算,
    after_seen 为 None 表示到现在):[Batch],按配置写的先后。批次文件不在本机(还没同步到,或写错了名字)的跳过,
    不当成没有改动——那一批的改动这时照常逐条报,只多报。"""
    from path2_web.annotation.store import batch_changes
    out = []
    for date, batch, table in configured(cfg):
        try:
            got = batch_changes(cfg, batch)
        except KeyError:
            continue
        before = before_seen is not None and _in(before_seen, got["machine"], got["seq"])
        after = after_seen is None or _in(after_seen, got["machine"], got["seq"])
        if before or not after:
            continue
        records = {(op["kind"], op["id"]): (op["before"], op["after"]) for op in got["ops"] if op["kind"] in KINDS}
        out.append(Batch(date, batch, table, records))
    return out


def prior_state(cfg: dict, before_seen: Mapping, after_seen: Optional[Mapping]) -> tuple[dict, list]:
    """前一次定格(before_seen)的标注,换成两次定格之间旧反馈标准化那几批写之后的样子:(状态, 那几批)。拿前一次定格的
    标注和后一次(after_seen;None 是现在)比反馈、样本的地方都经它读(模块说明「只有一个归一化点」)。"""
    from path2_web.annotation.store import read_annotations
    batches = batches_between(cfg, before_seen, after_seen)
    return as_standardized(read_annotations(cfg, as_of=before_seen)["state"], batches), batches


def _plain(v: Optional[Mapping]) -> Optional[dict]:
    """批次文件里的值去掉 symbol(状态里按它分到 charts),好和状态里的记录比。"""
    return None if v is None else {k: x for k, x in v.items() if k != "symbol"}


def as_standardized(state: Mapping, batches: Sequence[Batch]) -> dict:
    """前一次定格的状态,把这几批换过的记录换成写之后的值(只在状态里的值等于这一批写之前的值时换;见模块说明)。
    返回一份新状态,原状态不动;没有批次时原样返回同一个对象。"""
    if not batches:
        return state
    swap = {}
    for b in batches:
        for (kind, oid), (before, after) in b.records.items():
            if before is not None and after is not None:
                swap[(kind, oid)] = (_plain(before), _plain(after))
    charts = []
    for c in state.get("charts", []):
        c2 = dict(c)
        for kind, key in _CHART_KEY.items():
            if key in c:
                c2[key] = [swap[(kind, o["id"])][1] if (kind, o["id"]) in swap and o == swap[(kind, o["id"])][0] else o
                           for o in c[key]]
        charts.append(c2)
    return {**state, "charts": charts}


def change_items(batches: Sequence[Batch], pattern: str) -> list:
    """「上一轮以来的变化」里这几批各一项:{kind: standardize, id: 批次, change: standardized, date, table, records:
    [这个 pattern 换了的记录编号,按编号]};这一批没换这个 pattern 的记录时不出。"""
    out = []
    for b in batches:
        ids = sorted(oid for (_, oid), (before, after) in b.records.items()
                     if (after or before or {}).get("pattern") == pattern)
        if ids:
            out.append({"kind": "standardize", "id": b.batch, "change": "standardized", "date": b.date,
                        "table": b.table, "records": ids})
    return out
