"""把他说到的毛病交给维修窗口(deliver):他说了修的交过去、断了的接上,都走这里;大件拆成的票交给调度窗口(dispatch);标注对话记下一条时
告诉客服(tell_desk),他在那里说了修的转给客服安排(ask_desk),普通对话里聊出来的转给开着的客服(carried),弹出客服(pop_desk)。窗口活没活、什么算断了、还能不能再开一个、什么是大件,认法在 fix_window.py;命令行是
.claude/skills/annotation-fix/scripts/window.py 的 open 与 dispatch。

点名的几件归哪个维修窗口:
- 指明了哪个(to)的归它,在别的维修窗口手上正在改的也转得走,另给出叫那边停手的话;叫它开新的(new),开不了就拒绝,什么也不动(NoWay)。
- 都没指明的归先开的那个,一个都没开就弹一个。
断了的顺带接上,各回各的,没指明归谁的断了的也一样:原主开着、停住了,叫醒它;原主关了,还能再开一个就用原来的对话重开它(查好的都还在),
不能就归开着的那个,从原来的分支接着做。防的是一股脑塞给同一个窗口:有关联的、查了一半的,换到别处都得从头看。

- 交给开着的:这几条归它,给出要发给它的话(脚本发不了,会话用 SendMessage 发)。没送到也不丢:清单里已经归它,它改下一件之前
  会重看。同一段对话开着两处时不发:发给旧的那个,对话记录会岔成两支。
- 要弹的,先写归谁再弹,没弹成的退回弹之前的样子:弹窗要几十秒,这期间另一个窗口跑 here 会把看着没人管的认走,两边同修。
- 整段锁着(one_at_a_time),here 的认领拿同一把锁:两段对话同时交,不会弹出第三个。

开没开成只看预先定好的对话编号 WAIT 秒内有没有登记;没开成给他一条能粘贴的命令,不自动重试(会开出两个)。代理端口连不上的不开
(窗口看着正常、其实一直在重试)。查不成现在开着哪些对话的也不开:当成一个都没开,会多开出一个。弹之前等他的手停下来(_hands_off):
弹窗会抢键盘。

调度窗口同一套弹法,只是同一个仓库至多一个:已经有活着的就不弹,票留着、记在清单里。大件的票都做完了,交的时候顺手把那条标成修好
(以后票归了档、或在另一台上看,都不会又算成没修)。

客服由他打 /annotation-support 开,哪一步、在哪个对话里都行,不按走到哪一步替他弹(他 2026-12-24 定);一台机器至多一个。打在新对话里,那个对话
就是客服(客服已经在别处开着的,把聊出来的毛病转过去,他不用重说,2026-12-24 定);打在手上有别的活、当不了客服的对话里(tool_bug.py desk 认),用这套弹法另弹一个。每次都起新的,不接着开关掉的那个:它要用的都在清单里。
标注对话不等客服:客服没开着,记下的也在清单里,它开场时自己会看到,所以不为一条毛病去弹它。他在那里说了修的,客服开着就由客服分好窗口再交
(他 2026-12-24 定);没开着、没查到、同一段客服开着两处(发不了消息)的,直接交给维修窗口,不等。

只认主目录的轮次目录:给的是别的目录(试跑、测试)时什么也不开、不写,只说一句。
"""
from __future__ import annotations

import datetime as dt
import fcntl
import html
import os
import re
import shlex
import socket
import subprocess
import tempfile
import time
import uuid
from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Iterable, Optional
from urllib.parse import urlsplit

from path2_web.annotation import fix_window as F
from path2_web.annotation import tool_bugs as tb

