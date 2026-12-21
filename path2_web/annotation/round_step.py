"""一轮走到哪一步:用户眼里一轮是四步(spec §1.2;页头「下一步」一格的步名照 spec「agent 默认」D2),这里存、读「现在
第几步」,也是「开着的轮」唯一的认法。annotation-round 的会话侧命令 `.claude/skills/annotation-round/scripts/round_step.py`
(记一笔)、round_state.py(开头判断与续跑,path2_web/annotation/round_checks.py 的 opening / resume)和页面后端的
GET /progress(页头那一格)都读这里。

为什么要有它
------------
- 他两轮之间只开着页面,也要知道现在到哪一步、该谁做什么(§7.1 进度显示);页头与会话每条消息开头那句说的是同一件事。
- 会话断了或被压缩之后,照磁盘上记的这一步接着走,不凭印象(spec §6.1 P 类)。
- 「开着的轮」(定格到交还)管着一轮进行中不换规矩(合、撤工具修改)、挪出去只在开着的轮里收、定格拦「还有没走完的
  一轮」:几处各认各的,一处改了认法另一处没跟上,新流程交还之后下一轮就定格不了。认法只在这里写一处。

四步与磁盘上的记录
------------------
    1 看图    他     没有开着的轮,也没记开轮
    2 出题中  skill  记了开轮、还没定格(开轮记号);或开着的轮里还没记过别的
              他     其中记了开轮、还没定格,会话把待合的工具修改说给了他、在等他回话(等回话记号;后台修停用后
                     没有命令再写它)
    3 答题    他     开着的轮里最后记的是 asked(出题完:题摆好,接着发开轮那条消息)
    4 改版中  skill  最后记的是 answered(答题完:他说「答完了」或「先改吧」)或 revised(改版完:差交还前的检查与交还)
交还就是存下交还那几句(<R>.handback.md,交还前的检查全过时存,提前结束的一轮也存):之后回到第 1 步。
四步的先后、谁做什么、每一步做完怎么告诉对方,写在 SKILL.md「一轮四步」。等他回话那一段仍算第 2 步(步数按他的感受算,
开轮之后、定格之前都是出题中),只是该他:页头写该他、会话那条消息开头也写该他回话(Status.waiting、words_of)。

开着的轮:这个 pattern 的轮次目录里有 round 文件(名字 `<YYYY-MM-DD>-<n>.json`,定格写的),同名的交还记录
(.handback.md)与旧流程的改版报告(.report.md,只看在不在、不读内容:旧流程走完的一轮只有它)都没有。
开轮记号不算开着的轮:记了开轮之后还要定格(拦还有没走完的一轮)。

磁盘上的记录(只经会话侧命令写,后端只读投影给页面)
--------------------------------------------------
轮次目录随 Syncthing 在两台机器间同步、不进 git,两台都看得到;一轮只由跑它的那个会话写,不会两台同时写同一份。
这几份都不用 .json 结尾(那一层的 `*.json` 是 round 文件,读各轮的代码按它扫,还没更新代码的那台机器会把别的 .json 当成
读不出的 round 文件停下),也不放进日期打头的子目录(重放 scripts/replay.py 把子目录里日期不晚于那一轮的文件拷进那一轮
自己的副本,定格之前就会看到它)。整份先写临时文件再改名,不会读到写了一半的。
- 开轮记号:`<轮次目录>/<pattern>/opened.yaml`,{schema, pattern, at, machine}。他在会话里说开轮、开头判断给出新开之后
  记(定格之前还没有 round 文件,名字也没定死,所以按 pattern 存)。三个出口:定格写下 round 文件时去掉
  (revision.start_round 调 clear_opened);定格没做成、这一轮提前结束时去掉(move_out.end_early);他改主意不开了,会话
  照他的话去掉(命令 cancel)。兜底:记号早于这个 pattern 最后一轮的交还时不作数(pending_opened),出口漏了一处也不会
  在交还之后又显示第 2 步。
- 等回话记号:`<轮次目录>/<pattern>/waiting.yaml`,{schema, pattern, brief, at, machine};brief 是那份说明记录的编号
  (path2_web/annotation/tool_fixes.py「说明记录」)。开轮后会话跑 tool_fixes 的 brief、存下说明记录(有东西要他回话)
  时由 brief 记(mark_waiting;开轮记号不作数、有开着的轮时不记);没东西要他回话时 brief 不存说明记录,也就不记。
  出口:他回话后会话跑 apply(合了,或他说的不要都已记下)时由 apply 去掉;不跑 apply 就往下走时(他没表态,或没合
  之后他说照旧开)会话去掉(命令 replied);clear_opened 连它一起去掉。作数只在开轮记号还作数、没有开着的轮、记号不早于开轮记号时
  (pending_waiting):定格之后照开着的轮算,上一次开轮留下的不作数——旧代码那台机器的出口不认得它,漏去掉了也不会
  在下一次开轮时显示该他。旧代码不读这个文件,照旧显示第 2 步、该 skill。
- 一轮的记号:放在 round 文件旁 `<轮次目录>/<pattern>/<R 去掉 .json>.steps.yaml`,
  {schema, pattern, round, marks: [{mark, at, machine}, …]};marks 按记的先后,只往后加,mark 是 asked / answered /
  revised。重放只随前几轮的文件一起拷它。
  只往前记:已经记到的那一个再记一次什么也不做(续跑重做这一步不出错);往回记拒;可以跳过(他没等摆完就说「先改吧」
  时直接记 answered)。
- 改了几处:放在 round 文件旁 `<轮次目录>/<pattern>/<R 去掉 .json>.changed.yaml`,
  {schema, pattern, round, changed, at, machine};changed 是这一轮交还那几句里的「改了几处」(version_diff.py ①:
  他的反馈这一版状态变了的几条),交还前的检查全过、存交还那几句之前由它存(path2_web/annotation/backlog.py 的
  check),页面后端 GET /progress 经 numbers 读。后端不另算这个数:另算一个就可能和交还时说给他的对不上。比不出上一版的
  (定格时还没有 app)、提前结束的、这份代码之前交还的、旧流程的轮都没有它,读成 None。重放拷一轮时随交还记录一起拷
  (scripts/replay.py)。
at 是记的时刻(UTC,到秒),machine 是记的机器。

第几轮(numbers,GET /progress 的 ordinal 与 numbers_* 几个字段):round 文件照 round_paths 认、从 1 数,旧流程走完的
也算。有开着的轮是它排第几,一轮的数(题数、改了几处)也按它算;没有开着的轮(第 1 步,或第 2 步还没定格)是 round
文件个数 + 1,一轮的数按最后一个 round 文件那一轮算;一个 round 文件都没有时没有可算的那一轮。

给读的人的取法
- open_rounds(rounds_dir, pattern=None):开着的轮的 round 文件,按 pattern、先后排;
- closing(round_path):这一轮交还了没有(交还记录或旧流程的报告的路径,没有为 None);
- status(rounds_dir, pattern):这个 pattern 现在第几步(Status);status_of(round_path):开着的某一轮第几步;
  statuses(rounds_dir):轮次目录里每个 pattern 的;
- numbers(rounds_dir, pattern):第几轮、一轮的数按哪一轮算、那一轮改了几处(Numbers);changed_of(round_path):
  一轮交还时存下的改了几处(没有为 None);
- marks_of(round_path):一轮记过的记号;opened(rounds_dir, pattern):开轮记号(没有为 None);pending_opened:还作数的开轮
  记号;waiting / pending_waiting:等回话记号、还作数的等回话记号;words_of(status):给会话看的步名与该谁;heading:给他的消息开头怎么写;
- mark_opened / clear_opened / record:记开轮、去掉开轮记号、记一轮的记号(只给会话侧命令与定格、提前结束用);
  mark_waiting / clear_waiting:记、去掉等回话记号(只给 tool_fixes 的 brief / apply 与会话侧命令用);
  save_changed:存一轮的改了几处(只给交还前的检查用)。
"""
from __future__ import annotations

