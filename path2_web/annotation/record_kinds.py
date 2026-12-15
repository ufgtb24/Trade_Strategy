"""重放的空档:数一份标注与几份账本里每种记录各有几条(spec §5.8)。

为什么数
--------
重放(.claude/skills/annotation-round/scripts/replay.py)拿修之前、修之后两份代码在旧轮次的材料上各跑一遍、比结果。
旧轮次里从没出现过的那种记录,代码怎么改重放都报「一样」:处理它的代码每轮照跑,只是读到的是空的,看代码跑没跑到
看不出来。所以数记录本身:被重放的各轮材料里一条都没有的那种记录(某种取值)列为空档;改动碰到空档里那种记录的
处理,重放报「一样」不算验过(修的模块另配构造测试,或照修不了办,见 annotation-fix skill)。

重放在每份 checkout 里、对每一轮各跑一次本模块(用那份代码自己的格式定义数),数的是那一轮重放实际读到的材料:
定格时的标注副本,和这一轮用到的账本(这一轮的 mapping-before;走完那几步用的下一轮的 mapping-before,最后一轮
用现在的 mapping)。各轮按它自己存的格式数(旧 4 轮是旧格式)。

数什么(种类与取值都取格式本身的定义,不另写种类清单)
------------------------------------------------------
名字一律是「<哪份> <种类>[=<取值>]」。
- 标注(store):store.KINDS 每种对象一种(`标注 feedback`);取值固定的字段每种取值各一种(VALUE_FIELDS:样本的
  judgment、反馈的 target / source / answer、回答记录的 value,如 `标注 reply.value=upheld`);会话代写的批次
  (状态里的 drafted)一种 `标注 drafted`。数的是读出的状态(read_annotations,删掉的不算)。VALUE_FIELDS 只写
  「哪个字段取哪组常量」,取值本身是 store 里校验用的那组常量;以后哪种对象另加了取值固定的字段,要在这里配一行,
  没配之前这个字段只按种类数(数得粗,不会数错)。
- 新格式账本(ledger,format 2):他说的一处的值按 ledger.PLACE_KINDS 每种一种(`账本 places.cut`),取值固定的
  (ledger.PLACE_VALUES)每种取值各一种(`账本 places.days=upheld`、`账本 places.counts=no`);会话定的
  ledger.BY_SESSION_KEYS 各一种,skill 判的逐天与被他换掉的逐天(days、overruled)按 upheld / cleared,原因标签按
  mapping.SESSION_TAGS 各一种;待办一种,待办的 single_task 按 ledger.SINGLE_TASKS 各一种。
- 旧格式账本(ledger_legacy):条件行的开头词(HEADS 各一种,`旧账本 head=pending`);固定句(decisions):出局核对
  (OUTBOUND_CHOICES 各一种)、两轮之间的决定(另按两个固定标志各一种)、两轮之间对逐天说的话(upheld / cleared,
  另按 setback 标志)、切法题(CUT_ANSWERS 各一种,另 to:<node>、prevail:<编号> 各算一种);引特征条目(按用法
  CITE_USES、按谁认 CITE_BY)、出自特征(按谁认)、对着切法记录、读哪一段、node 改名、旧反馈换新写法。

两种格式里同一件事并成一种(旧格式读时由 ledger.convert_legacy 在内存里转成新形状,它怎么转就怎么并,名字用新格式
的):逐天判断(verdicts)的 upheld / cleared → `账本 places.days=…`;同意不再作数 → `账本 places.counts=no`;升级题的
作答 → `账本 places.escalation=…`;原因标签 → `账本 by_session.tags=…`;读法 → `账本 by_session.readings`;开头词表示
条件在 app 里、where 不是 none 的行 → `账本 by_session.conditions`(同一个 where 几行转换时并成一条,这里各数各的);
pending 行 → `账本 todos`(where 是 <node>.cut 的另数 `账本 todos.single_task=cut`)。其余旧格式
的记录转换时进「待迁移」或只作注记,新格式里没有同一种,名字前缀「旧账本」。分格式的条数另给(by_source),看得出
一种记录只在旧格式里有、还是新格式里也有。

node 改名:旧格式数那句固定句(`旧账本 node 改名`);新格式改名时就地换名、不留记录(ledger.rename_node),数不出来,
重放核不了,固定列一条 UNCHECKABLE。

公开的东西
----------
- names() → 这份代码认得的全部名字(按上面的次序;重放据此列出条数为 0 的);
- count(state, ledgers) → Counted:state 是 read_annotations 读出的状态(None = 不数标注),ledgers 是几个 mapping
  文件的路径(同一个文件给两次只数一次);
- count_dir(cfg, ledgers):读 cfg 指的标注目录再 count(重放在 checkout 里调它);
- UNCHECKABLE:(名字, 一句为什么)。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Mapping, Optional

import yaml

from path2_web import mapping as mapping_mod
from path2_web.annotation import ledger as L
from path2_web.annotation import ledger_legacy as LL
from path2_web.annotation import store

ANNOTATION, LEDGER, LEGACY = "标注", "账本", "旧账本"
# 取值固定的字段:(对象种类, 字段, 取值);取值是 store 校验用的常量(反馈的 answer 三组按 source 分,并起来数)
VALUE_FIELDS = (
    ("sample", "judgment", store.JUDGMENTS),
    ("feedback", "target", store.FEEDBACK_TARGETS),
    ("feedback", "source", store.FEEDBACK_SOURCES),
    ("feedback", "answer", tuple(dict.fromkeys(store.FEEDBACK_ANSWERS + store.ASKED_ANSWERS + store.BLIND_ANSWERS))),
    ("reply", "value", store.REPLY_VALUES),
)
UNCHECKABLE = (f"{LEDGER} node 改名", "新格式改名时就地换名、不留记录,数不出来:重放核不了")
_STATE_KEY = {"feature": "features", "pattern": "patterns", "reply": "replies"}   # 不挂在图上的几种在状态里的键
_CHART_KEY = {"box": "boxes", "sample": "samples", "feedback": "feedback", "annotated_cut": "annotated_cuts"}
_DRAFTED = f"{ANNOTATION} drafted"
_CUT_TO, _CUT_PREVAIL = LL.CUT_TO.rstrip(":"), LL.CUT_PREVAIL.rstrip(":")


@dataclass
class Counted:
    """counts:{名字: 条数}(names() 里的每个名字都在,没有的为 0);by_source:{名字: {标注 / 旧账本 / 账本: 条数}}
    (只列数到的);formats:读到的账本格式('legacy' / 2);problems:读不了的文件与原因。"""
    counts: dict
    by_source: dict = field(default_factory=dict)
    formats: list = field(default_factory=list)
    problems: list = field(default_factory=list)

    def to_json(self) -> dict:
        return {"counts": self.counts, "by_source": self.by_source, "formats": self.formats, "problems": self.problems}


def names() -> list[str]:
    """这份代码认得的全部名字,次序同模块说明「数什么」。"""
    out = [f"{ANNOTATION} {k}" for k in store.KINDS]
    out += [f"{ANNOTATION} {k}.{f}={v}" for k, f, vs in VALUE_FIELDS for v in vs]
    out.append(_DRAFTED)
    out += [f"{LEDGER} places.{k}" for k in L.PLACE_KINDS]
    out += [f"{LEDGER} places.{k}={v}" for k, vs in L.PLACE_VALUES.items() for v in vs]
    out += [f"{LEDGER} by_session.{k}" for k in L.BY_SESSION_KEYS]
    out += [f"{LEDGER} by_session.{k}={v}" for k in ("days", "overruled") for v in L.DAY_VALUES]
    out += [f"{LEDGER} by_session.tags={v}" for v in mapping_mod.SESSION_TAGS]
    out.append(f"{LEDGER} todos")
    out += [f"{LEDGER} todos.single_task={v}" for v in L.SINGLE_TASKS]
    out += [f"{LEGACY} head={h}" for h in LL.HEADS]
    out += [f"{LEGACY} outbound={v}" for v in LL.OUTBOUND_CHOICES]
    out += [f"{LEGACY} between", f"{LEGACY} between.setback", f"{LEGACY} between.invalidation"]
    out += [f"{LEGACY} said={v}" for v in L.DAY_VALUES] + [f"{LEGACY} said.setback"]
    out += [f"{LEGACY} cut={v}" for v in LL.CUT_ANSWERS] + [f"{LEGACY} cut={_CUT_TO}", f"{LEGACY} cut={_CUT_PREVAIL}"]
    out += [f"{LEGACY} cite.use={v}" for v in LL.CITE_USES] + [f"{LEGACY} cite.by={v}" for v in LL.CITE_BY]
    out += [f"{LEGACY} feature_source.by={v}" for v in LL.CITE_BY]
    out += [f"{LEGACY} cut_ref", f"{LEGACY} reads", f"{LEGACY} node 改名", f"{LEGACY} standardization"]
    return list(dict.fromkeys(out))


class _Tally:
    """数的过程中的账:各种记录的条数、哪种出自哪(标注 / 账本 / 旧账本)、读出的格式、读不出的问题。"""

    def __init__(self):
        self.counts = {n: 0 for n in names()}
        self.by_source: dict = {}

    def add(self, name: str, source: str, n: int = 1) -> None:
        if n <= 0:
            return
        self.counts[name] = self.counts.get(name, 0) + n      # 认不得的名字也照数(不该出现;出现了看得见)
        src = self.by_source.setdefault(name, {})
        src[source] = src.get(source, 0) + n


def count(state: Optional[Mapping], ledgers: Iterable = ()) -> Counted:
    """数一份标注状态与几份账本(模块说明)。账本文件读不了的记进 problems,其余照数。"""
    t = _Tally()
    if state is not None:
        _count_state(t, state)
    formats, problems, done = [], [], set()
    for p in ledgers:
        path = Path(p)
        key = str(path.resolve())
        if key in done:
            continue
        done.add(key)
        try:
            raw = yaml.safe_load(path.read_text(encoding="utf-8"))
        except (OSError, yaml.YAMLError) as e:
            problems.append(f"{path.name}: {type(e).__name__}")
            continue
        session = raw.get("session") if isinstance(raw, dict) else None
        fmt = L.format_of(session)
        if fmt is None:
            continue
        if fmt == "legacy":
            _count_legacy(t, session if isinstance(session, dict) else {})
        elif fmt == L.FORMAT:
            try:
                led = L.read_session(session)
            except L.LedgerError as e:
                problems.append(f"{path.name}: {e}")
                continue
            _count_ledger(t, led.session)
        else:
            problems.append(f"{path.name}: 账本格式 {fmt!r} 这份代码不认")
            continue
        if fmt not in formats:
            formats.append(fmt)
    return Counted(t.counts, t.by_source, formats, problems)


def count_dir(cfg: Mapping, ledgers: Iterable = ()) -> Counted:
    """读 cfg 指的标注目录(read_annotations)再 count。"""
    return count(store.read_annotations(dict(cfg))["state"], ledgers)


# ───────────────────────── 标注 ─────────────────────────
def _objects(state: Mapping) -> dict:
    """状态里每种对象的全部值:{种类: [值…]}(挂在图上的几种从各张图里收)。"""
    out = {k: list(state.get(_STATE_KEY[k]) or []) if k in _STATE_KEY else [] for k in store.KINDS}
    for chart in state.get("charts") or []:
        for k, key in _CHART_KEY.items():
            out.setdefault(k, []).extend(chart.get(key) or [])
    return out


def _count_state(t: _Tally, state: Mapping) -> None:
    """标注:各种对象的条数(store.KINDS),取值固定的字段(VALUE_FIELDS)每种取值各数一条。"""
    objs = _objects(state)
    for k in store.KINDS:
        t.add(f"{ANNOTATION} {k}", ANNOTATION, len(objs.get(k) or []))
    for k, f, vs in VALUE_FIELDS:
        for o in objs.get(k) or []:
            v = o.get(f) if isinstance(o, Mapping) else None
            if v in vs:
                t.add(f"{ANNOTATION} {k}.{f}={v}", ANNOTATION)
    t.add(_DRAFTED, ANNOTATION, len(state.get("drafted") or []))


# ───────────────────────── 新格式账本 ─────────────────────────
def _count_ledger(t: _Tally, session: Mapping) -> None:
    """新格式账本:user.places 各处按种类与取值数(PLACE_VALUES),by_session 下各段按种类数。"""
    mine, user = session.get("by_session") or {}, session.get("user") or {}
    for key, v in (user.get("places") or {}).items():
        kind = str(key).split(" ", 1)[0]
        t.add(f"{LEDGER} places.{kind}", LEDGER)
        value = v.get("value") if isinstance(v, Mapping) else None
        if value in L.PLACE_VALUES.get(kind, ()):
            t.add(f"{LEDGER} places.{kind}={value}", LEDGER)
    for k in L.BY_SESSION_KEYS:
        block = mine.get(k) or {}
        if k in ("days", "overruled"):
            for days in block.values():
                for d in (days or {}).values():
                    t.add(f"{LEDGER} by_session.{k}", LEDGER)
                    value = d.get("value") if isinstance(d, Mapping) else None
                    if value in L.DAY_VALUES:
                        t.add(f"{LEDGER} by_session.{k}={value}", LEDGER)
        elif k == "tags":
            for v in block.values():
                t.add(f"{LEDGER} by_session.tags", LEDGER)
                if v in mapping_mod.SESSION_TAGS:
                    t.add(f"{LEDGER} by_session.tags={v}", LEDGER)
        else:
            t.add(f"{LEDGER} by_session.{k}", LEDGER, len(block))
    for todo in user.get("todos") or []:
        t.add(f"{LEDGER} todos", LEDGER)
        if isinstance(todo, Mapping) and todo.get("single_task") in L.SINGLE_TASKS:
            t.add(f"{LEDGER} todos.single_task={todo['single_task']}", LEDGER)


# ───────────────────────── 旧格式账本 ─────────────────────────
def _count_legacy(t: _Tally, session: Mapping) -> None:
    """旧格式账本:和新格式是同一件事的并进新格式的名字(并法照 ledger.convert_legacy,见模块说明),
    旧格式独有的(固定句、开头词、node 改名)用「旧账本」的名字数。"""
    for fid, days in (session.get("verdicts") or {}).items():
        for value in L.DAY_VALUES:
            n = len((days or {}).get(value) or [])
            t.add(f"{LEDGER} places.days", LEGACY, n)
            t.add(f"{LEDGER} places.days={value}", LEGACY, n)
    for v in (session.get("tags") or {}).values():
        t.add(f"{LEDGER} by_session.tags", LEGACY)
        if v in mapping_mod.SESSION_TAGS:
            t.add(f"{LEDGER} by_session.tags={v}", LEGACY)
    for row in session.get("conditions") or []:
        state = row.get("state") if isinstance(row, Mapping) else None
        head, where = LL.head_of(state), str(row.get("where") or "") if isinstance(row, Mapping) else ""
        if head in LL.HEADS:
            t.add(f"{LEGACY} head={head}", LEGACY)
        if head in LL.IN_APP_HEADS and where != LL.NONE_WHERE:        # convert_legacy 搬成一条条件
            t.add(f"{LEDGER} by_session.conditions", LEGACY)
        if head == "pending":                                           # 搬成一条待办,改切法的带 single_task
            t.add(f"{LEDGER} todos", LEGACY)
            if where.endswith(".cut"):
                t.add(f"{LEDGER} todos.single_task=cut", LEGACY)
        for d in LL.decisions(state):
            _count_decision(t, d)
        for c in LL.cites(state):
            t.add(f"{LEGACY} cite.use={c.use}", LEGACY)
            t.add(f"{LEGACY} cite.by={c.by}", LEGACY)
        for s in LL.feature_sources(state):
            t.add(f"{LEGACY} feature_source.by={s.by}", LEGACY)
        n_read = len(LL.readings(state))
        t.add(f"{LEDGER} by_session.readings", LEGACY, n_read)
        t.add(f"{LEGACY} cut_ref", LEGACY, len(LL.cut_refs(state)))
        t.add(f"{LEGACY} reads", LEGACY, len(LL.reads(state)))
        t.add(f"{LEGACY} node 改名", LEGACY, len(LL.renames_in(state)))
        t.add(f"{LEGACY} standardization", LEGACY, len(LL.standardizations_in(state)))


def _count_decision(t: _Tally, d) -> None:
    """旧账本里一句固定句按它的种类与取值数;和新格式同一件事的(升级、同意不再作数)并进新格式的名字。"""
    if d.kind == "outbound":
        t.add(f"{LEGACY} outbound={d.value}", LEGACY)
    elif d.kind == "between":
        t.add(f"{LEGACY} between", LEGACY)
        if d.setback:
            t.add(f"{LEGACY} between.setback", LEGACY)
        if d.invalidation:
            t.add(f"{LEGACY} between.invalidation", LEGACY)
    elif d.kind == "said":
        if d.value:
            t.add(f"{LEGACY} said={d.value}", LEGACY)
        if d.setback:
            t.add(f"{LEGACY} said.setback", LEGACY)
    elif d.kind == "escalation":
        t.add(f"{LEDGER} places.escalation", LEGACY)
        t.add(f"{LEDGER} places.escalation={d.value}", LEGACY)
    elif d.kind == "cut":
        v = str(d.value)
        t.add(f"{LEGACY} cut={_CUT_TO if v.startswith(LL.CUT_TO) else _CUT_PREVAIL if v.startswith(LL.CUT_PREVAIL) else v}",
              LEGACY)
    elif d.kind == "consent":
        n = max(1, len(d.ids))
        t.add(f"{LEDGER} places.counts", LEGACY, n)
        t.add(f"{LEDGER} places.counts=no", LEGACY, n)