WAIT = 10.0                   # 弹窗之后等对话登记多少秒(正常不到半秒;待验证:机器很忙时)
STILL, PATIENCE = 2.0, 20.0   # 弹窗之前等他的手停下几秒、最多等几秒(待验证)
TITLE = "标注工具"                             # 桌面提醒的标题;在哪个窗口写在正文里
BIN_ENV = "ANNOTATION_FIX_BIN"                # 设了就只用这个目录里的 ghostty、notify-send:测试的总闸(tests/conftest.py)
GO_ON = "你接着标，"                           # 没交成的那句里;普通对话里说修的去掉它,他不在标注
MINE = "归这个窗口了"
NEW = "new"                                   # 归一个还没弹出来的维修窗口
HERE = "uv run python .claude/skills/annotation-fix/scripts/window.py here"
NOTED, QUIET = "清单里已经有了", "它几分钟没动静，看板会叫他去说一声"      # 发给客服的没送到也不要紧的缘由:等它去问修不修的,等它安排的
DESK_CMD = f'claude --name {F.DESK_NAME} "/{F.DESK_SKILL}"'       # 他自己开客服


@dataclass(frozen=True)
class Routed:
    """转给客服安排的 es:to 是客服现在的名字,boxed 是它正弹着选择框,lines 是叫会话把哪句话发给它。"""
    to: str
    es: list[dict]
    boxed: bool
    lines: list[str]


class NoWay(tb.Refused):
    """指明的那个窗口认不出、不收新的,或者开不了新的:什么也没动。"""


@dataclass
class Given:
    """点名的里交到一个窗口的 es:to 是它现在的名字,new 是不是刚弹出来的,boxed 是不是正弹着选择框。"""
    to: str
    es: list[dict] = field(default_factory=list)
    new: bool = False
    boxed: bool = False


@dataclass
class Sent:
    """交得怎样:lines 是会话照着做、照着说的几行;manual 是点名的没交成时要他做的一句(给他看的话),都交成了为 None;given 是点名的交到了哪几个
    窗口,本来就在自己手上的不算。只点名一件的直接用 to、new、boxed(fix_window.noted_line)。"""
    lines: list[str] = field(default_factory=list)
    manual: Optional[str] = None
    given: list[Given] = field(default_factory=list)

    @property
    def to(self) -> str:
        return self.given[0].to if self.given else F.NAME

    @property
    def new(self) -> bool:
        return any(g.new for g in self.given)

    @property
    def boxed(self) -> bool:
        return any(g.boxed for g in self.given)


def deliver(rounds: Path, main: Path, machine: str, ids: Iterable[str] = (), *, to: Optional[str] = None, new: bool = False,
            read_through: bool = False, dry_run: bool = False) -> Sent:
    """把 ids 和断了的都交出去(模块说明),ids 里先不修的从此算他要修。to 是归哪个开着的维修窗口(它现在的名字,或对话编号的开头),new 是另开一个;
    走不通的 → NoWay。read_through:另叫它从头看一遍标注时的对话。没有要交的什么也不做。别的出错只当没交成:毛病已经记下了,报成记不了,会话会再
    记一条。"""
    try:
        return _deliver(rounds, main, machine, set(ids), to, new, read_through, dry_run)
    except NoWay:
        raise
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError, tb.Refused) as e:
        return Sent(manual=f"交的时候出错了（{e}）。{GO_ON}我过会儿再交一次。")


def _trial(rounds: Path, main: Path) -> bool:
    """用的不是这个仓库真的轮次目录:试跑或测试,不弹窗口、不发消息。"""
    return Path(rounds).resolve() != tb.rounds_dir_of(main).resolve()


