"""特征定义正文的解析与新旧两版求差(词条见 path2/GLOSSARY.md「定义 / 特征定义」「都要有、有一种就算、辅证、反证」
「例图」;规矩见 .scratch/feedback-atom-concept/spec.md 第 9 节「定义的锁」)。

特征定义存在标注里就是一段文字(feature 记录的 definition,用户在页面上随时能改)。这里只认文字的格式、不认走势:
把四段写法拆成释义、按作用分段的带编号条目、条目下的口径、例图(算 / 不算),以及挂在每一条下面的出处与「会话加」。
变化求差(changes.py)照它比两版定义。纯计算,不读文件;对任何文字都不抛异常(页面不拦写法,认不出的行记进
problems)。

四段写法(行首的空白一律不算;空行跳过)
--------------------------------------
    <释义:一句话>                      第一个段头之前的第一行,可带「释义：」前缀
    出处：<用户的原话>                 挂在它上面最近的那一条(释义、条目、口径或一处例图),可以几行;
                                         一条的措辞写成几行时,出处、会话加之前的那几行都算它的措辞
    会话加：<原话里没有、会话加的成分>  同上
    都要有：                           段头独占一行:都要有 / 有一种就算 / 辅证 / 反证 / 例图（算） / 例图（不算）;
    1. <措辞>                            冒号全角半角都行、可省,例图的括号全角半角都行
    有一种就算：
    1. <措辞>                          编号 + 「.」「．」「、」「)」「）」之一;编号是这一段里这一条的身份,
    口径 1：<措辞>                       删了不复用(单条写下不改字,要改就删旧加新)
    例图（算）：                       口径挂在它上面最近的那一条条目下,编号是这一条里的身份
    IXHL 2025-07-24～2025-08-06        一行一处:股票 起～止,后面可以跟一段说明;止可以只写月-日(同一年),
    TNXP 2024-12-17 起                   写成「起」或「～」后面空着表示只给了起点;只写一天就是起止同一天
    例图（不算）：
    IZM 2024-04-16

有段头或出处、会话加行的才算四段写法(structured);都没有的是旧写法(如用户原来写的几行字),只留原文、不拆,
照样读得出,求差时报改前改后。

两版求差 diff_definitions(old, new)
-----------------------------------
文字有一点不同就先出一条 definition(改前改后全文,没有定义时为 None);两版都是四段写法时再逐条比,每条
{change, part, old, new}:
- gloss:释义的措辞变了;
- item_added / item_removed / item_reworded:条目或口径按(段、编号[、口径编号])对上,新版多了 / 少了 /
  同一编号的措辞变了(单条原地改字);一条换了段,就是旧段删一条、新段加一条;
- source:出处或「会话加」变了(措辞没变也报;字指确认后的措辞,出处另挂,所以不算改字);例图只改了日期后面的
  说明也报这一种;
- example_added / example_removed:例图按(算 / 不算、股票、起、止)对上,多了 / 少了。
part 是给人看的位置:「释义」「有一种就算 1」「有一种就算 1 / 口径 1」「例图（算）」「例图（算） IXHL 2025-07-24」;
old、new 是那一条的措辞(source 是出处、会话加那几行原样连起来,例图连同那一行;增减的例图是那一行),没有的
一边为 None。
"""
from __future__ import annotations

import datetime as _dt
import re
from dataclasses import dataclass, field
from typing import Optional

ROLES = ("都要有", "有一种就算", "辅证", "反证")
EXAMPLE_SIDES = ("算", "不算")
SOURCE, SESSION_ADDED = "出处", "会话加"

_HEADER = re.compile(r"(都要有|有一种就算|辅证|反证|例图\s*[（(]\s*(算|不算)\s*[)）])\s*[:：]?")
_ATTR = re.compile(r"(出处|会话加)\s*[:：]\s*(.*)")
_ITEM = re.compile(r"(\d+)\s*(?:[.．](?!\d)|[、)）])\s*(.*)")      # 「6.4 倍」这类小数开头的不是编号
_MEASURE = re.compile(r"口径\s*(\d+)\s*[:：]\s*(.*)")
_GLOSS_PREFIX = re.compile(r"^释义\s*[:：]\s*")
_EXAMPLE = re.compile(
    r"(?:[-*・•]\s*)?([A-Za-z][A-Za-z0-9.\-]*)\s+(\d{4}-\d{2}-\d{2})"
    r"(?:\s*([～~])\s*(\d{4}-\d{2}-\d{2}|\d{2}-\d{2})?|\s*(起))?"
    r"(?:[\s:：，,;；]+(.*))?")


@dataclass(frozen=True)
class Problem:
    """认不出的一行。line 从 1 起;reason:stray(不是这一段该有的行)、orphan(出处、会话加、口径前面没有能挂的
    那一条)、duplicate(同一段里编号重复,只认第一条)、example(例图行认不出股票与日期)。"""
    line: int
    text: str
    reason: str


@dataclass(frozen=True)
class Gloss:
    """释义:一句话,意思不改。"""
    text: str
    sources: tuple[str, ...] = ()
    session_added: tuple[str, ...] = ()
    line: int = 0