import datetime as dt
import os
import re
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Mapping, Optional

import yaml

from path2_web.config import MACHINE_PATTERN
from path2_web.tip_text import bi

SCHEMA = 1
SUFFIX = ".steps.yaml"
OPENED_FILE = "opened.yaml"
WAITING_FILE = "waiting.yaml"       # 等回话记号:开轮后在等他对待合的工具修改回话
HANDBACK_SUFFIX = ".handback.md"    # 交还那几句(交还前的检查全过时存,path2_web/annotation/backlog.py;提前结束也存)
REPORT_SUFFIX = ".report.md"        # 旧流程走完的改版报告(只看在不在)
CHANGED_SUFFIX = ".changed.yaml"    # 交还时存下的改了几处(模块说明「改了几处」)
ASKED, ANSWERED, REVISED = "asked", "answered", "revised"
MARKS = (ASKED, ANSWERED, REVISED)  # 一轮里记的先后
STEP_NAMES = {1: "look", 2: "ask", 3: "answer", 4: "revise"}    # 页头上的步名(前端 annotate/progress.ts 的 STEPS)
STEP_OF = {None: 2, ASKED: 3, ANSWERED: 4, REVISED: 4}   # 开着的轮里最后记的那一个 → 四步里的第几步
TOTAL = 4
STEP_WORDS = {1: ("看图", "他"), 2: ("出题中", "你"), 3: ("答题", "他"), 4: ("改版中", "你")}   # 给会话看的步名与该谁
WAITING_WHO = "他回话(工具修改:回「好」或说哪条不要)"                          # 等回话时第 2 步该谁
NEXT_ACTION = ("现在要你做的：", "现在不用你做什么")      # 给他的每条消息结尾那一段的两种开头(SKILL.md「一轮四步」同样写)
HIS_TURN = f"轮到他：发给他的那条消息结尾单独一段写「{NEXT_ACTION[0]}」，只写最该做的一件"     # 轮到他时命令提醒会话的一行
FIRST_READ = ("发之前先派 first-reader 读一遍(认不出这个名字:用 general-purpose,先读 ~/.claude/agents/first-reader.md 照做):只给它"
              "这条消息和「他在终端里什么时候看到」。会读错的、看完不知道该做什么的改掉,改过的至多再读一次;还有的照发,说明是哪一处")