def _deliver(rounds: Path, main: Path, machine: str, ids: set[str], to: Optional[str], new: bool, read_through: bool, dry_run: bool) -> Sent:
    if _trial(rounds, main):
        return Sent(["（试跑：不交给维修窗口）"] if ids else [])
    with one_at_a_time():
        running = F.agents()
        b = F.look(rounds, lambda: main, machine, running) if running is not None else None
        aim = _aim(b, to, new) if b else None                 # 要拒绝的,什么都还没写
        said = {e["id"] for e in tb.read(rounds).entries if e["id"] in ids and "aside" in e and "tickets" not in e}
        if not dry_run:                                       # 他说了修,先记下来:这次没弹成的,之后算断了的,会接着交
            tb.put(rounds, said, aside=None)
        if b is None:
            return Sent(manual=f"没查到维修窗口开没开着，怕多弹出一个。{GO_ON}我过会儿再交一次。")
        for e in b.entries if not dry_run else ():
            if "tickets" in e and e["status"] == tb.RECORDED and b.done(e):
                tb.update(rounds, e["id"], machine=machine, status=tb.FIXED)
        todo = [e for e in b.left if e["id"] in ids and (e["id"] in said or "to_desk" in e or _movable(b, e, aim))]
        goes, home = _plan(b, todo, [e for e in b.loose if e["id"] not in ids], aim)
        if read_through:
            goes.setdefault(aim or home, [])
        kept = {s for e in b.left if (s := F.owner(e)) in b.windows and F.transcript_of(s)}       # 关了、手上还留着几件的:以后会重开,不和它重名
        names = {F.name_of(s, b.live) for s in {*b.seats, *goes, *kept} - {NEW}}
        fresh = next(n for i in range(1, 99) if (n := F.NAME + (f" {i}" if i > 1 else "")) not in names)
        sent, failed = Sent(), []
        for session in sorted(goes, key=lambda s: (s not in b.seats, s == NEW)):         # 开着的先交,再重开关了的,最后弹新的
            es, through = goes[session], read_through and session == (aim or home)
            part = (_hand_over(b, session, es, main, rounds, through, dry_run) if session in b.seats else
                    _open(b, None if session == NEW else session, fresh, es, main, rounds, through, dry_run))
            asked = [e for e in es if e["id"] in ids]
            sent.lines += part.lines
            if asked or through or not ids and not read_through:
                sent.given += [replace(g, es=asked) for g in part.given]
                failed += [part.manual] if part.manual else []
            elif part.manual:
                sent.lines.append(f"另有 {len(es)} 件断了的没接上，和刚交的不是一回事。把这句告诉他：{part.manual}")
        sent.manual = " ".join(dict.fromkeys(failed)) or None
        return sent


def _aim(b: F.Board, to: Optional[str], new: bool) -> Optional[str]:
    """指明的是哪个窗口:对话编号,或 NEW;都没指明为 None。走不通 → NoWay,写明为什么、现在开着哪几个。"""
    if not (new or to):
        return None
    seats = [ln for s in b.seats for ln in F.seat_lines(b, s)]
    now = "\n现在开着的：\n" + "\n".join(seats) + f"\n归其中一个：{F.OPEN} <编号>… --to \"<窗口名>\"" if seats else "\n现在一个也没开"
    if new:
        if no := b.why_full():
            raise NoWay([f"开不了新的维修窗口：{no}{now}"])
        return NEW
    hit = [s for s in b.seats if F.name_of(s, b.live) == to] or [s for s in b.seats if s.startswith(to)]
    if len(hit) != 1:
        raise NoWay([(f"叫「{to}」的维修窗口不止一个，改写对话编号的开头：{'、'.join(s[:8] for s in hit)}" if hit else
                      f"没有叫「{to}」、开着的维修窗口") + now])
    if hit[0] in b.late:
        raise NoWay([f"「{to}」不收新的了：{b.why_full()}，归先开的那个{now}"])
    return hit[0]


def _movable(b: F.Board, e: dict, aim: Optional[str]) -> bool:
    """点名的这一件现在交不交得出去:没有人在做的都行;在维修窗口手上、或在自己手上正在改的,指明了归另一个才行。"""
    s = F.owner(e)
    return b.state(e) in (None, F.CLOSED, F.STOPPED) or bool(
        aim and s != aim and b.state(e) in (F.WORKING, F.WAITING) and (s == _me() or s in b.seats))