@dataclass(frozen=True)
class Measure:
    """一条条目下的口径(用户对怎么量这一条的裁决里不绑 pattern 的那一半)。"""
    number: int
    text: str
    sources: tuple[str, ...] = ()
    session_added: tuple[str, ...] = ()
    line: int = 0


@dataclass(frozen=True)
class Item:
    """一条条目:role 是 ROLES 之一,number 是它在这一段里的编号。"""
    role: str
    number: int
    text: str
    sources: tuple[str, ...] = ()
    session_added: tuple[str, ...] = ()
    measures: tuple[Measure, ...] = ()
    line: int = 0

    @property
    def part(self) -> str:
        return f"{self.role} {self.number}"


@dataclass(frozen=True)
class Example:
    """一处例图:counts 为 True 是「算」的、False 是「不算」的;end 为 None 表示只给了起点。raw 是这一行原样
    (去掉行首空白),note 是日期后面的说明。"""
    counts: bool
    symbol: str
    start: str
    end: Optional[str]
    raw: str
    note: str = ""
    sources: tuple[str, ...] = ()
    session_added: tuple[str, ...] = ()
    line: int = 0

    @property
    def side(self) -> str:
        return EXAMPLE_SIDES[0] if self.counts else EXAMPLE_SIDES[1]


@dataclass(frozen=True)
class Definition:
    """一段特征定义拆开的样子。text 是原文;structured 为 False 时是旧写法,只有 text。"""
    text: str
    structured: bool = False
    gloss: Optional[Gloss] = None
    items: tuple[Item, ...] = ()
    examples: tuple[Example, ...] = ()
    problems: tuple[Problem, ...] = field(default=())

    def item(self, role: str, number: int) -> Optional[Item]:
        """某一段的第几条;没有为 None。"""
        return next((i for i in self.items if i.role == role and i.number == number), None)


@dataclass
class _Node:
    """解析时攒着的一条(释义、条目、口径或例图),最后再冻成上面的不可变类。"""
    text: str
    line: int
    role: str = ""
    number: int = 0
    sources: list = field(default_factory=list)
    added: list = field(default_factory=list)
    measures: list = field(default_factory=list)
    counts: bool = True                 # 以下是例图才有的
    symbol: str = ""
    start: str = ""
    end: Optional[str] = None
    note: str = ""

    def attrs_open(self) -> bool:
        """还没挂出处、会话加:下一行不是段头、编号、出处时算这一条措辞的续行。"""
        return not (self.sources or self.added)


def _is_structured(lines: list[str]) -> bool:
    return any(_HEADER.fullmatch(s) or _ATTR.fullmatch(s) for s in lines)


def _parse_example(s: str) -> Optional[tuple]:
    """例图一行 → (symbol, start, end, note);认不出、日期不对或止早于起 → None。"""
    m = _EXAMPLE.fullmatch(s)
    if m is None:
        return None
    symbol, start, tilde, end, opened, note = m.groups()
    try:
        d0 = _dt.date.fromisoformat(start)
        if end is not None and len(end) == 5:
            end = f"{start[:4]}-{end}"
        if end is not None and _dt.date.fromisoformat(end) < d0:
            return None
    except ValueError:
        return None
    if tilde is None and opened is None:
        end = start                                     # 只写一天:起止同一天
    return symbol, start, end, (note or "").strip()


