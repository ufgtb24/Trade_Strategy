"""「读成 X」说明:skill 多推了一步的读法,贴在那道题或那条反馈旁,他点「不对」(wrong)下一轮撤回这一处。

为什么有它
----------
改之前不先给他看(spec §4.4:读错靠这一句和「不对」认出、撤得回)。所以 skill 自己多推的那一步——他没说、是 skill
读出来的——要摆在他眼前;只是复述他点的选项的不摆,免得成批列着他读不动、真有风险的几句混在里面认不出。哪些写、
哪些省、哪些该问他,由这里的判法定(decide),不靠会话自觉:
- **省**(skip):恰好复述他点的那个选项的原文、恰好在那一处——贴在一道他点了选项的选择题上,「读成」的那句就是
  选项原文(去掉首尾空白逐字相同),账本里指着的读法也是这句;碰到的反馈、样本只有贴着的图上他标的那几条,碰到的
  股票只有那张图的那只,没读、没改任何定义(条件读的定义句、出自的特征也算),没推出通用的读法,判下的日子只有题问的
  那一天。缺一样都写。
- **写**(write):其余的都写。碰到别的股票、别的反馈、别的条件的出处、定义,或推出一条通用的读法,都算多推了一步。
- **问**(ask):两种情况不写成说明、改成题,读法这一轮不生效(spec §4.4,防本该问他的写成一句说明、他没看到就生效了):
  · 新读法和他自己标过的日子对不上(days 里的一天和他放的正样本、他答的「该不该买」、盲看标记、他标的反馈那段、
    他说过的这天还算 / 不算相反);
  · 同一条反馈上两句处理互相打架(同一轮里另一条说明指着同一行读法而读成别的,或把同一天判成相反)。
  判成「问」的,写的命令拒写并列出对不上的地方,会话照它摆一道题;没有放行开关。

说明放在哪(只经会话侧脚本写,后端只读投影给页面;spec「agent 默认」D15,接口)
------------------------------------------------------------------------------
- 轮次目录 `<轮次目录>/<pattern>/read_as/` 下一条一个文件 `<YYYY-MM-DD>-<编号>.json`(日期是写的那天的本机日期,
  重放照日期拷)。编号 `x-<机器名>-<n>`,号的取法、先写临时文件再硬链接成正式名同题(questions.py)。随 Syncthing 在
  两台机器间同步,两台都看得到;不放进 questions/ 子目录:那里的文件题的代码按题读,认不出的报成读不出。
- 撤回记录:下一轮会话照他的「不对」把那一处改回去之后,写 `<YYYY-MM-DD>-<编号>.revoked.json`。说明文件摆下后不改;
  有撤回记录的说明不再贴在页面上、不再列进要撤回的。
- 读的时候(read):格式版本比这份代码新、字段不对的文件逐个报进 problems,不妨碍读其余的。

一条说明的字段
    {schema, id, pattern, created, machine, round, question | feedback, read, change,
     readings?, conditions?, stocks?, other_feedback?, definitions?, general?, days?}
- created(UTC,到秒)、machine:写的时刻与机器;round:哪一轮写的(round 文件名去掉 .json);
- question / feedback(恰好带一个):贴在哪道题旁(题号)或哪条反馈旁(他的反馈的编号);
- read:「你这句我读成 X」的 X;change:「所以改成 Y」的 Y。都是写给他看的白话,写之前查过内部词
  (internal_words.py);
- readings:这句读法记在账本哪几行上(`<记录编号>/<行号>`,账本 by_session.readings 的键)。账本里存的是 app 照着做的
  那个值,说明只存给他看的这句和指向它的键,同一个读法不在两处各有一个值;写的时候这些键必须已在账本里;
- conditions:为这句改了账本里哪几条条件(where,账本 by_session.conditions 的键;写的时候必须已在账本里)。条件的
  from、lines 引到的反馈与样本、reads 读的定义、sources 出自的特征,都算这句碰到的;
- stocks、other_feedback、definitions:会话另报的这句还用到的别的股票、别的反馈、读了或改了的定义(pattern 名或特征名);
- general:为真表示推出了一条通用的读法(不只管这一处);
- days:这句读法判下的日子 [{symbol, date, value, feedback?}],value 是 upheld(这天带着那个毛病、不该买)/ cleared
  (不带、可以买);带 feedback(他的反馈编号)时说的是那条反馈的毛病,不带说的是这天整体该不该买。

「不对」存在哪(页面写进标注,会话只读)
--------------------------------------
页面上点 wrong 存成一条回答记录(store.py「回答记录」,spec D14):{id, pattern, question: <说明编号>, value: wrong}。
说明编号就是这条说明的「题号」:一条说明只留一个「不对」(同一道题只留一个作答的那条规矩照管),撤回「不对」= 删掉
这条记录。这种回答记录不是哪道题的作答(questions.answers 跳过它),只由这里的 wrong_marks 读。

给读的人的取法
- read(rounds_dir, pattern=None) → Reading(notes 还贴着的说明,按 pattern、写的时刻、编号排;revoked 已撤回的
  [(说明, 撤回记录)];problems 读不出的文件);
- facts(read_result, ledger, rounds_dir, pattern) → Facts:判法要的他标过的东西、账本、题与作答、同 pattern 的说明;
- decide(draft, facts) → Decision(outcome skip / write / ask,reasons 每条一句给会话看的理由);
- write(rounds_dir, pattern, draft, facts, machine=...) → 写下的说明;不是 write 的判定 → Refused;
- wrong_marks(read_result) → {(pattern, 说明编号): Mark}:他点了「不对」的;
- to_revoke(reading, marks, pattern=None) → [(说明, Mark)]:点了不对、还没撤回的(下一轮开头照它撤回);
- revoke(rounds_dir, pattern, 说明编号, machine=..., reply=… 或 quote=…, round=None) → 写下的撤回记录。
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Mapping, Optional, Sequence

from path2_web.annotation import internal_words
from path2_web.config import MACHINE_PATTERN
from path2_web.data import TRAIN_END, check_symbol

SCHEMA = 1
DIR_NAME = "read_as"
SUFFIX = ".json"
REVOKED_SUFFIX = ".revoked.json"
WRONG = "wrong"                                   # 回答记录的 value:他点了「不对」
SKIP, WRITE, ASK = "skip", "write", "ask"         # 判定
UPHELD, CLEARED = "upheld", "cleared"
DAY_VALUES = (UPHELD, CLEARED)
_LISTS = ("readings", "conditions", "stocks", "other_feedback", "definitions")
_REQUIRED = ("schema", "id", "pattern", "created", "machine", "round", "read", "change")
_OPTIONAL = ("question", "feedback") + _LISTS + ("general", "days")
_ID_RE = re.compile(rf"x-({MACHINE_PATTERN})-([1-9]\d*)")
_FILE_RE = re.compile(rf"(\d{{4}}-\d{{2}}-\d{{2}})-(x-{MACHINE_PATTERN}-[1-9]\d*)\.json")
_REVOKED_RE = re.compile(rf"(\d{{4}}-\d{{2}}-\d{{2}})-(x-{MACHINE_PATTERN}-[1-9]\d*)\.revoked\.json")
_QID_RE = re.compile(rf"q-{MACHINE_PATTERN}-[1-9]\d*")
_FID_RE = re.compile(rf"f-{MACHINE_PATTERN}-[1-9]\d*")
_REC_RE = re.compile(rf"[fs]-{MACHINE_PATTERN}-[1-9]\d*")
_LINE_RE = re.compile(rf"([fs]-{MACHINE_PATTERN}-[1-9]\d*)/([1-9]\d*)")
_DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")
_ROUND_RE = re.compile(r"\d{4}-\d{2}-\d{2}-[1-9]\d*")
_TIME_RE = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z")
_REVOKED_KEYS = (("schema", "read_as", "pattern", "at", "machine"), ("round", "reply", "quote"))


class Refused(Exception):
    """不写:reasons 是每一条原因(给会话看)。"""

    def __init__(self, reasons: list[str]):
        super().__init__(";".join(reasons))
        self.reasons = reasons


@dataclass
class Reading:
    """读一遍说明:notes 还贴着的(没有撤回记录的);revoked 已撤回的 [(说明, 撤回记录)];unreadable 读不出的文件
    [(位置, 原因)]。"""
    notes: list[dict] = field(default_factory=list)
    revoked: list[tuple[dict, dict]] = field(default_factory=list)
    unreadable: list[tuple[str, str]] = field(default_factory=list)

    @property
    def problems(self) -> list[str]:
        return [f"{where}：{why}" for where, why in self.unreadable]


@dataclass(frozen=True)
class Decision:
    """判定:outcome 是 skip / write / ask;reasons 每条一句(skip:为什么能省;write:多推了哪几步;ask:对不上哪里)。"""
    outcome: str
    reasons: tuple


@dataclass(frozen=True)
class Mark:
    """他点的一个「不对」:record 是那条回答记录的编号,at(UTC 到秒)、machine 取写它的那条操作。"""
    record: str
    at: str
    machine: str


@dataclass
class Facts:
    """判法要的东西(facts() 从标注、账本、轮次目录读出;测试可直接造)。
    - feedback:这个 pattern 他的反馈 {编号: 反馈(带 symbol)}(store.own_feedback:picked 与答「不是」的作答);
    - samples:这个 pattern 的样本 {编号: 样本(带 symbol)};blind:盲看标记 [反馈(带 symbol)];
    - questions:这个 pattern 的题 {题号: 题}(还摆着的、答了的、已结束的都在);answers:{题号: questions.Answer};
    - said_days:他说过的逐天 {(反馈编号, 日期): upheld / cleared}(账本里他说的与页面上的取晚的);
    - conditions、readings:账本 by_session 里的条件与读法;
    - notes:同一个 pattern 还贴着的说明;
    - node_names:这个 pattern 的 app 的 node 名(查内部词时放过)。"""
    pattern: str
    feedback: dict = field(default_factory=dict)
    samples: dict = field(default_factory=dict)
    blind: list = field(default_factory=list)
    questions: dict = field(default_factory=dict)
    answers: dict = field(default_factory=dict)
    said_days: dict = field(default_factory=dict)
    conditions: dict = field(default_factory=dict)
    readings: dict = field(default_factory=dict)
    notes: list = field(default_factory=list)
    node_names: tuple = ()


# ---------------------------------------------------------------- 位置与读

def note_dir(rounds_dir: Path, pattern: str) -> Path:
    """一个 pattern 的说明目录。"""
    return Path(rounds_dir) / pattern / DIR_NAME


def read(rounds_dir: Path, pattern: Optional[str] = None) -> Reading:
    """读说明:给了 pattern 只读它的,否则读轮次目录下每个 pattern 的(下划线、点打头的目录不是 pattern)。"""
    out = Reading()
    root = Path(rounds_dir)
    if pattern is not None:
        dirs = [note_dir(root, pattern)]
    else:
        dirs = [d / DIR_NAME for d in sorted(root.iterdir()) if d.is_dir() and not d.name.startswith(("_", "."))] \
            if root.is_dir() else []
    found, ends = [], {}
    for folder in dirs:
        if not folder.is_dir():
            continue
        pat = folder.parent.name
        for f in sorted(folder.iterdir()):
            if f.name.startswith(".") or not f.is_file():
                continue
            where = f"{pat}/{DIR_NAME}/{f.name}"
            rm, m = _REVOKED_RE.fullmatch(f.name), _FILE_RE.fullmatch(f.name)
            if rm is None and m is None:
                out.unreadable.append((where, "文件名不是「日期-编号.json」或「日期-编号.revoked.json」"))
                continue
            try:
                doc = json.loads(f.read_text(encoding="utf-8"))
            except (OSError, ValueError) as e:
                out.unreadable.append((where, f"读不出（{e}）"))
                continue
            if rm is not None:
                why = revoked_problems(doc) if isinstance(doc, dict) else ["不是对象"]
                if not why and (doc["read_as"] != rm.group(2) or doc["pattern"] != pat):
                    why = ["文件名里的编号或所在的 pattern 目录与内容不一致"]
                if why:
                    out.unreadable.append((where, "；".join(why)))
                else:
                    ends.setdefault((pat, doc["read_as"]), []).append(doc)
                continue
            why = problems(doc) if isinstance(doc, dict) else ["不是对象"]
            if not why and (doc["id"] != m.group(2) or doc["pattern"] != pat):
                why = ["文件名里的编号或所在的 pattern 目录与内容不一致"]
            if why:
                out.unreadable.append((where, "；".join(why)))
            else:
                found.append(doc)
    found.sort(key=lambda n: (n["pattern"], n["created"], _seq(n["id"])))
    for n in found:
        rec = ends.get((n["pattern"], n["id"]))
        if rec:
            out.revoked.append((n, min(rec, key=lambda r: r["at"])))
        else:
            out.notes.append(n)
    return out


def problems(n: Mapping, *, check_id: bool = True) -> list[str]:
    """一条说明的字段合不合格(模块说明「一条说明的字段」),返回问题描述(合格为空)。只查形状,不查它说得对不对。"""
    if n.get("schema") != SCHEMA:
        return [f"格式版本是 {n.get('schema')!r},这份代码只认 {SCHEMA}(另一台机器的代码更新?先更新这台)"]
    missing = [k for k in _REQUIRED if k not in n]
    extra = sorted(set(n) - set(_REQUIRED) - set(_OPTIONAL))
    if missing or extra:
        return [f"缺少 {missing},多出 {extra}"]
    out = []
    if check_id and not (isinstance(n["id"], str) and _ID_RE.fullmatch(n["id"])):
        out.append(f"编号应为 x-<机器名>-<序号>,实为 {n['id']!r}")
    if not isinstance(n["machine"], str) or not re.fullmatch(MACHINE_PATTERN, n["machine"]):
        out.append(f"machine 不合格:{n['machine']!r}")
    if not isinstance(n["created"], str) or not _TIME_RE.fullmatch(n["created"]):
        out.append(f"created 应为 YYYY-MM-DDTHH:MM:SSZ,实为 {n['created']!r}")
    return out + draft_problems(n)


def draft_problems(d: Mapping) -> list[str]:
    """会话给的那部分(贴在哪、读成什么、改成什么、碰到什么、判下的日子)的形状。"""
    out = []
    if not (isinstance(d.get("round"), str) and _ROUND_RE.fullmatch(d["round"])):
        out.append(f"round 应为 round 文件名去掉 .json(YYYY-MM-DD-n),实为 {d.get('round')!r}")
    if ("question" in d) == ("feedback" in d):
        out.append("question(贴在哪道题旁)与 feedback(贴在哪条反馈旁)恰好带一个")
    elif "question" in d and not (isinstance(d["question"], str) and _QID_RE.fullmatch(d["question"])):
        out.append(f"question 应为题号 q-<机器名>-<序号>,实为 {d['question']!r}")
    elif "feedback" in d and not (isinstance(d["feedback"], str) and _FID_RE.fullmatch(d["feedback"])):
        out.append(f"feedback 应为反馈编号 f-<机器名>-<序号>,实为 {d['feedback']!r}")
    for key in ("read", "change"):
        if not (isinstance(d.get(key), str) and d[key].strip()):
            out.append(f"{key} 应为非空字符串")
    for key in _LISTS:
        v = d.get(key)
        if key in d and not (isinstance(v, list) and v and all(isinstance(x, str) and x.strip() for x in v)
                             and len(set(v)) == len(v)):
            out.append(f"{key} 应为不重复的非空字符串列表,没有就不带这个键")
    for x in d.get("readings") or ():
        if isinstance(x, str) and not _LINE_RE.fullmatch(x):
            out.append(f"readings 里的 {x!r} 应为 <记录编号>/<行号>")
    for x in d.get("other_feedback") or ():
        if isinstance(x, str) and not _FID_RE.fullmatch(x):
            out.append(f"other_feedback 里的 {x!r} 应为反馈编号")
    for x in d.get("stocks") or ():
        if isinstance(x, str):
            try:
                check_symbol(x)
            except ValueError as e:
                out.append(str(e))
    if "general" in d and d["general"] is not True:
        out.append("general 只存 true,没有就不带这个键")
    days = d.get("days")
    if "days" in d:
        if not (isinstance(days, list) and days and all(isinstance(x, dict) for x in days)):
            out.append("days 应为非空数组,每天一个对象 {symbol, date, value, feedback?}")
        else:
            for i, x in enumerate(days, 1):
                out += [f"days 第 {i} 天:{w}" for w in _day_problems(x)]
    return out


def _day_problems(x: Mapping) -> list[str]:
    out = []
    if set(x) - {"symbol", "date", "value", "feedback"} or not {"symbol", "date", "value"} <= set(x):
        return ["应为 {symbol, date, value, feedback?}"]
    try:
        check_symbol(x["symbol"])
    except (ValueError, TypeError) as e:
        out.append(str(e))
    if not (isinstance(x["date"], str) and _DATE_RE.fullmatch(x["date"])):
        out.append(f"date 应为 YYYY-MM-DD,实为 {x['date']!r}")
    elif x["date"] > TRAIN_END:
        out.append(f"date {x['date']} 晚于训练段末日 {TRAIN_END}")
    if x["value"] not in DAY_VALUES:
        out.append(f"value 应为 {' / '.join(DAY_VALUES)},实为 {x['value']!r}")
    if "feedback" in x and not (isinstance(x["feedback"], str) and _FID_RE.fullmatch(x["feedback"])):
        out.append(f"feedback 应为反馈编号,实为 {x['feedback']!r}")
    return out


def revoked_problems(r: Mapping) -> list[str]:
    """一条撤回记录的字段:{schema, read_as, pattern, at, machine, round?, reply | quote}。"""
    if r.get("schema") != SCHEMA:
        return [f"格式版本是 {r.get('schema')!r},这份代码只认 {SCHEMA}(另一台机器的代码更新?先更新这台)"]
    required, optional = _REVOKED_KEYS
    missing = [k for k in required if k not in r]
    extra = sorted(set(r) - set(required) - set(optional))
    if missing or extra:
        return [f"缺少 {missing},多出 {extra}"]
    out = []
    if not (isinstance(r["read_as"], str) and _ID_RE.fullmatch(r["read_as"])):
        out.append(f"read_as 应为说明编号,实为 {r['read_as']!r}")
    if not (isinstance(r["at"], str) and _TIME_RE.fullmatch(r["at"])):
        out.append(f"at 应为 YYYY-MM-DDTHH:MM:SSZ,实为 {r['at']!r}")
    if "round" in r and not (isinstance(r["round"], str) and _ROUND_RE.fullmatch(r["round"])):
        out.append(f"round 应为 YYYY-MM-DD-n,实为 {r['round']!r}")
    if ("reply" in r) == ("quote" in r):
        out.append("撤回的依据:reply(他点的「不对」那条记录)与 quote(他在对话里的原话)恰好带一个")
    elif any(k in r and not (isinstance(r[k], str) and r[k].strip()) for k in ("reply", "quote")):
        out.append("reply、quote 应为非空字符串")
    return out


# ---------------------------------------------------------------- 判法要的东西

def facts(read_result: Mapping, ledger, rounds_dir: Path, pattern: str, node_names: Sequence[str] = ()) -> Facts:
    """从标注(store.read_annotations 的结果)、账本(ledger.Ledger)、轮次目录读出判法要的东西;node_names 是这个
    pattern 的 app 的 node 名(没有 app 为空)。"""
    from path2_web.annotation import ledger as L
    from path2_web.annotation import questions as Q
    from path2_web.annotation.store import blind_mark, own_feedback
    state = read_result["state"]
    fb, samples, blind = {}, {}, []
    for c in state["charts"]:
        for s in c["samples"]:
            if s["pattern"] == pattern:
                samples[s["id"]] = {**s, "symbol": c["symbol"]}
        for f in c.get("feedback", []):
            if f["pattern"] != pattern:
                continue
            rec = {**f, "symbol": c["symbol"]}
            if own_feedback(f):
                fb[f["id"]] = rec
            elif blind_mark(f):
                blind.append(rec)
    qr = Q.read(rounds_dir, pattern)
    every = list(qr.questions) + [q for q, _e in getattr(qr, "ended", ())]
    qs = {q["id"]: q for q in every}
    ans = {qid: a for (pat, qid), a in Q.answers(read_result, every).items() if pat == pattern}
    values = L.now(ledger.session, L.page_values(read_result, pattern))
    said = {(fid, d): v for fid, vs in L.user_verdicts(values).items() for v in DAY_VALUES for d in vs[v]}
    bs = ledger.by_session
    return Facts(pattern=pattern, feedback=fb, samples=samples, blind=blind, questions=qs, answers=ans,
                 said_days=said, conditions=dict(bs.get("conditions") or {}), readings=dict(bs.get("readings") or {}),
                 notes=read(rounds_dir, pattern).notes, node_names=tuple(node_names))


# ---------------------------------------------------------------- 判法

def decide(d: Mapping, f: Facts, *, recorded: bool = False) -> Decision:
    """判一句说明写不写(模块说明「为什么有它」)。d 是会话给的那部分(draft_problems 合格的);recorded 为真时(写的
    时候)指着的读法与条件必须已在账本里、读法的值也拿来比。形状不对、指着的东西不在 → Refused。"""
    why = draft_problems(d) + _pointer_problems(d, f, recorded)
    if why:
        raise Refused(why)
    clash = day_conflicts(d, f) + same_feedback_conflicts(d, f)
    if clash:
        return Decision(ASK, tuple(clash))
    beyond = extra_steps(d, f, recorded=recorded)
    if beyond:
        return Decision(WRITE, tuple(beyond))
    return Decision(SKIP, ("恰好复述他点的那个选项的原文，只在这道题那一处，没有多推",))


def _pointer_problems(d: Mapping, f: Facts, recorded: bool) -> list[str]:
    """贴的地方在不在;写的时候,指着的账本读法与条件在不在。"""
    out = []
    if "question" in d and d["question"] not in f.questions:
        out.append(f"这个 pattern 的轮次目录里没有题 {d['question']}")
    if "feedback" in d and d["feedback"] not in f.feedback:
        out.append(f"{d['feedback']} 不是他在这个 pattern 上的反馈")
    for x in d.get("days") or ():
        if "feedback" in x and x["feedback"] not in f.feedback:
            out.append(f"days 里 {x['symbol']} {x['date']} 的 {x['feedback']} 不是他在这个 pattern 上的反馈")
    for x in d.get("other_feedback") or ():
        if x not in f.feedback:
            out.append(f"other_feedback 里的 {x} 不是他在这个 pattern 上的反馈")
    if recorded:
        out += [f"账本里没有 {k} 的读法:先记读法(ledger.py reading),再写说明" for k in d.get("readings") or ()
                if k not in f.readings]
        out += [f"账本里没有条件 {k}:先记条件(ledger.py cond),再写说明" for k in d.get("conditions") or ()
                if k not in f.conditions]
    return out


def place_of(d: Mapping, f: Facts) -> tuple[set, set, set]:
    """那一处:(股票, 他的记录编号, (股票, 日期))。贴在题上:题贴着的图那只股票、那一天,图上他标的反馈(那天落在
    反馈的起止里)与样本(样本日就是那天),以及答「不是」时带出的那条反馈;贴在反馈上:那条反馈的股票与它本身。"""
    if "feedback" in d:
        fb = f.feedback[d["feedback"]]
        return {fb["symbol"]}, {d["feedback"]}, set()
    q = f.questions[d["question"]]
    if "symbol" not in q:
        return set(), set(), set()
    sym, day = q["symbol"], q["date"]
    recs = {i for i, x in f.feedback.items() if x["symbol"] == sym and x["start"] <= day <= x["end"]}
    recs |= {i for i, s in f.samples.items() if s["symbol"] == sym and s["date"] == day}
    a = f.answers.get(d["question"])
    if a is not None and a.kind == "feedback":
        recs.add(a.record)
    return {sym}, recs, {(sym, day)}


def reach(d: Mapping, f: Facts) -> tuple[set, set, set, bool]:
    """这句碰到的:(股票, 他的记录编号, 定义, 是否通用)。记录:贴着的反馈、读法所在的记录、条件 from 与 lines 引到的、
    会话另报的反馈、判下的日子说的反馈;股票:这些记录所在的、会话另报的、判下的日子的;定义:条件 reads 读的定义
    (pattern 定义写「pattern」、特征写编号)、sources 出自的特征、会话另报的。"""
    recs = set()
    if "feedback" in d:
        recs.add(d["feedback"])
    recs |= {k.split("/")[0] for k in d.get("readings") or ()}
    defs = set(d.get("definitions") or ())
    for key in d.get("conditions") or ():
        c = f.conditions.get(key) or {}
        recs |= {x for x in c.get("from") or () if _REC_RE.fullmatch(str(x))}
        recs |= {str(x).split("/")[0] for x in c.get("lines") or ()}
        for r in c.get("reads") or ():
            defs.add(f"pattern 定义「{r['pattern']}」" if "pattern" in r else f"特征 {r.get('feature')}")
        defs |= {f"特征 {s}" for s in c.get("sources") or ()}
    recs |= set(d.get("other_feedback") or ())
    recs |= {x["feedback"] for x in d.get("days") or () if "feedback" in x}
    stocks = set(d.get("stocks") or ()) | {x["symbol"] for x in d.get("days") or ()}
    for r in recs:
        rec = f.feedback.get(r) or f.samples.get(r)
        if rec is not None:
            stocks.add(rec["symbol"])
    return stocks, recs, defs, d.get("general") is True


def extra_steps(d: Mapping, f: Facts, *, recorded: bool = False) -> list[str]:
    """多推了哪几步(空 = 恰好复述他点的选项、恰在那一处,能省)。"""
    out = []
    a = f.answers.get(d["question"]) if "question" in d else None
    if "feedback" in d:
        out.append("贴在反馈上：没有他点的选项可复述，这句是读他写的话")
    elif a is None:
        out.append("这道题他还没答")
    elif a.value != "choice" or a.option_text is None:
        out.append("他没点选择题的选项（该不该买的答法、附的话、起草题都不是选项原文）")
    else:
        if _norm(d["read"]) != _norm(a.option_text):
            out.append("「读成」的这句不是他点的那个选项的原文")
        if recorded:
            out += [f"账本里 {k} 记的读法不是他点的那个选项的原文" for k in d.get("readings") or ()
                    if _norm(str(f.readings[k].get("text", ""))) != _norm(a.option_text)]
    stocks, recs, defs, general = reach(d, f)
    p_stocks, p_recs, p_days = place_of(d, f)
    if stocks - p_stocks:
        out.append(f"碰到别的股票：{'、'.join(sorted(stocks - p_stocks))}")
    if recs - p_recs:
        out.append(f"碰到别的反馈或样本（条件的出处也算）：{'、'.join(sorted(recs - p_recs))}")
    if defs:
        out.append(f"碰到定义：{'、'.join(sorted(defs))}")
    if general:
        out.append("推出了一条通用的读法")
    days = {(x["symbol"], x["date"]) for x in d.get("days") or ()}
    if days - p_days:
        out.append("判下了题问的那天以外的日子：" + "、".join(f"{s} {t}" for s, t in sorted(days - p_days)))
    return out


def day_conflicts(d: Mapping, f: Facts) -> list[str]:
    """新读法和他自己标过的日子对不上(模块说明「问」第一种):days 里每一天对他放的样本、他答的「该不该买」、盲看
    标记、他标的反馈那段、他说过的这天还算 / 不算。"""
    out = []
    buys = {(q["symbol"], q["date"]): f.answers[qid].value for qid, q in f.questions.items()
            if q.get("type") == "buy" and qid in f.answers and f.answers[qid].value in ("yes", "no")}
    for x in d.get("days") or ():
        sym, day, value, fid = x["symbol"], x["date"], x["value"], x.get("feedback")
        at = f"{sym} {day}"
        judged = {s["judgment"] for s in f.samples.values() if s["symbol"] == sym and s["date"] == day}
        marks = {b.get("answer") for b in f.blind if b["symbol"] == sym and b["start"] <= day <= b["end"]}
        said = f.said_days.get((fid, day)) if fid else None
        if value == UPHELD:
            if "pos" in judged:
                out.append(f"{at}：读成不该买，他在这天放了正样本")
            if buys.get((sym, day)) == "yes":
                out.append(f"{at}：读成不该买，他答过这天该买")
            if "pos" in marks:
                out.append(f"{at}：读成不该买，他盲看时标了这天该买")
            if said == CLEARED:
                out.append(f"{at}：读成还带 {fid} 的毛病，他说过这天不算")
        else:
            if said == UPHELD:
                out.append(f"{at}：读成不带 {fid} 的毛病，他说过这天还算")
            spans = [fid] if fid else [i for i, fb in f.feedback.items() if fb["symbol"] == sym]
            for i in spans:
                fb = f.feedback[i]
                if fb["symbol"] == sym and fb["start"] <= day <= fb["end"]:
                    out.append(f"{at}：读成不带毛病，这天落在他标的反馈 {i} 那段里")
            if not fid:
                if "neg" in judged:
                    out.append(f"{at}：读成可以买，他在这天放了负样本")
                if buys.get((sym, day)) == "no":
                    out.append(f"{at}：读成可以买，他答过这天不该买")
                if "neg" in marks:
                    out.append(f"{at}：读成可以买，他盲看时标了这天不该买")
    return out


def same_feedback_conflicts(d: Mapping, f: Facts) -> list[str]:
    """同一条反馈上两句处理互相打架(模块说明「问」第二种):同一轮里贴着、碰到同一条反馈的另一条说明,指着同一行
    读法却读成别的,或把同一天判成相反。"""
    out = []
    mine = _feedback_of(d, f)
    readings = set(d.get("readings") or ())
    days = {(x["symbol"], x["date"], x.get("feedback")): x["value"] for x in d.get("days") or ()}
    for n in f.notes:
        if n["round"] != d["round"] or n.get("id") == d.get("id"):
            continue
        shared = mine & _feedback_of(n, f)
        if not shared:
            continue
        for k in sorted(readings & set(n.get("readings") or ())):
            if _norm(n["read"]) != _norm(d["read"]):
                out.append(f"{k}：这一轮另一句说明读成「{n['read']}」，这句读成「{d['read']}」")
        for x in n.get("days") or ():
            v = days.get((x["symbol"], x["date"], x.get("feedback")))
            if v is not None and v != x["value"]:
                out.append(f"{x['symbol']} {x['date']}：这一轮另一句说明判成 {x['value']}，这句判成 {v}")
    return out


def _feedback_of(d: Mapping, f: Facts) -> set:
    """一句说明碰到的他的反馈(reach 的记录里是反馈的)。"""
    return {r for r in reach(d, f)[1] if r in f.feedback}


# ---------------------------------------------------------------- 写

def write(rounds_dir: Path, pattern: str, draft: Mapping, f: Facts, *, machine: str,
          root: Optional[Path] = None, now: Optional[dt.datetime] = None) -> dict:
    """写一条说明:先按写的时候的账本判(decide(recorded=True)),是 write 才写;skip、ask、形状不对、read 与 change 里
    查到内部词 → Refused(全部原因一起报,一个文件也不写)。返回写下的说明。root 是查内部词用的仓库根(测试用)。"""
    if not re.fullmatch(MACHINE_PATTERN, machine or ""):
        raise ValueError(f"机器名不合格:{machine!r}")
    for key in ("schema", "id", "pattern", "created", "machine"):
        if key in draft:
            raise Refused([f"{key} 由写说明的脚本填,不用给"])
    dec = decide(draft, f, recorded=True)
    if dec.outcome == ASK:
        raise Refused(["改成题，不写成说明：" + "；".join(dec.reasons)])
    if dec.outcome == SKIP:
        raise Refused(["省掉，不写：" + "；".join(dec.reasons)])
    words = internal_words.find(f"{draft['read']}\n{draft['change']}", f.node_names, root=root)
    if words:
        raise Refused([internal_words.describe(words)])
    t = (now or dt.datetime.now(dt.timezone.utc)).astimezone(dt.timezone.utc).replace(microsecond=0)
    entry = {"schema": SCHEMA, "id": "", "pattern": pattern, "created": t.strftime("%Y-%m-%dT%H:%M:%SZ"),
             "machine": machine, **draft}
    folder = note_dir(rounds_dir, pattern)
    folder.mkdir(parents=True, exist_ok=True)
    day = (now or dt.datetime.now(dt.timezone.utc)).astimezone().date().isoformat()     # 本机日期
    n = 1 + max((int(m.group(2)) for p in folder.iterdir()
                 if (fm := _FILE_RE.fullmatch(p.name)) and (m := _ID_RE.fullmatch(fm.group(2)))
                 and m.group(1) == machine), default=0)
    for _ in range(1000):
        entry["id"] = f"x-{machine}-{n}"
        path = folder / f"{day}-{entry['id']}{SUFFIX}"
        if _link(folder, path, _ordered(entry)):
            return _ordered(entry)
        n += 1
    raise RuntimeError("连着 1000 个编号都被占了")


def wrong_marks(read_result: Mapping) -> dict:
    """他点的「不对」{(pattern, 说明编号): Mark}(回答记录里 value 为 wrong 的;两台各点一次的取早的)。"""
    from path2_web.annotation.questions import written
    out: dict = {}
    for r in read_result["state"].get("replies", []):
        if r["value"] != WRONG:
            continue
        at, machine = written(read_result["revs"]["reply"][r["id"]])
        key = (r["pattern"], r["question"])
        if key not in out or (at, r["id"]) < (out[key].at, out[key].record):
            out[key] = Mark(r["id"], at, machine)
    return out


def to_revoke(reading: Reading, marks: Mapping, pattern: Optional[str] = None) -> list[tuple[dict, Mark]]:
    """他点了「不对」、还没撤回的说明 [(说明, Mark)],按说明的先后。"""
    return [(n, marks[(n["pattern"], n["id"])]) for n in reading.notes
            if (pattern is None or n["pattern"] == pattern) and (n["pattern"], n["id"]) in marks]


def revoke(rounds_dir: Path, pattern: str, nid: str, *, machine: str, reply: Optional[str] = None,
           quote: Optional[str] = None, round: Optional[str] = None,
           now: Optional[dt.datetime] = None) -> dict:
    """写撤回记录:会话已照他的「不对」(reply 是那条记录的编号)或他在对话里的原话(quote)把这一处改回去之后写。
    说明不在、已撤回、字段不合格 → Refused。"""
    if not re.fullmatch(MACHINE_PATTERN, machine or ""):
        raise ValueError(f"机器名不合格:{machine!r}")
    reading = read(rounds_dir, pattern)
    if nid not in {n["id"] for n in reading.notes}:
        done = [r for n, r in reading.revoked if n["id"] == nid]
        raise Refused([f"说明 {nid} 已经撤回过（{done[0]['at']}）" if done
                       else f"pattern {pattern} 里没有还贴着的说明 {nid}"])
    t = (now or dt.datetime.now(dt.timezone.utc)).astimezone(dt.timezone.utc).replace(microsecond=0)
    entry = {"schema": SCHEMA, "read_as": nid, "pattern": pattern, "at": t.strftime("%Y-%m-%dT%H:%M:%SZ"),
             "machine": machine}
    if round is not None:
        entry["round"] = round
    if reply is not None:
        entry["reply"] = reply
    if quote is not None:
        entry["quote"] = quote
    why = revoked_problems(entry)
    if why:
        raise Refused(why)
    folder = note_dir(rounds_dir, pattern)
    day = (now or dt.datetime.now(dt.timezone.utc)).astimezone().date().isoformat()
    path = folder / f"{day}-{nid}{REVOKED_SUFFIX}"
    if not _link(folder, path, entry):
        raise Refused([f"{path.name} 已存在:这条说明今天已经撤回过"])
    return entry


# ---------------------------------------------------------------- 内部

def _link(folder: Path, path: Path, doc: Mapping) -> bool:
    """先写隐藏的临时文件,再硬链接成正式名;正式名已存在为 False(绝不覆盖)。"""
    tmp = folder / f".{path.name}.{os.getpid()}.tmp"
    tmp.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    try:
        os.link(tmp, path)
        return True
    except FileExistsError:
        return False
    finally:
        tmp.unlink()


def _norm(s: str) -> str:
    """比原文时只去掉首尾空白与连着的空白差别。"""
    return " ".join(s.split())


def _seq(nid: str) -> tuple:
    m = _ID_RE.fullmatch(nid)
    return (int(m.group(2)), m.group(1)) if m else (0, nid)


def _ordered(n: Mapping) -> dict:
    keys = _REQUIRED[:6] + ("question", "feedback", "read", "change") + _LISTS + ("general", "days")
    return {k: n[k] for k in keys if k in n}