ROUND_NAME = re.compile(r"\d{4}-\d{2}-\d{2}-[1-9]\d*")
_HEAD = "# 只经 annotation-round 的 round_step.py 写(path2_web/annotation/round_step.py)\n"
_WAITING_HEAD = ("# 只经 annotation-round 的 tool_fixes.py brief 写;apply、round_step.py replied 与去掉开轮记号时去掉"
                 "(path2_web/annotation/round_step.py)\n")
_CHANGED_HEAD = "# 只经 annotation-round 的交还前的检查(check.py handback)写(path2_web/annotation/round_step.py)\n"


class Refused(Exception):
    """不记:reasons 是每一条原因(给会话看)。"""

    def __init__(self, reasons: list[str]):
        super().__init__(";".join(reasons))
        self.reasons = reasons


@dataclass(frozen=True)
class Status:
    """一个 pattern 现在第几步。step:1~4;round:开着的那一轮(round 文件名去掉 .json),记了开轮还没定格、第 1 步为
    None;last:那一轮最后记的记号(asked / answered / revised),没记过为 None;opened_at:开轮记号的时刻(只在记了开轮、
    还没定格时有);waiting:在等他对哪份说明回话(说明记录的编号;只在记了开轮、还没定格、等回话记号作数时有,这时
    第 2 步该他);unreadable:读不出的那份记录 (文件名, 原因);several:不止一轮开着时各轮的名字(按最后一轮算)。"""
    step: int
    round: Optional[str] = None
    last: Optional[str] = None
    opened_at: Optional[str] = None
    waiting: Optional[str] = None
    unreadable: Optional[tuple[str, str]] = None
    several: tuple = ()

    # check: verdict
    @property
    def problems_bi(self) -> list[dict]:
        """要让人看见的问题,每条一个 {en, zh}(页面悬停用两版,会话用中文)。"""
        out = []
        if self.several:
            out.append(bi(f"more than one round is open ({', '.join(self.several)}); the last one is shown",
                          f"不止一轮开着（{'、'.join(self.several)}），按最后一轮算"))
        if self.unreadable:
            out.append(_unreadable_bi(*self.unreadable))
        return out

    # check: verdict
    @property
    def problems(self) -> list[str]:
        return [p["zh"] for p in self.problems_bi]


