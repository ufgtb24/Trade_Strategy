"""一轮走到哪一步:用户眼里一轮是四步(spec §1.2;页头「下一步」一格的步名照 spec「agent 默认」D2),这里存、读「现在
第几步」,也是「开着的轮」唯一的认法。annotation-round 的会话侧命令 `.claude/skills/annotation-round/scripts/round_step.py`
(记一步)、round_state.py(开头判断与续跑,path2_web/annotation/round_checks.py 的 opening / resume)和页面后端的
GET /progress(页头那一格)都读这里。

为什么要有它
------------
- 他两轮之间只开着页面,也要知道现在到哪一步、该谁做什么(§7.1 进度显示)。
- 会话断了或被压缩之后,照磁盘上记的这一步接着走,不凭印象(spec §6.1 P 类)。
- 「开着的轮」(定格到交还)管着一轮进行中不换规矩(合、撤工具修改)、挪出去只在开着的轮里收、定格拦「还有没走完的
  一轮」:几处各认各的,一处改了认法另一处没跟上,新流程交还之后下一轮就定格不了。认法只在这里写一处。

四步与磁盘上的记录
------------------
    1 看图    他     没有开着的轮
    2 出题中  skill  开着的轮里还没记过步(定格就是开轮:round 文件在,就进了第 2 步)
    3 答题    他     最后记的是 asked(出题完:题摆好、开轮那条消息发出)
    4 改版中  skill  最后记的是 answered(答题完:他说「答完了」或「先改吧」)或 revised(改版完:差交还前的检查与交还)
交还就是存下交还那几句(<R>.handback.md,交还前的检查全过时存,提前结束的一轮也存):之后回到第 1 步。
四步的先后、谁做什么、每一步做完怎么告诉对方,写在 SKILL.md「一轮四步」。

开着的轮:这个 pattern 的轮次目录里有 round 文件(名字 `<YYYY-MM-DD>-<n>.json`,定格写的),同名的交还记录
(.handback.md)与旧流程的改版报告(.report.md,只看在不在、不读内容:旧流程走完的一轮只有它)都没有。

步记录存在哪(只经会话侧命令写,后端只读投影给页面)
--------------------------------------------------
- 一轮一份,放在 round 文件旁:`<轮次目录>/<pattern>/<R 去掉 .json>.steps.yaml`。轮次目录随 Syncthing 在两台机器间
  同步、不进 git,两台都看得到;一轮只由跑它的那个会话写,不会两台同时写同一份。
- 不用 .json 结尾:那一层的 `*.json` 是 round 文件,读各轮的代码按它扫,还没更新代码的那台机器会把它当成读不出的
  round 文件停下。不放进日期打头的子目录:重放(scripts/replay.py)把子目录里日期不晚于那一轮的文件拷进那一轮
  自己的副本,定格之前就会看到它;放在 round 文件旁,重放只随前几轮的文件一起拷。
- 内容 {schema, pattern, round, steps: [{step, at, machine}, …]},steps 按记的先后,只往后加;step 是 asked /
  answered / revised,at 是记的时刻(UTC,到秒),machine 是记的机器。整份先写临时文件再改名,不会读到写了一半的。
- 只往前记:已经记到的那一步再记一次什么也不做(续跑重做这一步不出错);往回记拒(asked 之后不再记 asked 之前的)。
  可以跳过一步(他没等摆完就说「先改吧」时直接记 answered)。

给读的人的取法
- open_rounds(rounds_dir, pattern=None):开着的轮的 round 文件,按 pattern、先后排;
- closing(round_path):这一轮交还了没有(交还记录或旧流程的报告的路径,没有为 None);
- status(rounds_dir, pattern):这个 pattern 现在第几步(Status);statuses(rounds_dir):轮次目录里每个 pattern 的;
- steps_of(round_path):一轮记过的步;
- record(round_path, step, machine=...):记一步(只给会话侧命令用);不合格 → Refused。
"""
from __future__ import annotations

