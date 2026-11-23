"""一行一行的原话(lines)、行首与切法记录在会话这一侧的事实:哪些股票要多存各 node 的事件、行首挂的 node 对着
哪份切法记录、原子怎么成组(`.scratch/feedback-atom-concept/spec.md` 第 3 节「有切法记录的股票算『标过』」、
第 4 节、第 5 节「round 文件」、第 12 节「摘要（每轮读齐输入）多出的」)。

纯函数:输入是 read_annotations(...)["state"] 的形状(和 round 文件里的 AppBuys),不读文件、不读行情。只比日期、
K 线根数和 node 名,不认事件类型、不认哪两头是同一条边界:「算不算冲突、算不算对上」由会话按拓扑判。

本模块管什么
------------
- 范围:有切法记录的股票(cut_symbols)、有行首或切法记录的股票(head_symbols)——定格与改版报告重跑时,前者
  没有样本、反馈也要跑,后者另存各个 node 的全部事件与每个 hit 绑了哪些事件(app_buys(nodes=True));
- 记录:这个 pattern 带 lines 的记录(反馈不论来源、正样本与负样本),各行的原话、原子、原子之外的字;
- 行首挂的 node 对着哪份切法记录(block_cut):同一只股票上 node 相同,且记录的用户那段(store.cut_span)或它的
  见到的段的外包络,和这一块见到的段的外包络共用至少一根 K 线。只按日期认,不看 app 版本、不按 ref 认(同一次
  形状里几组点事件共用一段基准 event 起止,按 ref 认会把几组认成一份);和界面行首认切法记录用的是同一条规矩
  (path2_web_ui/src/annotate/headCuts.ts 的 sameCut);
- 原子组(atom_groups):分组键只用原子;共享的一行里没有原子时按这一行成组;旧反馈一个旧 issue 算一组。
"""
from __future__ import annotations

from typing import Mapping, Optional

from path2_web.annotation.store import cut_span


def _overlaps(a, b) -> bool:
    """两段日期 (start, end) 有没有共用的 K 线(两端都含;日期都是交易日)。"""
    return a[0] <= b[1] and b[0] <= a[1]


def hull(spans) -> Optional[tuple]:
    """几段日期的外包络 (最早的起点, 最晚的终点);没有段为 None。"""
    spans = list(spans)
    if not spans:
        return None
    return min(s for s, _ in spans), max(e for _, e in spans)


# ───────────────────────── 范围:要跑、要多存的股票 ─────────────────────────
def cut_symbols(state: Mapping, pattern: str) -> set:
    """有这个 pattern 的切法记录的股票。"""
    return {c["symbol"] for c in state["charts"] if any(x["pattern"] == pattern for x in c.get("annotated_cuts", ()))}


def _has_head(record: Mapping) -> bool:
    """记录里有没有哪一行挂了 node 或现象时段。"""
    return any(line.get("nodes") or line.get("stretch") for line in record.get("lines") or ())


def head_symbols(state: Mapping, pattern: str) -> set:
    """有行首(这个 pattern 的反馈、样本里有一行挂了 node 或现象时段)或有这个 pattern 的切法记录的股票。"""
    out = cut_symbols(state, pattern)
    for c in state["charts"]:
        recs = [*c["samples"], *c.get("feedback", ())]
        if any(r["pattern"] == pattern and _has_head(r) for r in recs):
            out.add(c["symbol"])
    return out


# ───────────────────────── 一行的原话 ─────────────────────────
def line_atoms(line: Mapping) -> list[str]:
    """一行原话里的原子(按出现的先后,同一个原子出现几次就几项)。"""
    return [e["atom"] for e in line.get("body") or () if isinstance(e, dict)]


def line_text(line: Mapping) -> str:
    """一行原话去掉标记后的字(原子的字照原样连进去;同 store.lines_note 的一行)。"""
    return "".join(e if isinstance(e, str) else e["atom"] for e in line.get("body") or ())


def outside_text(line: Mapping) -> str:
    """一行原话里原子之外的字(按原样连起来,不去标点)。"""
    return "".join(e for e in line.get("body") or () if isinstance(e, str))


def record_lines(record: Mapping) -> list[dict]:
    """一条记录的行:带 lines 的取 lines;旧写法的 note 按换行拆成没有行首的行(只在已有的换行处拆,和面板把旧反馈
    转成新写法、旧反馈标准化同一种拆法;空 note 没有行)。"""
    if record.get("lines"):
        return list(record["lines"])
    note = record.get("note") or ""
    return [{"body": [t] if t else []} for t in note.split("\n")] if note else []


# ───────────────────────── 行首挂的 node 对着哪份切法记录 ─────────────────────────
def block_hits_cut(block: Mapping, cut: Mapping) -> bool:
    """行首挂的一个 node(block:{node, seen, …})和一份切法记录对不对得上(模块说明「行首挂的 node 对着哪份」;调用方
    先按股票、pattern 筛好)。块没有见到的段(这一处没有这个 node 的事件)时对不上任何一份。"""
    h = hull(tuple(sp) for sp in block.get("seen") or ())
    if cut["node"] != block["node"] or h is None:
        return False
    user, was = cut_span(cut), hull(tuple(sp) for sp in cut["seen"])
    return (user is not None and _overlaps(user, h)) or (was is not None and _overlaps(was, h))


def block_cut(block: Mapping, cuts) -> Optional[Mapping]:
    """cuts(同一只股票、同一个 pattern 的切法记录)里和这一块对得上的那一份;没有为 None。同一 node 上用户那段相交的
    记录存储只收一份,两份都对得上(两台机器各建、同步后才相交,读的时候列在 violations 里)时取先出现的。"""
    return next((c for c in cuts if block_hits_cut(block, c)), None)
