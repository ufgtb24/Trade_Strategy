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
    各题型共有        {schema, id, pattern, type, created, machine, rank, round?, text?}
    buy(该不该买)另有 {symbol, date, unannotated, about?, recommendation?}
    选择题另有        {topic, options, recommendation, symbol?, date?},text 必有
    draft(起草题)另有 {topic, parts, transcripts?}
- schema:格式版本(SCHEMA);type:题型,buy 或一种选择题(见下面「选择题」),以后的题型往 TYPES 里加,并加它自己的
  字段;
- created:摆题时刻(UTC,到秒);machine:摆题的机器;rank:要紧程度,1 最要紧,页面按 (rank, created, 题号) 排,
  前几道摆开、其余折起(挡着别的事的、会动他东西的、碰到他正样本的给小的数,逐天题给大的);
- round:哪一轮摆的(round 文件名去掉 .json,如 2026-12-14-1),两轮之间摆的不带;text:题干补一句(可选,比如
  「新一版在这天新买了」),不写工具哪次改过;
- buy:问 symbol 这只股票 date 这天该不该买,date 是 app 的一个买点日(页面打开 compare、当前日竖线停在这天)。
  unannotated 为真表示这是他没标过的买点(从没标过的股票里抽的):不带推荐(防推荐等于替他在自己的话里挑一句),
  题面只给哪只、哪天、那一根;about 是题问的那个毛病(可选,一句白话,如「阶跃放量够不够」),带了它页面上多一个
  「不是这个毛病、是别的毛病」(other);recommendation 是推荐的答法 yes / no(可选,没标过的买点不许带)。
- 选择题:skill 遇到要他定的事(他原话两种读法、盖不盖、粒度、挂哪个特征、上限那层意思等,spec §4.1、§4.2 列的
  那些),出成一道一点就答的题。各种选择题字段相同、页面画法相同,type 只说这道题从哪来(读的人按它分来源):
    reading       读法:他原话有两种读法、结果不同,或原话没说到眼前这种情形,问「该怎样」
    supersession  盖掉 X / 两句都留:分不清他的新话是改口、补充还是例外
    granularity   粒度:分不清他这句是只说一个特征在这里算,还是对整天下判断
    placement     挂哪个特征:话里没特征名、拿不准挂哪,或一个现有特征都对不上(挂 pattern 还是新起一个)
    cap           上限那层意思:会话定的数值上限要不要「过了这个数,这一次就不再买」(问意思,不问数)
    collision     和他的正样本相撞:新条件或会话定的上限挡掉了他的正样本
    orphan        还在买、却什么都没做的反馈:这一轮没改、没题、没待办、没挪出去
    escalation    连着两轮改了还在买的反馈,问他差在哪
    deferral      同一处第二次被挪出这一轮(不挪第三次,改成问他)
    fix           修工具转成的题:会改变工具替他做什么、或改错了平时看不出的修改,问他做不做
    chat          会话里当场问过他、他没答的
  topic:一句「关于哪件事」(如「你 11-17 说的『上方有前高』」);text:题干(必有);options:两三个选项,每个是一句
  白话,键按先后是 a、b、c(store.OPTION_KEYS);recommendation:推荐的那个选项的键(必有,spec §4.1「其余推荐项放
  第一」;页面上它排第一、标 rec);symbol、date:贴着的那张图(两个都带或都不带;带了页面上点开落到那张图的 compare、
  当前日竖线停在那天,不带就只答不落图)。选择题没有「不是这个毛病」(other):那是「该不该买」的题专有的。
- 起草题(draft):会话照他的原话起草的定义改动,他点「好」才经写定义脚本写进定义(spec §2.5;path2_web/annotation/
  draft.py)。topic:一句关于哪件事(如「你 12-14 说的『阶跃涨得特别猛的先站几天』写进定义」);parts:一处或几处
  (同一次谈话里的几处合成一道题),每处改一个 pattern 定义或一个特征定义,形状见 draft.py「一处(part)存成什么」:
  新句、被换掉的旧句、每处出处原话与标出的会话加的字都在里面;transcripts:摆题时核对话出处用的对话记录(本机路径),
  写的时候再拿它们核一遍。没有图、没有选项:页面上答「好 / 不好」(approve / reject,推荐 approve,排第一),
  可附一句话;不好的,会话照他附的话重新起草再摆一道。