import datetime as dt
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import yaml

SCHEMA = 1
SUFFIX = ".steps.yaml"
HANDBACK_SUFFIX = ".handback.md"    # 交还那几句(交还前的检查全过时存,path2_web/annotation/backlog.py;提前结束也存)
REPORT_SUFFIX = ".report.md"        # 旧流程走完的改版报告(只看在不在)
ASKED, ANSWERED, REVISED = "asked", "answered", "revised"
STEPS = (ASKED, ANSWERED, REVISED)  # 记的先后
STEP_OF = {None: 2, ASKED: 3, ANSWERED: 4, REVISED: 4}   # 最后记的那一步 → 四步里的第几步
TOTAL = 4
ROUND_NAME = re.compile(r"\d{4}-\d{2}-\d{2}-[1-9]\d*")
_MACHINE = re.compile(r"[A-Za-z0-9_]+")


class Refused(Exception):
    """不记:reasons 是每一条原因(给会话看)。"""

    def __init__(self, reasons: list[str]):
        super().__init__(";".join(reasons))
        self.reasons = reasons


@dataclass(frozen=True)
class Status:
    """一个 pattern 现在第几步。step:1~4;round:开着的那一轮(round 文件名去掉 .json),第 1 步为 None;last:那一轮
    步记录里最后一步(asked / answered / revised),没记过为 None;problems:读不出的步记录、不止一轮开着,每条一句
    (unreadable:读不出的那份 (文件名, 原因);several:开着的几轮的名字)。几轮都开着时按最后一轮算。"""
    step: int
    round: Optional[str] = None
    last: Optional[str] = None
    unreadable: Optional[tuple[str, str]] = None
    several: tuple = ()

    @property
    def problems(self) -> list[str]:
        out = []
        if self.several:
            out.append(f"不止一轮开着({'、'.join(self.several)}),按最后一轮算")
        if self.unreadable:
            out.append(f"步记录 {self.unreadable[0]} 读不出({self.unreadable[1]}),按还没记过步算")
        return out

    def to_dict(self) -> dict:
        return {"step": self.step, "round": self.round, "last": self.last,
                "unreadable": list(self.unreadable) if self.unreadable else None, "several": list(self.several)}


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
    """开着的轮(模块说明):round 文件在、还没交还;按 pattern、先后排。不给 pattern 时看轮次目录下每个 pattern。"""
    return [f for d in _pattern_dirs(rounds_dir, pattern) for f in round_paths(d.parent, d.name) if closing(f) is None]


# ---------------------------------------------------------------- 读

def steps_path(round_path) -> Path:
    R = Path(round_path)
    return R.with_name(R.stem + SUFFIX)


