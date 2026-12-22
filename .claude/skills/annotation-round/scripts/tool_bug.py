"""毛病记录的读写命令。记什么、放哪、凭据关、状态与「已生效」怎么认,全在 path2_web/annotation/tool_bugs.py 的
模块说明里;这里只是外壳。从任何 worktree 调用,读写的都是主目录轮次目录里那一份(两台机器经 Syncthing 共用)。

    P=.claude/skills/annotation-round/scripts/tool_bug.py
    uv run python $P said  --round R --step S --quote 他的原话 [--quote …] --summary 记的是哪件事 --context 当时的情况
                           [--ask] [--held 他因此放下的事] [--session 对话编号] [--cost C] [--category K]
    uv run python $P spotted --round R --step S --transcript 对话记录.jsonl [--transcript …]
                           (--quote 原话 | --error 报错)… --cost 让他多花了什么 [--category K]
    uv run python $P update <编号> [--status S [--note 说明]] [--summary 一句话] [--tier 档] [--category K]
                                  [--recommend-later 为什么] [--held-done] [--aside]
    uv run python $P list  [--open | --status S …] [--place 那一处]
    uv run python $P show  <编号> [--branch B]
    uv run python $P effective <编号> [--branch B]
    uv run python $P find-quote --transcript 对话记录.jsonl … (--quote 原话 | --error 报错)

- said:annotation-round 记他说的,照字面、不核原话。存好就自己交给维修窗口(path2_web/annotation/fix_launch.py:弹一个、重开、
  或转给开着的那个,最多花 30 秒),再打印一行 📝,原样贴进给他的回话:他看见这一行,就是真的存进去了;窗口没弹成的,那行照实写,
  带一条他能粘贴的命令。--ask:他是在问、查出来是工具的毛病——只存成先不修,打印要接在回话末尾的那一问,他应了才交。没带
  --summary 的,📝 那行写他的原话。--context 写他当时在看什么,给修的人当线索,不打印给他。--held 写他因为这处毛病放下、要回来做
  的事,写明他要的是什么,开轮前会先提这件;--session 缺省是跑命令的这段对话,补记别的对话里的事时另给。在维修窗口里记的直接归
  它。挪出这一轮的那一处不在这里记:用 move_out.py(同时贴页面上的旁注、认第二次,path2_web/annotation/move_out.py)。
- spotted:找毛病代理记的,过凭据关——每段 --quote 要在 --transcript 的他打的字里逐字找到,每段 --error 要在工具
  输出里逐字找到,还要有 --cost;不过就一条也不写。
- 第四种来源 counted(积压数连着涨、待办过期)由定格时的脚本自己记,不经这条命令;list、show 照常列出它。
- update:修的模块改状态(recorded / fixed / declined / asked / unfixable / unfounded;unfixable、unfounded
  要带 --note 写为什么)、写给他看的一句话(--summary)与档(--tier:direct / notice / question);改成 asked 时
  推荐先不做的带 --recommend-later 写给他看的一句为什么(不带就是推荐做)。--held-done:他放下的那件弄好了,以后不再提。
  --aside:他说这件先不修,他的话或缘由(如「在走 wayfinder」)写进 --note:写了,开轮、交还就说「先放着」,不说在等他回。撤掉、放下的那件正在维修窗口手上时,打印叫它停手的话。
- list:默认列全部;--status 可给几次。单给 --open 是另一种列法,他说到标注工具时先跑它:还没修的(没修完、这台的代码里也没有
  修它的提交;他说的排前面)各到哪了、刚修好的,各一段,另报这段对话手上的 annotation-round 是不是旧的。读不出的
  文件在末尾逐个报出。
- show:一条的全部字段,外加它在主目录检出的分支(或 --branch)上生效没有。effective:只报生效没有。
- find-quote:只查不写,报找到的位置。
- --rounds-dir(试跑用):轮次目录,缺省是主目录的 outputs/annotation_rounds。--repo(试跑用):认生效看的仓库,
  缺省是主目录。

拒绝时打印「没记：」或「没改：」加每条原因,以 1 退出;找不到某条、读不出也以 1 退出。
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

SELF = ".claude/skills/annotation-round/scripts/tool_bug.py"


def _parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--rounds-dir", help="轮次目录(试跑用;缺省是主目录的 outputs/annotation_rounds)")
    common.add_argument("--repo", help="认生效看的仓库(试跑用;缺省是主目录)")
    ap = argparse.ArgumentParser(description="毛病记录的读写")
    sub = ap.add_subparsers(dest="cmd", required=True)

    def add_where_args(p):
        p.add_argument("--round", required=True, help="哪一轮")
        p.add_argument("--step", required=True, help="哪一步")
        p.add_argument("--cost", help="让他多花了什么")
        p.add_argument("--category", help="像哪一类")

    def add_text_args(p):
        p.add_argument("--quote", action="append", default=[], help="他的原话(可给几次)")
        p.add_argument("--error", action="append", default=[], help="报错(可给几次)")

    p = sub.add_parser("said", parents=[common], help="记他说的(照字面)")
    add_where_args(p)
    p.add_argument("--quote", action="append", default=[], required=True, help="他的原话(可给几次)")
    p.add_argument("--summary", help="记的是哪件事,一句话(写进给他看的那一行)")
    p.add_argument("--context", help="当时的情况:他在看什么、答案写没写、写在哪(给修的人当线索)")
    p.add_argument("--ask", action="store_true", help="他是在问:先不交,打印要问他的那一句")
    p.add_argument("--held", help="他因为这处毛病放下、要回来做的事,写明他要的是什么")
    p.add_argument("--session", help="在哪个对话里说的(对话编号;缺省是跑命令的这段对话)")
    p = sub.add_parser("spotted", parents=[common], help="记找毛病代理找出来的(过凭据关)")
    add_where_args(p)
    add_text_args(p)
    p.add_argument("--transcript", action="append", default=[], required=True, help="对话记录(可给几次)")
    p = sub.add_parser("update", parents=[common], help="改状态、一句话、档、类")
    p.add_argument("id")
    p.add_argument("--status")
    p.add_argument("--note", help="随状态、随 --aside 写的说明")
    p.add_argument("--summary", help="给他看的一句话")
    p.add_argument("--tier", help="档")
    p.add_argument("--category", help="像哪一类")
    p.add_argument("--held-done", action="store_true", help="他放下的那件弄好了")
    p.add_argument("--aside", action="store_true", help="他说这件先不修")
    p.add_argument("--recommend-later", help="改成问他(--status asked)时推荐先不做:给他看的一句为什么")
    p = sub.add_parser("list", parents=[common], help="列条目")
    p.add_argument("--open", action="store_true", help="还没修的、在维修窗口里的、刚修好的,分段列")
    p.add_argument("--status", action="append", default=[], help="只列这些状态(可给几次)")
    p.add_argument("--place", help="只列这一处的")
    for name in ("show", "effective"):
        p = sub.add_parser(name, parents=[common])
        p.add_argument("id")
        p.add_argument("--branch", help="认生效看的分支(缺省是主目录当前检出的分支)")
    p = sub.add_parser("find-quote", parents=[common], help="只查原话、不写")
    add_text_args(p)
    p.add_argument("--transcript", action="append", default=[], required=True, help="对话记录(可给几次)")
    return ap


def _line(e: dict, tb) -> str:
    """list 里一条一行。"""
    q = tb.clip(e["quotes"][0]["text"])
    more = f" 等 {len(e['quotes'])} 段" if len(e["quotes"]) > 1 else ""
    place = f" | 那一处 {e['place']}" if e["place"] else ""
    return f"- {e['id']} | {e['status']} | {e['source']} | {e['round']} · {e['step']}{place} | 「{q}」{more}"


def _located_lines(e: dict, tb) -> list[str]:
    """找毛病代理记的条目里每段引文找到的位置,记下后回执里打印。"""
    return [f"  「{tb.clip(q['text'])}」→ {loc['transcript']}:{loc['line']}"
            for q in e["quotes"] for loc in q.get("locations") or []]


def run(a, tb, rounds: Path, repo, machine: str) -> int:
    """执行一条子命令;repo() 给认生效看的仓库(用到才找)。拒绝 → tb.Refused 交给 main 打印。"""
    if a.cmd == "said":
        return _said(a, tb, rounds, repo, machine)
    elif a.cmd == "spotted":
        e = tb.record_spotted(rounds, rnd=a.round, step=a.step, transcripts=[Path(t) for t in a.transcript],
                            cost=a.cost, machine=machine, quotes=a.quote, errors=a.error, category=a.category)
    elif a.cmd == "update":
        if a.aside:
            e = tb.put_aside(rounds, a.id, a.note)
            print(f"先不修了：{e['id']}。他应了再交：{_open_cmd()} {e['id']}")
            return _stop(e, "他说先不修", tb, rounds, repo, machine)
        e = tb.update(rounds, a.id, machine=machine, status=a.status, note=a.note, summary=a.summary, tier=a.tier,
                      category=a.category, recommend_later=a.recommend_later, held_done="弄好了" if a.held_done else None)
        print(f"改好：{e['id']} 状态 {e['status']}")
        if a.held_done:
            print(f"{e['history'][-1]['note']}。开轮读齐输入时照这句读那一处:用绕法存下的,记录本身看不出他的本意")
        return _stop(e, a.note or "他不要了", tb, rounds, repo, machine) if a.status in (tb.UNFOUNDED, tb.DECLINED) else 0
    elif a.cmd == "list":
        return _list(a, tb, rounds, repo, machine)
    elif a.cmd in ("show", "effective"):
        e = tb.get(rounds, a.id)
        branch = a.branch or tb.checked_out_branch(repo())
        on = e["id"] in tb.effective_ids(repo(), branch)
        if a.cmd == "show":
            print(json.dumps(e, ensure_ascii=False, indent=1))
        print(f"{'生效' if on else '没生效'}：{e['id']}(分支 {branch})")
        return 0
    else:
        return _find_quote(a, tb)
    print(f"记下：{e['id']}")
    for line in _located_lines(e, tb):
        print(line)
    return 0


def _open_cmd() -> str:
    from path2_web.annotation.fix_window import OPEN
    return OPEN


def _said(a, tb, rounds: Path, repo, machine: str) -> int:
    """said:先存,再交,最后打印(模块说明)。"""
    from path2_web.annotation import fix_launch as L
    from path2_web.annotation import fix_window as F
    me = os.environ.get("CLAUDE_CODE_SESSION_ID")
    in_window = F.is_window(tb.read(rounds).entries, me)
    e = tb.record_said(rounds, rnd=a.round, step=a.step, quotes=a.quote, machine=machine, cost=a.cost, category=a.category,
                       summary=a.summary, context=a.context, held=a.held, aside=a.ask, session=a.session or me)
    undo = f"uv run python {SELF} update {e['id']}"
    print(f"记下：{e['id']}")
    if a.ask:
        print(f"答完他，末尾单独一段写（只问这一次）：\n{F.ASK}\n他应了：{F.OPEN} {e['id']}\n他说不急：{undo} --aside --note \"你说过不急\"")
    elif in_window:
        L.own(rounds, [e], me, machine)
        print("归这个窗口了")
    else:
        sent = L.deliver(rounds, repo(), machine, [e["id"]])
        print("\n".join(["这一行原样贴进给他的回话，单独成行：", F.noted_line(e, sent.manual), *sent.lines]))
    print(f"他说记错了：{undo} --status unfounded --note \"<他的话>\"" + ("" if a.ask else f"；说先不修：{undo} --aside --note \"<他的话>\""))
    return 0


def _stop(e: dict, why: str, tb, rounds: Path, repo, machine: str) -> int:
    """这一条正在维修窗口手上的:打印叫它停手的话;拆成票在做的,请他去那边停。"""
    from path2_web.annotation import fix_launch as L
    from path2_web.annotation import fix_window as F
    b = F.look(rounds, repo, machine)
    session = F.owner(e)
    if session in b.live and session != os.environ.get("CLAUDE_CODE_SESSION_ID"):
        print("\n".join(L.message(b, session, f"这件停手：{e['id']} {F.what(e)}（{why}）。已经提交的，每个提交逐个 `git revert`；别的照常改。")))
    if "tickets" in e and e["tickets"]["dir"] in (F.dispatching(repo()) or ""):
        print(f"它拆成票，「{F.BIG}」窗口还在做。告诉他：请到那边说「暂停」，不然它会接着做")
    return 0


# check: verdict
def _list(a, tb, rounds: Path, repo, machine: str) -> int:
    """list:单给 --open 时照 fix_window.list_lines 分段列;否则按 --open / --status / --place 筛。读不出的文件在末尾逐个报出。"""
    r = tb.read(rounds)
    entries = tb.open_entries(r.entries) if a.open else r.entries
    if a.open and not a.status and a.place is None:
        from path2_web.annotation import fix_window as F
        session = os.environ.get("CLAUDE_CODE_SESSION_ID")
        b = F.look(rounds, repo, machine)
        for line in F.list_lines(b, in_window=F.is_window(b.entries, session)):
            print(line)
        if F.stale_rules(F.transcript_of(session), repo):
            print("你手上的 annotation-round 是旧的：先用 Skill 工具重新调一次，再答他")
        for p in r.problems:
            print(f"读不出：{p}")
        return 0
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


# check: verdict
def _find_quote(a, tb) -> int:
    """find-quote:逐段核引文、报位置,不写任何东西;有一段找不到就以 1 退出。"""
    from path2_web.annotation import verbatim
    files = [Path(t) for t in a.transcript]
    asked = [(q, verbatim.WORDS) for q in a.quote] + [(q, verbatim.ERROR) for q in a.error]
    if not asked:
        raise tb.Refused(["没给 --quote 或 --error"])
    code = 0
    for text, scope in asked:
        c = verbatim.check_quote(files, text, scope)
        if c.found:
            print(f"找到：「{tb.clip(text)}」")
            for loc in c.locations:
                print(f"  {loc.transcript}:{loc.line}({loc.part},{loc.timestamp})")
        else:
            print(f"找不到：「{tb.clip(text)}」{c.problem}")
            code = 1
    return code


def main(argv=None) -> int:
    """命令行入口。主目录按本脚本所在的仓库问 git 找,不随当前目录变。"""
    here = Path(__file__).resolve()
    root = here.parents[4]
    if str(root) not in sys.path:      # 从仓库根以外的目录调起时也找得到 path2_web
        sys.path.insert(0, str(root))
    from path2_web.annotation import tool_bugs as tb
    from path2_web.config import load_config, machine_name
    a = _parser().parse_args(argv)
    verb = {"said": "没记", "spotted": "没记", "update": "没改"}.get(a.cmd, "读不出")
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
