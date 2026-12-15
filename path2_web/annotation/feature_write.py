"""会话代写特征定义:写之前的核对,以及只放行两种写入的白名单。annotation-round 的
scripts/write_feature_definition.py 是它的命令行外壳。

为什么要有它
------------
特征定义是用户的话:会话照他的话起草,摆成起草题,他点了「好」才写(词条见 path2/GLOSSARY.md「定义 / 特征定义」;
起草题见 draft.py)。会话一侧的规矩写在 annotation-round 的 references/between-rounds.md;这里把查得了的几样做成
机械的核对,任何一样不过就不写:
- 格式:四段写法,每一行都认得出(feature_definition.parse_definition 拆得开、没有 problems),有释义;
- 出处挂了没有:释义、每条条目、每条口径下都挂了出处;「会话加」标出的字在那一条的措辞里找得到。例图不要求挂出处
  (用户在题里选「这里不算」也会记成例图,那不是他说出内容的话),挂了的照样核。措辞里有没有他没说过、又没标
  「会话加」的字,由起草题那一步核(draft.py「规则二」);
- 出处引文:这一次新挂的出处,引的原话在它所指的地方逐字找得到(写法见下);指着反馈、样本的,和原话只差改过名的
  引用(原话里那几处主动引用是特征现在的名字,引文里是它以前的名字)也算找得到(mentions.renamed_back),别的差异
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
不再有字。所指处五种(前三种是他在页面上写的,到标注里找;对话里说的到对话记录里找):
    f-pc-107「跌回去了」             这条反馈的 note(新写法的反馈是各行原话连起来的那个 note;只差改过名的
                                     引用也算,见上)
    s-pc-12「…」                      这个样本的 note(同上)
    r-pc-30「…」                      这条回答记录他附的那句(note;选择题的选项原文是会话写的,不算)
    对话 2026-12-14「…」              对话记录里他打的字(verbatim.check_quote 的尺度),日期是他说这话的那天(本机
                                     日期),不是记下它的那天:逐字找到了、却不是那天说的,也算找不到
    账本 new_step 2026-11-22「…」     这个 pattern 的会话账本里他这一天说的原话(现在的值:一处的值、待办的原话,
                                     旧账本另加待迁移那一组里他的原话;ledger.user_quotes。理由、改法这些会话自己写的
                                     字、被换掉的旧话都不算)
    旧定义「…」                       这个特征现在存着的定义(写之前那一版)。旧写法在整段原文里找;四段写法
                                     在各条的措辞里找,出处、会话加两种行和「会话加」标出的字不算
所指处认不出、原话是空的,都算找不到。对话记录由调用方给(transcripts);只在写入当时核(cc 会定期清理旧的对话
记录),写下之后不再重核。

只核这一次新挂的出处:上一版里已经有的出处字串(写下时核过,或是用户在页面上自己写的)不重核,所以它指的那条
反馈 note 后来改了、删了,出处照样常挂、不删。

纯计算:状态、名字历史、旧定义、账本都由调用方读好传进来。
"""
from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Mapping, Optional, Sequence

from path2_web.annotation import verbatim
from path2_web.annotation.feature_definition import (
    SESSION_ADDED, Definition, Example, _parts_by_key, diff_definitions, parse_definition)
from path2_web.annotation.mentions import renamed_back
from path2_web.annotation.store import text_marks
from path2_web.config import MACHINE_PATTERN

FEEDBACK, SAMPLE, REPLY = "feedback", "sample", "reply"          # 他在页面上写的三种记录
CONVERSATION, LEDGER, OLD_DEFINITION = "conversation", "ledger", "old_definition"
RECORD_KINDS = (FEEDBACK, SAMPLE, REPLY)
OLD_DEFINITION_WORD = "旧定义"
LEDGER_WORD = "账本"
CONVERSATION_WORD = "对话"
NEW_BASE = "new"                     # 新建特征时预览给的 base