def _plan(b: F.Board, todo: list[dict], loose: list[dict], aim: Optional[str]) -> tuple[dict[str, list[dict]], str]:
    """点名的 todo、断了的 loose 各归哪个窗口(模块说明):({对话编号或 NEW: 几件}, 没有原主的归哪个)。"""
    room = b.limit - len(b.seats) - (aim == NEW)
    gone = [e for e in [*([] if aim else todo), *loose] if b.state(e) == F.CLOSED]
    again = [s for s in dict.fromkeys(_windows(b, gone)) if s in b.windows and F.transcript_of(s)][:max(room, 0)]
    home = next(iter([*b.taking, *again]), NEW)

    def whose(e: dict) -> str:
        s = F.owner(e)
        if aim and e in todo:
            return aim
        return s if s in again or s in b.taking or b.state(e) == F.STOPPED else home
    goes: dict[str, list[dict]] = {}
    for e in [*todo, *loose]:
        goes.setdefault(whose(e), []).append(e)
    return goes, home


def pop_desk(rounds: Path, main: Path) -> Optional[str]:
    """另弹一个客服窗口、登记成客服(模块说明)。弹成了为 None,没弹成、只是试跑的是给他看的一句。调它的已经拿着 one_at_a_time、核过没有开着的客服:
    这里再拿那把锁会自己等死。"""
    if _trial(rounds, main):
        return "（试跑：不弹客服窗口）"
    paste = f"另开一个终端，粘贴这一行：`cd {shlex.quote(str(main))} && {DESK_CMD}`"
    session = str(uuid.uuid4())
    try:
        F.register(main, session, "脚本弹出来的", kind=tb.DESK)
        return _pop(main, ["--session-id", session, "--name", F.DESK_NAME, f"/{F.DESK_SKILL}"], session, then=f"再{paste}")
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as e:
        return f"弹的时候出错了（{e}）。{paste}"


def tell_desk(rounds: Path, main: Path, e: dict) -> list[str]:
    """标注对话记下一条以后打印的:给他看的一行(fix_window.kept_line),客服开着时另有叫会话把哪句话发给它。没开着、没查到、只是试跑的不发
    (模块说明)。"""
    running = {} if _trial(rounds, main) else F.agents()
    desk = F.desk_of(main, running) if running else None
    if not desk:
        return [F.kept_line(e, None, unsure=running is None)]
    return [F.kept_line(e, F.name_of(desk, running, F.DESK_NAME)),
            *desk_message(running, desk, main, f"清单里多了一条标注工具的毛病：{e['id']} {F.what(e)}。请先查原因、写进记录，再问他修不修。")]


def desk_message(running: dict, desk: str, main: Path, text: str, anyway: str = NOTED) -> list[str]:
    """叫会话把 text 发给开着的客服:发给谁、原样发什么(anyway 同 _send);它手上的说明旧了的,前面叫它先重读。同一段客服开着两处的不发(同 message)。"""
    if len(running[desk]) > 1:
        return []
    if F.stale_rules(F.transcript_of(desk), lambda: main, F.DESK_SKILL):
        text = f"你手上的说明旧了：先重读 .claude/skills/{F.DESK_SKILL}/SKILL.md，往后照它做。\n{text}"
    return _send(running[desk][0], F.name_of(desk, running, F.DESK_NAME), text, anyway)


def ask_desk(rounds: Path, main: Path, machine: str, ids: Iterable[str], *, dry_run: bool = False) -> Optional[Routed]:
    """他在标注对话、转给客服的普通对话里说了修 ids 这几条:客服开着,就记成转给它安排的(tool_bugs 的 to_desk)。已经有人在做的、修好了的不转。一件也没转——客服没开着、没查到、
    开着两处、只是试跑、中途出错——为 None,照旧直接交(deliver)。以前归过的不是这台的维修窗口的(普通对话、另一台的窗口),从此不算在那边手上:不然
    客服没安排就关了时没有人接,另一台的窗口也还当成自己的。"""
    if _trial(rounds, main):
        return None
    try:
        with one_at_a_time():
            running = F.agents()
            desk = F.desk_of(main, running) if running else None
            if not desk or len(running[desk]) > 1:
                return None
            b, ids = F.look(rounds, lambda: main, machine, running), set(ids)
            es = [e for e in b.left if e["id"] in ids and "tickets" not in e and ("aside" in e or _movable(b, e, None))]
            if es and not dry_run:
                tb.put_to_desk(rounds, [e["id"] for e in es], machine)
                tb.put(rounds, [e["id"] for e in es if "window" in e and not (e["window"]["machine"] == machine and F.owner(e) in b.windows)], window=None)
        if not es:
            return None
        text = f"{_told_fix(es)}请照说明「别的对话发来消息」做。"
        return Routed(F.name_of(desk, running, F.DESK_NAME), es, b.desk_boxed, desk_message(running, desk, main, text, QUIET))
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError, tb.Refused):
        return None


