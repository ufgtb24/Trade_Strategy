"""挪出去:工具或 skill 出毛病时,把受影响的那一处挪出这一轮——不交给他、不写进他的东西,记一条毛病、页面上那一处
贴一格旁注「这一轮先不做、下一轮补」,其余照常走;下一轮那一处回来(spec §5.1)。annotation-round 的会话侧命令
`.claude/skills/annotation-round/scripts/move_out.py` 是它的外壳。

为什么要有它
------------
- 防工具毛病让标注停下(过去 21 次没有一次真走不下去),也防会话自己放行:检查不过、脚本报错时只有两条路——这一轮
  自己漏做的补上重跑;会话认为是工具本身错了,挪出去。没有放行开关。
- 挪出去是三样一起做(记毛病、贴旁注、交还时计进「几处挪到下一轮」),分开做会漏一样;这里一次做完,同一处重做
  不重记。

那一处(place)
--------------
毛病记录 place 字段里的键,由贴旁注的地方生成(place_key),同一处两次生成同一个字符串:
- 一条他的反馈 → 它的编号(f-…);一道题 → 题号(q-…);一张样本 → 样本编号(s-…);一张图 → 「股票 日期」;
- 整轮(WHOLE_ROUND,「整轮」):挪出去的正是这一轮要做的(定格失败、改过的 app 处处跑崩、剩下没有可问的)。
反馈的键就是编号本身,backlog 第 3 项「挪出去也算反馈的去处」按 place 切开后含不含反馈编号认,照样认得。

挪一处(move)
--------------
- 这一轮要开着:round 文件在、还没交还(没有 <R>.handback.md,旧流程没有 <R>.report.md)。
- 这一轮已挪过同一处(毛病记录里这一轮有这一处):不重记,旁注不在就补上。续跑重做这一步不会变成「第二次」。
- 第二次:这一处在这一轮 round 文件的 backlog.carried 里(上一轮挪出去、这一轮回来要做的;只做一件事的一轮把它带到
  再下一轮)——不挪、不记、不贴,拒绝(SecondTime)并给出摆一道 deferral 题要贴的那张图:同一处不挪第三次,当轮改成
  用业务话问他一题(spec §5.1;防同一处一轮轮挪下去)。只认「回来了又要挪」:更早挪过、中间照常做过的一处再出
  毛病,算新的一次。
- 先核旁注写得下(贴的地方在不在、形状),再记毛病、再写旁注:旁注被拒不留下一条没有旁注的毛病。
- 返回这一轮挪出去的处数(places_moved:交还那几句里的「几处挪到下一轮」,与交还前的检查报的同一个数)。

提前结束(end_early)
--------------------
记一条 place 为整轮的毛病;round 文件在时,把告诉他的那一句(查过内部词,pattern 名与 node 名放过)存成
<R>.handback.md:这一轮就此交还,「开着的轮」(定格到交还)照它认——一轮一直开着,修好的工具改动就合不进来
(SKILL 红线 11)。定格失败、round 文件不在的,只记毛病。整轮不算「第二次」、不进下一轮的 carried(下一轮本来就
整轮重做)、不贴旁注、不计进「几处挪到下一轮」;不过交还前的检查:这一轮什么都没交给他,检查核的「交给他的东西
有没有漏」无从谈起。
"""
from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Mapping, Optional

from path2_web.annotation import internal_words, tool_bugs
from path2_web.annotation import remarks as RA

WHOLE_ROUND = "整轮"
HANDBACK_SUFFIX = ".handback.md"          # 同 backlog.HANDBACK_SUFFIX(交还那几句;backlog 引这里的)
_ID = re.compile(r"[fqs]-[A-Za-z0-9]+-[1-9]\d*")
_CHART = re.compile(r"(\S+) (\d{4}-\d{2}-\d{2})")
_PIN_OF_ID = {"f": "feedback", "q": "question", "s": "sample"}


class Refused(Exception):
    """不挪:reasons 是每一条原因(给会话看)。"""

    def __init__(self, reasons: list[str]):
        super().__init__(";".join(reasons))
        self.reasons = reasons