_RECORD_KIND = {"f": FEEDBACK, "s": SAMPLE, "r": REPLY}
_RID = re.compile(rf"([fsr])-{MACHINE_PATTERN}-[1-9]\d*")
_LEDGER_LOC = re.compile(LEDGER_WORD + r"\s+(\S+?)\s+(\d{4}-\d{2}-\d{2})")
_CONVERSATION_LOC = re.compile(CONVERSATION_WORD + r"\s+(\d{4}-\d{2}-\d{2})")
_FEATURE_KEYS = {"id", "name", "definition"}
_CARRIED_KEYS = ("auto_match", "definition_exits")      # 改定义时原样带着、会话不改的键(用户在页面上定的)

LedgerOf = Callable[[str], Optional[Mapping]]   # pattern 名 → 写了它的 app 的 mapping 会话段原样(没有 app 为 None)


@dataclass(frozen=True)
class Source:
    """一条出处拆开的样子:kind 是 RECORD_KINDS 之一 / CONVERSATION / LEDGER / OLD_DEFINITION;fid 是那条记录(反馈、
    样本、回答记录)的编号;date 是他说这话的那天(对话)或账本那一天,pattern 是账本的 pattern;quotes 是几段原话。"""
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
    m = _RID.match(s)
    if m:
        q = _quotes(s[m.end():].lstrip())
        return None if q is None else Source(_RECORD_KIND[m.group(1)], q, fid=m.group(0))
    m = _CONVERSATION_LOC.match(s)
    if m:
        q = _quotes(s[m.end():].lstrip())
        return None if q is None else Source(CONVERSATION, q, date=m.group(1))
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


def _records(state: Mapping) -> dict:
    """状态里他在页面上写的三种记录:{编号: (种类, 记录)}(反馈、样本、回答记录)。"""
    out = {f["id"]: (FEEDBACK, f) for c in state.get("charts", []) for f in c.get("feedback", [])}
    out.update({s["id"]: (SAMPLE, s) for c in state.get("charts", []) for s in c.get("samples", [])})
    out.update({r["id"]: (REPLY, r) for r in state.get("replies", [])})
    return out


def _note_texts(kind: str, rec: Mapping, features: list, history: Optional[Mapping]) -> list[str]:
    """引文要在哪些字里找:记录 rec 的 note;反馈、样本再加上 note 里改过名的主动引用换回旧名的样子
    (mentions.renamed_back;history 是名字历史 by_name)。引文和后几样之一逐字对得上,就是只差改过名的引用。"""
    if kind == REPLY:
        return [rec.get("note") or ""]
    m = text_marks(kind, rec)
    return [rec.get("note") or "", *renamed_back(m["text"], m["atoms"], features, history)]


def _said_on(loc: verbatim.Location) -> Optional[str]:
    """对话记录里一处的本机日期(YYYY-MM-DD);没有时刻为 None。"""
    if not loc.timestamp:
        return None
    try:
        return dt.datetime.fromisoformat(loc.timestamp.replace("Z", "+00:00")).astimezone().date().isoformat()
    except ValueError:
        return None


# check: verdict
def _conversation_problems(head: str, src: Source, transcripts: Sequence[Path]) -> list[str]:
    """对话出处:每段原话在对话记录里他打的字中逐字找得到,且有一处是 src.date 那天说的。"""
    out = []
    for q in src.quotes:
        got = verbatim.check_quote(transcripts, q)
        if not got.found:
            out.append(f"{head}：「{q}」{got.problem}")
            continue
        days = sorted({d for d in map(_said_on, got.locations) if d})
        if src.date not in days:
            out.append(f"{head}：「{q}」是 {'、'.join(days) or '哪天说的认不出'} 说的，出处日期写成了 {src.date}"
                       "（写他说这话的那天，不写记下它的那天）")
    return out


def _ledger_quotes(session, date: str) -> list[str]:
    """账本(会话段原样,两种格式都行)里他这一天说的原话(ledger.user_quotes);读不出 → ValueError。"""
    from path2_web.annotation import ledger as L
    return L.user_quotes(L.read_session(session), date)


_RECORD_WORD = {FEEDBACK: "反馈", SAMPLE: "样本", REPLY: "回答记录"}