def parse_definition(text: Optional[str]) -> Definition:
    """拆一段特征定义(格式见模块说明)。None 当空文字。"""
    raw = text or ""
    lines = [s.strip() for s in raw.splitlines()]
    if not _is_structured(lines):
        return Definition(text=raw)

    problems: list[Problem] = []
    gloss: Optional[_Node] = None
    items: list[_Node] = []
    examples: list[_Node] = []
    section: Optional[str] = None          # None:还在第一个段头之前(释义那一块)
    target: Optional[_Node] = None         # 出处、会话加挂到哪一条;续行接到哪一条
    item: Optional[_Node] = None           # 口径挂到哪一条条目

    for no, s in enumerate(lines, start=1):
        if not s:
            continue
        hm = _HEADER.fullmatch(s)
        if hm:
            section = f"例图{hm.group(2)}" if hm.group(2) else hm.group(1)
            target = item = None
            continue
        am = _ATTR.fullmatch(s)
        if am:
            if target is None:
                problems.append(Problem(no, s, "orphan"))
            else:
                (target.sources if am.group(1) == SOURCE else target.added).append(am.group(2).strip())
            continue
        if section is not None and section.startswith("例图"):
            ex = _parse_example(s)
            if ex is None:
                problems.append(Problem(no, s, "example"))
                target = None
                continue
            symbol, start, end, note = ex
            target = _Node(s, no, counts=section == "例图算", symbol=symbol, start=start, end=end, note=note)
            examples.append(target)
            continue
        mm = _MEASURE.fullmatch(s)
        im = _ITEM.fullmatch(s)
        if mm is None and im is None:
            if target is not None and target.attrs_open() and (section is not None or target is gloss):
                target.text += "\n" + s                  # 续行:这一条的措辞写成了几行
            elif section is None and gloss is None:
                gloss = target = _Node(_GLOSS_PREFIX.sub("", s, count=1), no)
            else:
                problems.append(Problem(no, s, "stray"))
            continue
        if mm is not None:
            n = int(mm.group(1))
            if item is None:
                problems.append(Problem(no, s, "orphan"))
                target = None
            elif any(x.number == n for x in item.measures):
                problems.append(Problem(no, s, "duplicate"))
                target = None
            else:
                target = _Node(mm.group(2).strip(), no, number=n)
                item.measures.append(target)
            continue
        n = int(im.group(1))
        if section is None:
            problems.append(Problem(no, s, "stray"))
            target = None
        elif any(x.role == section and x.number == n for x in items):
            problems.append(Problem(no, s, "duplicate"))
            target = item = None
        else:
            target = item = _Node(im.group(2).strip(), no, role=section, number=n)
            items.append(item)

    return Definition(
        text=raw, structured=True,
        gloss=None if gloss is None else Gloss(gloss.text, tuple(gloss.sources), tuple(gloss.added), gloss.line),
        items=tuple(Item(i.role, i.number, i.text, tuple(i.sources), tuple(i.added),
                         tuple(Measure(m.number, m.text, tuple(m.sources), tuple(m.added), m.line) for m in i.measures),
                         i.line) for i in items),
        examples=tuple(Example(e.counts, e.symbol, e.start, e.end, raw=e.text, note=e.note, sources=tuple(e.sources),
                               session_added=tuple(e.added), line=e.line) for e in examples),
        problems=tuple(problems))


def _attrs_text(obj) -> str:
    """一条下面挂的出处、会话加,原样连成几行(求差的 source 用)。"""
    return "\n".join([f"{SOURCE}：{x}" for x in obj.sources] + [f"{SESSION_ADDED}：{x}" for x in obj.session_added])


def _entry(change: str, part: str, old: Optional[str], new: Optional[str]) -> dict:
    return {"change": change, "part": part, "old": old, "new": new}


def _parts_by_key(d: Definition) -> dict:
    """条目与口径按(段次序、编号、口径编号)→ (part, 对象)。"""
    out: dict = {}
    for i in d.items:
        out[(ROLES.index(i.role), i.number, 0)] = (i.part, i)
        for m in i.measures:
            out[(ROLES.index(i.role), i.number, m.number)] = (f"{i.part} / 口径 {m.number}", m)
    return out


def diff_definitions(old: Optional[str], new: Optional[str]) -> list[dict]:
    """新旧两版特征定义的差别(取值与次序见模块说明);两版文字相同 → []。空字符串当没有定义。"""
    old_t, new_t = (old or None), (new or None)
    if old_t == new_t:
        return []
    out = [{"change": "definition", "part": None, "old": old_t, "new": new_t}]
    a, b = parse_definition(old_t), parse_definition(new_t)
    if not (a.structured and b.structured):
        return out

    ga, gb = a.gloss, b.gloss
    if (ga.text if ga else None) != (gb.text if gb else None):
        out.append(_entry("gloss", "释义", ga.text if ga else None, gb.text if gb else None))
    if ga and gb and _attrs_text(ga) != _attrs_text(gb):
        out.append(_entry("source", "释义", _attrs_text(ga), _attrs_text(gb)))

    ta, tb = _parts_by_key(a), _parts_by_key(b)
    for key in sorted(ta.keys() | tb.keys()):
        if key not in tb:
            part, x = ta[key]
            out.append(_entry("item_removed", part, x.text, None))
        elif key not in ta:
            part, y = tb[key]
            out.append(_entry("item_added", part, None, y.text))
        else:
            (part, x), (_, y) = ta[key], tb[key]
            if x.text != y.text:
                out.append(_entry("item_reworded", part, x.text, y.text))
            if _attrs_text(x) != _attrs_text(y):
                out.append(_entry("source", part, _attrs_text(x), _attrs_text(y)))

    ea = {(e.counts, e.symbol, e.start, e.end): e for e in a.examples}
    eb = {(e.counts, e.symbol, e.start, e.end): e for e in b.examples}
    for key in sorted(ea.keys() | eb.keys(), key=lambda k: (not k[0], k[1], k[2], k[3] or "")):
        x, y = ea.get(key), eb.get(key)
        part = f"例图（{(x or y).side}）"
        if y is None:
            out.append(_entry("example_removed", part, x.raw, None))
        elif x is None:
            out.append(_entry("example_added", part, None, y.raw))
        elif (x.note, _attrs_text(x)) != (y.note, _attrs_text(y)):
            out.append(_entry("source", f"{part} {y.symbol} {y.start}", _example_text(x), _example_text(y)))
    return out


def _example_text(e: Example) -> str:
    """一处例图那一行连同下面的出处、会话加(只改了说明或出处时,source 的改前改后用)。"""
    return "\n".join(x for x in (e.raw, _attrs_text(e)) if x)
