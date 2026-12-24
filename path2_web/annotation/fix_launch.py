"""把他说到的毛病交给维修窗口(deliver):他说了修的交过去、断了的接上,都走这里;大件拆成的票交给调度窗口(dispatch);开轮时弹出客服
(pop_desk),标注对话记下一条时告诉它(tell_desk)。哪条归哪个窗口、窗口活没活、什么算断了、什么是大件,认法在 fix_window.py;命令行是
.claude/skills/annotation-fix/scripts/window.py 的 open 与 dispatch。

- 维修窗口开着:这几条归它,给出要发给它的话(脚本发不了,会话用 SendMessage 发)。没送到也不丢:清单里已经归它,它改下一件之前
  会重看。同一段对话开着两个窗口时不发:发给旧的那个,对话记录会岔成两支。
- 关了、手上还有没修完的:用原来的对话重开,查好的都还在,归它的没修完的一起带上。
- 其余弹一个新的。

开没开成只看预先定好的对话编号 WAIT 秒内有没有登记;没开成给他一条能粘贴的命令,不自动重试(会开出两个)。代理端口连不上的不开
(窗口看着正常、其实一直在重试)。查不成现在开着哪些对话的也不开:当成一个都没开,会开出第二个。弹之前等他的手停下来(_hands_off):
弹窗会抢键盘。会话一口气记两件时会同时跑两次,所以整段锁着。

调度窗口同一套弹法,只是同一个仓库至多一个:已经有活着的就不弹,票留着、记在清单里。大件的票都做完了,交的时候顺手把那条标成修好
(以后票归了档、或在另一台上看,都不会又算成没修)。

客服也是这套弹法,一台机器至多一个。每次都起新的,不接着开关掉的那个:它要用的都在清单里。没弹成不碍着开轮,给他一条能粘贴的命令。标注对话
不等客服:客服没开着,记下的也在清单里,它开场时自己会看到,所以不为一条毛病去弹它。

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
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Optional
from urllib.parse import urlsplit

from path2_web.annotation import fix_window as F
from path2_web.annotation import tool_bugs as tb

WAIT = 10.0                   # 弹窗之后等对话登记多少秒(正常不到半秒;待验证:机器很忙时)
STILL, PATIENCE = 2.0, 20.0   # 弹窗之前等他的手停下几秒、最多等几秒(待验证)
TITLE = "标注工具"                             # 桌面提醒的标题;在哪个窗口写在正文里
BIN_ENV = "ANNOTATION_FIX_BIN"                # 设了就只用这个目录里的 ghostty、notify-send:测试的总闸(tests/conftest.py)
MINE = "归这个窗口了"
HERE = "uv run python .claude/skills/annotation-fix/scripts/window.py here"
DESK_CMD = f'claude --name {F.DESK_NAME} "/{F.DESK_SKILL}"'       # 他自己开客服


@dataclass
class Sent:
    """交得怎样:lines 是会话照着做、照着说的几行;manual 是没交成时要他做的一句(给他看的话),交成了为 None。to、new、boxed 是交给了哪个
    窗口、是不是刚弹出来的、是不是正弹着选择框(fix_window.noted_line);count 是点名的里交过去几件。"""
    lines: list[str] = field(default_factory=list)
    manual: Optional[str] = None
    to: str = F.NAME
    new: bool = False
    boxed: bool = False
    count: int = 0


def deliver(rounds: Path, main: Path, machine: str, ids: Iterable[str] = (), *, read_through: bool = False,
            dry_run: bool = False) -> Sent:
    """把 ids 和断了的都交给维修窗口(模块说明),ids 里先不修的从此算他要修。read_through:另叫它从头看一遍标注时的对话。没有
    要交的什么也不做。出错的也只当没交成:毛病已经记下了,报成记不了,会话会再记一条。"""
    try:
        return _deliver(rounds, main, machine, ids, read_through, dry_run)
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError, tb.Refused) as e:
        return Sent(manual=f"交的时候出错了（{e}）。你接着标，我过会儿再交一次。")


def _deliver(rounds: Path, main: Path, machine: str, ids: Iterable[str], read_through: bool, dry_run: bool) -> Sent:
    if Path(rounds).resolve() != tb.rounds_dir_of(main).resolve():
        return Sent(["（试跑：不交给维修窗口）"] if ids else [])
    with one_at_a_time():
        said = {e["id"] for e in tb.read(rounds).entries if e["id"] in set(ids) and "aside" in e and "tickets" not in e}
        if not dry_run:                                       # 他说了修,先记下来:这次没弹成的,之后算断了的,会接着交
            tb.put(rounds, said, aside=None)
        running = F.agents()
        if running is None:
            return Sent(manual="没查到维修窗口开没开着，怕弹出第二个。你接着标，我过会儿再交一次。")
        b = F.look(rounds, lambda: main, machine, running)
        for e in b.entries if not dry_run else ():
            if "tickets" in e and e["status"] == tb.RECORDED and b.done(e):
                tb.update(rounds, e["id"], machine=machine, status=tb.FIXED)
        named = [e for e in b.left if e["id"] in set(ids)]
        todo = [e for e in named if e["id"] in said or b.state(e) in (None, F.CLOSED, F.STOPPED)]
        todo += [e for e in b.loose if e not in todo]
        if not todo and not read_through:
            return Sent()
        alive = next((s for s in [*_windows(b, b.entries), *b.live] if s in b.live and s in b.windows), None)
        sent = (_hand_over(b, alive, todo, main, rounds, read_through, dry_run) if alive else
                _open(b, todo, main, rounds, read_through, dry_run))
        sent.count = sum(e in named for e in todo)
        return sent


def pop_desk(rounds: Path, main: Path) -> Optional[str]:
    """开轮时:没有开着的客服就弹一个(模块说明)。返回开轮那条消息里要带的一句(给他看的话);已经开着、只是试跑的为 None。"""
    if Path(rounds).resolve() != tb.rounds_dir_of(main).resolve():
        return None
    paste = f"另开一个终端，粘贴这一行：`cd {shlex.quote(str(main))} && {DESK_CMD}`"
    try:
        with one_at_a_time():
            running = F.agents()
            if running and F.desk_of(main, running):
                return None
            if running is None:                       # 当成没开着,会弹出第二个
                failed = f"没查到它开没开着。没看到那个窗口的话，{paste}"
            else:
                session = str(uuid.uuid4())
                F.register(main, session, "脚本弹出来的", kind=tb.DESK)
                failed = _pop(main, ["--session-id", session, "--name", F.DESK_NAME, f"/{F.DESK_SKILL}"], session, then=f"再{paste}")
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as e:
        failed = f"弹的时候出错了（{e}）。{paste}"
    say = "专管标注工具：哪里不对、想问为什么这样，到那边说；在这里说了，我也会记下、转给它。"
    return f"「{F.DESK_NAME}」窗口{say}它没弹出来，不急，要用时再开：{failed}" if failed else f"刚弹出来的「{F.DESK_NAME}」窗口{say}"


def tell_desk(rounds: Path, main: Path, e: dict) -> tuple[Optional[str], list[str]]:
    """标注对话记下一条以后:(开着的客服现在叫什么, 叫会话把哪句话发给它)。没开着、查不到、只是试跑的为 (None, []):不发(模块说明)。"""
    running = F.agents() or {}
    desk = F.desk_of(main, running) if Path(rounds).resolve() == tb.rounds_dir_of(main).resolve() else None
    if not desk:
        return None, []
    rows = running[desk]
    name = next((r["name"] for r in rows if r.get("name")), F.DESK_NAME)
    if len(rows) > 1:                                 # 同 message:发给旧的那个,对话记录会岔成两支
        return name, []
    return name, _send(rows[0], f"清单里多了一条标注工具的毛病：{e['id']} {F.what(e)}。请先查原因、写进记录，再问他修不修。", "清单里已经有了")


def dispatch(rounds: Path, main: Path, machine: str, ids: list[str], folder: str) -> Sent:
    """大件拆好的票交给调度窗口(模块说明):ids 从此看 folder 里的票,没有活着的调度窗口就弹一个。"""
    if Path(rounds).resolve() != tb.rounds_dir_of(main).resolve():
        return Sent(["（试跑：不弹调度窗口）"])
    with one_at_a_time():
        tb.put(rounds, ids, tickets={"dir": folder, "machine": machine}, window=None, aside=None)
        doing = F.dispatching(main, F.agents())
        if doing is None:
            session = str(uuid.uuid4())
            if manual := _pop(main, ["--session-id", session, "--name", F.BIG, f"/parallel-tickets {folder}"], session):
                return Sent(manual=manual)
            return Sent([f"弹出了「{F.BIG}」窗口（在 {machine} 上）。告诉他：开始了，在「{F.BIG}」窗口里做，要你定的也在那边问你。关了它就"
                         "停下，说一声能接着做。"])
    if folder in doing:
        return Sent(["没弹，做这一套的调度窗口已经开着。告诉他：做它的窗口开着，到那边说「继续」就行。"])
    return Sent([f"没弹，同一个仓库只能有一个调度窗口{'' if doing else '（认不出开着的那个在做哪一套）'}。告诉他：已经有一个调度窗口在做别的；"
                 "它做完了请关掉它，说一声，我再开这个。"])


def own(rounds: Path, entries: Iterable[dict], session: str, machine: str) -> None:
    """这几条归这个窗口;本来就归它的只去掉先不修,在等什么照旧。"""
    for e in entries:
        same = F.owner(e) == session
        tb.put(rounds, [e["id"]], aside=None, tickets=None, window=e["window"] if same else
               {"session": session, "machine": machine, "at": tb._iso(dt.datetime.now(dt.timezone.utc))})


def message(b: F.Board, session: str, text: str) -> list[str]:
    """叫会话把 text 发给 session 那个活着的窗口:发给谁、原样发什么。"""
    rows = b.live[session]
    if len(rows) > 1:
        return ["维修窗口那段对话开着两个窗口，不发消息：清单里已经写上了，它改下一件之前会看到"]
    return _send(rows[0], text, "它改下一件之前会重看清单")


def _send(row: dict, text: str, anyway: str) -> list[str]:
    """发给谁(row 是 agents 里它那一行)、原样发什么;anyway 是没送到也不要紧的缘由。"""
    return [f"用 SendMessage 发给 `uds:/run/user/{os.getuid()}/cc-socks/{row['pid']}.sock`，原样发（没送到也不要紧，{anyway}）：",
            f"{text}不用回这条消息。"]


def _windows(b: F.Board, entries: list[dict]) -> list[str]:
    """entries 归过的、这台机器上的维修窗口,后交给它的在前。"""
    mine = [e["window"] for e in entries if e.get("window", {}).get("machine") == b.machine]
    return [w["session"] for w in sorted(mine, key=lambda w: w["at"], reverse=True)]


def _hand_over(b: F.Board, alive: str, todo: list[dict], main: Path, rounds: Path, read_through: bool, dry_run: bool) -> Sent:
    """窗口开着:归它,给出要发给它的话。"""
    if dry_run:
        return Sent([f"维修窗口开着（{alive}）：不弹窗，转给它"])
    own(rounds, todo, alive, b.machine)
    if alive == os.environ.get("CLAUDE_CODE_SESSION_ID"):
        return Sent([MINE], to=F.name_of(alive, b.live))
    parts = []
    if F.stale_rules(F.transcript_of(alive), lambda: main, "annotation-fix"):
        parts.append("你手上的说明旧了：先重读 .claude/skills/annotation-fix/SKILL.md，往后照它做。")
    if todo:
        names = "\n".join(f"- {e['id']} {F.what(e)}" for e in todo)
        parts.append(f"这几条归你修，现在没有人在改：\n{names}\n他要修，不用再问他要不要修。先跑 `{HERE}` 看每件到哪了，原话看 "
                     f"`{F.BUG} show <编号>`。" + ("一次来了几件：照说明第 3 节，先全部查完原因、分好再动手。" if len(todo) > 1 else ""))
    if read_through:
        parts.append("他想让你把标注时的对话从头看一遍，找出工具让他不顺、他却没提的地方：照说明第 5 节做。")
    return Sent(message(b, alive, "\n".join(parts)), to=F.name_of(alive, b.live), boxed=b.boxed(alive))


def _open(b: F.Board, todo: list[dict], main: Path, rounds: Path, read_through: bool, dry_run: bool) -> Sent:
    """弹窗:有关了的窗口、手上还有没修完的就重开它,否则起新的。"""
    old = next((s for s in _windows(b, b.left) if s in b.windows and F.transcript_of(s)), None)
    session = old or str(uuid.uuid4())
    prompt = " ".join(["/annotation-fix", *([] if read_through else [e["id"] for e in todo])])
    args = ["-r", old, prompt] if old else ["--session-id", session, "--name", F.NAME, prompt]
    if dry_run:
        return Sent([f"{'重开原来的' if old else '弹一个新的'}维修窗口：", shlex.join(_command(main, "<脚本>")), "<脚本>：", _script(args)])
    F.register(main, session, "脚本弹出来的")
    if manual := _pop(main, args, session):
        return Sent(manual=manual)
    own(rounds, todo, session, b.machine)
    name = F.name_of(session, {}) if old else F.NAME
    return Sent([f"{'重开' if old else '弹出'}了「{name}」窗口（在 {b.machine} 上）"], to=name, new=not old)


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