# check: verdict
def _quote_problems(part: str, raw: str, src: Optional[Source], *, records: dict, old_text: Optional[str],
                    ledger: Optional[LedgerOf], features: list, history: Optional[Mapping],
                    transcripts: Sequence[Path]) -> list[str]:
    """一条新挂的出处在所指处找不找得到;找得到为 []。"""
    head = f"{part} 的出处「{raw}」"
    if src is None:
        return [f"{head} 认不出所指处：写成 f-… / s-… / r-…「原话」、{CONVERSATION_WORD} <他说这话的日期>「原话」、"
                f"{LEDGER_WORD} <pattern 名> <日期>「原话」或 {OLD_DEFINITION_WORD}「原话」"]
    if any(not q.strip() for q in src.quotes):
        return [f"{head} 引的原话是空的"]
    if src.kind in RECORD_KINDS:
        word = _RECORD_WORD[src.kind]
        kind, rec = records.get(src.fid, (None, None))
        if kind != src.kind:
            return [f"{head}：标注里没有{word} {src.fid}"]
        where, texts = f"{word} {src.fid} 的 note", _note_texts(kind, rec, features, history)
    elif src.kind == CONVERSATION:
        return _conversation_problems(head, src, transcripts)
    elif src.kind == LEDGER:
        if ledger is None:
            return [f"{head}：没给账本,核不了{LEDGER_WORD}出处"]
        try:
            session = ledger(src.pattern)
            texts = None if session is None else _ledger_quotes(session, src.date)
        except (LookupError, ValueError, OSError) as e:
            return [f"{head}：读不出 pattern {src.pattern} 的账本（{e}）"]
        if texts is None:
            return [f"{head}：没有哪个 app 的账本写了 pattern {src.pattern}"]
        if not texts:
            return [f"{head}：{src.pattern} 的账本里没有 {src.date} 这一天记下的用户原话"]
        where = f"账本 {src.pattern} {src.date} 记下的用户原话"
    else:
        if not (old_text or "").strip():
            return [f"{head}：这个特征原来没有定义"]
        where, texts = "旧定义（出处、会话加两种行和会话加标出的字不算）", _old_texts(old_text)
    return [f"{head}：「{q}」在{where}里逐字找不到" for q in src.quotes if not any(q in t for t in texts)]


# ───────────────────────── 核对 ─────────────────────────

# check: verdict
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


# check: verdict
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


# check: verdict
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


def check_definition(new_text: str, old_text: Optional[str], state: Mapping, ledger: Optional[LedgerOf],
                     history: Optional[Mapping] = None, transcripts: Sequence[Path] = ()) -> Report:
    """写之前的全部核对(见模块说明)。old_text 是这个特征现在存着的定义(新建的为 None);state 是 read_annotations
    的 state,history 是同一次读出的名字历史(name_history.by_name;不给就不认改过名的引用);ledger 按 pattern 名给
    写了它的 app 的会话段原样(LedgerOf);transcripts 是核对话出处用的对话记录。"""
    new, old = parse_definition(new_text), parse_definition(old_text)
    rep = Report(format=_format_problems(new), notices=_notices(old, new))
    if not new.structured:
        return rep
    rep.attached = _attached_problems(new)
    rep.lock = _lock_problems(old, new)
    known = {s for _, obj in (_entries(old) if old.structured else []) for s in obj.sources}
    for part, obj in _entries(new):
        for raw in obj.sources:
            if raw in known:
                continue
            rep.checked += 1
            rep.quotes += source_problems(part, raw, state, old_text=old_text, ledger=ledger, history=history,
                                          transcripts=transcripts)
    return rep


# check: verdict
def source_problems(part: str, raw: str, state: Mapping, *, old_text: Optional[str], ledger: Optional[LedgerOf],
                    history: Optional[Mapping], transcripts: Sequence[Path]) -> list[str]:
    """一条出处(「出处：」后面的字 raw)在所指处逐字找不找得到:找得到为 [],否则每个问题一句(以 part 打头说是哪一条
    的)。pattern 定义的起草题也用它核出处(draft.py)。"""
    return _quote_problems(part, raw, parse_source(raw), records=_records(state), old_text=old_text, ledger=ledger,
                           features=state.get("features", []), history=history, transcripts=transcripts)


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
