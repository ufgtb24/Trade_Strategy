"""挪出去:工具或 skill 出毛病时,把受影响的那一处挪出这一轮——不交给他、不写进他的东西,记一条毛病、记一格旁注
(页面上写「下一轮处理」,不提工具;贴在反馈旁的不显示),其余照常走;下一轮那一处回来(spec §5.1)。annotation-round 的会话侧命令
`.claude/skills/annotation-round/scripts/move_out.py` 是它的外壳。

为什么要有它
------------
- 防工具毛病让标注停下,也防会话自己放行:检查不过、脚本报错时只有两条路——这一轮自己漏做的补上重跑;会话认为是
  工具本身错了,挪出去。没有放行开关;交还前的检查对挪出去的那一处不拦(backlog 模块说明),其余照查。
- 挪出去是三样一起做(记毛病、贴旁注、交还时计进「几处挪到下一轮」),分开做会漏一样;这里一次做完,同一处重做
  不重记。

那一处(place)
--------------
毛病记录 place 字段里的键,由贴旁注的地方生成(place_key),同一处两次生成同一个字符串:
- 一条他的反馈 → 它的编号(f-…);一道题 → 题号(q-…);一张样本 → 样本编号(s-…);一张图 → 「股票 日期」;
- 整轮(WHOLE_ROUND,「整轮」):挪出去的正是这一轮要做的(定格失败、改过的 app 处处跑崩、剩下没有可问的)。
反馈的键就是编号本身,backlog 第 3 项「挪出去也算反馈的去处」按 place 切开后含不含反馈编号认,照样认得。

毛病记录里的两种(都是来源 moved_out,按 moved_out 字段分;字段见 tool_bugs 模块说明)
- moved_out 为真:这一处挪出去了。places_moved 只数它。
- moved_out 为假、带 deferral:回来的那一处又出了毛病,改成问他一题(见下「第二次」;places_deferred)。
- moved_out 为假、不带 deferral(not_moved):工具在这一处出了毛病,会话绕过去照常做了(如查内部词把正当的词拦了、
  换个说法发了出去);没有贴的地方的(交还那几句被拦错)place 记整轮。修的人照样读到这两种。

挪一处(move)
--------------
- 这一轮要开着:round 文件在、还没交还(开着的轮的认法在 path2_web/annotation/round_step.py)。
- 这一轮已挪过同一处:不重记,旁注不在就补上。续跑重做这一步不会变成「第二次」。
- 第二次:这一处在这一轮 round 文件的 backlog.carried 里(上一轮挪出去、这一轮回来要做的),或上一轮它已经改成问他
  (上一轮有它带 deferral 的那条,不挪第三次)——不挪、不贴,记一条改成问他的毛病(这一次又出的毛病,修的人要知道
  上次的没修好),拒绝(SecondTime)并给出摆一道 deferral 题要贴的那张图;交还前的检查要有贴着它、还摆着或这一轮摆的
  那道题(上一轮那道还没答就算)(spec §5.1「同一处第二次又被挪出去,不再挪第三次,当轮改成用业务话问他一题」;
  防同一处一轮轮挪下去)。只看紧挨着的上一轮:更早挪过、中间一轮照常做完了的一处再出毛病,隔着照常做的一轮,不是
  一轮轮挪下去,算新的一次(未安排人审:他会不会更想这时也被问)。
- 先核旁注写得下(贴的地方在不在、形状),再记毛病、再写旁注:旁注被拒不留下一条没有旁注的毛病。
- 返回这一轮挪出去的处数(places_moved:交还那几句里的「几处挪到下一轮」,与交还前的检查报的同一个数)。

提前结束(end_early)
--------------------
只在这一轮确实交不出东西时才行,否则就是放行(跳过交还前的检查,下一轮定格又把基准换掉,漏的就再也找不回):
round 文件不在(定格失败);或现在的 app 在这一轮每只股票上都跑崩(改过的 app 处处跑崩)。app 在哪只股票上还跑得起来
的拒——剩下没有可问的也一样:照常走完交还前的检查(挪出去的那几处不拦),交还那几句里说一句。
- 记一条 place 为整轮的毛病;round 文件不在(定格没做成)时去掉开轮记号(round_step.py),页头回到第 1 步;
  round 文件在时,把告诉他的那一句(查过内部词,pattern 名与 node 名放过)存成
  <R>.handback.md:这一轮就此交还,「开着的轮」(定格到交还)照它认——一轮一直开着,修好的工具改动就合不进来
  (annotation-fix 的 window.py merge:动到页面以外的只在没有开着的轮时合)。
- 整轮不算「第二次」、不贴旁注、不计进「几处挪到下一轮」;下一轮开轮把这一轮挪出去的、这一轮列回来却没做的都接着
  列回来(backlog 的 carried)。
"""
from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Mapping, Optional