- 读的时候(read):格式版本比这份代码新、题型这份代码不认识、字段不对的文件逐个报进 problems,不妨碍读其余题:
  另一台机器的新代码摆了新题型,这台旧代码不会把它当成认识的题读错。

回答存在哪(页面写进标注,会话只读)
----------------------------------
页面上点的回答经 path2_web/annotation/store.py 写进标注(格式见那里「题带出的作答」「回答记录」;spec「agent 默认」
D14,接口):
- 答「是 / 不是」(yes / no):一条反馈这种记录,source 为 asked、question 为题号、answer 为 pos / neg;答「不是」的
  target 是他点的 point(这一天)或 family(这一族),附的一句是 note,点了「不是这个毛病、是别的」的带 other;
  这条在侧栏里显示成反馈,他能照常改;
- 选择题点了一个选项:一条回答记录(kind reply),value 为 choice、option 为那个选项的键(a / b / c),附的一句是
  note;读回(answers)时带上题里那个选项的原文(option_text),「他点的那个选项」以它为准;
- 起草题点了「好 / 不好」:一条回答记录(kind reply),value 为 approve / reject,附的一句是 note;写定义脚本只认
  approve;
- 「不问了 / 先放着」(drop / later):一条回答记录(kind reply),value 为 drop / later,附的一句是 note;
- 「读成 X」说明上点的「不对」也是回答记录(value 为 wrong,question 是说明编号 x-…,path2_web/annotation/read_as.py),
  不是哪道题的作答:answers 跳过它;
- 时刻与机器名不另存,取写它的那条操作(revs 里的引用 `<机器名>-<时刻>-<序号>#<第几条>`):时刻是那一批的时间戳
  (写入时取当前时刻与目录里已有最晚时刻 +1 毫秒中较晚的,正常就是墙钟),读回时截到秒。他后来在侧栏里改了那条
  反馈,时刻就是最后一次改的时刻:比先后(spec §2.2「取晚的」)要的正是他最后一次说的;
- 一道题只留一个现在的作答(store 的 question_answered);两台机器同步前各答一次的,answers 取时刻晚的那条,
  另一条列在 also 里。

给读的人的取法
- read(rounds_dir, pattern=None):读题(一个 pattern 或全部),返回 Reading(questions 按 pattern、rank、created、
  题号排,problems 是读不出的文件);
- answers(read_result, questions=None):每道题现在的作答 {(pattern, 题号): Answer};read_result 是
  store.read_annotations 的结果;给了 questions(read 读出的题)时,选择题的作答带上选项原文;
- unanswered(questions, answers):还没答的题(页面上摆着的就是它们);
- find(rounds_dir, 题号):按题号找一道题;unapproved(read_result, 题):起草题还不能照着写的原因(他点了「好」为 None);draft_part:写定义脚本
  要写的那一处(起草题里改这个定义的,且他点了「好」);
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

from path2_web.annotation import draft
from path2_web.annotation.store import OPTION_KEYS, WRONG
from path2_web.config import MACHINE_PATTERN
from path2_web.data import TRAIN_END, check_symbol

SCHEMA = 1
DIR_NAME = "questions"
SUFFIX = ".json"
CHOICE_TYPES = ("reading", "supersession", "granularity", "placement", "cap", "collision", "orphan", "escalation",
                "deferral", "fix", "chat")    # 选择题,字段相同、只是来源不同(模块说明「选择题」)
