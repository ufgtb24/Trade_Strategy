"""题问到的反馈,题摆出来以后他改没改过(他 2026-12-20 提:改了题问到的反馈,这道题还成不成立、要不要答,页面上看不出)。
纯计算,不读文件:标注的历次修改(history)由调用方经 store.feedback_history 读好传进来。只报改没改、改前改后各是什么;意思变没变、
题还问不问由会话读新话判。

一道题问的是哪几条反馈(asked)
------------------------------
题文件不另存这件事,照题自己的字认,早先摆的题也认得出:
- 逐天题:它的 feedback 就是;
- 起草题:不认(它的出处在写进定义时另核);
- 其余题:题面(topic、text、about)里写着这条反馈的股票(或题就贴在这只股票上),并且用「」『』照抄了它的一截原话
  (about 整句也算一截)。比的时候不看空白和标点,省略号两边各算一截;不到 MIN_CHARS 个字的,要等于它的一整行才算,
  免得一个词撞上别的反馈。同一只股票上有几条都写着这句的,取题面写着起点、或题贴着的那天落在起止里的那条;分不出
  就都算。
问的是反馈的哪一版:摆题那一刻的。照抄的话在那一刻哪条反馈里都找不到,才往前找带着它的最晚一版:题的稿先写、后摆,
两台机器也可能还没同步到,他改在这中间的,题上引的仍是旧话。

改没改(changed)
---------------
拿那一版和现在(或给定时刻)的比:起止、每一行的字(不看空白)、每一行挂的 node 与现象时段。只有存法不同、这几样都一样的
不算改;他给特征改名、合并特征时,页面把引用它的原话一起换了字,也不算(两个名字当同一个字比)。删掉了的 now 为 None。
"""
from __future__ import annotations

import re
from typing import Mapping, Optional, Sequence

from path2_web.annotation import store
from path2_web.annotation.questions import DAY, DRAFT
from path2_web.annotation.skill_days import lines_of

MIN_CHARS = 4            # 题面里照抄的一截原话,至少几个字才拿来认反馈
_QUOTED = re.compile(r"「([^「」]+)」|『([^『』]+)』")
_ELLIPSIS = re.compile(r"…+|\.{3,}")
_NOT_WORDS = re.compile(r"[\s，。、；：！？,.;:!?（）()“”\"'·]+")


def _squeeze(s: str) -> str:
    """去掉空白和标点,只留字。"""
    return _NOT_WORDS.sub("", s)


def _stamp(at: str) -> str:
    """UTC 时刻 YYYY-MM-DDTHH:MM:SSZ(旧账本里只到天)写成批次时间戳的样子,取这一秒、这一天的末尾,按字串比先后。"""
    s = at.replace("-", "").replace(":", "").rstrip("Z")
    return (s if "T" in s else s + "T235959") + ".999Z"


def _iso(ts: str) -> str:
    """批次时间戳写成 YYYY-MM-DDTHH:MM:SSZ。"""
    return f"{ts[:4]}-{ts[4:6]}-{ts[6:11]}:{ts[11:13]}:{ts[13:15]}Z"


def _side(fb: Mapping) -> dict:
    """一版反馈给人看的几样:起止,原话一行一个(连同挂的 node 与现象时段)。"""
    return {"start": fb["start"], "end": fb["end"], "lines": lines_of(fb)}


def _same_names(renames: Sequence[tuple], since: str) -> list[tuple[str, str]]:
    """since 之后改过名、合并过的特征:[(名字, 同一个特征的几个名字共用的记号)],长的名字在前(短的可能是长的一截)。"""
    group: dict = {}
    for ts, old, new in renames:
        if ts > since:
            both = group.get(old, {old}) | group.get(new, {new})
            group.update({n: both for n in both})
    return [(n, f"\x00{sorted(group).index(min(group[n]))}\x00") for n in sorted(group, key=len, reverse=True)]


def _content(side: Mapping, names: Sequence[tuple]) -> tuple:
    def words(body: str) -> str:
        for name, mark in names:
            body = body.replace(name, mark)
        return "".join(body.split())
    return side["start"], side["end"], [(words(ln["body"]), sorted(ln.get("nodes") or ()), ln.get("stretch"))
                                        for ln in side["lines"] if ln["body"].strip()]


def _fragments(q: Mapping) -> list[str]:
    """题面里照抄他原话的几截(也会有不是他的话的,对不上任何反馈就没用)。"""
    quoted = [a or b for a, b in _QUOTED.findall(_text(q))] + ([q["about"]] if q.get("about") else [])
    return [w for x in quoted for part in _ELLIPSIS.split(x) if (w := _squeeze(part))]


def _text(q: Mapping) -> str:
    return "\n".join(q.get(k) or "" for k in ("topic", "text", "about"))