class SecondTime(Refused):
    """同一处上一轮挪出去、这一轮回来了又要挪:不挪,改成问他一题。chart 是那道 deferral 题要贴的图
    (股票, 日期),不带图的题为 None。"""

    def __init__(self, reasons: list[str], place: str, chart: Optional[tuple[str, str]]):
        super().__init__(reasons)
        self.place = place
        self.chart = chart


@dataclass
class Moved:
    """挪一处的结果:bug 是这一次记下的毛病(这一轮已挪过的为 None,already 为真);note 是这一次写下的旁注(已在的为
    None);count 是这一轮挪出去的处数。"""
    place: str
    bug: Optional[dict]
    note: Optional[dict]
    count: int
    already: bool = False


@dataclass
class Ended:
    """提前结束的结果:bug 是记下的毛病;saved 是存下的 <R>.handback.md(round 文件不在为 None)。"""
    bug: dict
    saved: Optional[Path] = None


# ---------------------------------------------------------------- 那一处

def place_key(pin: Mapping) -> str:
    """贴的地方(question / feedback / sample 之一,或 symbol + date)→ 那一处的键。"""
    for k in ("feedback", "question", "sample"):
        if k in pin:
            return str(pin[k])
    return f"{pin['symbol']} {pin['date']}"


def pin_of(place: str) -> Optional[dict]:
    """那一处的键 → 贴的地方;整轮、认不出的(旧写法的自由文字)为 None。"""
    if _ID.fullmatch(place):
        return {_PIN_OF_ID[place[0]]: place}
    m = _CHART.fullmatch(place)
    return {"symbol": m.group(1), "date": m.group(2)} if m else None


def bug_round(pattern: str, stem: str) -> str:
    """毛病记录里写的「哪一轮」:<pattern>/<round 名>(下一轮开轮按它把这一轮挪出去的列回来)。"""
    return f"{pattern}/{stem}"


def places_moved(bugs: tool_bugs.Reading, pattern: str, stem: str) -> list[str]:
    """这一轮挪出去的各处(毛病记录里这一轮的 moved_out,不含整轮)的键,按记下的先后。"""
    rnd = bug_round(pattern, stem)
    return [e["place"] for e in bugs.entries
            if e["source"] == tool_bugs.MOVED_OUT and e["round"] == rnd and e["place"] != WHOLE_ROUND]


def chart_of_place(place: str, facts: RA.Facts) -> Optional[tuple[str, str]]:
    """那一处落在哪张图上 (股票, 日期):反馈取它的起点那天,样本取样本日,题取它贴着的图,图就是它;找不到为 None。"""
    pin = pin_of(place) or {}
    if "feedback" in pin:
        fb = facts.feedback.get(pin["feedback"])
        return (fb["symbol"], fb["start"]) if fb else None
    return RA.chart_of(pin, facts) if pin else None


# ---------------------------------------------------------------- 挪一处

def move(round_path, pin: Mapping, *, step: str, reason: str, machine: str, read_result: Mapping,
         quotes: Iterable[str] = (), errors: Iterable[str] = (), cost: Optional[str] = None,
         category: Optional[str] = None, now: Optional[dt.datetime] = None) -> Moved:
    """把 pin 指的那一处挪出 round_path 这一轮(模块说明「挪一处」)。read_result 是 store.read_annotations 的结果
    (核贴的地方在不在)。不合格 → Refused;第二次 → SecondTime。"""
    R, pattern, rnd = _open_round(round_path)
    rounds = R.parent.parent
    place = place_key(pin)
    facts = RA.facts(read_result, _empty_ledger(), rounds, pattern)
    if place in ((rnd.get("backlog") or {}).get("carried") or ()):
        raise SecondTime([f"{_shown(place, facts)} 上一轮挪出去过、这一轮回来了,不挪第二次:改成问他一题——用业务话说"
                          "这一处是什么、工具在这里做不了什么、请他定怎么办,摆成 deferral 题"],
                         place, chart_of_place(place, facts))
    draft = {"round": R.stem, "kind": RA.DEFERRED, **pin}
    why = RA.where_problems(draft, facts)
    if why:
        raise Refused(why)
    bugs = tool_bugs.read(rounds)
    here = [e for e in bugs.entries if e["source"] == tool_bugs.MOVED_OUT
            and e["round"] == bug_round(pattern, R.stem) and e["place"] == place]
    bug = None
    if not here:
        bug = tool_bugs.record_moved_out(rounds, rnd=bug_round(pattern, R.stem), step=step, place=place, reason=reason,
                                         machine=machine, quotes=quotes, errors=errors, cost=cost, category=category,
                                         now=now)
    note = None
    if not any(_same_pin(n, pin) and n["round"] == R.stem for n in _deferred(rounds, pattern)):
        note = RA.write(rounds, pattern, draft, facts, machine=machine, now=now)
    count = len(places_moved(tool_bugs.read(rounds), pattern, R.stem))
    return Moved(place=place, bug=bug, note=note, count=count, already=bool(here))


