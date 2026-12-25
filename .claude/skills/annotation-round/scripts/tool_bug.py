"""毛病记录的读写命令。记什么、放哪、状态与「已生效」怎么认,全在 path2_web/annotation/tool_bugs.py 的
模块说明里;这里只是外壳。从任何 worktree 调用,读写的都是主目录轮次目录里那一份(两台机器经 Syncthing 共用)。

    P=.claude/skills/annotation-round/scripts/tool_bug.py
    uv run python $P said  --round R --step S --quote 他的原话 [--quote …] --summary 记的是哪件事 --context 当时的情况
                           [--fix [--to 窗口名 | --new]] [--to-desk] [--held 他因此放下的事] [--session 对话编号] [--cost C] [--category K]
    uv run python $P update <编号> [--status S [--note 说明]] [--summary 一句话] [--category K]
                                  [--context 查到的] [--held-done] [--aside]
    uv run python $P list  [--open | --status S …] [--place 那一处]
    uv run python $P show  <编号> [--branch B]
    uv run python $P desk                      # 打了 /annotation-support 就跑:登记成客服,接着打印 list --open 的几段;有别的活的对话里另弹一个;
                                               # 客服已经在别处开着的,打印怎么把这段对话里聊出来的毛病转过去
    uv run python $P offer                     # 客服跑:还没问过他修不修的几件,连同三个选项打印成一段

- said:记他说的,照字面、不核原话。存成什么、打印什么,看在哪种对话里跑(fix_window.py 的 kind_of),记进 by。修不修由他定(2026-12-23 他定的),
  没说的先存成攒着的。标注对话:打印给他看的一行 📝(客服会去查原因、问他修不修),客服开着的,连同发给它的那句。客服:打印 📝 开头的三选一
  (现在修、先攒着、撤销),原样贴进给他的回话,他不回就是攒着。「现在修」那一项(带 --fix 的在 📝 那行)写着改好了能不能马上换上,照 --context 里写的
  要动哪些文件估。--fix:他已经说了要修——在标注对话里、客服开着的,转给客服安排(fix_launch.ask_desk),打印一行 📝 和发给它的那句;别的存好就自己交给维修窗口
  (path2_web/annotation/fix_launch.py:弹一个、重开、或转给开着的那个,最多花 30 秒),打印一行 📝;窗口没弹成的,那行照实写,带一条
  他能粘贴的命令。看见 📝,就是真的存进去了。没带 --summary 的,📝 那行写他的原话。--context 写他当时在看什么,给修的人当线索,不打印给他。--held 写他因为这处毛病放下、要回来做
  的事,写明他要的是什么、现在存的是什么:记答题完时、开轮前会先提这件;--session 缺省是跑命令的这段对话,补记别的对话里的事时另给。在维修窗口、普通对话里记的直接归
  它,不问。--to-desk(随 desk 打印的命令用):普通对话里聊出来的不归它自己,转给在别处开着的客服——没说修的由客服去问,带 --fix 的由客服安排
  (fix_launch.carried),打印给他看的一段 📝 和发给客服的那句;客服这时没开着的,记下的照旧在清单里,带 --fix 的直接交给维修窗口。挪出这一轮的那一处不在这里记:用 move_out.py(同时贴页面上的旁注、认第二次,path2_web/annotation/move_out.py)。
- 来源 counted(积压数连着涨、待办过期)由定格时的脚本自己记,不经这条命令;list、show 照常列出它。
- update:改状态(recorded / fixed / declined / unfounded;unfounded 要带 --note 写为什么)、给他看的一句话(--summary)。--held-done:他放下的那件弄好了,以后不再提。
  --aside:他说了修又改口先攒着,就回到攒着的里;要等什么的(如「在走 wayfinder」)写进 --note:写了就是「先放着」,不和攒着的一起提、一起交。撤掉、放下的那件正在维修窗口手上时,打印叫它停手的话。
- list:默认列全部;--status 可给几次。单给 --open 是另一种列法,他说到标注工具时先跑它:还没修的(没修完、这台的代码里也没有
  修它的提交;他说的排前面)各到哪了、刚修好的,各一段,另报这段对话手上的说明是不是旧的。在客服里另打印每个维修窗口忙不忙、
  手上几件各动哪些文件、还能不能再开一个(fix_window.window_lines)。读不出的文件在末尾逐个报出。
- desk:这个对话在走标注流程、是维修窗口、在调度实施票(「做大件」窗口)、手上还有在改的,当不了客服,另弹一个客服窗口(fix_launch.py 的 pop_desk);这台已经有一个开着的客服,不开
  第二个:手上没有别的活的,把聊出来的毛病转给它(fix_window.carry_lines)。都打印怎么告诉他。登记上了的,打印一段开场说明(fix_window.INTRO),每次打开贴给他一次,有要查原因的先贴、后台的 desk --rest 再叫醒它接着查;压缩过、说明旧了再跑一次不碍事,贴过的不再贴。
- offer:还没问过的(fix_window.py 的 unoffered)各写上 offered,从此算他攒着的,第二次跑不再列;所以查完原因、马上要贴给他时才跑。
- show:一条的全部字段,外加出自哪份对话记录(查原因的先去读他那时说了什么、贴了什么图;这台找不到的照实说)、它在主目录检出的分支(或 --branch)上生效没有。
- --rounds-dir(试跑用):轮次目录,缺省是主目录的 outputs/annotation_rounds。--repo(试跑用):认生效看的仓库,
  缺省是主目录。

拒绝时打印「没记：」或「没改：」加每条原因,以 1 退出;找不到某条、读不出也以 1 退出。
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Optional

SELF = ".claude/skills/annotation-round/scripts/tool_bug.py"
READ = ".claude/skills/annotation-round/scripts/transcript.py"
PASTE = "这一行原样贴进给他的回话，单独成行："
PASTE_LAST = "还有别的要转的，先接着记，这一段先不贴、不发；都记完了，把最后这一段原样贴进给他的回话："
SEND_NOW = "下面的现在就照做，不等都记完："
PASTE_WAIT = 60.0         # desk --rest 最多等说明贴出去多少秒(待验证)
AS_BEFORE = "这个对话接着做原来的事：annotation-support 的说明是给那个窗口的，这里别的都不照做"


def _parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--rounds-dir", help="轮次目录(试跑用;缺省是主目录的 outputs/annotation_rounds)")
    common.add_argument("--repo", help="认生效看的仓库(试跑用;缺省是主目录)")
    ap = argparse.ArgumentParser(description="毛病记录的读写")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("said", parents=[common], help="记他说的(照字面)")
    p.add_argument("--round", required=True, help="哪一轮")
    p.add_argument("--step", required=True, help="哪一步")
    p.add_argument("--cost", help="让他多花了什么")
    p.add_argument("--category", help="像哪一类")
    p.add_argument("--quote", action="append", default=[], required=True, help="他的原话(可给几次)")
    p.add_argument("--summary", help="记的是哪件事,一句话(写进给他看的那一行)")
    p.add_argument("--context", help="当时的情况:他在看什么、答案写没写、写在哪(给修的人当线索)")
    p.add_argument("--fix", action="store_true", help="他已经说了要修:不问,直接交给维修窗口")
    who = p.add_mutually_exclusive_group()
    who.add_argument("--to", metavar="窗口名", help="随 --fix:归哪个开着的维修窗口,同 window.py open")
    who.add_argument("--new", action="store_true", help="随 --fix:另开一个维修窗口,同 window.py open")
    who.add_argument("--to-desk", action="store_true", help="不归这个对话,转给在别处开着的客服(desk 打印的那行命令里带着)")
    p.add_argument("--held", help="他因为这处毛病放下、要回来做的事,写明他要的是什么、现在存的是什么")
    p.add_argument("--session", help="在哪个对话里说的(对话编号;缺省是跑命令的这段对话)")
    p = sub.add_parser("update", parents=[common], help="改状态、一句话、类")
    p.add_argument("id", help="编号,或短编号(只写数字 63,不带 #)")
    p.add_argument("--status")
    p.add_argument("--note", help="随状态、随 --aside 写的说明")
    p.add_argument("--summary", help="给他看的一句话")
    p.add_argument("--category", help="像哪一类")
    p.add_argument("--context", help="查到的原因、几种改法、图在哪:接到原来写的后面(他要拿去另一个对话单独谈时)")
    p.add_argument("--held-done", action="store_true", help="他放下的那件弄好了")
    p.add_argument("--aside", action="store_true", help="他说这件先不修")
    p = sub.add_parser("list", parents=[common], help="列条目")
    p.add_argument("--open", action="store_true", help="还没修的、在维修窗口里的、刚修好的,分段列")
    p.add_argument("--status", action="append", default=[], help="只列这些状态(可给几次)")
    p.add_argument("--place", help="只列这一处的")
    p = sub.add_parser("desk", parents=[common], help="把这个对话登记成客服,接着列还没修的;有别的活的对话里另弹一个客服窗口")
    p.add_argument("--rest", action="store_true", help="登记完照它打印的在后台跑:等开场说明贴给他了,再列还没修的")
    sub.add_parser("offer", parents=[common], help="还没问过他修不修的几件,连同三个选项打印成一段")
    p = sub.add_parser("show", parents=[common], help="一条的全部字段,出自哪份对话记录,和它生效没有")
    p.add_argument("id", help="编号,或短编号(只写数字 63,不带 #)")
    p.add_argument("--branch", help="认生效看的分支(缺省是主目录当前检出的分支)")
    return ap


def _line(e: dict, tb) -> str:
    """list 里一条一行。"""
    q = tb.clip(e["quotes"][0]["text"])
    more = f" 等 {len(e['quotes'])} 段" if len(e["quotes"]) > 1 else ""
    place = f" | 那一处 {e['place']}" if e["place"] else ""
    return f"- {e['id']} | #{e['no']} | {e['status']} | {e['source']} | {e['round']} · {e['step']}{place} | 「{q}」{more}"


def run(a, tb, rounds: Path, repo, machine: str) -> int:
    """执行一条子命令;repo() 给认生效看的仓库(用到才找)。拒绝 → tb.Refused 交给 main 打印。"""
    if a.cmd in ("update", "show"):
        a.id = tb.full_id(rounds, a.id)
    if a.cmd == "said":
        return _said(a, tb, rounds, repo, machine)
    if a.cmd == "update":
        from path2_web.annotation.fix_window import what
        was = tb.get(rounds, a.id)
        if a.aside:
            if a.status or a.held_done or a.summary or a.category or a.context:          # 同一条命令里给的别的也存
                tb.update(rounds, a.id, machine=machine, status=a.status, note=a.note if a.status else None, summary=a.summary,
                          category=a.category, held_done="弄好了" if a.held_done else None, context=a.context)
            tb.put_aside(rounds, a.id, a.note)
            print(f"先不修了：{a.id} {what(was)}。他应了再交：{_open_cmd()} {a.id}")
            return _stop(was, "他说先不修", tb, rounds, repo, machine)
        e = tb.update(rounds, a.id, machine=machine, status=a.status, note=a.note, summary=a.summary,
                      category=a.category, held_done="弄好了" if a.held_done else None, context=a.context)
        print(f"改好：{e['id']} {what(e)}，状态 {e['status']}")
        if a.held_done:
            print(f"{e['history'][-1]['note']}。读那一处时照这句:用绕法存下的,记录本身看不出他的本意")
        return _stop(was, a.note or "他不要了", tb, rounds, repo, machine) if a.status in (tb.UNFOUNDED, tb.DECLINED) else 0
    if a.cmd == "list":
        return _list(a, tb, rounds, repo, machine)
    if a.cmd == "desk":
        if a.rest:
            return _rest(tb, rounds, repo, machine)
        code = _desk(tb, rounds, repo(), machine)
        return _opening(tb, rounds, repo, machine) if code is None else code
    if a.cmd == "offer":
        return _offer(tb, rounds, repo, machine)
    e = tb.get(rounds, a.id)
    branch = a.branch or tb.checked_out_branch(repo())
    on = e["id"] in tb.effective_ids(repo(), branch)
    print(json.dumps(e, ensure_ascii=False, indent=1))
    if where := _said_where(e):
        print(where)
    print(f"{'生效' if on else '没生效'}：{e['id']}(分支 {branch})")
    return 0


def _said_where(e: dict) -> str:
    """这一条出自哪份对话记录;没记是哪段对话的(脚本数出来的、旧条目)为空。"""
    from path2_web.annotation.fix_window import transcript_of
    if not (session := e.get("session")):
        return ""
    if session == os.environ.get("CLAUDE_CODE_SESSION_ID"):
        return "就是在这个对话里说的"
    f = transcript_of(session)
    return f"出自别的对话，查原因之前先读（贴的图在原文件里）：uv run python {READ} {f}" if f else "出自别的对话，这台找不到它的记录：只有上面的原话和 context 可看，别猜他那时在看什么"


def _open_cmd() -> str:
    from path2_web.annotation.fix_window import OPEN
    return OPEN


def _said(a, tb, rounds: Path, repo, machine: str) -> int:
    """said:先存,再交,最后打印(模块说明)。"""
    from path2_web.annotation import fix_launch as L
    from path2_web.annotation import fix_window as F
    me = os.environ.get("CLAUDE_CODE_SESSION_ID")
    kind = F.kind_of(me, repo())
    if a.to_desk and F.is_desk(repo(), me):           # 普通对话后来自己当了客服,还照旧话带着它:当成没带
        a.to_desk = False
    mine = kind in (tb.REPAIR, tb.OTHER) and not a.to_desk
    hold = not (a.fix or mine)
    ask = hold and kind == tb.DESK and not a.to_desk
    e = tb.record_said(rounds, rnd=a.round, step=a.step, quotes=a.quote, machine=machine, cost=a.cost, category=a.category,
                       summary=a.summary, context=a.context, held=a.held, aside=hold, offered=ask, by=kind, session=a.session or me)
    undo = f"uv run python {SELF} update {e['id']}"
    print(f"记下：{e['id']}")
    pile, swap, later = [], "", F.LATER
    try:
        if ask or (a.fix and not mine):
            b = F.look(rounds, repo, machine)
            pile = [x for x in F.piled(b) if x["id"] != e["id"] and "offered" in x]
            swap, later = F.swap_words(b, [e], pile), F.lands_words(b, [e]) if kind == tb.DESK else later
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError):                  # 已经存下了,别报成没记
        pass
    if mine:
        L.own(rounds, [e], me, machine)
        print("归这个窗口了" if kind == tb.REPAIR else f"归这个对话了，在这里改。不在这里改的，交给维修窗口：先 {undo} --aside，再 {F.OPEN} {e['id']}")
    elif a.fix and a.to_desk:
        sent = L.Sent() if L.ask_desk(rounds, repo(), machine, [e["id"]]) else L.deliver(rounds, repo(), machine, [e["id"]])
        print("\n".join([PASTE_LAST, *L.carried(rounds, repo(), machine, e, sent.manual), *([SEND_NOW, *sent.lines] if sent.lines else [])]))
    elif a.fix and kind == tb.MARKING and not (a.to or a.new) and (went := L.ask_desk(rounds, repo(), machine, [e["id"]])):
        print("\n".join([PASTE, F.routed_line(e, went.to, went.boxed), *went.lines]))
    elif a.fix:
        try:
            sent = L.deliver(rounds, repo(), machine, [e["id"]], to=a.to, new=a.new)
        except L.NoWay as no:
            print(f"记下了，还没交出去：{no.reasons[0]}\n归定了就跑：{F.OPEN} {e['id']}（后面跟 --to，或都不写）")
            return 1
        # 没经这次交的:存好到轮到它之间,已经被一个维修窗口认走了
        to = sent.to if sent.given or sent.manual else F.look(rounds, repo, machine).where(tb.get(rounds, e["id"]))
        print("\n".join([PASTE, F.noted_line(e, sent.manual, to=to, new=sent.new, boxed=sent.boxed, pile=len(pile), later=later), *sent.lines]))
    elif ask:
        _ask([e], pile, swap, "原样贴在回话末尾", "；一次记了几件的，只贴最后这份")
    else:
        told = [PASTE_LAST, *L.carried(rounds, repo(), machine, e)] if a.to_desk else [PASTE, *L.tell_desk(rounds, repo(), e)]
        print("\n".join([*told, f"他随后说修：{F.OPEN} {e['id']}{' --to-desk' if a.to_desk else ''}",
                         "他随后说先不管、不急：什么都不用跑，本来就攒着，客服会问他"]))
    print(f"他{'选 3、说记错了（记了几件、没说哪件的，问一句）' if ask else '说记错了'}：{undo} --status unfounded --note \"<他的话>\""
          f"；说了修又改口先攒着：{undo} --aside。--note \"<等什么>\" 只在他说了要等什么时加：加了就不再问他，他说一起修也不带上")
    return 0


def _ask(es: list, pile: list, swap: str, where: str, once: str = "") -> None:
    """印出三个选项(fix_window.choice_lines,前三个参数同它):贴在哪、他选 1 跑什么。"""
    from path2_web.annotation import fix_window as F
    ids = [e["id"] for e in [*pile, *es]]
    print(f"{where}（只问这一次{once}。他不回、选 2、说不急，就是攒着，什么都不用跑）：\n{F.choice_lines(es, pile, swap)}\n"
          f"他选 1、说修：{F.OPEN} {' '.join(ids)}" + ("（他只要其中几件的，只写那几件）" if len(ids) > 1 else ""))


# check: none — 客服只能有一个,登记不上是已经有了、或这个对话有别的活,不是规矩
def _desk(tb, rounds: Path, main: Path, machine: str) -> Optional[int]:
    """desk:把跑命令的这段对话登记成客服,登记上了为 None;手上有别的活的另弹一个(模块说明),客服已经在别处开着、手上又没有别的活的,转给它,打印怎么
    做、怎么告诉他,返回退出码。认不出的、手上有别的活而客服开着的 → Refused。整段锁着:核过没有开着的到弹出来,中间不会又开一个。"""
    from path2_web.annotation import fix_launch as L
    from path2_web.annotation import fix_window as F
    me = os.environ.get("CLAUDE_CODE_SESSION_ID")
    if not me:
        raise tb.Refused(["认不出这段对话的编号（环境里没有 CLAUDE_CODE_SESSION_ID）：在 Claude Code 的对话里跑"])
    with L.one_at_a_time():
        running = F.agents()
        if running is None:
            raise tb.Refused(["查不到现在开着哪些对话（`claude agents --json` 没跑成），怕开着两个客服。再跑一次"])
        kind = F.kind_of(me, main, running)
        busy = any(F.owner(e) == me and "aside" not in e for e in tb.open_entries(tb.read(rounds).entries))               # 当了客服就没人改它了
        no = (None if kind == tb.DESK else "是维修窗口" if kind == tb.REPAIR else "手上还有在改的毛病" if busy else
              "在调度实施票" if me in F.dispatchers(main, running) else
              "在走标注流程" if kind == tb.MARKING and F.transcript_of(me) else None)
        if (other := F.desk_of(main, running)) not in (None, me):
            name = F.name_of(other, running, F.DESK_NAME)
            if no:
                raise tb.Refused([f"客服已经开着一个（「{name}」窗口）。告诉他：请到那边说\n{AS_BEFORE}"])
            print("\n".join(F.carry_lines(F.look(rounds, lambda: main, machine, running), name)))
            return 0
        if no is None:
            F.register(main, me, "他自己开的", kind=tb.DESK)
            print("登记了：这个对话是客服。")
            return None
        failed = L.pop_desk(rounds, main)
    print(f"没登记：这个对话{no}，当不了客服，{'另弹一个没弹成' if failed else '另弹了一个'}。\n"
          f"告诉他：{failed or f'「{F.DESK_NAME}」窗口弹出来了，工具的事到那边说；在这里说过、记下的，不用再说一遍。'}\n{AS_BEFORE}")
    return 1 if failed else 0


def _opening(tb, rounds: Path, repo, machine: str) -> int:
    """desk 登记上以后:叫它把开场说明(fix_window.INTRO)贴给他,再列还没修的。有要查、要交的,查完要几分钟,他打开时对着空窗口:先只贴说明、结束这一回合,后台的
    desk --rest 等说明贴出去了再叫醒它接着做。不能叫它在回合中途贴:真对话试过三次,三次都没显示出来,它却当成贴过了。"""
    from path2_web.annotation import fix_window as F
    me, running = os.environ["CLAUDE_CODE_SESSION_ID"], F.agents() or {}
    if F.introduced(repo(), me, running):
        print("开场那段说明这次打开时贴过了，不再贴。")
        return _overview(tb.read(rounds), rounds, repo, machine)
    b = F.look(rounds, repo, machine, running)
    if F.unoffered(b) or b.loose or any(map(b.arranging, b.left)) or F.talked_before(me):
        print("这一回合只做两件事，别的都等下一回合：\n"
              f"1. 用 Bash 工具的 run_in_background 跑 `uv run python {SELF} desk --rest`：说明贴出去以后它会叫醒你，照它打印的接着做。\n"
              f"2. 然后把两条横线之间的贴给他，一个字不改，前后都不加话，贴完就结束这一回合。\n----\n{F.INTRO}\n----")
        return 0
    print(f"写给他的这一条，开头贴两条横线之间的，一个字不改，前面不加话；现在就有的（停着的大件、攒着几件）接在它后面，没有就到这段为止：\n----\n{F.INTRO}\n----")
    return _overview(tb.read(rounds), rounds, repo, machine)


# check: none — 只拦跑错地方的,不管内容
def _rest(tb, rounds: Path, repo, machine: str) -> int:
    """desk --rest(后台跑):等开场说明贴出去了(至多 PASTE_WAIT 秒),再列还没修的。没贴出去的,叫它在下一条里补上。"""
    from path2_web.annotation import fix_window as F
    me, running = os.environ.get("CLAUDE_CODE_SESSION_ID"), F.agents() or {}
    if not F.is_desk(repo(), me):
        raise tb.Refused(["这个对话不是客服：先跑 desk"])
    end = time.monotonic() + PASTE_WAIT
    while not (posted := F.introduced(repo(), me, running)) and time.monotonic() < end:
        time.sleep(1)
    print("说明贴出去了，不再贴。照客服说明「开场」接着做：" if posted else
          f"没看到你贴过那段说明。写给他的那一条，开头补上两条横线之间的，一个字不改：\n----\n{F.INTRO}\n----")
    return _overview(tb.read(rounds), rounds, repo, machine)


def _offer(tb, rounds: Path, repo, machine: str) -> int:
    """offer:写上问过了,再打印(模块说明)。"""
    from path2_web.annotation import fix_window as F
    b = F.look(rounds, repo, machine)
    if not (new := F.unoffered(b)):
        print("没有还没问过他的")
        return 0
    pile = [e for e in F.piled(b) if e not in new]
    swap = F.swap_words(b, new, pile)                  # 写上问过了以前算好:算不成时下次还会列
    tb.put_offered(rounds, [e["id"] for e in new])
    _ask(new, pile, swap, "贴在回话末尾，每件后面补上查到的原因")
    print(f"他选 3、说记错了{'（没说哪件的，问一句）' if len(new) > 1 else ''}：uv run python {SELF} update <编号> --status unfounded --note \"<他的话>\"")
    return 0


def _stop(e: dict, why: str, tb, rounds: Path, repo, machine: str) -> int:
    """他改口以前(e)正在维修窗口手上的:打印叫它停手的话;等客服安排的,告诉客服不用交了;拆成票在做的,请他去那边停。"""
    from path2_web.annotation import fix_launch as L
    from path2_web.annotation import fix_window as F
    b = F.look(rounds, repo, machine, F.agents() if "to_desk" in e else None)
    session = F.owner(e)
    if b.arranging(e):
        if b.desk not in (None, os.environ.get("CLAUDE_CODE_SESSION_ID")):
            print("\n".join(L.desk_message(b.running, b.desk, repo(), f"这件不用安排了：{e['id']} {F.what(e)}（{why}）。")))
    elif session in b.live and session != os.environ.get("CLAUDE_CODE_SESSION_ID") and F.kind_of(session, repo()) != tb.MARKING:      # 标注对话从不收消息
        print("\n".join(L.message(b, session, f"这件停手：{e['id']} {F.what(e)}（{why}）。已经提交的，每个提交逐个 `git revert`；别的照常改。")))
    elif session and session == os.environ.get("CLAUDE_CODE_SESSION_ID"):
        print("它在你手上：停手。已经提交的，每个提交逐个 `git revert`，不然那一批合不进")
    if "tickets" in e and e["tickets"]["dir"] in (F.dispatching(repo()) or ""):
        print(f"它拆成票，「{F.BIG}」窗口还在做。告诉他：请到那边说「暂停」，不然它会接着做")
    return 0


# check: verdict
def _list(a, tb, rounds: Path, repo, machine: str) -> int:
    """list:单给 --open 时是 _overview;否则按 --open / --status / --place 筛。读不出的文件在末尾逐个报出。"""
    r = tb.read(rounds)
    entries = tb.open_entries(r.entries) if a.open else r.entries
    if a.open and not a.status and a.place is None:
        return _overview(r, rounds, repo, machine)
    if a.status:
        bad = [s for s in a.status if s not in tb.STATUSES]
        if bad:
            raise tb.Refused([f"状态只能是 {'、'.join(tb.STATUSES)} 之一:{bad}"])
        entries = [e for e in entries if e["status"] in a.status]
    if a.place is not None:
        entries = [e for e in entries if e["place"] == a.place]
    print(f"{len(entries)} 条" + ("(没修完的)" if a.open else ""))
    for e in entries:
        print(_line(e, tb))
    for p in r.problems:
        print(f"读不出：{p}")
    return 0


# check: none — 把读不出的文件照报一遍,不是规矩
def _overview(r, rounds: Path, repo, machine: str) -> int:
    """还没修的各到哪了、刚修好的(fix_window.list_lines),这段对话手上的说明旧没旧。"""
    from path2_web.annotation import fix_window as F
    from path2_web.annotation import tool_bugs as tb
    from path2_web.config import board_url, load_config
    session = os.environ.get("CLAUDE_CODE_SESSION_ID")
    kind = F.kind_of(session, repo())
    for line in F.list_lines(F.look(rounds, repo, machine, F.agents() if kind == tb.DESK else None), kind=kind,
                             board=board_url(load_config())):
        print(line)
    if kind == tb.DESK:                                 # 只有他打命令才调得起,会话自己只能重读文件
        if F.stale_rules(F.transcript_of(session), repo, F.DESK_SKILL):
            print(f"你手上的说明旧了：先重读 .claude/skills/{F.DESK_SKILL}/SKILL.md，往后照它做，再答他")
    elif F.stale_rules(F.transcript_of(session), repo):
        print("你手上的 annotation-round 是旧的：先用 Skill 工具重新调一次，再答他")
    for p in r.problems:
        print(f"读不出：{p}")
    return 0


def main(argv=None) -> int:
    """命令行入口。主目录按本脚本所在的仓库问 git 找,不随当前目录变。"""
    here = Path(__file__).resolve()
    root = here.parents[4]
    if str(root) not in sys.path:      # 从仓库根以外的目录调起时也找得到 path2_web
        sys.path.insert(0, str(root))
    from path2_web.annotation import tool_bugs as tb
    from path2_web.config import load_config, machine_name
    a = _parser().parse_args(argv)
    verb = {"said": "没记", "update": "没改", "desk": "没登记"}.get(a.cmd, "读不出")
    try:
        rounds = Path(a.rounds_dir) if a.rounds_dir else tb.rounds_dir_of(tb.main_checkout(here.parent))

        def repo() -> Path:
            return Path(a.repo) if a.repo else tb.main_checkout(here.parent)
        return run(a, tb, rounds, repo, machine_name(load_config()))
    except tb.Refused as e:
        print(f"{verb}：" + ("\n- " + "\n- ".join(e.reasons) if len(e.reasons) > 1 else e.reasons[0]))
        return 1
    except (tb.NotInRepo, RuntimeError, OSError, ValueError) as e:
        print(f"{verb}：{e}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