def _names(q: Mapping, symbol: str) -> bool:
    """题面里写没写这只股票,或题就贴在它上面。"""
    return q.get("symbol") == symbol or \
        re.search(rf"(?<![A-Za-z0-9.^-]){re.escape(symbol)}(?![A-Za-z0-9])", _text(q)) is not None


def _quoted_in(fb: Mapping, fragments: Sequence[str]) -> set:
    """这几截里,哪几截是从这一版反馈里抄的。"""
    lines = [_squeeze(ln["body"]) for ln in lines_of(fb)]
    whole = "".join(lines)
    return {x for x in fragments if x in lines or (len(x) >= MIN_CHARS and x in whole)}


def _dated(q: Mapping, fb: Mapping) -> bool:
    """题面写着这条反馈的起点(写全的,或省了年份的月日),或题贴着的那天落在它的起止里。"""
    return re.search(rf"(?<!\d)(?:{fb['start'][:5]})?{fb['start'][5:]}(?!\d)", _text(q)) is not None or \
        (q.get("symbol") == fb["symbol"] and "date" in q and fb["start"] <= q["date"] <= fb["end"])


def _asked(q: Mapping, history: Mapping) -> list[tuple[str, str, dict]]:
    """题 q 问的是哪几条反馈的哪一版 [(反馈编号, 写那一版的批次时间戳, 那一版的值)](模块说明)。"""
    if q["type"] == DRAFT:
        return []
    by = _stamp(q["created"]) if "created" in q else None
    past = {fid: seen for fid, all_ in history["versions"].items()       # 摆题那一刻还在的反馈,各版从早到晚
            if (seen := [x for x in all_ if by is None or x[0] <= by]) and seen[-1][1] is not None}
    if q["type"] == DAY:
        return [(q["feedback"], *past[q["feedback"]][-1])] if q["feedback"] in past else []

    def quoted(v: Optional[Mapping], fragments) -> set:
        """题面从这一版里抄了哪几截;别的 pattern 的、不是他的反馈的、题面没提这只股票的为空。"""
        if v is None or not store.own_feedback(v) or v["pattern"] != q.get("pattern", v["pattern"]) or not _names(q, v["symbol"]):
            return set()
        return _quoted_in(v, fragments)
    fragments = _fragments(q)
    hits = {fid: (*seen[-1], x) for fid, seen in past.items() if (x := quoted(seen[-1][1], fragments))}
    left = set(fragments).difference(*(x for _ts, _v, x in hits.values()))
    for fid, seen in past.items():                                       # 那一刻哪条里都找不到的几截,往前找
        old = next(((ts, v, x) for ts, v in reversed(seen[:-1]) if (x := quoted(v, left))), None)
        if fid not in hits and old is not None:
            hits[fid] = old
    said: dict = {}                                                      # 题面点了日子的那几条,各股票抄自它们的几截
    for _ts, v, x in hits.values():
        if _dated(q, v):
            said.setdefault(v["symbol"], set()).update(x)
    return [(fid, *hits[fid][:2]) for fid in past if fid in hits
            and (_dated(q, hits[fid][1]) or not hits[fid][2] <= said.get(hits[fid][1]["symbol"], set()))]


def asked(q: Mapping, history: Mapping) -> list[tuple[str, dict]]:
    """题 q 问的是哪几条反馈的哪一版 [(反馈编号, 那一版的值)](模块说明),按编号第一次出现的先后。history 是
    store.feedback_history 的结果;q 不必摆过(没有 created 的稿,按现在的算)。"""
    return [(fid, v) for fid, _ts, v in _asked(q, history)]


def changed(q: Mapping, history: Mapping, until: Optional[str] = None) -> list[dict]:
    """题 q 问到的反馈里,后来改过的 [{feedback, symbol, at, was: {start, end, lines}, now: 同形或 None}];没有为 []。
    until 给了 UTC 时刻就拿那时的比(答题那一刻他看到的是哪一版),不给比现在的;at 是最后一次改的时刻。"""
    out = []
    for fid, since, fb in _asked(q, history):
        seen = [x for x in history["versions"][fid] if until is None or x[0] <= _stamp(until)]
        if not seen:
            continue
        ts, now = seen[-1]
        was, then = _side(fb), None if now is None else _side(now)
        names = _same_names(history["renames"], since)
        if then is None or _content(was, names) != _content(then, names):
            out.append({"feedback": fid, "symbol": fb["symbol"], "at": _iso(ts), "was": was, "now": then})
    return out


def _said(side: Optional[Mapping]) -> str:
    if side is None:
        return "（删掉了）"
    days = side["start"] if side["start"] == side["end"] else f"{side['start']}～{side['end']}"
    return f"{days}「{' / '.join(ln['body'] for ln in side['lines'])}」"


def describe(x: Mapping) -> str:
    """改过的一条(changed 的一项)写成给会话看的一句。"""
    return f"{x['feedback']} {x['symbol']} {_said(x['was'])} → {_said(x['now'])}（{x['at']}）"
