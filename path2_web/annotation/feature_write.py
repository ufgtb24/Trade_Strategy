"""会话代写特征定义:写之前的核对,以及只放行两种写入的白名单。annotation-round 的
scripts/write_feature_definition.py 是它的命令行外壳。

为什么要有它
------------
特征定义是用户的话:会话照他的话起草,他对这一次改动同意后才写(词条见 path2/GLOSSARY.md「定义 / 特征定义」)。
会话一侧的规矩写在 annotation-round 的 references/between-rounds.md;这里把查得了的几样做成机械的核对,任何一样
不过就不写:
- 格式:四段写法,每一行都认得出(feature_definition.parse_definition 拆得开、没有 problems),有释义;
- 出处挂了没有:释义、每条条目、每条口径下都挂了出处;「会话加」标出的字在那一条的措辞里找得到。只查得出
  有没有挂、有没有标,查不出措辞是不是越出了原话,那一层靠用户看全文时确认。例图不要求挂出处(用户在题里选
  「这里不算」也会记成例图,那不是他说出内容的话),挂了的照样核;
- 出处引文:这一次新挂的出处,引的原话在它所指的地方逐字找得到(写法见下);指着反馈的,和 note 只差改过名的引用
  (note 里那几处主动引用是特征现在的名字,引文里是它以前的名字)也算找得到(mentions.renamed_back),别的差异
  照旧报;
- 定义的锁(上一版是四段写法时):同一编号的条目、口径措辞不改字;新加的条目取这一段现有最大号之后的号,新加的
  口径取这一条现有最大号之后的号;留下来的释义、条目、口径、例图,原来挂的出处一条不少。删掉、改了的编号不复用,
  只查得出「不小于现有最大号」这一半:更早删掉的最大号,上一版里已经看不到;
- 白名单(append_batch 之前的最后一道):一批只有一条操作,它要么只改一个已有特征的定义(编号、名字原样;
  特征上用户在页面上定的自动匹配开关 auto_match、定义里的退出 definition_exits 原样带着——会话不改它们,也不能
  因为重新拼对象把它们悄悄丢掉,见 store 模块说明「退出、自动匹配开关……」),要么新建一个只带编号、名字、定义
  的特征,名字不和已有的重。样本、框、反馈、属性、特征名、合并一律拒。

出处的写法
----------
一行「出处：<所指处><原话>」。原话用「」括起,可以连着几段(「…」「…」),里面可以嵌套「」;最后一个」之后
不再有字。所指处三种:
    f-pc-107「跌回去了」             这条反馈的 note(新写法的反馈是各行原话连起来的那个 note;只差改过名的
                                     引用也算,见上)
    账本 new_step 2026-11-22「…」     这个 pattern 的会话账本里,这一天记下的固定句里的用户原话(ledger.decisions 认出的
                                     quote;理由、改法这些会话自己写的字不算)
    旧定义「…」                       这个特征现在存着的定义(写之前那一版)。旧写法在整段原文里找;四段写法
                                     在各条的措辞里找,出处、会话加两种行和「会话加」标出的字不算
所指处认不出、原话是空的,都算找不到。

只核这一次新挂的出处:上一版里已经有的出处字串(写下时核过,或是用户在页面上自己写的)不重核,所以它指的那条
反馈 note 后来改了、删了,出处照样常挂、不删。

纯计算:状态、名字历史、旧定义、账本都由调用方读好传进来。
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Callable, Mapping, Optional

from path2_web.annotation.feature_definition import (
    SESSION_ADDED, Definition, Example, _parts_by_key, diff_definitions, parse_definition)
from path2_web.annotation.ledger_legacy import decisions
from path2_web.annotation.mentions import renamed_back
from path2_web.annotation.store import text_marks
from path2_web.config import MACHINE_PATTERN

FEEDBACK, LEDGER, OLD_DEFINITION = "feedback", "ledger", "old_definition"
OLD_DEFINITION_WORD = "旧定义"
LEDGER_WORD = "账本"
NEW_BASE = "new"                     # 新建特征时预览给的 base

_FID = re.compile(rf"f-{MACHINE_PATTERN}-[1-9]\d*")
_LEDGER_LOC = re.compile(LEDGER_WORD + r"\s+(\S+?)\s+(\d{4}-\d{2}-\d{2})")
_FEATURE_KEYS = {"id", "name", "definition"}
_CARRIED_KEYS = ("auto_match", "definition_exits")      # 改定义时原样带着、会话不改的键(用户在页面上定的)

# ledger(pattern) → 这个 pattern 的账本条件行 [{where, from, state}];没有哪个 app 的账本写这个 pattern → None
LedgerRows = Callable[[str], Optional[list]]


@dataclass(frozen=True)
class Source:
    """一条出处拆开的样子:kind 是 FEEDBACK / LEDGER / OLD_DEFINITION;fid 是反馈编号;pattern、date 是账本那一天;
    quotes 是几段原话。"""
    kind: str
    quotes: tuple[str, ...]
    fid: Optional[str] = None
    pattern: Optional[str] = None
    date: Optional[str] = None


@dataclass
class Report:
    """一次核对的结果。各列表里是给会话看的一句话;notices 只提示、不拦。checked 是核了几条新挂的出处。"""
    format: list = field(default_factory=list)
    attached: list = field(default_factory=list)       # K7:出处挂了没有、会话加标得对不对
    quotes: list = field(default_factory=list)
    lock: list = field(default_factory=list)
    notices: list = field(default_factory=list)
    checked: int = 0

    @property
    def ok(self) -> bool:
        return not (self.format or self.attached or self.quotes or self.lock)


# ───────────────────────── 出处 ─────────────────────────

def _quotes(text: str) -> Optional[tuple[str, ...]]:
    """text 是一段或几段相连的「…」(可嵌套),之后只许有空白 → 各段里面的话;不是这样 → None。"""
    out, pos, n = [], 0, len(text)
    while pos < n and text[pos] == "「":
        depth = 0
        for i in range(pos, n):
            depth += {"「": 1, "」": -1}.get(text[i], 0)
            if depth == 0:
                out.append(text[pos + 1:i])
                pos = i + 1
                break
        else:
            return None
    return tuple(out) if out and not text[pos:].strip() else None


def parse_source(text: str) -> Optional[Source]:
    """一条出处(「出处：」后面的字)→ Source;写法认不出 → None(写法见模块说明)。"""
    s = text.strip()
    m = _FID.match(s)
    if m:
        q = _quotes(s[m.end():].lstrip())
        return None if q is None else Source(FEEDBACK, q, fid=m.group(0))
    m = _LEDGER_LOC.match(s)
    if m:
        q = _quotes(s[m.end():].lstrip())
        return None if q is None else Source(LEDGER, q, pattern=m.group(1), date=m.group(2))
    if s.startswith(OLD_DEFINITION_WORD):
        q = _quotes(s[len(OLD_DEFINITION_WORD):].lstrip())
        return None if q is None else Source(OLD_DEFINITION, q)
    return None


def _entries(d: Definition) -> list[tuple[str, object]]:
    """一段四段写法里挂得了出处的每一条:(位置, 对象),依次是释义、条目、条目下的口径、例图。"""
    out: list = []
    if d.gloss is not None:
        out.append(("释义", d.gloss))
    for i in d.items:
        out.append((i.part, i))
        out += [(f"{i.part} / 口径 {m.number}", m) for m in i.measures]
    out += [(f"例图（{e.side}） {e.symbol} {e.start}", e) for e in d.examples]
    return out


def _wording(obj) -> str:
    """一条的措辞(例图是那一行)。"""
    return getattr(obj, "raw", None) or obj.text


def _old_texts(old_text: Optional[str]) -> list[str]:
    """引「旧定义」时在哪些字里找:旧写法是整段原文;四段写法是每一条的措辞(例图是那一行),其中「会话加」标出的字
    换成占位、不算(出处、会话加两种行本身也不算)。"""
    d = parse_definition(old_text)
    if not d.structured:
        return [d.text]
    out = []
    for _, obj in _entries(d):
        w = _wording(obj)
        for x in obj.session_added:
            if x:
                w = w.replace(x, "\0")
        out.append(w)
    return out


def _feedback_notes(state: Mapping) -> dict:
    """状态里全部反馈:{编号: 反馈}。"""
    return {f["id"]: f for c in state.get("charts", []) for f in c.get("feedback", [])}


def _note_texts(fb: Mapping, features: list, history: Optional[Mapping]) -> list[str]:
    """引文要在哪些字里找:反馈 fb 的 note,加上 note 里改过名的主动引用换回旧名的样子(mentions.renamed_back;
    history 是名字历史 by_name)。引文和后几样之一逐字对得上,就是只差改过名的引用。"""
    m = text_marks("feedback", fb)
    return [fb.get("note") or "", *renamed_back(m["text"], m["atoms"], features, history)]


def _ledger_quotes(rows: list, date: str) -> list[str]:
    """账本条件行里,这一天记下的固定句里的用户原话。"""
    return [d.quote for r in rows for d in decisions(r.get("state")) if d.date == date and d.quote]


def _quote_problems(part: str, raw: str, src: Optional[Source], *, notes: dict, old_text: Optional[str],
                    ledger: LedgerRows, features: list, history: Optional[Mapping]) -> list[str]:
    """一条新挂的出处在所指处找不找得到;找得到为 []。"""
    head = f"{part} 的出处「{raw}」"
    if src is None:
        return [f"{head} 认不出所指处：写成 f-…「原话」、{LEDGER_WORD} <pattern 名> <日期>「原话」或 "
                f"{OLD_DEFINITION_WORD}「原话」"]
    if any(not q.strip() for q in src.quotes):
        return [f"{head} 引的原话是空的"]
    if src.kind == FEEDBACK:
        if src.fid not in notes:
            return [f"{head}：标注里没有反馈 {src.fid}"]
        where, texts = f"反馈 {src.fid} 的 note", _note_texts(notes[src.fid], features, history)
    elif src.kind == LEDGER:
        try:
            rows = ledger(src.pattern)
        except (LookupError, ValueError, OSError) as e:
            return [f"{head}：读不出 pattern {src.pattern} 的账本（{e}）"]
        if rows is None:
            return [f"{head}：没有哪个 app 的账本写了 pattern {src.pattern}"]
        texts = _ledger_quotes(rows, src.date)
        if not texts:
            return [f"{head}：{src.pattern} 的账本里没有 {src.date} 这一天记下的用户原话"]
        where = f"账本 {src.pattern} {src.date} 记下的用户原话"
    else:
        if not (old_text or "").strip():
            return [f"{head}：这个特征原来没有定义"]
        where, texts = "旧定义（出处、会话加两种行和会话加标出的字不算）", _old_texts(old_text)
    return [f"{head}：「{q}」在{where}里逐字找不到" for q in src.quotes if not any(q in t for t in texts)]


# ───────────────────────── 核对 ─────────────────────────

def _format_problems(new: Definition) -> list[str]:
    """格式:非空、四段写法、每一行都认得出、有释义。"""
    if not new.text.strip():
        return ["新定义是空的"]
    if not new.structured:
        return ["不是四段写法：要有段头（都要有 / 有一种就算 / 辅证 / 反证 / 例图（算） / 例图（不算））和每条下面的出处"]
    out = [f"第 {p.line} 行「{p.text}」认不出（{_PROBLEM_TEXT.get(p.reason, p.reason)}）" for p in new.problems]
    if new.gloss is None:
        out.append("没有释义：第一个段头之前的第一行是释义")
    return out


_PROBLEM_TEXT = {"stray": "不是这一段该有的行", "orphan": "前面没有能挂它的那一条",
                 "duplicate": "这一段里编号重复", "example": "例图要写成「股票 起～止」"}


def _attached_problems(new: Definition) -> list[str]:
    """K7:释义、条目、口径都挂了出处;每条「会话加」的字在那一条的措辞里。"""
    out = []
    for part, obj in _entries(new):
        if not obj.sources and not isinstance(obj, Example):
            out.append(f"{part} 没挂出处")
        for x in obj.session_added:
            if not x.strip():
                out.append(f"{part} 有一行「{SESSION_ADDED}」是空的")
            elif x not in _wording(obj):
                out.append(f"{part} 的「{SESSION_ADDED}：{x}」在这一条的措辞里找不到")
    return out


def _examples_by_key(d: Definition) -> dict:
    """例图按(算不算、股票、起、止)→ (位置, 对象)。"""
    return {(e.counts, e.symbol, e.start, e.end): (f"例图（{e.side}） {e.symbol} {e.start}", e) for e in d.examples}


def _lock_problems(old: Definition, new: Definition) -> list[str]:
    """上一版是四段写法时:同一编号不改字、新编号取最大号之后、留下的那几条出处不少。条目与口径的键是
    (段次序、编号、口径编号),口径编号 0 表示条目本身(同 diff_definitions)。"""
    if not (old.structured and new.structured):
        return []
    out = []
    a, b = _parts_by_key(old), _parts_by_key(new)
    kept = [((part, x), b[k]) for k, (part, x) in a.items() if k in b]
    for (part, x), (_, y) in kept:
        if x.text != y.text:
            out.append(f"{part} 原地改了字：单条写下不改字，要改就删掉这一条、另加一条新编号的")
    ea, eb = _examples_by_key(old), _examples_by_key(new)
    kept += [(ea[k], eb[k]) for k in ea if k in eb]
    if old.gloss is not None and new.gloss is not None:
        kept.insert(0, (("释义", old.gloss), ("释义", new.gloss)))
    for (part, x), (_, y) in kept:
        lost = [s for s in x.sources if s not in y.sources]
        if lost:
            out.append(f"{part} 少了原来挂的出处：{'、'.join('「' + s + '」' for s in lost)}（出处常挂、不删）")
    for (role, number, measure), (part, _) in b.items():
        if (role, number, measure) in a:
            continue
        if measure == 0:
            used, what = [n for r, n, m in a if r == role and m == 0], "这一段"
        else:
            used, what = [m for r, n, m in a if r == role and n == number and m > 0], "这一条的口径"
        if used and (measure or number) <= max(used):
            out.append(f"{part} 是新加的：编号要取{what}现有最大号 {max(used)} 之后的号（编号不复用）")
    return out


def _notices(old: Definition, new: Definition) -> list[str]:
    """只提示、不拦的:旧写法第一次整段换成四段写法;释义改了字(意思变没变由用户确认)。"""
    if not new.structured:
        return []
    if not old.text.strip():
        return []
    if not old.structured:
        return [f"原来不是四段写法：这次整段换成四段写法，用户原来写的话要挂作出处（写成 {OLD_DEFINITION_WORD}「原话」）"]
    if old.gloss is not None and new.gloss is not None and old.gloss.text != new.gloss.text:
        return ["释义改了字：释义的意思不改，意思变了就该另起一个特征；请用户确认意思没变"]
    return []


def check_definition(new_text: str, old_text: Optional[str], state: Mapping, ledger: LedgerRows,
                     history: Optional[Mapping] = None) -> Report:
    """写之前的全部核对(见模块说明)。old_text 是这个特征现在存着的定义(新建的为 None);state 是 read_annotations
    的 state,history 是同一次读出的名字历史(name_history.by_name;不给就不认改过名的引用);ledger 按 pattern 名给
    账本条件行。"""
    new, old = parse_definition(new_text), parse_definition(old_text)
    rep = Report(format=_format_problems(new), notices=_notices(old, new))
    if not new.structured:
        return rep
    rep.attached = _attached_problems(new)
    rep.lock = _lock_problems(old, new)
    known = {s for _, obj in (_entries(old) if old.structured else []) for s in obj.sources}
    notes = _feedback_notes(state)
    for part, obj in _entries(new):
        for raw in obj.sources:
            if raw in known:
                continue
            rep.checked += 1
            rep.quotes += _quote_problems(part, raw, parse_source(raw), notes=notes, old_text=old_text, ledger=ledger,
                                          features=state.get("features", []), history=history)
    return rep


def item_changes(old_text: Optional[str], new_text: str) -> tuple[list[str], list[str]]:
    """两版之间加了、删了的条目与口径的位置(「有一种就算 3」「有一种就算 1 / 口径 1」);一边不是四段写法时
    逐条比不了,为两个空表。"""
    entries = diff_definitions(old_text, new_text)
    return ([e["part"] for e in entries if e["change"] == "item_added"],
            [e["part"] for e in entries if e["change"] == "item_removed"])


# ───────────────────────── 白名单 ─────────────────────────

def check_ops(state: Mapping, ops) -> list[str]:
    """要送进 append_batch 的操作是不是两种写入之一;是为 [],否则每条原因一句。
    - 改定义:{kind: feature, id: 已有特征, value: {id、name 原样, definition: 非空字串, 现在带着的 _CARRIED_KEYS
      原样}};
    - 新建:{kind: feature, base: null, value: {id, name, definition}},编号不是已有特征的,名字不和已有特征重。"""
    if not isinstance(ops, list) or len(ops) != 1:
        return ["一次只能写一条操作：改一个特征的定义，或新建一个特征"]
    op = ops[0]
    if not isinstance(op, dict) or op.get("kind") != "feature":
        return [f"只能写特征（kind feature），这一条是 {op.get('kind') if isinstance(op, dict) else op!r}"]
    value, oid = op.get("value"), op.get("id")
    if not isinstance(value, dict):
        return [f"不能删特征 {oid}（合并、删词请用户在页面上做）"]
    out = []
    features = {f["id"]: f for f in state.get("features", [])}
    cur = features.get(oid) if op.get("base") is not None else None
    extra = sorted(set(value) - _FEATURE_KEYS - (set(_CARRIED_KEYS) if cur is not None else set()))
    if extra:
        out.append(f"只能写编号、名字、定义，多了 {extra}")
    if cur is not None:
        changed = [k for k in _CARRIED_KEYS if value.get(k) != cur.get(k)]
        if changed:
            out.append(f"{changed} 要原样带着（用户在页面上定的，会话不改，也不能丢）")
    if value.get("id") != oid:
        out.append("值里的编号和 id 不一致")
    if not isinstance(value.get("definition"), str) or not value["definition"].strip():
        out.append("定义要是非空的字")
    if op.get("base") is None:
        if oid in features:
            out.append(f"{oid} 已经是一个特征，新建要取新编号")
        name = value.get("name")
        if not isinstance(name, str) or not name.strip():
            out.append("新特征要有名字")
        elif any(f["name"] == name for f in features.values()):
            out.append(f"已经有叫「{name}」的特征：改它的定义，不另建")
    else:
        if cur is None:
            out.append(f"标注里没有特征 {oid}")
        elif value.get("name") != cur["name"]:
            out.append(f"不能改特征名（「{cur['name']}」→「{value.get('name')}」），改名请用户在页面上做")
    return out
