"""起草题的一处:会话照他的原话起草的定义改动,摆给他看的样子,以及写之前的规则二核对。

为什么要有它
------------
「这个 pattern 该怎样」的话只住在定义里(pattern 定义、特征定义)。要写进去的(新加一句、换掉旧句),会话照他的原话
起草,摆成答题那一块里的一道起草题(questions.py「起草题」),他点了「好」才经两个写定义脚本写,写的那一批带会话
代写的标记(store 模块说明「会话代写的批次」)。防:定义写错了平时看不出,app 和核对都照着错的定义走。
起草题给他看三样:新句、被换掉的旧句、每处出处原话与标出的「会话加」的字。同一次谈话里的几处合成一道题:一道题有几处
(part),一处改一个 pattern 定义或一个特征定义。

一处(part)存成什么
-------------------
    {target: "pattern" | "feature", name, feature?, base, definition, pieces, sources?, added?}
- target、name:改哪个 pattern 的定义(name 是 pattern 名),或哪个特征的定义(name 是起草时它的名字;feature 是它的
  编号,新建一个他说过名字的特征时为 null);
- base:起草时这个定义的全文(没有定义为空串);写的时候定义还得是这一版,他在页面上又改过就不写、重新起草;
- definition:要写成的全文;
- pieces:改了哪几处,摆给他看的就是它:[{at?, old?, new?, sources?, added?}],old 是被换掉的旧句、new 是新句(只有
  一边的是删掉或新加),at 是特征定义里那一条的位置(如「有一种就算 3」「例图（算）」);特征定义的每处另带这一条新挂的
  出处 sources 与「会话加」的字 added(就是定义里那一条下面的「出处：」「会话加：」两种行);
- sources、added:只在 pattern 定义上。pattern 定义是他的原话照用、改在原处,文字里不挂出处,所以出处(写法同特征定义的
  「出处：」后面那一段,见 feature_write.py「出处的写法」)和会话加的字放在这一处上,对整处的新句都算。
pattern 定义按行比:一段连着改的几行合成一处(old、new 各是那几行);特征定义按条比(feature_definition.diff_definitions,
不报整段那一条),旧写法第一次改成四段写法的整段算一处。

规则二(写进定义的出处)
----------------------
摆题之前、写之前各核一遍(写之前那一遍才算数:对话记录会被定期清理,只在写入当时核;摆题前那一遍让他不至于点了「好」
才发现写不进去)。任何一样不过就不摆、不写:
- 出处逐字找得到:每处出处的原话到它所指的地方逐字找(页面上写的到标注里找,对话里说的到对话记录里找,日期是他说这话
  的那天,feature_write.source_problems)。特征定义只核这一次新挂的(上一版已有的出处写下时核过);pattern 定义核这一处
  给的全部出处;
- 他没说过的字都标了「会话加」:新句里每个字要么落在出处原话的一段连着的字里(至少 MIN_RUN 个字一起在原话里出现,单个字
  到处都有、不算),要么在标出的「会话加」的字里;标点、空白不算。pattern 定义只看新加、改了的字(按行、再按字对齐旧
  定义),没动的字不看;特征定义看新加、改了措辞的每一条的整段措辞,只拿这一条自己的出处和会话加比。引他旧定义里的话
  写成出处「旧定义「…」」;
- 会话加的字在新句里找得到;pattern 定义改了字就要有出处;特征定义另过 feature_write.check_definition 的全部核对
  (格式、每条挂了出处、定义的锁)。
拦:新句里有「几天之内」「大半」却没标会话加;出处原话在标注和这次对话里都找不到。放:他点了「好」、出处逐字找得到、
会话加的字都标了。

状态、对话记录、账本都由调用方给(questions.py 的命令和两个写定义脚本);只有 ledger_rows、session_transcripts 两个
给命令行用的取法读文件。
"""
from __future__ import annotations

import difflib
import os
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Optional, Sequence

import yaml

from path2_web.annotation import feature_write as FW
from path2_web.annotation import verbatim
from path2_web.annotation.feature_definition import Example, diff_definitions, parse_definition

PATTERN, FEATURE = "pattern", "feature"
TARGETS = (PATTERN, FEATURE)
MIN_RUN = 2         # 新句里一段字至少这么长、一起出现在出处原话里,才算他说过(会话默认,待验证 · 检查)
PART_KEYS = (("target", "name", "base", "definition", "pieces"), ("feature", "sources", "added"))
PIECE_KEYS = ("at", "old", "new", "sources", "added")


class Refused(Exception):
    """不摆、不写:reasons 是每一条原因。"""

    def __init__(self, reasons: list[str]):
        super().__init__(";".join(reasons))
        self.reasons = reasons