from path2_web.annotation import internal_words, round_step, tool_bugs
from path2_web.annotation import remarks as RA

WHOLE_ROUND = "整轮"
HANDBACK_SUFFIX = round_step.HANDBACK_SUFFIX   # 交还那几句(backlog.HANDBACK_SUFFIX 引这里的)
_ID = re.compile(r"[fqs]-[A-Za-z0-9]+-[1-9]\d*")
_CHART = re.compile(r"(\S+) (\d{4}-\d{2}-\d{2})")
_PIN_OF_ID = {"f": "feedback", "q": "question", "s": "sample"}


class Refused(Exception):
    """不挪:reasons 是每一条原因(给会话看)。"""

    def __init__(self, reasons: list[str]):
        super().__init__(";".join(reasons))
        self.reasons = reasons


class SecondTime(Refused):
    """同一处上一轮挪出去、这一轮回来了又出毛病:不挪,改成问他一题。bug 是记下的这一次(没挪的那种;这一轮已记过
    为 None),chart 是那道 deferral 题要贴的图 (股票, 日期),不带图的题为 None。"""

    def __init__(self, reasons: list[str], bug: Optional[dict], chart: Optional[tuple[str, str]]):
        super().__init__(reasons)
        self.bug = bug
        self.chart = chart


@dataclass
class Moved:
    """挪一处的结果:bug 是这一次记下的毛病(这一轮已挪过的为 None);note 是这一次写下的旁注(已在的为 None);count 是
    这一轮挪出去的处数。"""
    place: str
    bug: Optional[dict]
    note: Optional[dict]
    count: int

    @property
    def already(self) -> bool:
        """这一处这一轮之前已挪过(这一次没重记)。"""
        return self.bug is None


@dataclass
class Ended:
    """提前结束的结果:bug 是记下的毛病;saved 是存下的 <R>.handback.md(round 文件不在为 None)。"""
    bug: dict
    saved: Optional[Path] = None


@dataclass(frozen=True)
class Problem:
    """记进毛病记录的那几样:哪一步、为什么、他的原话或报错、让他多花了什么、像哪一类。"""
    step: str
    reason: str
    quotes: tuple = ()
    errors: tuple = ()
    cost: Optional[str] = None
    category: Optional[str] = None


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


def _entries(bugs: tool_bugs.Reading, pattern: str, stem: str, moved: bool) -> list[dict]:
    """这一轮来源 moved_out 的条目里,挪出去了(moved 为真)或没挪的那几条,不含整轮,按记下的先后。"""
    rnd = bug_round(pattern, stem)
    return [e for e in bugs.entries if e["source"] == tool_bugs.MOVED_OUT and e["round"] == rnd
            and e["moved_out"] is moved and e["place"] != WHOLE_ROUND]


def places_moved(bugs: tool_bugs.Reading, pattern: str, stem: str) -> list[str]:
    """这一轮挪出去的各处的键(提前结束记的整轮、没挪的不算)。"""
    return [e["place"] for e in _entries(bugs, pattern, stem, True)]


def places_deferred(bugs: tool_bugs.Reading, pattern: str, stem: str) -> list[str]:
    """这一轮回来了又出毛病、改成问他的各处的键(没挪、带 deferral 的)。"""
    return [e["place"] for e in _entries(bugs, pattern, stem, False) if e.get("deferral")]


def places_worked_around(bugs: tool_bugs.Reading, pattern: str, stem: str) -> list[str]:
    """这一轮工具出了毛病、会话绕过去照常做了的各处的键(没挪、不带 deferral 的;整轮那条不在其中)。"""
    return [e["place"] for e in _entries(bugs, pattern, stem, False) if not e.get("deferral")]


def ended_early(bugs: tool_bugs.Reading, pattern: str, stem: str) -> bool:
    """这一轮提前结束过(毛病记录里这一轮有整轮那一条)。"""
    rnd = bug_round(pattern, stem)
    return any(e["source"] == tool_bugs.MOVED_OUT and e["round"] == rnd and e["place"] == WHOLE_ROUND
               and e["moved_out"] for e in bugs.entries)


def chart_of_place(place: str, facts: RA.Facts) -> Optional[tuple[str, str]]:
    """那一处落在哪张图上 (股票, 日期):反馈取它的起点那天,样本取样本日,题取它贴着的图,图就是它;找不到为 None。"""
    pin = pin_of(place) or {}
    if "feedback" in pin:
        fb = facts.feedback.get(pin["feedback"])
        return (fb["symbol"], fb["start"]) if fb else None
    return RA.chart_of(pin, facts) if pin else None


