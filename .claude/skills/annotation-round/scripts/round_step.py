"""记下一轮走到哪一步(会话侧命令):页头「下一步」一格和开头判断都照它记的认。存在哪、怎么认第几步见
path2_web/annotation/round_step.py 的模块说明;这里只是外壳。

    P=.claude/skills/annotation-round/scripts/round_step.py
    uv run python $P opened <pattern>   # 开轮:他说开轮、开头判断给出新开之后,定格之前 → 第 2 步 出题中
    uv run python $P asked <R>          # 出题完:题都摆上页面,接着照它打印的写开轮那条消息 → 第 3 步 答题(该他)
    uv run python $P answered <R>       # 答题完:他说「答完了」或「先改吧」 → 第 4 步 改版中
    uv run python $P revised <R>        # 改版完:app 改完、账记完、说明贴完,接下来是交还前的检查与交还(仍是第 4 步)
    uv run python $P cancel <pattern>   # 记了开轮、他改主意不开了(定格之前):去掉开轮记号 → 回到第 1 步
    uv run python $P replied <pattern>  # 工具修改的说明发出后不跑 apply 就往下走:不再等他 → 第 2 步该你
    uv run python $P show <pattern>     # 这个 pattern 现在第几步(只读)
    uv run python $P open [--wait]      # 改标注工具的会话用:有没有哪个 pattern 开着一轮(只读)

open 看的是主目录的轮次目录(从哪个 worktree 跑都一样),记了开轮、还没定格的也算;没有开着的以 0 退出,有的逐个列出、
以 1 退出。--wait 每分钟看一次,等到都交还才返回(放后台跑,它结束就是能合了)。清单里还有没修的毛病时一并列出,连同
提交说明怎么写编号才算销了账。

opened 先把他说过、没修好又没有人在改的毛病交给维修窗口,再看有没有要停下来问他的(他放下的事没弄好、有改好的在等他看,
path2_web/annotation/fix_window.py 的 before_opening):有就不记,打印怎么核、怎么问、他选了各跑什么,以 1 退出。核完、问完照旧要开
的带 --go。记下以后另打印一句工具的现状,写进开轮那条消息。带 --rounds-dir(试跑)的不翻这段对话的记录、也不开窗:跑测试的多半
正是一段在说工具毛病的对话。

<R> 是本轮的 round 文件。定格时开轮记号自动去掉(round 文件在,这一轮就开着、仍是第 2 步);交还前的检查带 --text 存下
交还那几句就是交还(回到第 1 步),不用这条命令记;定格没做成、这一轮提前结束时,挪出去的命令自己去掉开轮记号。
开轮后在等他对工具修改回话(第 2 步该他)也不用这条命令记:tool_fixes.py brief 存下说明记录时自己记,他回话后 apply
自己去掉;不跑 apply 就往下走时(他没表态,或没合之后他说照旧开)用 replied 去掉。

记下打印「记下：…」,已经记过打印「已经记过：…」,都以 0 退出(asked 之后该他,另打印页面上一共摆着几道、大约多久,
和一行提醒:发给他的那条消息结尾写他该做什么——没有要他先答的题时改说不用等他;opened 第一次记时另打印一行:先重新调一次 annotation-round);不记(round 文件不在、已交还、往回记、有开着的轮等)打印「没记：」加每条原因,以 1 退出,什么也不写。opened、cancel、replied、show 另有 --rounds-dir(轮次目录,试跑用;缺省是本仓库的
outputs/annotation_rounds),open 也有(缺省是主目录的)。除 open 外,末行固定一句「规则:重读……」。
"""
from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path
from typing import Optional

RELOAD = ("- 往下走之前先用 Skill 工具重新调一次 annotation-round（这一回合里刚为开这一轮调过的不用）：对话开着时它的正文不会"
          "自己换新，你手上的可能是旧规矩。调完照新的接着走，不用再记一次开轮")
POLL = 60          # open --wait 隔多少秒看一次
MINUTES_PER_QUESTION = 6          # 一道题大约多久(照试过的一次 28 道约 2 小时 50 分;待验证)
REREAD = "规则：上下文压缩过或记不清时，重读 .claude/skills/annotation-round/SKILL.md 与当前这一步标着「先读」的 reference"