@dataclass(frozen=True)
class Target:
    """改哪一个定义:kind 是 PATTERN / FEATURE;name 是 pattern 名或特征名;feature 是特征编号(新建为 None)。"""
    kind: str
    name: str
    feature: Optional[str] = None


def resolve(state: Mapping, kind: str, key: str, *, new: bool = False) -> Target:
    """按名字(特征也可以给编号)认出要改的定义;new 为真时 key 是要新建的特征名。认不出 → Refused。"""
    if kind == PATTERN:
        if not any(p["name"] == key for p in state.get("patterns", [])):
            raise Refused([f"标注里没有叫 {key!r} 的 pattern"])
        return Target(PATTERN, key)
    features = state.get("features", [])
    if new:
        if any(f["name"] == key for f in features):
            raise Refused([f"已经有叫「{key}」的特征：改它的定义，不另建"])
        return Target(FEATURE, key)
    found = [f for f in features if f["id"] == key] or [f for f in features if f["name"] == key]
    if not found:
        raise Refused([f"标注里没有叫「{key}」的特征（要新建一个他说过名字的特征，标成新建）"])
    if len(found) > 1:
        raise Refused([f"有几个特征都叫「{key}」：{'、'.join(f['id'] for f in found)}，改用编号"])
    return Target(FEATURE, found[0]["name"], found[0]["id"])


def current(state: Mapping, target: Target) -> str:
    """这个定义现在的全文(没有定义、新建的特征为空串)。"""
    if target.kind == PATTERN:
        found = [p for p in state.get("patterns", []) if p["name"] == target.name]
    else:
        found = [f for f in state.get("features", []) if target.feature is not None and f["id"] == target.feature]
    return (found[0].get("definition") or "") if found else ""


# ───────────────────────── 摆给他看的几处 ─────────────────────────

def _line_starts(lines: list[str]) -> list[int]:
    """几行用换行连起来之后,每一行的起点。"""
    out, at = [], 0
    for t in lines:
        out.append(at)
        at += len(t) + 1
    return out


def _line_blocks(base: str, text: str):
    """按行对齐两版定义:不一样的每一段 (旧的第 i1～i2 行, 新的第 j1～j2 行)。"""
    old, new = (base.split("\n") if base else []), (text.split("\n") if text else [])
    sm = difflib.SequenceMatcher(None, old, new, autojunk=False)
    return old, new, [(i1, i2, j1, j2) for op, i1, i2, j1, j2 in sm.get_opcodes() if op != "equal"]


def pattern_pieces(base: str, text: str) -> list[dict]:
    """pattern 定义改了的几处(按行比,一段连着改的几行合成一处)。"""
    old, new, blocks = _line_blocks(base, text)
    out = []
    for i1, i2, j1, j2 in blocks:
        piece = {}
        if i2 > i1:
            piece["old"] = "\n".join(old[i1:i2])
        if j2 > j1:
            piece["new"] = "\n".join(new[j1:j2])
        out.append(piece)
    return out


def feature_pieces(base: str, text: str) -> list[dict]:
    """特征定义改了的几处(按条比;两版不都是四段写法时整段一处)。新加的条带它挂的出处与会话加的字。"""
    changes = [c for c in diff_definitions(base or None, text or None) if c["change"] != "definition"]
    if not changes:
        return [{k: v for k, v in (("old", base or None), ("new", text or None)) if v}] if base != text else []
    entries = dict(FW._entries(parse_definition(text)))      # 位置 → 那一条(释义、条目、口径、例图)
    old_sources = {part: set(obj.sources) for part, obj in FW._entries(parse_definition(base))} if base else {}
    out = []
    for c in changes:
        piece = {"at": c["part"]}
        if c["old"]:
            piece["old"] = c["old"]
        if c["new"]:
            piece["new"] = c["new"]
        obj = entries.get(c["part"])
        if obj is not None and c["change"] in ("item_added", "gloss", "source") and not isinstance(obj, Example):
            fresh = [s for s in obj.sources if s not in old_sources.get(c["part"], set())]
            if fresh:
                piece["sources"] = fresh
            if obj.session_added:
                piece["added"] = list(obj.session_added)
        out.append(piece)
    return out


# ───────────────────────── 规则二 ─────────────────────────

def _ignorable(ch: str) -> bool:
    """不用他说过的字:空白、标点、符号。"""
    return ch.isspace() or unicodedata.category(ch)[0] in "PS"


