"""另开窗口改标注工具:弹出、认领维修窗口。哪条归哪个窗口、窗口活没活怎么认,在 path2_web/annotation/fix_window.py 的
模块说明里;一台机器最多一个维修窗口,几处毛病在里面排队。

    P=.claude/skills/annotation-fix/scripts/window.py
    uv run python $P open [<编号>…] [--dry-run]    # 标注窗口跑:他回了「修」
    uv run python $P here [<编号>…] [--only]       # 维修窗口跑:认领,打印副本该在哪

open:
- 维修窗口还开着:把这几条归它,打印要用 SendMessage 发给它的话;同一段对话开着两个窗口时不发(发给旧的那个,对话记录会
  岔成两支)。
- 没开着,但这台上有窗口关掉时手上还有没修完的:用原来的对话编号重开,查好的都还在;带上归它的全部没修完的编号。
- 其余:弹一个新的。不带编号(交还那句之后他说「修」)就是照 /annotation-fix 收齐清单、通读标注时的对话,总是新开。
开没开成只看一件事:预先定好的对话编号 WAIT 秒内有没有出现在活着的对话里。没开成打印一条能直接粘贴的命令,以 1 退出,不自动
重试(会开出两个)。两种情况一开始就不开:查不成现在开着哪些对话(同样会开出两个);代理的端口连不上(不试的话窗口看着正常、
其实一直在重试)。
--dry-run 只打印会怎么开:弹窗的命令和窗口里跑的脚本。不弹窗、不试代理、什么也不写。

here:认领归这个窗口的,打印每条记的是什么、出自哪段对话记录、他放下的事,和副本的路径。
- 带编号:这几条归这个窗口,原来归它的照旧;带 --only 时就只有这几条,没点到的放回清单(谈定只改哪几条之后跑)。不带就放回的话,
  窗口压缩后照开场白的编号再跑一次,标注窗口后来转进来的就被悄悄放回去了。
- 不带编号(他手打的 /annotation-fix):没修的、又没归别的窗口的都认下,标注窗口再说「修」时才认得出它开着。
- 副本的位置定死成 .claude/worktrees/fix-<对话编号前 8 位>:窗口重开后多半落在主目录里,靠它找回原来的副本。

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

WAIT = 10.0          # 弹窗之后等对话登记多少秒(正常不到半秒;待验证:机器很忙时)
_WINDOW = ["bash", "-i"]     # 窗口里用交互的 bash 跑脚本:代理和 claude 的启动参数都写在 ~/.bashrc 里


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
    """弹窗的命令。优先用装在 home 目录里的那个 ghostty:PATH 里的可能是临时挂载的,ghostty 重启后就没了。"""
    exe = Path.home() / ".local" / "bin" / "ghostty"
    return [str(exe) if exe.exists() else "ghostty", "+new-window", f"--working-directory={main}", "-e", *_WINDOW, script]


def _launch(main: Path, args: list[str], session: str, agents) -> bool:
    """弹窗,等这段对话登记。登记了为 True。"""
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
        return False
    end = time.monotonic() + WAIT
    while time.monotonic() < end:
        if session in (agents() or {}):
            return True
        time.sleep(0.2)
    return False


def _hand_over(F, b, session: str, entries: list[dict]) -> None:
    """窗口开着:打印要发给它的话,和跟他说的。"""
    rows = b.live[session]
    names = "\n".join(f"- {e['id']} {F.what(e)}" for e in entries) or "- 清单里没修的都算，重新收齐一遍"
    print("已经有一个维修窗口开着，这几条归它了。")
    if len(rows) == 1:
        sock = Path(os.environ.get("CLAUDE_CODE_MESSAGING_SOCKET") or f"/run/user/{os.getuid()}/cc-socks/-")
        print(f"用 SendMessage 发给 `uds:{sock.with_name(str(rows[0]['pid']) + '.sock')}`，原样发：\n"
              f"标注窗口转来几处要修的，已归这个窗口，排在手上那件后面：\n{names}\n"
              f"和开窗时带进来的一样做；先跑 `{F.BUG} show <编号>` 看原话。不用回这条消息。\n"
              "（没送到也不要紧：它合之前会再看一遍清单。请他去那个窗口看一眼）")
    else:
        print("那段对话开着两个窗口，不发消息：它合之前会再看一遍清单，请他去那边说一声")
    print("跟他说：这件也交给已经开着的维修窗口了，排在手上那件后面；改好在那边给你看。")


def _open(a, F, tb, b, main: Path, rounds: Path) -> int:
    """open 子命令(模块说明)。"""
    entries = [tb.get(rounds, i) for i in dict.fromkeys(a.id)]
    if F.agents() is None:
        print("窗口没开：查不到现在开着哪些对话（`claude agents --json` 没跑成），怕开出第二个。再跑一次；还不行就告诉他，请他说一声"
              f"有没有「{F.NAME}」这个窗口开着")
        return 1
    mine = sorted((e["window"] for e in b.entries if e.get("window", {}).get("machine") == b.machine),
                  key=lambda w: w["at"], reverse=True)
    alive = next((w["session"] for w in mine if w["session"] in b.live), None)
    if alive and a.dry_run:
        print(f"维修窗口开着（{alive}）：不弹窗，把这几条转给它")
        return 0
    if alive:
        tb.put(rounds, [e["id"] for e in entries], window={**_owner(tb, alive, b.machine), "handed": True})
        _hand_over(F, b, alive, entries)
        return 0
    unfinished = {e["window"]["session"] for e in b.left if e.get("window")}
    old = next((w["session"] for w in mine if entries and w["session"] in unfinished and F.transcript_of(w["session"])), None)
    if old:
        entries += [e for e in b.left if e.get("window", {}).get("session") == old and e["id"] not in a.id]
    session = old or str(uuid.uuid4())
    prompt = " ".join(["/annotation-fix", *(e["id"] for e in entries)])
    args = [*(["-r", old] if old else ["--session-id", session, "--name", F.NAME]), prompt]
    if a.dry_run:
        print(f"{'重开原来的' if old else '弹一个新的'}维修窗口：\n{shlex.join(_command(main, '<脚本>'))}\n<脚本>：\n{_script(args)}", end="")
        return 0
    if down := _proxy_down():
        print(f"窗口没开：{down}。请他先把代理打开，再说一次「修」")
        return 1
    if not _launch(main, args, session, F.agents):
        by_hand = shlex.join(["claude", *(args if old else args[2:])])       # 不带预先定的编号:这次可能已经占用了它
        print("窗口没开成。请他看一眼有没有弹出一个停着等他按的窗口；没有就另开一个终端，粘贴这一行：\n"
              f"cd {shlex.quote(str(main))} && {by_hand}")
        return 1
    tb.put(rounds, [e["id"] for e in entries], window=_owner(tb, session, b.machine))
    first = f"先改这件：{F.what(entries[0])}。它查好原因会在那边跟你说" if entries else "它先看一遍记着的和你标注时的对话，再在那边跟你说推荐怎么改"
    print(f"窗口开好了。跟他说：维修窗口开在 {b.machine} 上，叫「{F.NAME}」，{first}。结尾照旧写他现在该接着做的那一件")
    return 0


def _owner(tb, session: str, machine: str) -> dict:
    return {"session": session, "machine": machine, "at": tb._iso(dt.datetime.now(dt.timezone.utc))}


def _here(a, F, tb, b, main: Path, rounds: Path) -> int:
    """here 子命令(模块说明)。"""
    me = os.environ.get("CLAUDE_CODE_SESSION_ID")
    if not me:
        print("认不出这段对话的编号（环境里没有 CLAUDE_CODE_SESSION_ID）：在 Claude Code 的对话里跑")
        return 1
    others = [s for s in b.live if s != me]
    if others:
        names = "；".join(F.what(e) for e in b.left if e.get("window", {}).get("session") in others)
        print(f"已经有一个维修窗口开着（「{F.NAME}」，手上：{names or '没有没修完的'}）：先请他去那边说。他坚持就在这边做，各用各的副本")
    own = [e for e in b.left if e.get("window", {}).get("session") == me]
    if a.only and a.id:
        back = [e for e in own if e["id"] not in a.id]
        tb.put(rounds, [e["id"] for e in back], window=None)
        own = [e for e in own if e not in back]
        for e in back:
            print(f"放回清单：{e['id']} {F.what(e)}" + ("（标注窗口后来转进来的，他说过要修：没跟他说好不修的，再带上它的编号跑一次 here）"
                                                    if e["window"].get("handed") else ""))
    new = ([e for e in (tb.get(rounds, i) for i in dict.fromkeys(a.id)) if e.get("window", {}).get("session") not in (me, *others)]
           if a.id else [e for e in b.left if b.state(e) in (None, F.CLOSED) and e not in own])
    tb.put(rounds, [e["id"] for e in new], window=_owner(tb, me, b.machine))
    take = own + new
    print(f"归这个窗口的 {len(take)} 条" + (f"（`{F.BUG} show <编号>` 看原话和当时的情况）：" if take else ""))
    for e in take:
        print(f"- {e['id']} {F.what(e)}" + (f"\n  他因此放下的事：{e['held']}" if e.get("held") else "")
              + (f"\n  出自对话记录：{t}" if (t := F.transcript_of(e.get("session"))) else ""))
    copy = main / ".claude" / "worktrees" / f"fix-{me[:8]}"
    print(f"副本在 {copy}：先进这个副本再动手，不在主目录里改" if copy.is_dir()
          else f"还没有副本：动手前先建在 {copy}，不在主目录里改")
    return 0


def _parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description="弹出、认领改标注工具的窗口")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for cmd, text in (("open", "标注窗口跑:他回了「修」"), ("here", "维修窗口跑:认领,打印副本该在哪")):
        p = sub.add_parser(cmd, help=text)
        p.add_argument("id", nargs="*", help="毛病编号")
        p.add_argument("--rounds-dir", help="轮次目录(试跑用;缺省是主目录的 outputs/annotation_rounds)")
        if cmd == "open":
            p.add_argument("--dry-run", action="store_true", help="只打印会怎么开,不弹窗、什么也不写")
        else:
            p.add_argument("--only", action="store_true", help="只留这几条,原来归这个窗口、没点到的放回清单")
    return ap


def main(argv=None) -> int:
    here = Path(__file__).resolve()
    if str(here.parents[4]) not in sys.path:      # 从仓库根以外的目录调起时也找得到 path2_web
        sys.path.insert(0, str(here.parents[4]))
    from path2_web.annotation import fix_window as F
    from path2_web.annotation import tool_bugs as tb
    from path2_web.config import load_config, machine_name
    a = _parser().parse_args(argv)
    try:
        top = tb.main_checkout(here.parent)
        rounds = Path(a.rounds_dir).resolve() if a.rounds_dir else tb.rounds_dir_of(top)
        b = F.look(rounds, lambda: top, machine_name(load_config()))
        return {"open": _open, "here": _here}[a.cmd](a, F, tb, b, top, rounds)
    except tb.Refused as e:
        print("没做：" + ";".join(e.reasons))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