def _parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description="记下一轮走到哪一步")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for cmd, what in (("opened", "开轮:定格之前"), ("cancel", "记了开轮、他改主意不开了"),
                      ("replied", "工具修改的说明发出后不跑 apply 就往下走"), ("show", "现在第几步(只读)")):
        p = sub.add_parser(cmd, help=what)
        p.add_argument("pattern", help="标注里的 pattern 名")
        p.add_argument("--rounds-dir", help="轮次目录(试跑用;缺省是本仓库的 outputs/annotation_rounds)")
        if cmd == "opened":
            p.add_argument("--go", action="store_true", help="开轮前要核、要问的都核过问过了,照旧开")
    p = sub.add_parser("open", help="有没有哪个 pattern 开着一轮(只读)")
    p.add_argument("--wait", action="store_true", help="每分钟看一次,等到都交还才返回")
    p.add_argument("--rounds-dir", help="轮次目录(试跑用;缺省是主目录的 outputs/annotation_rounds)")
    for mark, what in (("asked", "出题完:题都摆上页面,接着写开轮那条消息"),
                       ("answered", "答题完:他说「答完了」或「先改吧」"),
                       ("revised", "改版完:app 改完、账记完、说明贴完")):
        p = sub.add_parser(mark, help=what)
        p.add_argument("round", help="本轮的 round 文件 outputs/annotation_rounds/<P>/<YYYY-MM-DD>-<n>.json")
    return ap


def _how_many(cfg: dict, R: Path) -> tuple[str, Optional[str]]:
    """开轮那条消息里说的「一共几道、大约多久」:页面上还摆着没答的(数法同 questions.py open:他在对话里答过、记进账本的
    不算),其中这一轮新摆几道。返回 (那一句, 叫他答的那几行提醒前面加什么;没有要他答的为 None)。只做一件事的一轮逐道列出来:问这件事本身的要先等他答,别的答了
    留到下一轮——哪道是由会话认,两轮之间摆的、没记轮次的也可能就是。标注或题读不出时说读不出,不挡着记。"""
    from path2_web.annotation import draft
    from path2_web.annotation import questions as Q
    from path2_web.annotation.round_checks import ONE_THING, WAIT_IF_ABOUT_IT, load_round
    from path2_web.annotation.store import read_annotations
    pattern = R.parent.name
    try:
        task = (load_round(R).get("backlog") or {}).get("single_task")
        try:
            session = draft.ledger_of([])(pattern)
        except (draft.Refused, LookupError, ValueError, OSError):      # 还没有 app、账本读不出:只按页面上的作答算
            session = None
        reading = Q.read(R.parent.parent, pattern)
        rows = Q.unanswered(reading.questions, Q.current_answers(read_annotations(cfg), session, pattern,
                                                                 reading.questions))
    except (ValueError, OSError) as e:
        return f"页面上摆着几道数不出（{e}）：跑 questions.py open {pattern} 看", ""
    new = sum(q.get("round") == R.stem for q in rows)
    if not rows:
        return "没有要他先答的题：不用等他，接着记 answered 往下做", None
    each = f"（每道约 {MINUTES_PER_QUESTION} 分钟，待验证）"
    if task:
        return (f"页面上还有 {len(rows)} 道没答：{Q.listed(rows)}。这一轮{ONE_THING.get(task, task)}：{WAIT_IF_ABOUT_IT}（记 "
                f"answered）。要等的，开轮那条消息只请他答那几道{each}；别的照摆，答了留到下一轮改"), "要等他答时，"
    return (f"页面上摆着 {len(rows)} 道（这一轮新摆 {new} 道），全答完大约 {len(rows) * MINUTES_PER_QUESTION / 60:.1f} 小时"
            f"{each}：开轮那条消息照它说"), ""


def _main_checkout() -> Path:
    from path2_web.annotation import tool_bugs
    return tool_bugs.main_checkout(Path(__file__).resolve().parent)


def _open(a) -> int:
    """open 子命令(见模块说明)。"""
    from path2_web.annotation import fix_window as F
    from path2_web.annotation.round_step import open_now
    from path2_web.annotation.tool_bugs import rounds_dir_of
    from path2_web.config import load_config, machine_name
    rounds = Path(a.rounds_dir).resolve() if a.rounds_dir else rounds_dir_of(_main_checkout())
    now = open_now(rounds)
    while now and a.wait:
        time.sleep(POLL)
        now = open_now(rounds)
    print(f"有开着的轮：{'、'.join(now)}" if now else "没有开着的轮")
    for line in F.repair_lines(F.look(rounds, _main_checkout, machine_name(load_config()))):
        print(line)
    return 1 if now else 0