def _told_fix(es: list[dict]) -> str:
    """发给客服的:这几件他说了修,它该做什么。"""
    return (f"他在别的对话里说了要修：{'；'.join(f'{e["id"]} {F.what(e)}' for e in es)}。查原因、写进记录，分好归哪个窗口就直接交，不再问他修不修："
            f"{F.OPEN} {' '.join(e['id'] for e in es)} --arranged。")


def carried(rounds: Path, main: Path, machine: str, e: dict, manual: Optional[str] = None) -> list[str]:
    """普通对话里聊出来的转给开着的客服,记下 e 以后打印的:给他看的一段,叫会话把哪句话发给客服。这段对话里记的、还没着落的(没说修的、等客服安排的、客服
    没开着就直接往外交的)都写在里面:几件的记完只贴、只发一次。没开着、没查到、只是试跑的不发,给他看的照实写。manual 是 e 直接交、没交成时要他做的。"""
    running = {} if _trial(rounds, main) else F.agents()
    desk = F.desk_of(main, running) if running else None
    b = F.look(rounds, lambda: main, machine, running)
    here = [x for x in b.left if x.get("session") == e.get("session") != F.owner(x)]
    ask = [x for x in F.unoffered(b) if x in here]
    fix = [x for x in here if "to_desk" in x and (b.arranging(x) or x in b.loose)]
    twice = bool(desk) and len(running[desk]) > 1
    given = [x for x in here if x not in fix and (x in b.loose or "aside" not in x and F.owner(x) in b.windows and not F.waits(x))] if twice or not desk else []
    line = F.carried_line(b, ask, fix, given, F.name_of(desk, running, F.DESK_NAME) if desk else None, manual=(manual or "").replace(GO_ON, ""), twice=twice)
    if not desk or not (ask or fix):
        return [line]
    text = (_told_fix(fix) if fix else "") + (
        f"他在别的对话里聊到、没说要不要修的：{'；'.join(f'{x["id"]} {F.what(x)}' for x in ask)}。查原因、写进记录，再问他修不修。" if ask else "")
    anyway = NOTED if not fix else QUIET if not ask else f"{NOTED}；他说了修的，{QUIET}"
    return [line, *desk_message(running, desk, main, f"{text}请照说明「别的对话发来消息」做。", anyway)]


def dispatch(rounds: Path, main: Path, machine: str, ids: list[str], folder: str) -> Sent:
    """大件拆好的票交给调度窗口(模块说明):ids 从此看 folder 里的票,没有活着的调度窗口就弹一个。"""
    if _trial(rounds, main):
        return Sent(["（试跑：不弹调度窗口）"])
    with one_at_a_time():
        tb.put(rounds, ids, tickets={"dir": folder, "machine": machine}, window=None, to_desk=None, aside=None)
        b = F.look(rounds, lambda: main, machine, F.agents())
        doing = b.doing
        if doing is None:
            session = str(uuid.uuid4())
            if manual := _pop(main, ["--session-id", session, "--name", F.BIG, f"/parallel-tickets {folder}"], session):
                return Sent(manual=manual)
            late = "".join(f"\n「{F.name_of(s, b.live)}」从现在起不再收新的，修完手上的就闲着；不用关它，不用跟他提" for s in b.seats[1:])
            return Sent([f"弹出了「{F.BIG}」窗口（在 {machine} 上）。告诉他：开始了，在「{F.BIG}」窗口里做，要你定的也在那边问你。关了它就"
                         f"停下，说一声能接着做。{late}"])
    if folder in doing:
        return Sent(["没弹，做这一套的调度窗口已经开着。告诉他：做它的窗口开着，到那边说「继续」就行。"])
    return Sent([f"没弹，同一个仓库只能有一个调度窗口{'' if doing else '（认不出开着的那个在做哪一套）'}。告诉他：已经有一个调度窗口在做别的；"
                 "它做完了请关掉它，说一声，我再开这个。"])


