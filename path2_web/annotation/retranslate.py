"""要重译:skill 的译法出处变了,下一轮照现在的字重译(spec §2.7「条件的译法」)。

为什么要有它
------------
skill 的译法有两种,都住在账本 by_session 下、每条一个现在的值(path2_web/annotation/ledger.py):条件读定义的哪一句
(conditions.<where>.reads),和对他某一行话取的读法(readings)。出处那句被他改了,旧译法就不再照着读。旧账本只能往后
追加,一句旧读法过时了还留在那一行里,摘要每轮都把它重报一遍;这里不另存「要重译」的标记,只拿每条译法现在的值和
现在的定义、标注比,比出来的就是要重译的。照现在的字重记一次(ledger.py cond / reading),它的值就跟上了,不再报。

怎么比
------
- 条件读 pattern 定义的原句({pattern: 原句}):这句现在不在 pattern 定义里(两边去掉全部空白再比:定义可能折行)。
- 条件读特征定义的一条({feature, item, use[, mark]}):这个特征没了、定义不是四段写法了、这一条(连同口径)没了;
  记了 mark(记下时那一条字的指纹,item_mark)的,现在那一条的字指纹对不上。没记 mark 的(旧账本转来的)只核
  这一条还在不在。
- 读法({mark, text}):那一行现在没字了,或那一行字的指纹对不上。只差改过名的主动引用(那一行里改过名的引用换回
  旧名后指纹对得上)不算改了字。

纯计算:状态是 store.read_annotations 的 state(读哪一刻的由调用方定,摘要给定格时的),不读文件。
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Mapping, Optional, Sequence

from path2_web.annotation import plan_marks
from path2_web.annotation.feature_definition import parse_definition


@dataclass(frozen=True)
class Stale:
    """一条要重译的译法。kind:condition(条件读的那一句)/ reading(读法);key:条件的 where 或读法的
    <记录编号>/<行号>;what:读的是哪句(给会话看,带出处);why:一句为什么要重译。"""
    kind: str
    key: str
    what: str
    why: str


def _squash(text: Optional[str]) -> str:
    """去掉全部空白(定义可能折行,比原句在不在定义里时两边都这样比)。"""
    return re.sub(r"\s+", "", text or "")


def in_definition(sentence: Optional[str], definition: Optional[str]) -> bool:
    """引的这句原话现在还在定义里(两边去掉全部空白再比);句子是空的算不在。"""
    return bool(_squash(sentence)) and _squash(sentence) in _squash(definition)


def item_text(features: Sequence[Mapping], fid: str, part: str) -> Optional[str]:
    """特征 fid 现在的定义里这一条(part 写成「<段> <n>[ / 口径 <m>]」)的字;特征没了、不是四段写法、没有这一条或这个
    口径 → None。引口径的,字是条目的字加上那个口径的字。"""
    from path2_web.annotation.ledger_legacy import LedgerError, parse_part
    f = next((x for x in features if x.get("id") == fid), None)
    if f is None:
        return None
    try:
        role, number, measure = parse_part(part)
    except LedgerError:
        return None
    d = parse_definition(f.get("definition"))
    it = d.item(role, number) if d.structured else None
    if it is None:
        return None
    if measure is None:
        return it.text
    m = next((x for x in it.measures if x.number == measure), None)
    return None if m is None else f"{it.text}\n{m.text}"


def item_mark(text: str) -> str:
    """一条特征条目字的短指纹(同读法的指纹:plan_marks.line_mark,去掉首尾空白后 sha1 前 6 位)。"""
    return plan_marks.line_mark(text)


def _pattern_definition(state: Mapping, pattern: str) -> Optional[str]:
    """标注里这个 pattern 现在的定义原文;没有这个 pattern 为 None。"""
    pat = next((p for p in state.get("patterns") or () if p.get("name") == pattern), None)
    return None if pat is None else pat.get("definition")


def _records(state: Mapping, pattern: str) -> dict:
    """这个 pattern 的反馈与样本 {编号: 记录}(读法挂在它们的某一行上)。"""
    out = {}
    for c in state.get("charts") or ():
        for key in ("feedback", "samples"):
            for r in c.get(key) or ():
                if r.get("pattern") == pattern:
                    out[r["id"]] = r
    return out


def _renamed_lines(rec: Mapping, k: int, features: Sequence[Mapping], history: Optional[Mapping]) -> list:
    """记录 rec 第 k 行改名之前可能的样子(这一行里改过名的主动引用换回旧名,mentions.renamed_back);旧写法的 note
    没有主动引用,没有这一行也为 []。"""
    from path2_web.annotation.mentions import renamed_back
    from path2_web.annotation.store import body_marks
    lines = rec.get("lines") or []
    if not 1 <= k <= len(lines):
        return []
    m = body_marks(lines[k - 1]["body"])
    return renamed_back(m["text"], m["atoms"], features, history)


def stale(session: Mapping, state: Mapping, pattern: str, history: Optional[Mapping] = None) -> list:
    """账本(新形状,ledger.read_session 读出的 session)里出处变了、要重译的译法 [Stale],条件在前(按 where)、读法在后
    (按键)。state 是这一刻的标注状态;history 是名字历史 by_name(认改过名的引用,不给只认现在的名字)。"""
    mine = session.get("by_session") or {}
    features = list(state.get("features") or ())
    definition = _pattern_definition(state, pattern)
    out = []
    for where, c in sorted((mine.get("conditions") or {}).items()):
        for r in c.get("reads") or ():
            if "pattern" in r:
                if not in_definition(r["pattern"], definition):
                    out.append(Stale("condition", where, f"pattern 定义「{r['pattern']}」",
                                     "这句现在不在 pattern 定义里(他改了或删了)"))
                continue
            text = item_text(features, r["feature"], r["item"])
            what = f"特征 {r['feature']} 的「{r['item']}」"
            if text is None:
                out.append(Stale("condition", where, what, "这个特征现在的定义里没有这一条了"))
            elif r.get("mark") and item_mark(text) != r["mark"]:
                out.append(Stale("condition", where, what, "这一条的字改过了"))
    records = _records(state, pattern)
    for addr, v in sorted((mine.get("readings") or {}).items()):
        rid, _, k = addr.rpartition("/")
        rec = records.get(rid) or {}
        now = dict(plan_marks.note_lines(rec.get("note"))).get(int(k))
        if now is not None and any(plan_marks.line_mark(t) == v["mark"]
                                   for t in (now, *_renamed_lines(rec, int(k), features, history))):
            continue
        out.append(Stale("reading", addr, f"读法「{v['text']}」",
                         "那一行现在没有字了" if now is None else "那一行的字改过了"))
    return out


def lines(items: Sequence[Stale]) -> list[str]:
    """要重译的几条写成摘要里的几行(不含节标题);没有为 []。"""
    out = []
    for s in items:
        how = (f"ledger.py cond {s.key} 照现在的字重记读哪一句" if s.kind == "condition"
               else f"ledger.py reading {s.key} 照现在的字重记")
        out.append(f"- {'条件' if s.kind == 'condition' else '读法'} `{s.key}`:{s.what}——{s.why};{how}")
    return out