# ---------------------------------------------------------------- 挪一处、只记不挪

# check: verdict
def move(round_path, pin: Mapping, problem: Problem, *, machine: str, read_result: Mapping,
         now: Optional[dt.datetime] = None) -> Moved:
    """把 pin 指的那一处挪出 round_path 这一轮(模块说明「挪一处」)。read_result 是 store.read_annotations 的结果
    (核贴的地方在不在)。不合格 → Refused;第二次 → SecondTime(已记下没挪的那一条)。"""
    R, pattern, rnd = _open_round(round_path)
    rounds = R.parent.parent
    place = place_key(pin)
    facts = RA.facts(read_result, _empty_ledger(), rounds, pattern)
    draft = {"round": R.stem, "kind": RA.DEFERRED, **pin}
    why = RA.where_problems(draft, facts)
    if why:
        raise Refused(why)
    came_back = place in ((rnd.get("backlog") or {}).get("carried") or ())
    if came_back or place in _asked_last_round(R, pattern):
        bug = _record(rounds, pattern, R.stem, place, problem, machine=machine, moved=False, deferral=True, now=now)
        why = "上一轮挪出去过、这一轮回来了,不挪第二次" if came_back else "上一轮已经因为工具的毛病改成问他、这一轮又出了毛病,不再挪"
        raise SecondTime([f"{_shown(place, facts)} {why}:改成问他一题——用业务话说这一处是什么、工具在这里做不了什么、"
                          "请他定怎么办,摆成贴着它的 deferral 题(上一轮那道还摆着没答就不用再摆);交还前的检查要这道题"],
                         bug, chart_of_place(place, facts))
    bug = _record(rounds, pattern, R.stem, place, problem, machine=machine, moved=True, now=now)
    note = None
    if not any(RA.same_pin(n, pin) and n["round"] == R.stem for n in _deferred(rounds, pattern)):
        note = RA.write(rounds, pattern, draft, facts, machine=machine, now=now)
    count = len(places_moved(tool_bugs.read(rounds), pattern, R.stem))
    return Moved(place=place, bug=bug, note=note, count=count)


# check: verdict
def not_moved(round_path, pin: Optional[Mapping], problem: Problem, *, machine: str, read_result: Mapping,
              now: Optional[dt.datetime] = None) -> Optional[dict]:
    """工具在这一处出了毛病,会话绕过去照常做了(这一处没挪):只记一条没挪的毛病,不贴旁注、不计数、不要题。pin 为 None
    时没有贴的地方(交还那几句被拦错),place 记整轮。返回记下的(这一轮同一处已记过为 None)。这一轮没开着、贴的地方
    不在 → Refused。"""
    R, pattern, _rnd = _open_round(round_path)
    if pin is not None:
        facts = RA.facts(read_result, _empty_ledger(), R.parent.parent, pattern)
        why = RA.where_problems({"round": R.stem, "kind": RA.DEFERRED, **pin}, facts)
        if why:
            raise Refused(why)
    place = WHOLE_ROUND if pin is None else place_key(pin)
    return _record(R.parent.parent, pattern, R.stem, place, problem, machine=machine, moved=False, now=now)


# ---------------------------------------------------------------- 提前结束

# check: verdict
def end_early(round_path, problem: Problem, *, say: str, machine: str, allowed: Iterable[str] = (),
              cfg: Optional[dict] = None, registry=None, now: Optional[dt.datetime] = None) -> Ended:
    """这一轮提前结束(模块说明「提前结束」)。say 是告诉他的那一句;allowed 是查内部词时另放过的词(pattern 名、node
    名);cfg、registry 跑 app 用(缺省同页面后端)。round 文件不在(定格失败)只记毛病;已交还、改过 app 还跑得起来
    → Refused。"""
    R = Path(round_path)
    pattern = R.parent.name
    if not say.strip():
        raise Refused(["告诉他的那一句是空的:一句话说这一轮为什么提前结束"])
    words = internal_words.find(say, (pattern, *allowed))
    if words:
        raise Refused([f"告诉他的那一句里{internal_words.describe(words)}"])
    if R.exists():
        _R, _p, rnd = _open_round(R)
        why = _still_runs(rnd, cfg=cfg, registry=registry)
        if why:
            raise Refused([why])
    bug = tool_bugs.record_moved_out(R.parent.parent, rnd=bug_round(pattern, R.stem), step=problem.step,
                                     place=WHOLE_ROUND, reason=problem.reason, machine=machine, quotes=problem.quotes,
                                     errors=problem.errors, cost=problem.cost, category=problem.category, now=now)
    saved = None
    if R.exists():
        saved = R.with_name(R.stem + HANDBACK_SUFFIX)
        saved.write_text(say.rstrip("\n") + "\n", encoding="utf-8")
    else:
        round_step.clear_opened(R.parent)    # 定格没做成:记过的开轮就此作罢,页头回到第 1 步
    return Ended(bug=bug, saved=saved)