def own(rounds: Path, entries: Iterable[dict], session: str, machine: str) -> None:
    """这几条归这个窗口;本来就归它的只去掉先不修,在等什么照旧。"""
    for e in entries:
        same = F.owner(e) == session
        tb.put(rounds, [e["id"]], aside=None, tickets=None, window=e["window"] if same else
               {"session": session, "machine": machine, "at": tb._iso(dt.datetime.now(dt.timezone.utc))}, to_desk=None)


def message(b: F.Board, session: str, text: str) -> list[str]:
    """叫会话把 text 发给 session 那个活着的窗口:发给谁、原样发什么。"""
    rows, name = b.live[session], F.name_of(session, b.live)
    if len(rows) > 1:
        return [f"「{name}」那段对话同时开着两处，不发消息：清单里已经写上了，它改下一件之前会看到"]
    return _send(rows[0], name, text, "它改下一件之前会重看清单")


def _send(row: dict, name: str, text: str, anyway: str) -> list[str]:
    """发给谁(row 是 agents 里它那一行)、原样发什么;anyway 是没送到也不要紧的缘由。"""
    return [f"用 SendMessage 发给 `uds:/run/user/{os.getuid()}/cc-socks/{row['pid']}.sock`（「{name}」），原样发（没送到也不要紧，{anyway}）：",
            f"{text}不用回这条消息。"]


def _me() -> Optional[str]:
    """跑命令的这段对话的编号。"""
    return os.environ.get("CLAUDE_CODE_SESSION_ID")


def _windows(b: F.Board, entries: list[dict]) -> list[str]:
    """entries 归过的、这台机器上的维修窗口,后交给它的在前。"""
    mine = [e["window"] for e in entries if e.get("window", {}).get("machine") == b.machine]
    return [w["session"] for w in sorted(mine, key=lambda w: w["at"], reverse=True)]


def _origin(b: F.Board, e: dict, session: str) -> str:
    """从别的窗口转来的这一件,原来那边怎样了。"""
    was = F.owner(e)
    if was in (None, session):
        return ""
    if e["window"]["machine"] != b.machine:
        return f"（原来在 {e['window']['machine']} 上，那边的分支这台没有）"
    if was in b.live:
        return f"（从「{b.where(e)}」转来，那边不改它了）"
    return f"（原来在「{b.where(e)}」改，那边关了：`here` 列着它原来分支的，从那里接着做）"


def _hand_over(b: F.Board, session: str, es: list[dict], main: Path, rounds: Path, read_through: bool, dry_run: bool) -> Sent:
    """窗口开着:归它,给出要发给它的话;从另一个开着的窗口手上转走的,另给出叫那边停手的话。"""
    name = F.name_of(session, b.live)
    if dry_run:
        return Sent([f"「{name}」开着（{session}）：不弹窗，转给它 {len(es)} 件"])
    own(rounds, es, session, b.machine)
    stop = _stop_there(b, es, session, name)
    if session == _me():
        return Sent([MINE, *stop])
    parts = []
    if F.stale_rules(F.transcript_of(session), lambda: main, "annotation-fix"):
        parts.append("你手上的说明旧了：先重读 .claude/skills/annotation-fix/SKILL.md，往后照它做。")
    if es:
        names = "\n".join(f"- {e['id']} {F.what(e)}{_origin(b, e, session)}" for e in es)
        parts.append(f"这几条归你修，现在没有人在改：\n{names}\n他要修，不用再问他要不要修。先跑 `{HERE}` 看每件到哪了，原话看 "
                     f"`{F.BUG} show <编号>`。" + ("一次来了几件：照说明第 3 节，先全部查完原因、分好再动手。" if len(es) > 1 else ""))
    if read_through:
        parts.append("他想让你把标注时的对话从头看一遍，找出工具让他不顺、他却没提的地方：照说明第 5 节做。")
    return Sent([*stop, *message(b, session, "\n".join(parts))], given=[Given(name, boxed=b.boxed(session))])


