"""定义上看得出出处:pattern 定义、特征定义的每一行是他写的,还是会话起草、他在答题那一块点了「好」的。

为什么要有它
------------
「这个 pattern 该怎样」的话只住在定义里;有的是他自己在页面上写的,有的是会话照他的原话起草、他点了「好」才写进去的
(起草题,path2_web/annotation/draft.py)。两种混在一起看不出来,事后就认不出哪句是会话的措辞;下一轮读「上一轮以来他
改了什么」时,会话写的话还会被当成他的新改动读回来。所以写定义的那一批在标注里带会话代写的标记(store 模块说明「会话
代写的批次」),这里据此算两样:
- line_authors:页面上的定义每一行是谁写的;
- drafted_since 与 segments:两次读之间会话代写了哪几批、一个对象的改动怎样按批次切成「他的」「会话的」几段
  (changes.pattern_changes 用它把会话代写的单列,不算他的改动)。

怎么认一行
----------
按行比(定义按换行拆成行,空定义没有行)。从一个对象第一次被会话代写之前的样子起,所有行都算他写的;之后顺着它的
改动一段一段往下走:会话代写的那一批改动(写之前 → 写之后),新出来的行和改了字的行记成会话起草的(带那道起草题的
题号,标记出现之前认出的旧批次题号为 None);两批之间和最后一批之后的改动(前一批写之后 → 下一批写之前 / 现在),
新出来的行和改了字的行记成他写的。没改的行照旧。所以他后来改过的那一行算他写的,会话后来改过的算会话起草的。
从没被会话代写过的对象整段算他写的,不出现在结果里。行按字对齐(difflib,行的序列),一行里改了一个字就是整行换了。

纯计算:只读状态(store.read_annotations 的 state,含 drafted)。
"""
from __future__ import annotations

import difflib
from typing import Mapping, Optional

DRAFTED, USER = "drafted", "user"          # segments 里一段是谁的


def _lines(value: Optional[Mapping]) -> list[str]:
    """一个 pattern 或特征的定义拆成的行;没有定义(或对象不在)为 []。"""
    text = (value or {}).get("definition") or ""
    return text.split("\n") if text else []


def _carry(old: list, new: list, tags: list, tag) -> list:
    """old 每一行的出处 tags 对到 new 上:没改的行照旧,新出来的、改了字的行记成 tag。"""
    out = [tag] * len(new)
    sm = difflib.SequenceMatcher(None, old, new, autojunk=False)
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            out[j1:j2] = tags[i1:i2]
    return out


def _current(state: Mapping, kind: str, oid: str) -> Optional[Mapping]:
    """状态里这个 pattern(按名字)或特征(按编号)现在的值;已删为 None。"""
    if kind == "pattern":
        return next((p for p in state.get("patterns", []) if p["name"] == oid), None)
    return next((f for f in state.get("features", []) if f["id"] == oid), None)


def by_object(entries) -> dict:
    """会话代写的批次按对象分:{(kind, id): [批次…]},保持重放先后。"""
    out: dict = {}
    for d in entries:
        out.setdefault((d["kind"], d["id"]), []).append(d)
    return out


def segments(start: Optional[Mapping], entries: list, end: Optional[Mapping]) -> list[tuple]:
    """一个对象从 start(前一次的值)到 end(后一次的值)之间的改动,按会话代写的批次 entries(这个对象的,按重放先后)
    切成几段:[(USER 或 DRAFTED, 改前的值, 改后的值, 那一批或 None)…]。他的那几段改前改后一样的不出。"""
    out, cur = [], start
    for d in entries:
        if cur != d["before"]:
            out.append((USER, cur, d["before"], None))
        out.append((DRAFTED, d["before"], d["after"], d))
        cur = d["after"]
    if cur != end:
        out.append((USER, cur, end, None))
    return out


def line_authors(state: Mapping) -> dict:
    """被会话代写过、现在还在的每个定义,每一行是谁写的:{(kind, id): [None 或 {"question": 题号或 None}…]},和现在的
    定义逐行对齐;None 是他写的,{"question": …} 是会话起草、他点了「好」的那道题(认法见模块说明)。"""
    out = {}
    for (kind, oid), entries in by_object(state.get("drafted") or ()).items():
        now = _current(state, kind, oid)
        if now is None:
            continue
        first = entries[0]["before"]
        tags: list = [None] * len(_lines(first))
        for who, a, b, d in segments(first, entries, now):
            tags = _carry(_lines(a), _lines(b), tags, {"question": d["question"]} if who == DRAFTED else None)
        if any(tags):
            out[(kind, oid)] = tags
    return out


def drafted_since(old_state: Mapping, new_state: Mapping) -> list:
    """new_state 里有、old_state 里没有的会话代写批次(两次读之间写的),按重放先后。"""
    seen = {d["batch"] for d in old_state.get("drafted") or ()}
    return [d for d in new_state.get("drafted") or () if d["batch"] not in seen]