# check: none — 问他一次,不是规矩:他说照旧开就开
def _opened(a, rounds: Path, machine: str, words) -> int:
    """opened 子命令(见模块说明):有要核、要问的先不记,打印给会话;没有的、带 --go 的记开轮。"""
    from path2_web.annotation import fix_launch as L
    from path2_web.annotation import fix_window as F
    from path2_web.annotation import round_step as S
    from path2_web.annotation import tool_bugs
    board = None
    if S.status(rounds, a.pattern).step == 1:            # 已经记过开轮、有开着的轮的,照旧由 mark_opened 认
        L.hand_over_loose(rounds, _main_checkout(), machine)
        board = F.look(rounds, _main_checkout, machine)
        done = S.round_paths(rounds, a.pattern)
        ask = [] if a.go else F.before_opening(
            board, a.pattern, repo=_main_checkout, last_round=done[-1] if done else None,
            transcript=None if a.rounds_dir else F.transcript_of(os.environ.get("CLAUDE_CODE_SESSION_ID")))
        if ask:
            print("\n".join(ask))
            return 1
    doc = S.mark_opened(rounds, a.pattern, machine=machine)
    print(f"{'记下' if doc else '已经记过'}：{a.pattern} 开轮,{words(S.status(rounds, a.pattern))}")
    if doc:
        print(RELOAD)
        if line := F.standing_line(board):
            print(f"开轮那条消息里带一句：{line}")
        given_up, told = F.settle_on_opening(board)
        for bug_id in given_up:
            tool_bugs.update(rounds, bug_id, machine=machine, held_done="没弄,他说照现在存的走")
        tool_bugs.put(rounds, told, raised=doc["at"])
    return 0


def main(argv=None) -> int:
    root = Path(__file__).resolve().parents[4]
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    a = _parser().parse_args(argv)
    if a.cmd == "open":
        return _open(a)
    from path2_web.annotation import round_step as S
    from path2_web.config import load_config, machine_name, rounds_dir

    def words(st: "S.Status") -> str:
        name, who = S.words_of(st)
        return f"第 {st.step} 步,共 {S.TOTAL} 步({name},该{who})"

    folder = None            # <轮次目录>/<pattern>
    try:
        cfg = load_config()
        rounds = (Path(a.rounds_dir).resolve() if a.rounds_dir else rounds_dir(cfg)) \
            if a.cmd in ("opened", "cancel", "replied", "show") else None
        folder = rounds / a.pattern if rounds is not None else Path(a.round).parent
        if a.cmd == "show":
            st = S.status(rounds, a.pattern)
            where = st.round or ("记了开轮、还没定格" if st.opened_at else "没有开着的轮")
            wait = f";在等他对说明 {st.waiting} 回话" if st.waiting else ""
            print(f"{a.pattern}:{where}{wait};{words(st)};这一轮的记号 {st.last or '没有'}")
            for p in st.problems:
                print(f"- 注意:{p}")
            return 0
        if a.cmd == "opened":
            return _opened(a, rounds, machine_name(cfg), words)
        if a.cmd == "cancel":
            gone = S.clear_opened(rounds / a.pattern)
            print(f"去掉了开轮记号：{a.pattern},{words(S.Status(step=1))}" if gone
                  else f"没有开轮记号：{a.pattern} 本来就没记开轮")
            return 0
        if a.cmd == "replied":
            gone = S.clear_waiting(rounds / a.pattern)
            print(f"{'不再等他回话' if gone else '本来就没在等他回话'}：{a.pattern},{words(S.status(rounds, a.pattern))}")
            return 0
        R = Path(a.round)
        entry = S.record(R, a.cmd, machine=machine_name(cfg))
        print(f"{'记下' if entry else '已经记过'}：{R.stem} {a.cmd},{words(S.Status(step=S.STEP_OF[a.cmd]))}")
        if a.cmd == "asked":
            said, when = _how_many(cfg, R.resolve())
            print(said)
            if when is not None:
                print(when + S.HIS_TURN)
                print(S.FIRST_READ)      # 开轮那条消息:他照它决定先答哪些题
        return 0
    except S.Refused as e:
        print("没记：")
        for r in e.reasons:
            print(f"- {r}")
        return 1
    finally:
        if folder is not None:
            print(S.heading(folder.parent, folder.name))      # 倒数第二行:给他的消息开头现在怎么写
        print(REREAD)


if __name__ == "__main__":
    raise SystemExit(main())