def _unreadable_bi(f: str, why: str) -> dict:
    """读不出的一份记录的那句问题(两版;Status 与 Numbers 共用一处文字)。"""
    return bi(f"the record {f} cannot be read ({why}); counted as nothing recorded", f"记录 {f} 读不出（{why}），按没记过算")


@dataclass(frozen=True)
class Numbers:
    """一个 pattern 是第几轮、一轮的数按哪一轮算(模块说明「第几轮」)。ordinal:第几轮(从 1 数);
    round:一轮的数按它算的那一轮(round 文件名去掉 .json;有开着的轮就是它,没有就是最后一个 round 文件,一个都没有为
    None);round_ordinal:它是第几轮(round 为 None 时为 None);changed:它交还时存下的改了几处(还开着、旧流程的轮、
    没存的为 None;0 是存了、一处也没改);unreadable:读不出的改了几处记录 (文件名, 原因),这时 changed 为 None。"""
    ordinal: int
    round: Optional[str] = None
    round_ordinal: Optional[int] = None
    changed: Optional[int] = None
    unreadable: Optional[tuple[str, str]] = None

    # check: verdict
    @property
    def problems_bi(self) -> list[dict]:
        """要让人看见的问题(同 Status.problems_bi)。"""
        return [_unreadable_bi(*self.unreadable)] if self.unreadable else []

    # check: verdict
    @property
    def problems(self) -> list[str]:
        return [p["zh"] for p in self.problems_bi]


# ---------------------------------------------------------------- 开着的轮

def closing(round_path) -> Optional[Path]:
    """这一轮的交还记录(.handback.md),没有时旧流程的改版报告(.report.md);都没有(还开着)为 None。"""
    R = Path(round_path)
    for suffix in (HANDBACK_SUFFIX, REPORT_SUFFIX):
        p = R.with_name(R.stem + suffix)
        if p.exists():
            return p
    return None


def _round_key(f: Path) -> tuple:
    date, _, n = f.stem.rpartition("-")
    return date, int(n)


def _pattern_dirs(rounds_dir: Path, pattern: Optional[str]) -> list[Path]:
    """要看的 pattern 目录:给了 pattern 只看它的;否则轮次目录下每个(下划线、点打头的目录不是 pattern,如毛病记录)。"""
    root = Path(rounds_dir)
    if pattern is not None:
        return [root / pattern]
    return [d for d in sorted(root.iterdir()) if d.is_dir() and not d.name.startswith(("_", "."))] \
        if root.is_dir() else []


def round_paths(rounds_dir: Path, pattern: str) -> list[Path]:
    """这个 pattern 的 round 文件(按名字认,`<YYYY-MM-DD>-<n>.json`),按先后排。"""
    d = Path(rounds_dir) / pattern
    files = [f for f in d.iterdir() if f.is_file() and f.suffix == ".json" and ROUND_NAME.fullmatch(f.stem)] \
        if d.is_dir() else []
    return sorted(files, key=_round_key)


def open_rounds(rounds_dir: Path, pattern: Optional[str] = None) -> list[Path]:
    """开着的轮(模块说明):round 文件在、还没交还;按 pattern、先后排。不给 pattern 时看轮次目录下每个 pattern。
    开轮记号不算。"""
    return [f for d in _pattern_dirs(rounds_dir, pattern) for f in round_paths(d.parent, d.name) if closing(f) is None]


def open_now(rounds_dir: Path) -> list[str]:
    """开着的轮,连同记了开轮、还没定格的 pattern:每个一句「<pattern> 第几轮文件 / 记了开轮」。改标注工具的修改能不能合、
    说到的毛病现在换不换得上,都看它空不空。"""
    out = [f"{f.parent.name} {f.stem}" for f in open_rounds(rounds_dir)]
    for f in sorted(Path(rounds_dir).glob(f"*/{OPENED_FILE}")):
        try:
            if pending_opened(rounds_dir, f.parent.name) is not None:
                out.append(f"{f.parent.name} 记了开轮、还没定格")
        except ValueError as e:                  # 读不出:说不准就当开着,别在一轮中途合进去
            out.append(f"{f.parent.name} 开轮记号读不出({e})")
    return out


# ---------------------------------------------------------------- 读

