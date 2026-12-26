"""从维修看板、标注页头去一段对话所在的终端窗口(GET /repairs 给每件配上去处,POST /repairs/jump 真的去)。哪件轮到谁动、去哪个对话,在 fix_window.py 的
place;这里只管那段对话在哪个终端窗口、去不去得成。

- 窗口号从对话进程的环境里取(WINDOWID,终端给它里面的程序设的),不靠窗口标题。查去处(seat_of)只看不动;真去(jump)由 raise_window.py 在另一个进程里做。
- 去不成的各写明怎么办(Seat.how):几个对话开在同一个终端窗口里的,只到得了窗口,换不了标签页;关了的,给一行能粘贴的命令;在另一台机器上的,写是哪台;
  查不到窗口的(Wayland 下没有窗口号)、调了却没到最前的,写对话名。
- 只去清单里牵涉到的对话:页面给的是对话编号,在看板现在这几行的去处里找得到才去,不收窗口号、进程号、命令。防的是一个开着的网页能摆弄他的桌面。
- 和弹窗同一个总闸(fix_launch.BIN_ENV):设了就只跑那个目录里的 raise-window,测试、试跑里不会真去。
"""
from __future__ import annotations

import datetime as dt
import os
import shlex
import subprocess
import sys
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Optional

from path2_web.annotation import fix_launch as L
from path2_web.annotation import fix_window as F
from path2_web.annotation import tool_bugs as tb
from path2_web.tip_text import bi

JUMP, TAB, CLOSED, ELSEWHERE, UNKNOWN = "jump", "tab", "closed", "elsewhere", "unknown"
SCREEN = ("DISPLAY", "XAUTHORITY")


@dataclass(frozen=True)
class Seat:
    """去哪个窗口:session 是对话编号(没开着的客服、认不出的调度窗口为 None),name 是它现在的名字。how:jump 去得成 / tab 去得成,到了要他自己点标签 /
    closed 关了 / elsewhere 在另一台机器上 / unknown 查不到窗口。say 是要他做的一句(两种语言),paste 是给他粘贴的一行;不用他做什么的为 None。"""
    session: Optional[str]
    name: str
    how: str
    say: Optional[dict] = None
    paste: Optional[str] = None


def seat_of(b: F.Board, e: dict, p: F.Place) -> Optional[Seat]:
    """这一件的去处(只看不动);没有要去的为 None。"""
    if p.to is None:
        return None
    name, running = b.called(p.to), b.running or {}
    at = e.get("window", {}).get("machine")
    if p.to == F.owner(e) and at != b.machine:
        return Seat(None, name, ELSEWHERE, bi(f"it is on the other machine, {at}: go to 「{name}」 there", f"在另一台机器 {at} 上，到那边的「{name}」去"))
    session = b.session_of(p.to)
    if b.running is None or p.to == F.BIG and not session:
        return Seat(session, name, UNKNOWN, _lost(name))
    if session not in running:
        run = L.DESK_CMD if p.to == tb.DESK else shlex.join(["claude", "-r", session])
        say = bi(f"「{name}」 is not open; to open it, paste this line in a new terminal:", f"「{name}」没开着；要开它，另开一个终端，粘贴这一行：")
        return Seat(session, name, CLOSED, say, f"cd {shlex.quote(str(b.main))} && {run}")
    if not (window := _window_of(running[session])):
        return Seat(session, name, UNKNOWN, _lost(name))
    if any(s != session and _window_of(rows) == window for s, rows in running.items()):
        return Seat(session, name, TAB, bi(f"that terminal window has several sessions open; once there, click the tab 「{name}」 yourself",
                                           f"那个终端窗口里开着几个对话，到了以后自己点「{name}」那个标签"))
    return Seat(session, name, JUMP)