def _stop_there(b: F.Board, es: list[dict], session: Optional[str], name: str) -> list[str]:
    """这几件里从别的开着的维修窗口手上转走的:叫那边停手的话,一个窗口一条。是自己手上的不用。"""
    out = []
    for was in b.seats:
        if was not in (_me(), session) and (mine := [e for e in es if F.owner(e) == was]):
            listed = "；".join(f"{e['id']} {F.what(e)}" for e in mine)
            out += message(b, was, f"停手，转给「{name}」了：{listed}。已经提交的，每个提交逐个 `git revert`；别的照常改。")
    return out


def _open(b: F.Board, old: Optional[str], fresh: str, es: list[dict], main: Path, rounds: Path, read_through: bool, dry_run: bool) -> Sent:
    """弹窗:old 是关了、要用原来的对话重开的那个,没有就弹一个叫 fresh 的。先写归谁再弹,没弹成的退回去(模块说明)。"""
    session, name = old or str(uuid.uuid4()), F.name_of(old, {}) if old else fresh
    prompt = " ".join(["/annotation-fix", *([] if read_through else [e["id"] for e in es])])
    args = ["-r", old, prompt] if old else ["--session-id", session, "--name", fresh, prompt]
    if dry_run:
        return Sent([f"{'重开原来的' if old else '弹一个新的'}「{name}」：", shlex.join(_command(main, "<脚本>")), "<脚本>：", _script(args)])
    F.register(main, session, "脚本弹出来的")
    own(rounds, es, session, b.machine)
    manual: Optional[str] = "没弹成。"
    try:
        manual = _pop(main, args, session)
    finally:
        if manual:
            for e in es:
                tb.put(rounds, [e["id"]], window=e.get("window"), to_desk=e.get("to_desk"))
    if manual:
        return Sent(manual=manual)
    return Sent([f"{'重开' if old else '弹出'}了「{name}」（在 {b.machine} 上）", *_stop_there(b, es, session, name)],
                given=[Given(name, new=not old)])


# ---------------------------------------------------------------- 弹窗