DRAFT = "draft"                                # 起草题(模块说明「起草题」)
TYPES = ("buy",) + CHOICE_TYPES + (DRAFT,)
BUY_ANSWERS = ("yes", "no")                    # 推荐的答法、回答的取值(该不该买)
MIN_OPTIONS = 2                                # 选择题两三个选项(最多 len(OPTION_KEYS) 个)
_COMMON_KEYS = (("schema", "id", "pattern", "type", "created", "machine", "rank"), ("round", "text"))
_CHOICE_KEYS = (("text", "topic", "options", "recommendation"), ("symbol", "date"))    # text 在选择题里必有
_TYPE_KEYS = {"buy": (("symbol", "date", "unannotated"), ("about", "recommendation")),
              **{t: _CHOICE_KEYS for t in CHOICE_TYPES},
              DRAFT: (("topic", "parts"), ("transcripts",))}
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
    """一道题现在的作答。value:yes / no(题带出的作答)或 drop / later / choice / approve / reject(回答记录);record 是
    那条记录的编号;
    kind:feedback / reply;scope:答 no 的范围 point / family(他后来拖成 range 的就是 range),其余为 None;
    other:答 no 时点了「不是这个毛病、是别的」;note:他附的一句(没附为 None);symbol、start、end:题带出的作答
    那条反馈的股票与起止;at:写它的时刻(UTC,到秒,如 2026-12-14T10:20:30Z);machine:写它的机器;also:同一道题
    另有的作答编号(两台机器同步前各答一次时才有);option:value 为 choice 时点的选项键(a / b / c),其余为 None;
    option_text:那个选项在题里的原文(answers 给了题、题里有这个选项时才有,否则为 None)。"""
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
    option: Optional[str] = None
    option_text: Optional[str] = None

    def to_dict(self) -> dict:
        """option、option_text 只在选择题的作答(value 为 choice)上出现:其余作答的形状和没有选择题时一样。"""
        out = {"value": self.value, "record": self.record, "kind": self.kind, "at": self.at, "machine": self.machine,
               "note": self.note, "scope": self.scope, "other": self.other, "symbol": self.symbol,
               "start": self.start, "end": self.end, "also": list(self.also)}
        if self.option is not None:
            out.update(option=self.option, option_text=self.option_text)
        return out


# ---------------------------------------------------------------- 位置

def question_dir(rounds_dir: Path, pattern: str) -> Path:
    """一个 pattern 的题目录。"""
    return Path(rounds_dir) / pattern / DIR_NAME


# ---------------------------------------------------------------- 写