def _covered(text: str, quotes: Sequence[str], added: Sequence[str]) -> list[bool]:
    """text 每个字是不是他说过的或标了会话加的:落在出处原话里一段至少 MIN_RUN 个字的连着的字里,或落在一处会话加的
    字里(去掉空白比)。"""
    keep = [i for i, ch in enumerate(text) if not ch.isspace()]
    flat = "".join(text[i] for i in keep)
    hit = [False] * len(flat)
    qs = [verbatim.squeeze(q) for q in quotes if verbatim.squeeze(q)]
    for i in range(len(flat)):
        for q in qs:
            n = 0
            while i + n < len(flat) and flat[i:i + n + 1] in q:
                n += 1
            if n >= MIN_RUN:
                hit[i:i + n] = [True] * n
    for word in (verbatim.squeeze(w) for w in added):
        at = flat.find(word) if word else -1
        while at >= 0:
            hit[at:at + len(word)] = [True] * len(word)
            at = flat.find(word, at + 1)
    out = [True] * len(text)
    for k, i in enumerate(keep):
        out[i] = hit[k]
    return out


def unmarked(text: str, spans: Sequence[tuple[int, int]], quotes: Sequence[str], added: Sequence[str]) -> list[str]:
    """text 里 spans 这几段(新加、改了的字)中,他没说过、又没标会话加的字,连着的合成一段,按先后。"""
    ok = _covered(text, quotes, added)
    out, run = [], ""
    for start, end in sorted(spans):
        for i in range(start, end):
            if ok[i] or _ignorable(text[i]):
                if run:
                    out.append(run)
                run = ""
            else:
                run += text[i]
        if run:
            out.append(run)
        run = ""
    return out


def _inserted_spans(base: str, text: str) -> list[tuple[int, int]]:
    """新版 pattern 定义里新加、改了的字的位置:先按行对齐,整行新加的整行算;改了的那几行再按字对齐,只算改了的字。"""
    old, new, blocks = _line_blocks(base, text)
    starts = _line_starts(new)
    out = []
    for i1, i2, j1, j2 in blocks:
        if j2 == j1:
            continue
        at = starts[j1]
        if i2 == i1:
            out.append((at, at + len("\n".join(new[j1:j2]))))
            continue
        a, b = "\n".join(old[i1:i2]), "\n".join(new[j1:j2])
        sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
        out += [(at + k1, at + k2) for op, _, _, k1, k2 in sm.get_opcodes() if op in ("replace", "insert")]
    return out


def _quotes_of(sources: Sequence[str]) -> list[str]:
    """几处出处里的原话(写法认不出的不算,它另有「认不出所指处」的问题)。"""
    return [q for raw in sources for q in (FW.parse_source(raw).quotes if FW.parse_source(raw) else ())]


def _pattern_problems(part: Mapping, state: Mapping, *, ledger, history, transcripts) -> list[str]:
    """pattern 定义那一处的规则二(模块说明)。"""
    text, base = part["definition"], part["base"]
    sources, added = part.get("sources") or [], part.get("added") or []
    out = []
    if not text.strip():
        out.append("新定义是空的")
    spans = _inserted_spans(base, text)
    if spans and not sources:
        out.append("改了 pattern 定义的字，却没给出处：每处新句都要有他的原话撑着")
    for raw in sources:
        out += FW.source_problems("这一处", raw, state, old_text=base, ledger=ledger, history=history,
                                  transcripts=transcripts)
    flat = "".join(text[s:e] for s, e in spans)
    out += [f"会话加的「{w}」在新加、改了的字里找不到" for w in added if not w.strip() or w not in flat]
    out += [f"「{w}」不在他的原话里，也没标会话加" for w in unmarked(text, spans, _quotes_of(sources), added)]
    return out


def unmarked_entries(base: str, text: str) -> list[str]:
    """特征定义里新加、改了措辞的每一条(释义、条目、口径;例图不算)中,不在这一条自己的出处原话里、又没标会话加的字,
    每处一句(模块说明「规则二」)。新版不是四段写法时为 [](格式另由 check_definition 拦)。"""
    new, old = parse_definition(text), parse_definition(base or None)
    if not new.structured:
        return []
    before = {at: FW._wording(obj) for at, obj in (FW._entries(old) if old.structured else [])}
    out = []
    for at, obj in FW._entries(new):
        if isinstance(obj, Example) or before.get(at) == FW._wording(obj):
            continue
        words = obj.text
        out += [f"{at}：「{w}」不在这一条的出处原话里，也没标会话加"
                for w in unmarked(words, [(0, len(words))], _quotes_of(obj.sources), obj.session_added)]
    return out


