"""另开窗口改标注工具:弹出、认领维修窗口。哪条归哪个窗口、窗口活没活怎么认,在 path2_web/annotation/fix_window.py 的
模块说明里;一台机器最多一个维修窗口,几处毛病在里面排队。

    P=.claude/skills/annotation-fix/scripts/window.py
    uv run python $P open [<编号>…] [--dry-run]    # 标注窗口跑:他回了「修」
    uv run python $P here [<编号>…] [--only]       # 维修窗口跑:认领,打印副本该在哪

open:不带编号是他没点哪一件(交还那句之后回的「修」),照手打的 /annotation-fix 收齐了谈。
- 维修窗口还开着:归它,打印要发给它的话;同一段对话开着两个窗口时不发(发给旧的那个,对话记录会岔成两支)。
- 关了、手上还有没修完的:带编号时用原来的对话重开,查好的都还在,归它的全部没修完的编号一起带上。
- 其余弹一个新的。
开没开成只看预先定好的对话编号 WAIT 秒内有没有登记。没开成给一条能粘贴的命令,以 1 退出,不自动重试(会开出两个)。代理端口
连不上的不开(窗口看着正常、其实一直在重试)。--dry-run 给改这份脚本的人在真弹窗
之前核对:只打印弹窗的命令和窗口里跑的脚本,什么也不做。

here:不带编号时,没在别的窗口手上的都认下,标注窗口再说「修」才认得出它开着;带编号时这几条归它,原来归它的照旧。--only 才把
没点到的放回清单:缺省就放回的话,窗口压缩后照开场白的编号再跑一次,后来转进来的会悄悄丢掉。副本的位置定死成
.claude/worktrees/fix-<对话编号前 8 位>:窗口重开后多半落在主目录里,靠它找回来。

查不成现在开着哪些对话时,两样都不做:当成一个都没开,会开出第二个、抢走别的窗口手上的。
--rounds-dir(试跑用):轮次目录,缺省是主目录的 outputs/annotation_rounds(从哪个 worktree 跑都一样)。
"""
from __future__ import annotations

import argparse
import datetime as dt
import os
import shlex
import socket
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path
from urllib.parse import urlsplit

_ROOT = Path(__file__).resolve().parents[4]
if str(_ROOT) not in sys.path:      # 从仓库根以外的目录调起时也找得到 path2_web
    sys.path.insert(0, str(_ROOT))

from path2_web import config  # noqa: E402
from path2_web.annotation import fix_window as F  # noqa: E402
from path2_web.annotation import tool_bugs as tb  # noqa: E402

WAIT = 10.0          # 弹窗之后等对话登记多少秒(正常不到半秒;待验证:机器很忙时)


# ---------------------------------------------------------------- 弹窗

def _proxy_down() -> str | None:
    """代理的端口连不上时说一句;连得上为 None。地址照新窗口会用的认:~/.bashrc 里设的(它自己会先打一行字,取末行)。"""
    url = ""
    try:
        r = subprocess.run(["bash", "-ic", 'echo; echo "$https_proxy"'], capture_output=True, text=True, timeout=20,
                           start_new_session=True)
        url = (r.stdout.splitlines() or [""])[-1]
        where = urlsplit(url)
        socket.create_connection((where.hostname, where.port), timeout=2).close()
    except (OSError, ValueError, TypeError, subprocess.TimeoutExpired) as e:
        return f"代理没开（{url or '没设 https_proxy'}：{e}）"
    return None


def _script(args: list[str]) -> str:
    """窗口里跑的脚本:起对话,退出后留在 shell 里,报错看得见;一开头删掉自己。"""
    return f'rm -f -- "${{0:?}}"\n{shlex.join(["claude", *args])}\nexec bash\n'


def _command(main: Path, script: str) -> list[str]:
    """弹窗的命令。优先用装在 home 目录里的那个 ghostty:PATH 里的可能是临时挂载的,ghostty 重启后就没了。用交互的 bash 跑
    脚本:代理和 claude 的启动参数都写在 ~/.bashrc 里。"""
    exe = Path.home() / ".local" / "bin" / "ghostty"
    return [str(exe) if exe.exists() else "ghostty", "+new-window", f"--working-directory={main}", "-e", "bash", "-i", script]