def place(rounds_dir: Path, pattern: str, question: Mapping, *, machine: str,
          now: Optional[dt.datetime] = None) -> dict:
    """摆一道题:question 是这道题自己的字段(type 缺省 buy,选择题写它的来源;rank 缺省 1;round、text 与题型字段照
    模块说明),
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
    for key in ("round", "text", "about", "topic"):
        if key in q and not (isinstance(q[key], str) and q[key].strip()):
            out.append(f"{key} 应为非空字符串,没有就不带这个键")
    if q["type"] in CHOICE_TYPES:
        _choice_problems(q, out)
        return out
    if q["type"] == DRAFT:
        _draft_problems(q, out)
        return out
    _chart_problems(q, out)                              # buy
    if not isinstance(q["unannotated"], bool):
        out.append("unannotated 应为 true / false")
    if "recommendation" in q:
        if q["recommendation"] not in BUY_ANSWERS:
            out.append(f"recommendation 应为 {' / '.join(BUY_ANSWERS)},实为 {q['recommendation']!r}")
        elif q["unannotated"] is True:
            out.append("他没标过的买点的题不带推荐(推荐等于替他挑)")
    return out


def _chart_problems(q: Mapping, out: list) -> None:
    """贴着的那张图:symbol 的格式、date 的格式与不晚于训练段末日。"""
    try:
        check_symbol(q["symbol"])
    except (ValueError, TypeError) as e:
        out.append(str(e))
    d = q["date"]
    if not isinstance(d, str) or not _DATE_RE.fullmatch(d):
        out.append(f"date 应为 YYYY-MM-DD,实为 {d!r}")
    elif d > TRAIN_END:
        out.append(f"date {d} 晚于训练段末日 {TRAIN_END}")


def _choice_problems(q: Mapping, out: list) -> None:
    """选择题自己的字段(模块说明「选择题」):两三个不重复的白话选项、推荐其中一个、图要么带全要么不带。"""
    opts = q["options"]
    if not (isinstance(opts, list) and MIN_OPTIONS <= len(opts) <= len(OPTION_KEYS)
            and all(isinstance(o, str) and o.strip() for o in opts)):
        out.append(f"options 应为 {MIN_OPTIONS}～{len(OPTION_KEYS)} 个非空字符串")
    elif len({o.strip() for o in opts}) < len(opts):
        out.append("options 里有两个一样的选项")
    else:
        keys = OPTION_KEYS[:len(opts)]
        if q["recommendation"] not in keys:
            out.append(f"recommendation 应为选项键 {' / '.join(keys)} 之一,实为 {q['recommendation']!r}")
    if ("symbol" in q) != ("date" in q):
        out.append("symbol 与 date 要么都带(贴着那张图),要么都不带")
    elif "symbol" in q:
        _chart_problems(q, out)


def _strs(v, *, nonempty: bool = False) -> bool:
    """v 是不是全是非空字符串的列表(nonempty:列表本身也不空)。"""
    return isinstance(v, list) and (not nonempty or bool(v)) and all(isinstance(x, str) and x.strip() for x in v)


def _draft_problems(q: Mapping, out: list) -> None:
    """起草题自己的字段(模块说明「起草题」、draft.py「一处(part)存成什么」):只查形状。"""
    if "transcripts" in q and not _strs(q["transcripts"], nonempty=True):
        out.append("transcripts 应为非空的对话记录路径列表,没有就不带这个键")
    parts = q["parts"]
    if not isinstance(parts, list) or not parts or not all(isinstance(p, dict) for p in parts):
        out.append("parts 应为非空数组,每处是一个对象")
        return
    required, optional = draft.PART_KEYS
    for i, p in enumerate(parts, 1):
        at = f"第 {i} 处"
        missing, extra = [k for k in required if k not in p], sorted(set(p) - set(required) - set(optional))
        if missing or extra:
            out.append(f"{at}缺少 {missing},多出 {extra}")
            continue
        if p["target"] not in draft.TARGETS:
            out.append(f"{at}的 target 应为 {' / '.join(draft.TARGETS)},实为 {p['target']!r}")
            continue
        if not (isinstance(p["name"], str) and p["name"].strip()):
            out.append(f"{at}的 name 应为非空字符串")
        if not isinstance(p["base"], str) or not (isinstance(p["definition"], str) and p["definition"].strip()):
            out.append(f"{at}的 base 应为字符串、definition 应为非空字符串")
        is_pattern = p["target"] == draft.PATTERN
        if is_pattern and "feature" in p:
            out.append(f"{at}改 pattern 定义,不带 feature")
        if not is_pattern and ("feature" not in p or not (p["feature"] is None or isinstance(p["feature"], str))):
            out.append(f"{at}改特征定义,feature 应为特征编号(新建为 null)")
        for key in ("sources", "added"):
            if key in p and (not is_pattern or not _strs(p[key])):
                out.append(f"{at}的 {key} 只在 pattern 定义上,是字符串列表")
        pieces = p["pieces"]
        if not isinstance(pieces, list) or not pieces:
            out.append(f"{at}的 pieces 应为非空数组")
            continue
        for k, piece in enumerate(pieces, 1):
            bad = not isinstance(piece, dict) or set(piece) - set(draft.PIECE_KEYS) \
                or not ({"old", "new"} & set(piece)) \
                or any(not (isinstance(piece[x], str) and piece[x]) for x in ("at", "old", "new") if x in piece) \
                or any(not _strs(piece[x]) for x in ("sources", "added") if x in piece)
            if bad:
                out.append(f"{at}第 {k} 条改动应为 {{at?, old?, new?, sources?, added?}},old、new 至少一个")


def option_text(q: Mapping, key: Optional[str]) -> Optional[str]:
    """选择题 q 里键为 key 的那个选项的原文;q 不是选择题或没有这个选项为 None。"""
    if q.get("type") not in CHOICE_TYPES or key not in OPTION_KEYS:
        return None
    i = OPTION_KEYS.index(key)
    return q["options"][i] if i < len(q["options"]) else None


def answers(read_result: Mapping, questions: Optional[list] = None) -> dict:
    """每道题现在的作答 {(pattern, 题号): Answer}(模块说明「回答存在哪」)。read_result 是 store.read_annotations
    的结果(状态与 revs);一道题有几条作答时取时刻晚的,其余编号进 also。questions 是 read 读出的题:给了,选择题的
    作答带上题里那个选项的原文(option_text)。"""
    state, revs = read_result["state"], read_result["revs"]
    by_key = {(q["pattern"], q["id"]): q for q in questions or ()}
    found: dict = {}
    for chart in state["charts"]:
        for fb in chart.get("feedback", []):
            if fb["source"] != "asked":
                continue
            at, machine = written(revs["feedback"][fb["id"]])
            found.setdefault((fb["pattern"], fb["question"]), []).append(Answer(
                value="yes" if fb["answer"] == "pos" else "no", record=fb["id"], kind="feedback", at=at,
                machine=machine, note=fb.get("note") or None, scope=fb["target"] if fb["answer"] == "neg" else None,
                other=fb.get("other") is True, symbol=chart["symbol"], start=fb["start"], end=fb["end"]))
    for r in state.get("replies", []):
        if r["value"] == WRONG:                         # 「读成 X」说明上的「不对」,不是哪道题的作答(read_as.py)
            continue
        at, machine = written(revs["reply"][r["id"]])
        key = (r["pattern"], r["question"])
        found.setdefault(key, []).append(Answer(
            value=r["value"], record=r["id"], kind="reply", at=at, machine=machine, note=r.get("note"),
            option=r.get("option"), option_text=option_text(by_key.get(key, {}), r.get("option"))))
    out = {}
    for key, xs in found.items():
        xs.sort(key=lambda a: (a.at, a.record))
        last = xs[-1]
        out[key] = Answer(**{**last.__dict__, "also": tuple(a.record for a in xs[:-1])})
    return out


def find(rounds_dir: Path, qid: str) -> dict:
    """按题号找一道题(各 pattern 的都找);找不到、读不出 → Refused。"""
    reading = read(rounds_dir)
    found = [q for q in reading.questions if q["id"] == qid]
    if found:
        return found[0]
    bad = [p for p in reading.problems if qid in p]
    raise Refused(bad or [f"轮次目录 {rounds_dir} 里没有题 {qid}"])


def unapproved(read_result: Mapping, q: Mapping) -> Optional[str]:
    """起草题 q 还不能照着写的原因:他点了「好」(approve)为 None,否则一句(还没答、点了不好、不问了、先放着)。"""
    if q.get("type") != DRAFT:
        return f"{q.get('id')} 不是起草题"
    a = answers(read_result, [dict(q)]).get((q["pattern"], q["id"]))
    if a is None:
        return f"起草题 {q['id']} 他还没答"
    if a.value != "approve":
        said = {"reject": "不好", "drop": "不问了", "later": "先放着"}.get(a.value, a.value)
        return f"起草题 {q['id']} 他点的是「{said}」" + (f"，附话「{a.note}」" if a.note else "")
    return None


def draft_part(rounds_dir: Path, qid: str, read_result: Mapping, target: "draft.Target") -> tuple[dict, dict]:
    """写定义脚本要写的那一处:题号 qid 的起草题里改 target 的那一处,且他点了「好」。返回 (题, 那一处);题不在、不是
    起草题、没有这一处、他没点「好」 → Refused。"""
    q = find(rounds_dir, qid)
    if q["type"] != DRAFT:
        raise Refused([f"{qid} 不是起草题（是 {q['type']}）"])
    hits = [p for p in q["parts"] if draft.part_target(p).kind == target.kind and (
        p["name"] == target.name if target.kind == draft.PATTERN or target.feature is None
        else p.get("feature") == target.feature)]
    if not hits:
        raise Refused([f"起草题 {qid} 里没有改这个定义的一处（题里的：{'、'.join(p['name'] for p in q['parts'])}）"])
    why = unapproved(read_result, q)
    if why is not None:
        raise Refused([why])
    return q, hits[0]


def unanswered(questions: list[dict], answered: Mapping) -> list[dict]:
    """还没有作答的题(保持给的先后)。answered 是 answers() 的结果。"""
    return [q for q in questions if (q["pattern"], q["id"]) not in answered]


# ---------------------------------------------------------------- 修改引用

def written(ref: str) -> tuple[str, str]:
    """revs 里的引用 → (写它的时刻 UTC 到秒, 机器名)(read_as.py 读「不对」也用)。"""
    m = _REF_RE.fullmatch(ref)
    if m is None:
        raise ValueError(f"认不出的修改引用:{ref!r}")
    t = dt.datetime.strptime(m.group(2), "%Y%m%dT%H%M%S")
    return t.strftime("%Y-%m-%dT%H:%M:%SZ"), m.group(1)


# ---------------------------------------------------------------- 内部

def _seq(qid: str) -> tuple:
    m = _ID_RE.fullmatch(qid)
    return (int(m.group(2)), m.group(1)) if m else (0, qid)


def _ordered(q: Mapping) -> dict:
    """题按固定键序拷一份:共有的键在前,题型的键在后。"""
    keys = _COMMON_KEYS[0] + _COMMON_KEYS[1]
    tk = _TYPE_KEYS.get(q.get("type"), ((), ()))
    keys += tk[0] + tk[1]
    return {k: q[k] for k in keys if k in q}