def page(b: F.Board) -> list[dict]:
    """维修看板的四组,照 GROUPS 的先后:[{group, name, rows: [{kind, no, word, text, quote, noted, why, to, shown}]}]。no 是短编号(tool_bugs.short_numbers),text 是
    哪件事那一句,quote 是它原来说的事(text 就是它的为 None),noted 是哪天记下的(_day),to 是去处(Seat),shown 是给他看这件时的正文
    (_shown)。长的那个毛病编号不给页面。"""
    return [{"group": g, "name": F.GROUPS[g], "rows": [
        {"kind": p.kind, "no": e["no"], "word": F.PLACES[p.kind][1], "text": F.title(e), "quote": F.told(e) if e["summary"] else None,
         "noted": _day(e["created"]), "why": p.why, "to": (seat := seat_of(b, e, p)) and asdict(seat), "shown": _shown(e, p)}
        for e, p in rows]}
        for g, rows in F.by_turn(b).items()]


def _shown(e: dict, p: F.Place) -> Optional[str]:
    """给他看这件时的正文(tool_bugs 的 shown),看板上点开那一行显示。只有等他看的、改好等着合的、换上了的才有:他说不对、又在改的,存着的是改之前的样子。"""
    return e.get("shown") if p.kind == "landed" or F.waits(e) in (tb.LOOK, tb.OK) else None


def jump(b: F.Board, session: str) -> Optional[Seat]:
    """去 session 那段对话的窗口,返回去处(没去成的写着怎么办);看板现在没有哪一行要去它的,什么也不做,返回 None。"""
    seats = (seat_of(b, e, p) for rows in F.by_turn(b).values() for e, p in rows)
    seat = next((s for s in seats if s and s.session == session), None)
    if not seat or seat.how not in (JUMP, TAB):
        return seat
    window = _window_of(b.running[session])                       # 刚退出的查不到了
    if not (window and _raise(*window)):
        return replace(seat, how=UNKNOWN, say=_lost(seat.name))
    return seat if seat.how == JUMP else replace(seat, say=bi(
        f"switched to that terminal window; it has several sessions open, click the tab 「{seat.name}」 yourself",
        f"切到那个终端窗口了，里面开着几个对话，自己点「{seat.name}」那个标签"))


def _day(iso: str) -> str:
    """记录里的时刻(UTC)是这台钟的哪一天:今年的写月日,别的年份连年份写。"""
    at = dt.datetime.fromisoformat(iso).astimezone()
    return f"{at:%m-%d}" if at.year == dt.datetime.now().year else f"{at:%Y-%m-%d}"


def _lost(name: str) -> dict:
    """查不到窗口、没切成的那一句。"""
    return bi(f"cannot find which window 「{name}」 is in; switch to it yourself", f"查不到「{name}」在哪个窗口，请自己切过去")


def _window_of(rows: list[dict]) -> Optional[tuple[str, ...]]:
    """一段对话(agents 的几行)所在的终端窗口:(窗口号, 哪块屏幕…);同时开着两处的取后开的。环境里没有的(Wayland)、读不出的为 None。"""
    for r in sorted(rows, key=lambda r: r.get("startedAt") or 0, reverse=True):
        try:
            raw = Path(f"/proc/{int(r['pid'])}/environ").read_bytes()
        except (OSError, KeyError, ValueError, TypeError):
            continue
        env = dict(x.split("=", 1) for x in raw.decode("utf-8", "replace").split("\0") if "=" in x)
        if env.get("WINDOWID", "").isdigit() and env.get("DISPLAY"):
            return env["WINDOWID"], *(env.get(k, "") for k in SCREEN)
    return None


def _raise(window: str, *screen: str) -> bool:
    """把这个窗口调到最前,成了为真(raise_window.py)。"""
    only = os.environ.get(L.BIN_ENV)
    cmd = [str(Path(only) / "raise-window")] if only else [sys.executable, str(Path(__file__).with_name("raise_window.py"))]
    try:
        return subprocess.run([*cmd, window], env={**os.environ, **{k: v for k, v in zip(SCREEN, screen) if v}}, capture_output=True,
                              timeout=5).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False