def steps_of(round_path) -> list[dict]:
    """一轮记过的步(按记的先后);没有步记录为 []。读不出、形状不对 → ValueError(一句原因)。"""
    p = steps_path(round_path)
    if not p.exists():
        return []
    try:
        doc = yaml.safe_load(p.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as e:
        raise ValueError(f"读不出({type(e).__name__})") from None
    why = _shape(doc, Path(round_path))
    if why:
        raise ValueError(why)
    return list(doc["steps"])


def _shape(doc, R: Path) -> Optional[str]:
    if not isinstance(doc, dict) or set(doc) != {"schema", "pattern", "round", "steps"}:
        return "不是 {schema, pattern, round, steps}"
    if doc["schema"] != SCHEMA:
        return f"格式版本 {doc['schema']!r} 这份代码不认识(认识的是 {SCHEMA})"
    if doc["pattern"] != R.parent.name or doc["round"] != R.stem:
        return "里面写的 pattern 或 round 与所在位置对不上"
    steps = doc["steps"]
    if not isinstance(steps, list):
        return "steps 不是列表"
    seen = -1
    for s in steps:
        if not isinstance(s, dict) or set(s) != {"step", "at", "machine"} or s["step"] not in STEPS \
                or not isinstance(s["at"], str) or not isinstance(s["machine"], str):
            return f"steps 里有一项形状不对:{s!r}"
        k = STEPS.index(s["step"])
        if k <= seen:
            return "steps 不是只往前记的"
        seen = k
    return None


def status(rounds_dir: Path, pattern: Optional[str]) -> Status:
    """这个 pattern 现在第几步(模块说明「四步与磁盘上的记录」)。pattern 为 None(没选 pattern)、轮次目录不在:第 1 步。"""
    if pattern is None:
        return Status(step=1)
    rounds = open_rounds(rounds_dir, pattern)
    if not rounds:
        return Status(step=1)
    R = rounds[-1]
    several = tuple(f.stem for f in rounds) if len(rounds) > 1 else ()
    try:
        steps = steps_of(R)
    except ValueError as e:
        return Status(step=STEP_OF[None], round=R.stem, unreadable=(steps_path(R).name, str(e)), several=several)
    last = steps[-1]["step"] if steps else None
    return Status(step=STEP_OF[last], round=R.stem, last=last, several=several)


def statuses(rounds_dir: Path) -> dict[str, Status]:
    """轮次目录里每个 pattern 目录的 status;不在里面的 pattern 是第 1 步。"""
    return {d.name: status(rounds_dir, d.name) for d in _pattern_dirs(rounds_dir, None)}


# ---------------------------------------------------------------- 写

def record(round_path, step: str, *, machine: str, now: Optional[dt.datetime] = None) -> Optional[dict]:
    """记一步(只给会话侧命令用)。返回记下的那一项;已经记到这一步为 None(什么也不做)。
    round 文件不在、不是定格写的、不在 <轮次目录>/<pattern>/ 下、已交还,步名不认识,往回记,步记录读不出 → Refused。"""
    from path2_web.annotation.round_checks import CheckError, load_round      # 推迟导入:round_checks 也引本模块
    if not _MACHINE.fullmatch(machine or ""):
        raise ValueError(f"机器名不合格:{machine!r}")
    if step not in STEPS:
        raise Refused([f"步名 {step!r} 不认识(认识的:{'、'.join(STEPS)})"])
    R = Path(round_path)
    if not ROUND_NAME.fullmatch(R.stem) or R.suffix != ".json":
        raise Refused([f"{R.name} 不是 round 文件的名字(<YYYY-MM-DD>-<n>.json)"])
    try:
        load_round(R, R.parent.name)
    except CheckError as e:
        raise Refused([f"{e}:步只记在定格之后、交还之前的一轮里"]) from None
    done = closing(R)
    if done is not None:
        raise Refused([f"这一轮已经交还({done.name} 已存下):交还之后回到第 1 步,不再记步"])
    try:
        steps = steps_of(R)
    except ValueError as e:
        raise Refused([f"步记录 {steps_path(R).name} {e}:先弄清是谁写坏的,不要手修"]) from None
    if steps:
        last = steps[-1]["step"]
        if last == step:
            return None
        if STEPS.index(step) < STEPS.index(last):
            raise Refused([f"这一轮已经记到 {last}(第 {STEP_OF[last]} 步),不往回记 {step}"])
    t = (now or dt.datetime.now(dt.timezone.utc)).astimezone(dt.timezone.utc).replace(microsecond=0)
    entry = {"step": step, "at": t.strftime("%Y-%m-%dT%H:%M:%SZ"), "machine": machine}
    doc = {"schema": SCHEMA, "pattern": R.parent.name, "round": R.stem, "steps": [*steps, entry]}
    p = steps_path(R)
    tmp = p.with_name(f".{p.name}.{os.getpid()}.tmp")
    tmp.write_text("# 这一轮走到哪一步:只经 annotation-round 的 round_step.py 写(path2_web/annotation/round_step.py)\n"
                   + yaml.safe_dump(doc, allow_unicode=True, sort_keys=False), encoding="utf-8")
    os.replace(tmp, p)
    return entry