@contextmanager
def one_at_a_time():
    """查有没有开着的、弹、登记、记下归谁,一次只许一个(模块说明)。"""
    with open(Path(tempfile.gettempdir()) / f"annotation-fix-{os.getuid()}.lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def _pop(main: Path, args: list[str], session: str, then: str = "再跟我说一声，我接着弹。") -> Optional[str]:
    """代理通着、等他的手停下来,弹一个跑 `claude <args>` 的窗口。弹成了为 None,没弹成是要他做的一句(给他看的话);then 是代理没开的,他打开
    以后做什么。"""
    if down := _proxy_down():
        return f"{down}。请先把代理打开，{then}"
    _hands_off()
    if failed := _launch(main, args, session):
        if args[0] == "--session-id":                # 原来那个编号这次可能已经占用了:登记过的换一个、登记成同一种,别的不带编号
            args = args[2:]
            if kind := F.registered_as(main, session):
                args = ["--session-id", str(uuid.uuid4()), *args]
                F.register(main, args[1], "给他粘贴的那一行", kind=kind)
        by_hand = shlex.join(["claude", *args])
        return f"{failed}另开一个终端，粘贴这一行：`cd {shlex.quote(str(main))} && {by_hand}`"
    return None


def _proxy_down() -> Optional[str]:
    """代理的端口连不上时说一句;连得上为 None。地址照新窗口会用的认:~/.bashrc 里设的(它自己会先打一行字,取末行)。"""
    url = ""
    try:
        r = subprocess.run(["bash", "-ic", 'echo; echo "$https_proxy"'], capture_output=True, text=True, timeout=20,
                           start_new_session=True)
        url = (r.stdout.splitlines() or [""])[-1]
        where = urlsplit(url)
        socket.create_connection((where.hostname, where.port), timeout=2).close()
    except (OSError, ValueError, TypeError, subprocess.TimeoutExpired):
        return f"代理没开（{url or '没设 https_proxy'}）"
    return None


def _hands_off() -> None:
    """等他的手停下 STILL 秒,最多等 PATIENCE 秒。GNOME 给得出键盘鼠标空闲了多久;问不出(别的桌面)就不等。"""
    end = time.monotonic() + PATIENCE
    while time.monotonic() < end:
        try:
            r = subprocess.run([_program("gdbus"), "call", "--session", "--dest", "org.gnome.Mutter.IdleMonitor", "--object-path",
                                "/org/gnome/Mutter/IdleMonitor/Core", "--method", "org.gnome.Mutter.IdleMonitor.GetIdletime"],
                               capture_output=True, text=True, timeout=2)
        except (OSError, subprocess.TimeoutExpired):
            return
        idle = re.search(r"uint64 (\d+)", r.stdout)
        if not idle or int(idle[1]) >= STILL * 1000:
            return
        time.sleep(0.3)


def _script(args: list[str]) -> str:
    """窗口里跑的脚本:起对话,退出后留在 shell 里,报错看得见;一开头删掉自己。"""
    return f'rm -f -- "${{0:?}}"\n{shlex.join(["claude", *args])}\nexec bash\n'


def _program(name: str) -> str:
    """和他的桌面打交道的命令用哪个:BIN_ENV 指了目录就只用那里的;否则优先用装在 home 目录里的,PATH 里的 ghostty 可能是临时挂载的,它重启后
    就没了。"""
    if only := os.environ.get(BIN_ENV):
        return str(Path(only) / name)
    installed = Path.home() / ".local" / "bin" / name
    return str(installed) if installed.exists() else name


def notify(text: str) -> None:
    """发一条桌面提醒;发不出去不碍事(页头和客服也看得到)。正文认标记写法,引他的话要转义。"""
    try:
        subprocess.run([_program("notify-send"), "--", TITLE, html.escape(text, quote=False)], capture_output=True, timeout=5)
    except (OSError, subprocess.TimeoutExpired):
        pass


def _command(main: Path, script: str) -> list[str]:
    """弹窗的命令。用交互的 bash 跑脚本:代理和 claude 的启动参数都写在 ~/.bashrc 里。"""
    return [_program("ghostty"), "+new-window", f"--working-directory={main}", "-e", "bash", "-i", script]


def _launch(main: Path, args: list[str], session: str) -> Optional[str]:
    """弹窗,等这段对话登记。开成了为 None;没开成给要他做的前半句:肯定没弹出来的直接贴命令,弹没弹说不准的先看一眼。"""
    fd, path = tempfile.mkstemp(prefix="annotation-fix-", suffix=".sh")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(_script(args))
    try:
        sent = subprocess.run(_command(main, path), capture_output=True, timeout=WAIT).returncode == 0
    except subprocess.TimeoutExpired:        # 命令没返回,窗口可能还是弹出来了:照样等它登记
        sent = True
    except OSError:
        sent = False
    if not sent:
        os.unlink(path)
        return "请你"
    end = time.monotonic() + WAIT
    while time.monotonic() < end:
        if session in (F.agents() or {}):
            return None
        time.sleep(0.2)
    return "请你看一眼：真有新窗口，就照它的提示按完；没有，就"