def _feature_problems(part: Mapping, state: Mapping, *, ledger, history, transcripts) -> list[str]:
    """特征定义那一处的规则二:check_definition 的全部核对,加 unmarked_entries(模块说明)。"""
    text, base = part["definition"], part["base"]
    rep = FW.check_definition(text, base or None, state, ledger, history=history, transcripts=transcripts)
    return [*rep.format, *rep.attached, *rep.quotes, *rep.lock, *unmarked_entries(base, text)]


def problems(part: Mapping, state: Mapping, *, history: Optional[Mapping] = None, ledger=None,
             transcripts: Sequence[Path] = ()) -> list[str]:
    """一处的规则二核对(模块说明):通过为 [],否则每个问题一句。state 是 read_annotations 的 state,history 是同一次
    读出的名字历史 by_name;ledger 同 feature_write.check_definition;transcripts 是核对话出处的对话记录。"""
    if part["target"] == PATTERN:
        return _pattern_problems(part, state, ledger=ledger, history=history, transcripts=transcripts)
    return _feature_problems(part, state, ledger=ledger, history=history, transcripts=transcripts)


def build_part(state: Mapping, target: Target, text: str, *, sources: Sequence[str] = (),
               added: Sequence[str] = ()) -> dict:
    """照现在的标注起草一处:base 取这个定义现在的全文,pieces 由 base 和 text 算出。sources、added 只给 pattern 定义
    (特征定义的出处、会话加写在定义里)。不核对,核对用 problems。"""
    base = current(state, target)
    text = text.rstrip("\n")
    part: dict = {"target": target.kind, "name": target.name}
    if target.kind == FEATURE:
        part["feature"] = target.feature
    part.update(base=base, definition=text,
                pieces=pattern_pieces(base, text) if target.kind == PATTERN else feature_pieces(base, text))
    if target.kind == PATTERN:
        part.update(sources=list(sources), added=list(added))
    elif sources or added:
        raise Refused(["特征定义的出处、会话加写在定义里那一条下面（「出处：」「会话加：」两种行），不另给"])
    return part


def part_target(part: Mapping) -> Target:
    """一处改的是哪个定义。"""
    return Target(part["target"], part["name"], part.get("feature"))


def ledger_rows(mapping_args: Sequence[str] = ()):
    """按 pattern 名给账本条件行的函数(feature_write.LedgerRows,核「账本 …」出处用)。mapping_args 是几条
    「<pattern>=<mapping 文件>」(试跑用);没给的 pattern 按注册表找写了它的 app 的 mapping。写法不对 → Refused。"""
    given = {}
    for arg in mapping_args:
        pattern, sep, path = arg.partition("=")
        if not sep or not pattern or not path:
            raise Refused([f"--mapping 要写成 <pattern>=<mapping 文件>：{arg!r}"])
        given[pattern] = Path(path)
    registry = []

    def conditions(raw) -> list:
        return ((raw or {}).get("session") or {}).get("conditions") or []

    def rows(pattern: str):
        if pattern in given:
            try:
                raw = yaml.safe_load(given[pattern].read_text(encoding="utf-8")) or {}
            except yaml.YAMLError as e:
                raise ValueError(f"{given[pattern]} 读不出：{type(e).__name__}") from e
            return conditions(raw)
        from path2_web.annotation.revision import _find_mapping
        from path2_web.discovery import PatternRegistry
        if not registry:
            registry.append(PatternRegistry())
        found = _find_mapping(pattern, registry[0])
        return None if found is None else conditions(found[0])
    return rows


def session_transcripts() -> list[Path]:
    """这次对话的记录:Claude Code 的会话编号(环境变量 CLAUDE_CODE_SESSION_ID)对上的 ~/.claude/projects/*/<编号>.jsonl;
    不在 Claude Code 里跑、或找不到为 []。别的对话里说的,调用方另给。"""
    sid = os.environ.get("CLAUDE_CODE_SESSION_ID")
    if not sid:
        return []
    return sorted((Path.home() / ".claude" / "projects").glob(f"*/{sid}.jsonl"))


def stale(part: Mapping, state: Mapping) -> Optional[str]:
    """起草之后这个定义又被改过(他在页面上改了,或另一台机器同步来的)→ 一句原因;没改过为 None。新建的特征:同名
    特征已经有了也算。"""
    target = part_target(part)
    if target.kind == FEATURE and target.feature is None:
        if any(f["name"] == target.name for f in state.get("features", [])):
            return f"起草之后已经有了叫「{target.name}」的特征"
        return None
    if target.kind == FEATURE and not any(f["id"] == target.feature for f in state.get("features", [])):
        return f"特征 {target.feature} 已经不在了"
    if current(state, target) != part["base"]:
        return "起草之后这个定义又改过（页面上改的，或另一台机器同步来的）"
    return None