def end_early(round_path, *, step: str, reason: str, say: str, machine: str, quotes: Iterable[str] = (),
              errors: Iterable[str] = (), allowed: Iterable[str] = (), cost: Optional[str] = None,
              category: Optional[str] = None, now: Optional[dt.datetime] = None) -> Ended:
    """这一轮提前结束(模块说明「提前结束」)。say 是告诉他的那一句;allowed 是查内部词时另放过的词(pattern 名、node
    名)。round 文件不在(定格失败)只记毛病;在而已交还 → Refused。"""
    R = Path(round_path)
    pattern = R.parent.name
    words = internal_words.find(say, (pattern, *allowed))
    if words:
        raise Refused([f"告诉他的那一句里{internal_words.describe(words)}"])
    if not say.strip():
        raise Refused(["告诉他的那一句是空的:一句话说这一轮为什么提前结束、已经开修"])
    if R.exists():
        _open_round(R)
    bug = tool_bugs.record_moved_out(R.parent.parent, rnd=bug_round(pattern, R.stem), step=step, place=WHOLE_ROUND,
                                     reason=reason, machine=machine, quotes=quotes, errors=errors, cost=cost,
                                     category=category, now=now)
    saved = None
    if R.exists():
        saved = R.with_name(R.stem + HANDBACK_SUFFIX)
        saved.write_text(say.rstrip("\n") + "\n", encoding="utf-8")
    return Ended(bug=bug, saved=saved)


# ---------------------------------------------------------------- 内部

def _open_round(round_path) -> tuple[Path, str, dict]:
    """round 文件要在、是定格写的、在 <轮次目录>/<pattern>/ 下、还没交还;返回 (路径, pattern, 内容)。"""
    from path2_web.annotation.round_checks import CheckError, load_round
    R = Path(round_path)
    try:
        rnd = load_round(R, R.parent.name)
    except CheckError as e:
        raise Refused([f"{e}:挪出去要在开着的一轮里(定格之后、交还之前)"]) from None
    for suffix, what in ((HANDBACK_SUFFIX, "交还那几句"), (".report.md", "改版报告")):
        if R.with_name(R.stem + suffix).exists():
            raise Refused([f"这一轮已经交还({what} {R.stem + suffix} 已存下):交还之后不再挪,下一轮照常做"])
    return R, R.parent.name, rnd


def _empty_ledger():
    from path2_web.annotation import ledger as L
    return L.read_session(None)


def _deferred(rounds: Path, pattern: str) -> list[dict]:
    r = RA.read(rounds, pattern)
    return [n for n in r.remarks + r.expired if n["kind"] == RA.DEFERRED]


def _same_pin(note: Mapping, pin: Mapping) -> bool:
    return all(note.get(k) == pin.get(k) for k in ("question", "feedback", "sample", "symbol", "date"))


def _shown(place: str, facts: RA.Facts) -> str:
    """那一处给会话看的一句:反馈带股票与那段,图带股票与日子。"""
    pin = pin_of(place) or {}
    if "feedback" in pin and pin["feedback"] in facts.feedback:
        fb = facts.feedback[pin["feedback"]]
        span = fb["start"] if fb["start"] == fb["end"] else f"{fb['start']}～{fb['end']}"
        return f"反馈 {place}（{fb['symbol']} {span}）"
    if "question" in pin:
        return f"题 {place}"
    if "sample" in pin:
        return f"样本 {place}"
    return f"图 {place}"