def _launch(main: Path, args: list[str], session: str) -> str | None:
    """弹窗,等这段对话登记。开成了为 None;没开成给要他做的:肯定没弹出来的直接贴命令,弹没弹说不准的先看一眼。"""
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
        return "窗口没弹出来。请他"
    end = time.monotonic() + WAIT
    while time.monotonic() < end:
        if session in (F.agents() or {}):
            return None
        time.sleep(0.2)
    return "窗口里的对话没起来。请他看一眼有没有弹出新窗口：有就照它的提示按完，不用再贴命令；没有就"


# ---------------------------------------------------------------- open

def _open(a, b: F.Board, main: Path, rounds: Path) -> int:
    """open 子命令(模块说明)。"""
    entries = [tb.get(rounds, i) for i in dict.fromkeys(a.id)]
    if alive := next((s for s in _windows(b, b.entries) if s in b.live), None):
        return _hand_over(a, b, alive, entries, rounds)
    old = next((s for s in _windows(b, b.left) if entries and F.transcript_of(s)), None)
    entries += [e for e in b.left if old and F.owner(e) == old and e["id"] not in a.id]
    session = old or str(uuid.uuid4())
    prompt = " ".join(["/annotation-fix", *(e["id"] for e in entries)])
    args = ["-r", old, prompt] if old else ["--session-id", session, "--name", F.NAME, prompt]
    if a.dry_run:
        print(f"{'重开原来的' if old else '弹一个新的'}维修窗口：\n{shlex.join(_command(main, '<脚本>'))}\n<脚本>：\n{_script(args)}", end="")
        return 0
    if down := _proxy_down():
        print(f"窗口没开：{down}。请他先把代理打开，再说一次「修」")
        return 1
    if todo := _launch(main, args, session):
        by_hand = shlex.join(["claude", *(args if old else args[2:])])       # 不带预先定的编号:这次可能已经占用了它
        print(f"{todo}另开一个终端，粘贴这一行：\n"
              f"cd {shlex.quote(str(main))} && {by_hand}")
        return 1
    tb.put(rounds, [e["id"] for e in entries], window=_owned(b, session))
    first = (f"先改这件：{F.what(entries[0])}。它查好原因会在那边跟你说" if entries
             else "它先看一遍记着的和你标注时的对话，再在那边跟你说推荐怎么改")
    print(f"窗口开好了。跟他说：维修窗口开在 {b.machine} 上，叫「{F.NAME}」，{first}。结尾照旧写他现在该接着做的那一件")
    return 0


def _windows(b: F.Board, entries: list[dict]) -> list[str]:
    """entries 归过的、这台机器上的维修窗口,后交给它的在前。"""
    mine = [e["window"] for e in entries if e.get("window", {}).get("machine") == b.machine]
    return [w["session"] for w in sorted(mine, key=lambda w: w["at"], reverse=True)]


def _hand_over(a, b: F.Board, alive: str, entries: list[dict], rounds: Path) -> int:
    """窗口开着:这几条归它,打印要发给它的话,和跟他说的。他没点哪一件(不带编号)的,没在窗口手上的都归它。"""
    if a.dry_run:
        print(f"维修窗口开着（{alive}）：不弹窗，把这几条转给它")
        return 0
    if entries:
        order = "他说过要修这几条，不用再问他要不要一起修，和开窗时带进来的一样做"
    else:
        entries, order = b.free(), "他想改清单里还记着的，没点哪一件：照不带编号的做，收齐了讲给他听，他点头才动手"
    tb.put(rounds, [e["id"] for e in entries], window={**_owned(b, alive), **({"handed": True} if a.id else {})})
    rows = b.live[alive]
    print("已经有一个维修窗口开着，这几条归它了。")
    if len(rows) == 1:
        names = "\n".join(f"- {e['id']} {F.what(e)}" for e in entries)
        print(f"用 SendMessage 发给 `uds:/run/user/{os.getuid()}/cc-socks/{rows[0]['pid']}.sock`，原样发：\n"
              f"标注窗口转来 {len(entries)} 条，已归这个窗口，排在手上那件后面：\n{names}\n{order}。"
              f"先跑 `{F.BUG} show <编号>` 看原话。不用回这条消息。\n"
              "（没送到也不要紧：它合之前会再看一遍清单。请他去那个窗口看一眼）")
    else:
        print("那段对话开着两个窗口，不发消息：它合之前会再看一遍清单，请他去那边说一声")
    print("跟他说：交给已经开着的维修窗口了，排在手上那件后面；改好在那边给你看。")
    return 0