def _still_runs(rnd: Mapping, *, cfg: Optional[dict], registry) -> Optional[str]:
    """这一轮交不交得出东西:没有 app,或现在的 app 在这一轮每只股票上都跑崩(读不到行情的不算跑得起来),为 None;
    在哪只股票上跑得起来,返回拒的原因。"""
    from path2_web.annotation import revision
    from path2_web.config import load_config
    found = revision._find_mapping(rnd["pattern"], revision._registry() if registry is None else registry)
    if found is None:
        return None
    _m, mod = found
    cfg = load_config() if cfg is None else cfg
    symbols = sorted(rnd.get("buys") or {})
    load = getattr(mod, "load_params", None)
    params = load() if callable(load) and symbols else None
    ran = []
    for sym in symbols:
        try:
            revision.run_app(mod, cfg, sym, revision.FIRST_DAY, revision.TRAIN_END, params, revision.LABEL_HORIZON)
        except Exception:      # noqa: BLE001  app 自己跑崩(哪种异常都算)或读不到行情:都不算跑得起来
            continue
        ran.append(sym)
    if not ran:
        return None
    return (f"app 在 {'、'.join(ran)} 上跑得起来:不是提前结束的情形,照常走完交还前的检查(检查判错的那一处挪出去,"
            "剩下没有可问的也照常交还、在交还那几句里说)")


# ---------------------------------------------------------------- 内部

# check: verdict
def _open_round(round_path) -> tuple[Path, str, dict]:
    """round 文件要在、是定格写的、在 <轮次目录>/<pattern>/ 下、还没交还;返回 (路径, pattern, 内容)。"""
    from path2_web.annotation.round_checks import CheckError, load_round
    R = Path(round_path)
    try:
        rnd = load_round(R, R.parent.name)
    except CheckError as e:
        raise Refused([f"{e}:挪出去要在开着的一轮里(定格之后、交还之前)"]) from None
    done = round_step.closing(R)
    if done is not None:
        what = "交还那几句" if done.name.endswith(HANDBACK_SUFFIX) else "改版报告"
        raise Refused([f"这一轮已经交还({what} {done.name} 已存下):交还之后不再挪,下一轮照常做"])
    return R, R.parent.name, rnd


# check: verdict
def _asked_last_round(R: Path, pattern: str) -> list[str]:
    """紧挨着 R 的上一轮里回来了又出毛病、改成问他的各处(places_deferred):这一轮同一处再出毛病也不挪(不挪第三次)。"""
    from path2_web.annotation.round_checks import CheckError, round_files
    try:
        names = [f.name for f in round_files(R.parent, pattern)]
    except CheckError as e:
        raise Refused([f"{e}:认不出上一轮是哪个,先把它修好再挪"]) from None
    k = names.index(R.name) if R.name in names else 0
    if k == 0:
        return []
    return places_deferred(tool_bugs.read(R.parent.parent), pattern, Path(names[k - 1]).stem)


def _record(rounds: Path, pattern: str, stem: str, place: str, problem: Problem, *, machine: str, moved: bool,
            now: Optional[dt.datetime], deferral: bool = False) -> Optional[dict]:
    """记一条来源 moved_out 的毛病(moved 说这一处挪出去没有,deferral 说没挪的那一处改成问他);这一轮同一处同一种
    已记过的不重记,返回 None。"""
    rnd = bug_round(pattern, stem)
    if any(e["source"] == tool_bugs.MOVED_OUT and e["round"] == rnd and e["place"] == place
           and e["moved_out"] is moved and bool(e.get("deferral")) == deferral for e in tool_bugs.read(rounds).entries):
        return None
    return tool_bugs.record_moved_out(rounds, rnd=bug_round(pattern, stem), step=problem.step, place=place,
                                      reason=problem.reason, machine=machine, quotes=problem.quotes,
                                      errors=problem.errors, cost=problem.cost, category=problem.category, now=now,
                                      moved=moved, deferral=deferral)


def _empty_ledger():
    """空账本:旁注只查贴的地方在不在,不读账本里的读法与条件。"""
    from path2_web.annotation import ledger as L
    return L.read_session(None)


def _deferred(rounds: Path, pattern: str) -> list[dict]:
    """这个 pattern 的全部挪出去的旁注(还贴着的与已过了那一轮的)。"""
    r = RA.read(rounds, pattern)
    return [n for n in r.remarks + r.expired if n["kind"] == RA.DEFERRED]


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