def steps_path(round_path) -> Path:
    """一轮的记号文件(round 文件旁的 <R 去掉 .json>.steps.yaml)。"""
    R = Path(round_path)
    return R.with_name(R.stem + SUFFIX)


def _load(p: Path, keys: set, shape) -> Optional[dict]:
    """读一份记录:不在为 None;读不出、形状不对 → ValueError(一句原因,不带「读不出」三个字)。"""
    if not p.exists():
        return None
    try:
        doc = yaml.safe_load(p.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as e:
        raise ValueError(f"YAML 解析失败：{type(e).__name__}") from None
    if not isinstance(doc, dict) or set(doc) != keys:
        why = f"不是 {{{', '.join(sorted(keys))}}}"
    elif doc["schema"] != SCHEMA:
        why = f"格式版本 {doc['schema']!r} 这份代码不认识（认识的是 {SCHEMA}）"
    else:
        why = shape(doc)
    if why:
        raise ValueError(why)
    return doc


def marks_of(round_path) -> list[dict]:
    """一轮记过的记号(按记的先后);没有记号文件为 []。读不出、形状不对 → ValueError(一句原因)。"""
    R = Path(round_path)

    def shape(doc) -> Optional[str]:
        if doc["pattern"] != R.parent.name or doc["round"] != R.stem:
            return "里面写的 pattern 或 round 与所在位置对不上"
        if not isinstance(doc["marks"], list):
            return "marks 不是列表"
        seen = -1
        for m in doc["marks"]:
            if not isinstance(m, dict) or set(m) != {"mark", "at", "machine"} or m["mark"] not in MARKS \
                    or not isinstance(m["at"], str) or not isinstance(m["machine"], str):
                return f"marks 里有一项形状不对：{m!r}"
            if MARKS.index(m["mark"]) <= seen:
                return "marks 不是只往前记的"
            seen = MARKS.index(m["mark"])
        return None

    doc = _load(steps_path(R), {"schema", "pattern", "round", "marks"}, shape)
    return [] if doc is None else list(doc["marks"])


def opened(rounds_dir: Path, pattern: str) -> Optional[dict]:
    """开轮记号 {schema, pattern, at, machine};没有为 None。读不出、形状不对 → ValueError(一句原因)。"""
    def shape(doc) -> Optional[str]:
        if doc["pattern"] != pattern:
            return "里面写的 pattern 与所在位置对不上"
        if not isinstance(doc["at"], str) or not isinstance(doc["machine"], str):
            return "at、machine 不是字符串"
        return None

    return _load(Path(rounds_dir) / pattern / OPENED_FILE, {"schema", "pattern", "at", "machine"}, shape)


def pending_opened(rounds_dir: Path, pattern: str) -> Optional[dict]:
    """还作数的开轮记号:有记号、而且不早于这个 pattern 最后一轮的交还(交还记录存下的时刻);早于它的是那一轮留下、
    没去掉的旧记号,不作数(去掉记号的出口漏了一处时,页头不会在交还之后又跳回第 2 步)。没有为 None。
    读不出 → ValueError(同 opened)。"""
    mark = opened(rounds_dir, pattern)
    if mark is None:
        return None
    files = round_paths(rounds_dir, pattern)
    done = closing(files[-1]) if files else None
    if done is not None:
        handed = dt.datetime.fromtimestamp(done.stat().st_mtime, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        if handed >= mark["at"]:
            return None
    return mark


def waiting(rounds_dir: Path, pattern: str) -> Optional[dict]:
    """等回话记号 {schema, pattern, brief, at, machine};没有为 None。读不出、形状不对 → ValueError(一句原因)。"""
    def shape(doc) -> Optional[str]:
        if doc["pattern"] != pattern:
            return "里面写的 pattern 与所在位置对不上"
        if not all(isinstance(doc[k], str) for k in ("brief", "at", "machine")):
            return "brief、at、machine 不是字符串"
        return None

    return _load(Path(rounds_dir) / pattern / WAITING_FILE, {"schema", "pattern", "brief", "at", "machine"}, shape)


def pending_waiting(rounds_dir: Path, pattern: str, opened_mark: Optional[dict]) -> Optional[dict]:
    """还作数的等回话记号:opened_mark 是还作数的开轮记号(pending_opened 的结果),有它、这个 pattern 没有开着的轮、
    等回话记号不早于它时才作数(模块说明「等回话记号」);否则为 None。读不出 → ValueError(同 waiting)。"""
    if opened_mark is None or open_rounds(rounds_dir, pattern):
        return None
    mark = waiting(rounds_dir, pattern)
    return mark if mark is not None and mark["at"] >= opened_mark["at"] else None


def words_of(st: Status) -> tuple[str, str]:
    """给会话看的步名与该谁(STEP_WORDS;等他回话时第 2 步该他回话)。"""
    name, who = STEP_WORDS[st.step]
    return (name, WAITING_WHO) if st.waiting else (name, who)


def heading(rounds_dir: Path, pattern: str) -> str:
    """给他的每条消息开头怎么写(给会话看的一行):现在到哪照页头的写法,在走的一轮「round N · ask」,两轮之间「look」;
    不写第几步——页头不数步,look 也不算一轮里的步。"""
    step = status(rounds_dir, pattern).step
    at = STEP_NAMES[step] if step == 1 else f"round {numbers(rounds_dir, pattern).ordinal} · {STEP_NAMES[step]}"
    return f"给他的消息开头写「（{at}：…）」,冒号后一句该谁做什么;不写第几步"


def status_of(round_path, several: tuple = ()) -> Status:
    """开着的某一轮现在第几步(没记过是第 2 步,记号读不出也按没记过算、带上原因)。不看它交还了没有。"""
    R = Path(round_path)
    try:
        marks = marks_of(R)
    except ValueError as e:
        return Status(step=STEP_OF[None], round=R.stem, unreadable=(steps_path(R).name, str(e)), several=several)
    last = marks[-1]["mark"] if marks else None
    return Status(step=STEP_OF[last], round=R.stem, last=last, several=several)


def status(rounds_dir: Path, pattern: Optional[str]) -> Status:
    """这个 pattern 现在第几步(模块说明「四步与磁盘上的记录」)。pattern 为 None(没选 pattern)、轮次目录不在:第 1 步。
    开着的轮优先于开轮记号(定格之后那份记号已经没用,去掉之前也照开着的轮算)。记了开轮、还在等他回话时第 2 步带上
    waiting;等回话记号读不出时按没在等算、带上原因。"""
    if pattern is None:
        return Status(step=1)
    rounds = open_rounds(rounds_dir, pattern)
    if rounds:
        return status_of(rounds[-1], tuple(f.stem for f in rounds) if len(rounds) > 1 else ())
    try:
        mark = pending_opened(rounds_dir, pattern)
    except ValueError as e:
        return Status(step=1, unreadable=(OPENED_FILE, str(e)))
    if mark is None:
        return Status(step=1)
    try:
        wait = pending_waiting(rounds_dir, pattern, mark)
    except ValueError as e:
        return Status(step=2, opened_at=mark["at"], unreadable=(WAITING_FILE, str(e)))
    return Status(step=2, opened_at=mark["at"], waiting=wait["brief"] if wait else None)


def statuses(rounds_dir: Path) -> dict[str, Status]:
    """轮次目录里每个 pattern 目录的 status;不在里面的 pattern 是第 1 步。"""
    return {d.name: status(rounds_dir, d.name) for d in _pattern_dirs(rounds_dir, None)}


def changed_path(round_path) -> Path:
    """一轮的改了几处记录(round 文件旁的 <R 去掉 .json>.changed.yaml)。"""
    R = Path(round_path)
    return R.with_name(R.stem + CHANGED_SUFFIX)


def _is_count(v) -> bool:
    """是不是一个处数:不小于 0 的整数(True / False 不算)。"""
    return isinstance(v, int) and not isinstance(v, bool) and v >= 0


def changed_of(round_path) -> Optional[int]:
    """一轮交还时存下的改了几处;没有这份记录为 None。读不出、形状不对 → ValueError(一句原因)。不看它交还了没有。"""
    R = Path(round_path)

    def shape(doc) -> Optional[str]:
        if doc["pattern"] != R.parent.name or doc["round"] != R.stem:
            return "里面写的 pattern 或 round 与所在位置对不上"
        if not _is_count(doc["changed"]):
            return f"changed 不是不小于 0 的整数：{doc['changed']!r}"
        if not isinstance(doc["at"], str) or not isinstance(doc["machine"], str):
            return "at、machine 不是字符串"
        return None

    doc = _load(changed_path(R), {"schema", "pattern", "round", "changed", "at", "machine"}, shape)
    return None if doc is None else doc["changed"]


def numbers(rounds_dir: Path, pattern: str) -> Numbers:
    """这个 pattern 是第几轮、一轮的数按哪一轮算、那一轮改了几处(模块说明「第几轮」「改了几处」)。开着的轮照
    open_rounds 认(同 status:不止一轮开着时按最后一轮)。改了几处只在那一轮由交还记录走完时读:还开着的轮没有;
    旧流程的轮(走完的是改版报告)没有;记录读不出时为 None、带上原因。"""
    files = round_paths(rounds_dir, pattern)
    stems = [f.stem for f in files]
    still = open_rounds(rounds_dir, pattern)
    if still:
        k = stems.index(still[-1].stem) + 1
        return Numbers(ordinal=k, round=still[-1].stem, round_ordinal=k)
    if not files:
        return Numbers(ordinal=1)
    R = files[-1]
    n = Numbers(ordinal=len(files) + 1, round=R.stem, round_ordinal=len(files))
    if closing(R).name != R.stem + HANDBACK_SUFFIX:
        return n
    try:
        return replace(n, changed=changed_of(R))
    except ValueError as e:
        return replace(n, unreadable=(changed_path(R).name, str(e)))


# ---------------------------------------------------------------- 写

def _now(now: Optional[dt.datetime]) -> str:
    t = (now or dt.datetime.now(dt.timezone.utc)).astimezone(dt.timezone.utc).replace(microsecond=0)
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def _check_machine(machine: str) -> None:
    if not re.fullmatch(MACHINE_PATTERN, machine or ""):
        raise ValueError(f"机器名不合格:{machine!r}")


def _write(p: Path, doc: Mapping, head: str = _HEAD) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(f".{p.name}.{os.getpid()}.tmp")
    tmp.write_text(head + yaml.safe_dump(dict(doc), allow_unicode=True, sort_keys=False), encoding="utf-8")
    os.replace(tmp, p)


# check: verdict
def mark_opened(rounds_dir: Path, pattern: str, *, machine: str, now: Optional[dt.datetime] = None) -> Optional[dict]:
    """记开轮(他在会话里说开轮、开头判断给出新开之后):返回写下的记号;已经记过为 None(什么也不做)。
    这个 pattern 有开着的轮、pattern 名不合格、已有的记号读不出 → Refused;机器名不合格 → ValueError。"""
    _check_machine(machine)
    if not isinstance(pattern, str) or not pattern or "/" in pattern or pattern.startswith((".", "_")):
        raise Refused([f"pattern 名不合格:{pattern!r}"])
    rounds = open_rounds(rounds_dir, pattern)
    if rounds:
        raise Refused([f"{pattern} 有开着的轮({'、'.join(f.name for f in rounds)}):续跑那一轮,不另开"])
    try:
        if pending_opened(rounds_dir, pattern) is not None:
            return None
    except ValueError as e:
        raise Refused([f"开轮记号 {OPENED_FILE} 读不出({e}):先弄清是谁写坏的,不要手修"]) from None
    doc = {"schema": SCHEMA, "pattern": pattern, "at": _now(now), "machine": machine}
    _write(Path(rounds_dir) / pattern / OPENED_FILE, doc)
    return doc


def clear_opened(pattern_dir: Path) -> bool:
    """去掉 pattern_dir(<轮次目录>/<pattern>)里的开轮记号:定格写下 round 文件时、这一轮提前结束时、他改主意不开时调。
    等回话记号跟着开轮记号走,一起去掉。返回开轮记号去掉了没有(本来就没有为 False)。"""
    clear_waiting(pattern_dir)
    return _remove(Path(pattern_dir) / OPENED_FILE)


def mark_waiting(rounds_dir: Path, pattern: str, brief: str, *, machine: str,
                 now: Optional[dt.datetime] = None) -> Optional[dict]:
    """记等回话记号(tool_fixes.brief 存下说明记录 brief 之后调):返回写下的记号。开轮记号不作数(没记开轮、已交还、
    读不出)、这个 pattern 有开着的轮时什么也不做、返回 None:只有开轮之后、定格之前等他回话才算第 2 步该他。
    同一 pattern 再记一次(重跑了 brief)换成新的那份说明。机器名不合格 → ValueError。"""
    _check_machine(machine)
    try:
        mark = pending_opened(rounds_dir, pattern)
    except ValueError:
        return None
    if mark is None or open_rounds(rounds_dir, pattern):
        return None
    doc = {"schema": SCHEMA, "pattern": pattern, "brief": brief, "at": _now(now), "machine": machine}
    _write(Path(rounds_dir) / pattern / WAITING_FILE, doc, _WAITING_HEAD)
    return doc


def clear_waiting(pattern_dir: Path) -> bool:
    """去掉 pattern_dir(<轮次目录>/<pattern>)里的等回话记号:他回话后 apply 时、不跑 apply 就往下走时(命令 replied)、
    clear_opened 时调。返回去掉了没有(本来就没有为 False)。"""
    return _remove(Path(pattern_dir) / WAITING_FILE)


def save_changed(round_path, changed: int, *, machine: str, now: Optional[dt.datetime] = None) -> dict:
    """存一轮的改了几处(交还前的检查全过、存交还那几句之前调,path2_web/annotation/backlog.py 的 check):返回写下的
    记录。已有的换成这一份(上一次存了它、交还那几句却没存下时,重跑照新算的存)。changed 不是不小于 0 的整数、
    机器名不合格 → ValueError。"""
    _check_machine(machine)
    if not _is_count(changed):
        raise ValueError(f"改了几处不是不小于 0 的整数:{changed!r}")
    R = Path(round_path)
    doc = {"schema": SCHEMA, "pattern": R.parent.name, "round": R.stem, "changed": changed, "at": _now(now),
           "machine": machine}
    _write(changed_path(R), doc, _CHANGED_HEAD)
    return doc


def _remove(p: Path) -> bool:
    if not p.exists():
        return False
    p.unlink()
    return True


# check: verdict
def record(round_path, mark: str, *, machine: str, now: Optional[dt.datetime] = None) -> Optional[dict]:
    """记一轮的记号(只给会话侧命令用)。返回记下的那一项;已经记到这一个为 None(什么也不做)。
    round 文件不在、不是定格写的、不在 <轮次目录>/<pattern>/ 下、已交还,记号名不认识,往回记,记号文件读不出 → Refused;
    机器名不合格 → ValueError(会话侧命令取的是配置的机器名,配置错了照常报错)。"""
    from path2_web.annotation.round_checks import CheckError, load_round      # 推迟导入:round_checks 也引本模块
    _check_machine(machine)
    if mark not in MARKS:
        raise Refused([f"记号 {mark!r} 不认识(认识的:{'、'.join(MARKS)})"])
    R = Path(round_path)
    if not ROUND_NAME.fullmatch(R.stem) or R.suffix != ".json":
        raise Refused([f"{R.name} 不是 round 文件的名字(<YYYY-MM-DD>-<n>.json)"])
    try:
        load_round(R, R.parent.name)
    except CheckError as e:
        raise Refused([f"{e}:只在定格之后、交还之前的一轮里记"]) from None
    done = closing(R)
    if done is not None:
        raise Refused([f"这一轮已经交还({done.name} 已存下):交还之后回到第 1 步,不再记"])
    try:
        marks = marks_of(R)
    except ValueError as e:
        raise Refused([f"记号文件 {steps_path(R).name} 读不出({e}):先弄清是谁写坏的,不要手修"]) from None
    if marks:
        last = marks[-1]["mark"]
        if last == mark:
            return None
        if MARKS.index(mark) < MARKS.index(last):
            raise Refused([f"这一轮已经记到 {last}(第 {STEP_OF[last]} 步),不往回记 {mark}"])
    entry = {"mark": mark, "at": _now(now), "machine": machine}
    _write(steps_path(R), {"schema": SCHEMA, "pattern": R.parent.name, "round": R.stem, "marks": [*marks, entry]})
    return entry
