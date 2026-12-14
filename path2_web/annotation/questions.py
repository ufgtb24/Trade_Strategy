"""题与回答:annotation-round 摆到页面上答题那一块里的题,和用户在页面上点的回答怎么读回来。

题放在哪(只经会话侧脚本写,后端只读投影给页面)
------------------------------------------------
- 轮次目录 `<轮次目录>/<pattern>/questions/` 下一题一个文件 `<YYYY-MM-DD>-<题号>.json`(日期是摆题那天的本机日期)。
  轮次目录(缺省 outputs/annotation_rounds,后端的配置键 rounds_dir)随 Syncthing 在两台机器间同步、不进 git,
  两台都看得到。题按 pattern 存、不挂在某一轮的 round 文件里:题跨轮常驻,没答的一直摆着,换一轮照旧在;
  哪一轮摆的记在 round 里。
- 放子目录而不放在 `<pattern>/` 这一层:那一层的 `*.json` 是 round 文件,读各轮的代码按它扫。文件名以日期打头,
  重放(.claude/skills/annotation-round/scripts/replay.py)照「子目录里日期不晚于那一轮的文件」把它们拷进副本。
- 题号 `q-<机器名>-<n>`:n 接在这个 pattern 里这台机器已有的最大号之后;两台机器同步前各自摆题,号带机器名不会撞。
  新题先写隐藏的临时文件,再硬链接成正式名;正式名已存在(同一台机器同时摆两题)就换下一个号,绝不覆盖。
- 页面、会话、重放共用这个格式(spec「agent 默认」D15,接口):改它要先问用户。

一道题的字段
    {schema, id, pattern, type, created, machine, rank, round?, text?,   # 各题型共有
     symbol, date, unannotated, about?, recommendation?}                  # type 为 buy(该不该买)的
- schema:格式版本(SCHEMA);type:题型,现在只有 buy,以后的题型往 TYPES 里加,并加它自己的字段;
- created:摆题时刻(UTC,到秒);machine:摆题的机器;rank:要紧程度,1 最要紧,页面按 (rank, created, 题号) 排,
  前几道摆开、其余折起(挡着别的事的、会动他东西的、碰到他正样本的给小的数,逐天题给大的);
- round:哪一轮摆的(round 文件名去掉 .json,如 2026-12-14-1),两轮之间摆的不带;text:题干补一句(可选,比如
  「新一版在这天新买了」),不写工具哪次改过;
- buy:问 symbol 这只股票 date 这天该不该买,date 是 app 的一个买点日(页面打开 compare、当前日竖线停在这天)。
  unannotated 为真表示这是他没标过的买点(从没标过的股票里抽的):不带推荐(防推荐等于替他在自己的话里挑一句),
  题面只给哪只、哪天、那一根;about 是题问的那个毛病(可选,一句白话,如「阶跃放量够不够」),带了它页面上多一个
  「不是这个毛病、是别的毛病」(other);recommendation 是推荐的答法 yes / no(可选,没标过的买点不许带)。
- 读的时候(read):格式版本比这份代码新、题型这份代码不认识、字段不对的文件逐个报进 problems,不妨碍读其余题:
  另一台机器的新代码摆了新题型,这台旧代码不会把它当成认识的题读错。

回答存在哪(页面写进标注,会话只读)
----------------------------------
页面上点的回答经 path2_web/annotation/store.py 写进标注(格式见那里「题带出的作答」「回答记录」;spec「agent 默认」
D14,接口):
- 答「是 / 不是」(yes / no):一条反馈这种记录,source 为 asked、question 为题号、answer 为 pos / neg;答「不是」的
  target 是他点的 point(这一天)或 family(这一族),附的一句是 note,点了「不是这个毛病、是别的」的带 other;
  这条在侧栏里显示成反馈,他能照常改;
- 「不问了 / 先放着」(drop / later):一条回答记录(kind reply),value 为 drop / later,附的一句是 note;
- 时刻与机器名不另存,取写它的那条操作(revs 里的引用 `<机器名>-<时刻>-<序号>#<第几条>`):时刻是那一批的时间戳
  (写入时取当前时刻与目录里已有最晚时刻 +1 毫秒中较晚的,正常就是墙钟),读回时截到秒。他后来在侧栏里改了那条
  反馈,时刻就是最后一次改的时刻:比先后(spec §2.2「取晚的」)要的正是他最后一次说的;
- 一道题只留一个现在的作答(store 的 question_answered);两台机器同步前各答一次的,answers 取时刻晚的那条,
  另一条列在 also 里。

给读的人的取法
- read(rounds_dir, pattern=None):读题(一个 pattern 或全部),返回 Reading(questions 按 pattern、rank、created、
  题号排,problems 是读不出的文件);
- answers(read_result):每道题现在的作答 {(pattern, 题号): Answer};read_result 是 store.read_annotations 的结果;
- unanswered(questions, answers):还没答的题(页面上摆着的就是它们);
- place(rounds_dir, pattern, question, machine=...):摆一道题(只给会话侧脚本用),返回写下的题;不合格 → Refused。
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Mapping, Optional

from path2_web.config import MACHINE_PATTERN
from path2_web.data import TRAIN_END, check_symbol

SCHEMA = 1
DIR_NAME = "questions"
SUFFIX = ".json"
TYPES = ("buy",)
BUY_ANSWERS = ("yes", "no")                    # 推荐的答法、回答的取值(该不该买)
_COMMON_KEYS = (("schema", "id", "pattern", "type", "created", "machine", "rank"), ("round", "text"))
_TYPE_KEYS = {"buy": (("symbol", "date", "unannotated"), ("about", "recommendation"))}
_ID_RE = re.compile(rf"q-({MACHINE_PATTERN})-([1-9]\d*)")
_FILE_RE = re.compile(rf"(\d{{4}}-\d{{2}}-\d{{2}})-(q-{MACHINE_PATTERN}-[1-9]\d*)\.json")
_DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")
_REF_RE = re.compile(rf"({MACHINE_PATTERN})-(\d{{8}}T\d{{6}})\.\d{{3}}Z-[1-9]\d*#\d+")


class Refused(Exception):
    """不摆:reasons 是每一条原因。"""

    def __init__(self, reasons: list[str]):
        super().__init__(";".join(reasons))
        self.reasons = reasons


@dataclass
class Reading:
    """读一遍题:questions 已排好;unreadable 是读不出的文件 [(位置, 原因)],原因是逐字段的形状原话(只有中文)。"""
    questions: list[dict] = field(default_factory=list)
    unreadable: list[tuple[str, str]] = field(default_factory=list)

    @property
    def problems(self) -> list[str]:
        """读不出的文件,每条「位置：原因」。"""
        return [f"{where}：{why}" for where, why in self.unreadable]


@dataclass(frozen=True)
class Answer:
    """一道题现在的作答。value:yes / no(题带出的作答)或 drop / later(回答记录);record 是那条记录的编号;
    kind:feedback / reply;scope:答 no 的范围 point / family(他后来拖成 range 的就是 range),其余为 None;
    other:答 no 时点了「不是这个毛病、是别的」;note:他附的一句(没附为 None);symbol、start、end:题带出的作答
    那条反馈的股票与起止;at:写它的时刻(UTC,到秒,如 2026-12-14T10:20:30Z);machine:写它的机器;also:同一道题
    另有的作答编号(两台机器同步前各答一次时才有)。"""
    value: str
    record: str
    kind: str
    at: str
    machine: str
    note: Optional[str] = None
    scope: Optional[str] = None
    other: bool = False
    symbol: Optional[str] = None
    start: Optional[str] = None
    end: Optional[str] = None
    also: tuple = ()

    def to_dict(self) -> dict:
        return {"value": self.value, "record": self.record, "kind": self.kind, "at": self.at, "machine": self.machine,
                "note": self.note, "scope": self.scope, "other": self.other, "symbol": self.symbol,
                "start": self.start, "end": self.end, "also": list(self.also)}


# ---------------------------------------------------------------- 位置

def question_dir(rounds_dir: Path, pattern: str) -> Path:
    """一个 pattern 的题目录。"""
    return Path(rounds_dir) / pattern / DIR_NAME


# ---------------------------------------------------------------- 写

def place(rounds_dir: Path, pattern: str, question: Mapping, *, machine: str,
          now: Optional[dt.datetime] = None) -> dict:
    """摆一道题:question 是这道题自己的字段(type 缺省 buy;rank 缺省 1;round、text 与题型字段照模块说明),
    编号、created、machine、schema 由这里填。返回写下的题;字段不合格 → Refused(全部原因一起报,一个文件也不写)。"""
    if not re.fullmatch(MACHINE_PATTERN, machine or ""):
        raise ValueError(f"机器名不合格:{machine!r}")
    if not isinstance(pattern, str) or not pattern or "/" in pattern or pattern.startswith((".", "_")):
        raise Refused([f"pattern 名不合格:{pattern!r}"])
    t = (now or dt.datetime.now(dt.timezone.utc)).astimezone(dt.timezone.utc).replace(microsecond=0)
    body = {"type": "buy", "rank": 1, **question}
    for key in ("schema", "id", "pattern", "created", "machine"):
        if key in question:
            raise Refused([f"{key} 由摆题的脚本填,不用给"])
    entry = {"schema": SCHEMA, "id": "", "pattern": pattern, "type": body.pop("type"),
             "created": t.strftime("%Y-%m-%dT%H:%M:%SZ"), "machine": machine, **body}
    reasons = problems(entry, check_id=False)
    if reasons:
        raise Refused(reasons)
    folder = question_dir(rounds_dir, pattern)
    folder.mkdir(parents=True, exist_ok=True)
    day = (now or dt.datetime.now(dt.timezone.utc)).astimezone().date().isoformat()     # 本机日期
    n = 1 + max((int(m.group(2)) for f in folder.iterdir()
                 if (fm := _FILE_RE.fullmatch(f.name)) and (m := _ID_RE.fullmatch(fm.group(2)))
                 and m.group(1) == machine), default=0)
    for _ in range(1000):
        entry["id"] = f"q-{machine}-{n}"
        path = folder / f"{day}-{entry['id']}{SUFFIX}"
        tmp = folder / f".{path.name}.{os.getpid()}.tmp"
        tmp.write_text(json.dumps(_ordered(entry), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        try:
            os.link(tmp, path)
            return _ordered(entry)
        except FileExistsError:
            n += 1
        finally:
            tmp.unlink()
    raise RuntimeError("连着 1000 个题号都被占了")


# ---------------------------------------------------------------- 读

def read(rounds_dir: Path, pattern: Optional[str] = None) -> Reading:
    """读题:给了 pattern 只读它的,否则读轮次目录下每个 pattern 的(下划线、点打头的目录不是 pattern)。
    目录不存在就是一道也没有。"""
    out = Reading()
    root = Path(rounds_dir)
    if pattern is not None:
        dirs = [question_dir(root, pattern)]
    else:
        dirs = [d / DIR_NAME for d in sorted(root.iterdir()) if d.is_dir() and not d.name.startswith(("_", "."))] \
            if root.is_dir() else []
    for folder in dirs:
        if not folder.is_dir():
            continue
        for f in sorted(folder.iterdir()):
            if f.name.startswith(".") or not f.is_file():
                continue
            m = _FILE_RE.fullmatch(f.name)
            where = f"{folder.parent.name}/{DIR_NAME}/{f.name}"
            if m is None:
                out.unreadable.append((where, "文件名不是「日期-题号.json」"))
                continue
            try:
                q = json.loads(f.read_text(encoding="utf-8"))
            except (OSError, ValueError) as e:
                out.unreadable.append((where, f"读不出（{e}）"))
                continue
            reasons = problems(q) if isinstance(q, dict) else ["不是对象"]
            if not reasons and (q["id"] != m.group(2) or q["pattern"] != folder.parent.name):
                reasons = ["文件名里的题号或所在的 pattern 目录与内容不一致"]
            if reasons:
                out.unreadable.append((where, '；'.join(reasons)))
            else:
                out.questions.append(_ordered(q))
    out.questions.sort(key=lambda q: (q["pattern"], q["rank"], q["created"], _seq(q["id"])))
    return out


def problems(q: Mapping, *, check_id: bool = True) -> list[str]:
    """一道题的字段合不合格(模块说明「一道题的字段」),返回问题描述(合格为空)。"""
    if q.get("schema") != SCHEMA:
        return [f"格式版本是 {q.get('schema')!r},这份代码只认 {SCHEMA}(另一台机器的代码更新?先更新这台)"]
    if q.get("type") not in TYPES:
        return [f"题型 {q.get('type')!r} 这份代码不认识(只认 {' / '.join(TYPES)};另一台机器的代码更新?先更新这台)"]
    required = _COMMON_KEYS[0] + _TYPE_KEYS[q["type"]][0]
    optional = _COMMON_KEYS[1] + _TYPE_KEYS[q["type"]][1]
    missing = [k for k in required if k not in q]
    extra = sorted(set(q) - set(required) - set(optional))
    if missing or extra:
        return [f"缺少 {missing},多出 {extra}"]
    out = []
    if check_id and not _ID_RE.fullmatch(q["id"] if isinstance(q["id"], str) else ""):
        out.append(f"题号应为 q-<机器名>-<序号>,实为 {q['id']!r}")
    if not isinstance(q["machine"], str) or not re.fullmatch(MACHINE_PATTERN, q["machine"]):
        out.append(f"machine 不合格:{q['machine']!r}")
    if not isinstance(q["created"], str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", q["created"]):
        out.append(f"created 应为 YYYY-MM-DDTHH:MM:SSZ,实为 {q['created']!r}")
    if not isinstance(q["rank"], int) or isinstance(q["rank"], bool) or q["rank"] < 1:
        out.append(f"rank 应为不小于 1 的整数,实为 {q['rank']!r}")
    for key in ("round", "text", "about"):
        if key in q and not (isinstance(q[key], str) and q[key].strip()):
            out.append(f"{key} 应为非空字符串,没有就不带这个键")
    if q["type"] == "buy":
        try:
            check_symbol(q["symbol"])
        except (ValueError, TypeError) as e:
            out.append(str(e))
        d = q["date"]
        if not isinstance(d, str) or not _DATE_RE.fullmatch(d):
            out.append(f"date 应为 YYYY-MM-DD,实为 {d!r}")
        elif d > TRAIN_END:
            out.append(f"date {d} 晚于训练段末日 {TRAIN_END}")
        if not isinstance(q["unannotated"], bool):
            out.append("unannotated 应为 true / false")
        if "recommendation" in q:
            if q["recommendation"] not in BUY_ANSWERS:
                out.append(f"recommendation 应为 {' / '.join(BUY_ANSWERS)},实为 {q['recommendation']!r}")
            elif q["unannotated"] is True:
                out.append("他没标过的买点的题不带推荐(推荐等于替他挑)")
    return out


def answers(read_result: Mapping) -> dict:
    """每道题现在的作答 {(pattern, 题号): Answer}(模块说明「回答存在哪」)。read_result 是 store.read_annotations
    的结果(状态与 revs);一道题有几条作答时取时刻晚的,其余编号进 also。"""
    state, revs = read_result["state"], read_result["revs"]
    found: dict = {}
    for chart in state["charts"]:
        for fb in chart.get("feedback", []):
            if fb["source"] != "asked":
                continue
            at, machine = _written(revs["feedback"][fb["id"]])
            found.setdefault((fb["pattern"], fb["question"]), []).append(Answer(
                value="yes" if fb["answer"] == "pos" else "no", record=fb["id"], kind="feedback", at=at,
                machine=machine, note=fb.get("note") or None, scope=fb["target"] if fb["answer"] == "neg" else None,
                other=fb.get("other") is True, symbol=chart["symbol"], start=fb["start"], end=fb["end"]))
    for r in state.get("replies", []):
        at, machine = _written(revs["reply"][r["id"]])
        found.setdefault((r["pattern"], r["question"]), []).append(Answer(
            value=r["value"], record=r["id"], kind="reply", at=at, machine=machine, note=r.get("note")))
    out = {}
    for key, xs in found.items():
        xs.sort(key=lambda a: (a.at, a.record))
        last = xs[-1]
        out[key] = Answer(**{**last.__dict__, "also": tuple(a.record for a in xs[:-1])})
    return out


def unanswered(questions: list[dict], answered: Mapping) -> list[dict]:
    """还没有作答的题(保持给的先后)。answered 是 answers() 的结果。"""
    return [q for q in questions if (q["pattern"], q["id"]) not in answered]


# ---------------------------------------------------------------- 内部

def _written(ref: str) -> tuple[str, str]:
    """revs 里的引用 → (写它的时刻 UTC 到秒, 机器名)。"""
    m = _REF_RE.fullmatch(ref)
    if m is None:
        raise ValueError(f"认不出的修改引用:{ref!r}")
    t = dt.datetime.strptime(m.group(2), "%Y%m%dT%H%M%S")
    return t.strftime("%Y-%m-%dT%H:%M:%SZ"), m.group(1)


def _seq(qid: str) -> tuple:
    m = _ID_RE.fullmatch(qid)
    return (int(m.group(2)), m.group(1)) if m else (0, qid)


def _ordered(q: Mapping) -> dict:
    """题按固定键序拷一份:共有的键在前,题型的键在后。"""
    keys = _COMMON_KEYS[0] + _COMMON_KEYS[1]
    tk = _TYPE_KEYS.get(q.get("type"), ((), ()))
    keys += tk[0] + tk[1]
    return {k: q[k] for k in keys if k in q}