def _owned(b: F.Board, session: str) -> dict:
    return {"session": session, "machine": b.machine, "at": tb._iso(dt.datetime.now(dt.timezone.utc))}


# ---------------------------------------------------------------- here

def _here(a, b: F.Board, main: Path, rounds: Path) -> int:
    """here 子命令(模块说明)。"""
    me = os.environ.get("CLAUDE_CODE_SESSION_ID")
    if not me:
        print("认不出这段对话的编号（环境里没有 CLAUDE_CODE_SESSION_ID）：在 Claude Code 的对话里跑")
        return 1
    others = [s for s in b.live if s != me]
    if others:
        names = "；".join(F.what(e) for e in b.left if F.owner(e) in others)
        print(f"已经有一个维修窗口开着（「{F.NAME}」，手上：{names or '没有没修完的'}）：先请他去那边说。他坚持就在这边做，各用各的副本")
    own = [e for e in b.left if F.owner(e) == me]
    if a.id:
        new = [e for e in (tb.get(rounds, i) for i in dict.fromkeys(a.id)) if F.owner(e) not in (me, *others)]
    else:
        new = [e for e in b.free() if e not in own]
    back = [e for e in own if e["id"] not in a.id] if a.only else []
    tb.put(rounds, [e["id"] for e in new], window=_owned(b, me))
    tb.put(rounds, [e["id"] for e in back], window=None)
    for e in back:
        handed = "（标注窗口后来转进来的，他说过要修：没跟他说好不修的，再带上它的编号跑一次 here）"
        print(f"放回清单：{e['id']} {F.what(e)}{handed if e['window'].get('handed') else ''}")
    take = [e for e in own + new if e not in back]
    print(f"归这个窗口的 {len(take)} 条（`{F.BUG} show <编号>` 看原话和当时的情况）：")
    for e in take:
        print(f"- {e['id']} {F.what(e)}")
        if e.get("held"):
            print(f"  他因此放下的事：{e['held']}")
        if said_in := F.transcript_of(e.get("session")):
            print(f"  出自对话记录：{said_in}")
    copy = main / ".claude" / "worktrees" / f"fix-{me[:8]}"
    print(f"副本在 {copy}：先进这个副本再动手，不在主目录里改" if copy.is_dir()
          else f"还没有副本：动手前先建在 {copy}，不在主目录里改")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="弹出、认领改标注工具的窗口")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("open", help="标注窗口跑:他回了「修」")
    p.add_argument("--dry-run", action="store_true", help="只打印会怎么开,不弹窗、什么也不写")
    h = sub.add_parser("here", help="维修窗口跑:认领,打印副本该在哪")
    h.add_argument("--only", action="store_true", help="只留这几条,原来归这个窗口、没点到的放回清单")
    for x in (p, h):
        x.add_argument("id", nargs="*", help="毛病编号")
        x.add_argument("--rounds-dir", help="轮次目录(试跑用;缺省是主目录的 outputs/annotation_rounds)")
    a = ap.parse_args(argv)
    top = tb.main_checkout(_ROOT)
    rounds = Path(a.rounds_dir).resolve() if a.rounds_dir else tb.rounds_dir_of(top)
    try:
        running = F.agents()
        if running is None:
            print("没做：查不到现在开着哪些对话（`claude agents --json` 没跑成），怕开出第二个窗口、抢了别的窗口手上的。再跑一次；"
                  f"还不行就告诉他，请他说一声有没有「{F.NAME}」这个窗口开着")
            return 1
        b = F.look(rounds, lambda: top, config.machine_name(config.load_config()), running)
        return (_open if a.cmd == "open" else _here)(a, b, top, rounds)
    except tb.Refused as e:
        print("没做：" + "；".join(e.reasons))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
