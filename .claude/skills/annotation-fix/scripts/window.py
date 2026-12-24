"""维修窗口的几条命令:交给它、认领、给他看、问他、记他点了头、合、把大件交给调度窗口。哪条归哪个窗口、窗口活没活怎么认,在 path2_web/annotation/fix_window.py 的
模块说明里;弹窗与转交在 path2_web/annotation/fix_launch.py。

    P=.claude/skills/annotation-fix/scripts/window.py
    uv run python $P open [<编号>…] [--dry-run]    # 别的对话跑:把这几条和断了的交过去;不带编号另叫它从头看一遍标注时的对话
    uv run python $P here [<编号>…] [--redo]       # 维修窗口跑:认领,打印每件到哪了、副本在哪、有没有开着的轮
    uv run python $P here --agreed "<他的原话>"     # 他明确说要这个对话收工具毛病:登记成维修窗口
    uv run python $P show <分支>…                  # 给他看之前跑:标成在等他看、发桌面提醒,打印那条消息的开头
    uv run python $P ask <编号>…                   # 有一处要他定,问之前跑:标成在等他回、发桌面提醒
    uv run python $P ok <分支>                     # 他点了头:当场跑,不再算在等他
    uv run python $P merge <分支> --reviewed "<审查指出几处、各怎么了结>"   # 核过就合进来(测试过没过也由它核),把合进来的几条标成修好
    uv run python $P dispatch <编号>… [<实施目录>]  # 拆成票的大件:弹一个调度窗口去做;停着的接着做也是它(哪个对话都能跑)

open:拆成票的大件不在这里交,停着的用 dispatch 接着做。--dry-run 给改这几份代码的人在真弹窗之前核对,只打印会怎么开。
here:登记过的维修窗口,还没修、没在活着的窗口手上、也不是先不修的都认下(不是他说的那几种来源也算);普通对话只认带的编号;标注对话、客服不改工具,
一件也不认。带编号的不管
在不在里面都认,在别的活着的对话手上的除外(那边标了先放着的认得走:他要拿去单独谈);拆成票在做的除外,
要收回来自己改,先标成先不修(tool_bug.py update <编号> --aside)再带编号跑。平常带编号跑
不动「在等他看」的标记(窗口压缩后会照开场白的编号再跑一次);他答了、他说不对要重改、他看过之后又改了那处的,带 --redo 才清掉。
show:几个分支一起给他看就一起写,提醒只发一条。已经在等他看的不再列(只有改过的那处要再看);全都已经在等的,全列。有没带编号的提交时
提醒一句,不拦。
ok:这一批里在等他看的几条记成点过头。前一批(这个分支从它的末尾长出来)的、还没给他看过的、他说先不修的不算在他那句「好」里,列出来。
merge:不合的几种——分支上有他不要的、说先不修的、拆成票在做的、没点头的、没带编号的提交;没写审查的结果(--reviewed;先给他看以后,他点头多半早于审查回来,写了什么原样进合并说明);主目录里有人合到一半;工作分支没并进来(测过的不是合出来的样子);规则总量超了上限;全量、挑出的页面测试在分支
现在的内容上没有一遍跑完、都过的记录(_untested);开着一轮而动到页面以外的文件(等交还)。合好把这个分支的副本删掉(里面还有没提交的就留着)。一个分支合的是给他看过的全部:他不要的那件,先把它的每个提交逐个 git revert,清单就认得出没生效。他点头
之后又加的提交,合好时逐条列出来给他。合的那几秒拿着 parallel-tickets 的合并锁(_locked):票的执行者在锁里核过分支没变才合,中间不能
插进来别的合并。
dispatch:实施目录记进这几条(tool_bugs 的 tickets),省略时用记着的。弹不弹、怎么告诉他,照它打印的。

--rounds-dir(试跑用):轮次目录,缺省是主目录的 outputs/annotation_rounds(从哪个 worktree 跑都一样);给了别的目录就不弹窗。
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[4]
if str(_ROOT) not in sys.path:      # 从仓库根以外的目录调起时也找得到 path2_web
    sys.path.insert(0, str(_ROOT))

from path2_web import config  # noqa: E402
from path2_web.annotation import fix_launch as L  # noqa: E402
from path2_web.annotation import fix_window as F  # noqa: E402
from path2_web.annotation import tool_bugs as tb  # noqa: E402
from path2_web.annotation.round_step import open_now  # noqa: E402

RULES = ".claude/skills/annotation-fix/scripts/rules.py"
SUITE = "~/.claude/skills/test-suite/scripts"
PASSED = {"ok", "known", "conflict?", "flaky?", "ok-after-oom"}       # 测试文件的这几种结果算过(run_suite.py);known 是登记过的旧失败
LOCK_WAIT = 60                       # 有票正往主目录合时等多少秒:锁里只做几秒的事
TAG = "他不要其中一件时退不干净，合了也没人告诉他。拆开、各带编号重新提交（`git reset --soft`；内容没变的，测试不用重跑）"
RUN_KEYS = {"commit", "dirty", "complete", "unrun", "only", "collected_files", "collected_whole", "files"}
SELF = "uv run python .claude/skills/annotation-fix/scripts/window.py"


def _git(repo: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    r = subprocess.run(["git", "-C", str(repo), "-c", "core.quotepath=off", *args], capture_output=True, text=True)
    if check and r.returncode != 0:
        raise tb.Refused([f"git {' '.join(args[:2])} 没做成：{(r.stderr or r.stdout).strip()}"])
    return r


# ---------------------------------------------------------------- 分支上有什么

def _on_branch(main: Path, branch: str) -> dict[str, list[str]]:
    """这个分支比工作分支多出来的、还算数的修改 {编号: 它的提交},先改的在前。"""
    found = tb.live_fix_commits(main, [branch, f"^{tb.checked_out_branch(main)}"])
    out: dict[str, list[str]] = {}
    for sha in reversed(found):
        for i in found[sha]:
            out.setdefault(i, []).append(sha)
    return out


def _bare(main: Path, branch: str) -> list[str]:
    """这个分支上没带编号的提交,每个一行「提交号 标题」;合并、退掉别的提交的不算。"""
    log = _git(main, "log", "--no-merges", "--format=%h %s%x1f%n%b%x1e", branch, f"^{tb.checked_out_branch(main)}").stdout
    return [ln.partition("\x1f")[0].strip() for ln in log.split("\x1e")
            if ln.strip() and not tb.ids_in_message(ln) and "This reverts commit" not in ln]


def _since_ok(main: Path, branch: str, entries: list[dict], on: dict[str, list[str]]) -> list[str]:
    """他点头之后这几条又加的提交(window.tip 之后的)的标题;只改了说明、换了位置的不算。"""
    out: dict[str, str] = {}
    for e in entries:
        if not e["window"].get("tip"):
            continue
        new = _git(main, "log", "--no-merges", "--reverse", "--right-only", "--cherry-pick", "--format=%H %s", f"{e['window']['tip']}...{branch}",
                   check=False).stdout.splitlines()
        out.update(ln.split(" ", 1) for ln in new if ln.split(" ", 1)[0] in on[e["id"]])
    return list(out.values())


def _where(main: Path) -> dict[str, str]:
    """还没合的修改各在哪个分支 {编号: 分支}:后一批从前一批的末尾长出来,也带着前一批的,取带的件数最少的那个。件数一样(后一批刚长出来、
    还没改)取提交多的:审查以后补的都在前一批上。"""
    work = tb.checked_out_branch(main)
    refs = _git(main, "for-each-ref", "refs/heads", "--no-merged", work, f"--format=%(ahead-behind:{work}) %(refname:short)").stdout
    found = []
    for ahead, _, br in map(str.split, refs.splitlines()):
        on = _on_branch(main, br)
        found.append((len(on), -int(ahead), br, on))
    return {i: br for _, _, br, on in sorted(found, key=lambda x: x[:3], reverse=True) for i in on}


@contextmanager
def _locked(main: Path):
    """拿着主目录的合并锁(模块说明);有人拿着就等,等不到不合。没装 parallel-tickets 的不用拿。"""
    lock = Path(F.TICKET_LOCK).expanduser()
    if not lock.exists():
        yield
        return
    r = subprocess.run([sys.executable, str(lock), "-C", str(main), "acquire", "fix", "--who", F.NAME, "--op", "merge", "--wait", str(LOCK_WAIT)],
                       capture_output=True, text=True)
    if r.returncode:
        raise tb.Refused([f"有一张票正往主目录合，等了 {LOCK_WAIT} 秒还没完：{(r.stdout or r.stderr).strip()}。过一会儿再跑这条；"
                          "写着「已退出」的是那边中断留下的，请他到调度窗口说「继续」，由那边收拾"])
    try:
        yield
    finally:
        subprocess.run([sys.executable, str(lock), "-C", str(main), "release", "fix"], capture_output=True)


def _beyond_page(main: Path, branch: str) -> list[str]:
    """这个分支动到的页面以外的文件(规则、脚本、后端):开着一轮时换上,前后半轮就不是一套。"""
    files = _git(main, "diff", "--name-only", f"{tb.checked_out_branch(main)}...{branch}").stdout.splitlines()
    return [f for f in files if not f.startswith(F.PAGE_DIR) and f != F.PAGE_TESTS]


def _copies(main: Path) -> dict[str, Path]:
    """各副本 {检出的分支: 目录}(主目录不算)。"""
    out = {}
    for block in _git(main, "worktree", "list", "--porcelain").stdout.split("\n\n"):
        f = dict(ln.partition(" ")[::2] for ln in block.splitlines())
        if "branch" in f and Path(f["worktree"]) != main:
            out[f["branch"].removeprefix("refs/heads/")] = Path(f["worktree"])
    return out


# ---------------------------------------------------------------- 测试过没过

def _runs(main: Path, branch: str) -> list[dict]:
    """在这个分支现在的内容上跑的那几遍,新的在前。run_suite.py 每跑一遍都记一份(挑页面测试的 select_tests.py 也经它跑),写着
    跑完时的提交、有没有没提交的改动。只看内容一不一样:改了提交说明、并进来的一个字没变,都不用重跑。跑到一半才提交的不算。"""
    born = min(map(int, _git(main, "log", "--format=%at", f"{tb.checked_out_branch(main)}..{branch}").stdout.split()))
    runs = []
    for f in sorted(Path.home().glob(".cache/test-suite/*/runs/*.json"), key=lambda f: f.name, reverse=True):
        try:
            started = datetime.strptime(f.name[:15], "%Y%m%dT%H%M%S").timestamp()
            if started < born:                      # 比分支上最早的改动还早
                break
            r = json.loads(f.read_text(encoding="utf-8"))
        except ValueError:                          # 别的文件,或正写到一半
            continue
        if RUN_KEYS <= r.keys() and r["commit"] and not r["dirty"]:
            runs.append((started, r))
    if not runs:
        return []
    tree = _git(main, "rev-parse", f"{branch}^{{tree}}").stdout.strip()
    log = _git(main, "log", "--no-walk", "--ignore-missing", "--format=%T %H %ct", *{r["commit"] for _, r in runs}).stdout
    same = {sha: int(at) for of, sha, at in map(str.split, log.splitlines()) if of == tree}
    return [r for started, r in runs if started >= same.get(r["commit"], float("inf"))]


def _page_units(main: Path, branch: str) -> set[str]:
    """这个分支动到的,该跑哪几份页面测试:照分支上的清单,由 select_tests.py 挑(同一条命令加 --run 就是跑它们)。"""
    files = _git(main, "diff", "--name-only", f"{tb.checked_out_branch(main)}...{branch}").stdout.splitlines()
    manifest = _git(main, "show", f"{branch}:{F.PAGE_TESTS}", check=False)
    if manifest.returncode or not files:
        return set()
    with tempfile.NamedTemporaryFile("w", encoding="utf-8") as f:
        f.write(manifest.stdout)
        f.flush()
        r = subprocess.run([sys.executable, str(Path(SUITE).expanduser() / "select_tests.py"), "--root", str(main), "--manifest", f.name,
                            "--files", *files], capture_output=True, text=True)
    if r.returncode not in (0, 3, 4):               # 3、4:有挑不准的、一个也没挑中,都不是出错
        raise tb.Refused([f"挑不出该跑哪些页面测试：{(r.stderr or r.stdout).strip()}"])
    return {ln.removeprefix("pick: ") for ln in r.stdout.splitlines() if ln.startswith("pick: ")}


def _untested(main: Path, branch: str) -> list[str]:
    """合之前还差哪几样测试,每样一句、带该跑的命令;全量和挑出的页面测试都过了为空。"""
    if not Path(SUITE).expanduser().is_dir():
        return [f"这台没装 test-suite（{SUITE}），没有测试记录可核，认不出测试过没过：装上它，再跑一遍测试"]
    if (copy := _copies(main).get(branch)) and (new := _git(copy, "ls-files", "--others", "--exclude-standard").stdout.splitlines()):
        return [f"副本里有没加进提交的新文件：{'、'.join(new[:3])}{' 等' if len(new) > 3 else ''}。测的时候带着它，合进来就没有了："
                "要的提交、重新测，不要的删掉"]
    runs, left = _runs(main, branch), []

    def say(what: str, results: list[dict], cmd: str) -> None:
        bad = list(dict.fromkeys(x["file"] for x in results if x["final"] not in PASSED | {"not-run"}))
        why = f"没过：{'、'.join(bad)}" if bad else "没跑完" if results else "没跑过（跑的时候还有没提交的改动、跑过又补了提交的，都不算）"
        left.append(f"{what}{why}。在副本里跑 `python3 {SUITE}/{cmd}`")
    whole = [r for r in runs if not r["only"] and r["collected_files"] == r["collected_whole"] > 0]
    if not any(r["complete"] and not r["unrun"] and all(x["final"] in PASSED for x in r["files"]) for r in whole):
        say("全量", whole[0]["files"] if whole else [], "run_suite.py run")
    pages, seen = _page_units(main, branch), [x for r in runs for x in r["files"]]
    if todo := pages - {x["file"] for x in seen if x["final"] in PASSED}:                  # 只补没过的那几份就行:一遍要十来分钟
        say("页面测试", [x for x in seen if x["file"] in todo], f"select_tests.py --manifest {F.PAGE_TESTS} --run" if todo == pages
            else f"run_suite.py --manifest {F.PAGE_TESTS} run --only {' '.join(sorted(todo))}")
    return left


# ---------------------------------------------------------------- 各条命令

def _open(a, main: Path, rounds: Path, machine: str) -> int:
    big = [e for i in a.id if "tickets" in (e := tb.get(rounds, i)) and e["status"] == tb.RECORDED]
    if big:
        print(f"拆成票的大件不归维修窗口，没交：{''.join(map(F.named, big))}。停着的，他说接着做就跑 {F.DISPATCH} {' '.join(e['id'] for e in big)}")
    small = [i for i in a.id if i not in {e["id"] for e in big}]
    b = F.look(rounds, lambda: main, machine)
    held = {e["id"]: (F.what(e), b.where(e)) for e in b.left if e["id"] in small and b.in_talk(e)}
    for i, (what, name) in held.items():
        print(f"没交，还在「{name}」对话手上，那边停着等他回话：{what}。请他去那边回；他要改由维修窗口做，先跑 {F.BUG} update {i} --aside，再跑这条")
    small = [i for i in small if i not in held]
    if held and not small:
        return 0
    sent = L.deliver(rounds, main, machine, small, read_through=not a.id, dry_run=a.dry_run)
    if sent.manual:
        print(f"没交过去。把这句告诉他：{sent.manual}")
        return 1
    if not sent.lines and not small:
        return 0
    print("\n".join(sent.lines or ["不用交：这几条已经修好，或者已经在改了"]))
    if sent.lines and not a.dry_run and sent.lines[0] != L.MINE:
        print(f"是他刚应了的，跟他说一句：{f'{sent.count} 件一起，' if sent.count > 1 else ''}{'新开了' if sent.new else '交给'}维修窗口「{sent.to}」{'，交给它' if sent.new else ''}了，"
              + ("它正弹着一个框等你，点完马上开始" if sent.boxed else f"改好了{F.LATER}" if a.id else "找到的会在那边列给你挑"))
    return 0


def _here(a, main: Path, rounds: Path, machine: str) -> int:
    me = os.environ.get("CLAUDE_CODE_SESSION_ID")
    if not me:
        raise tb.Refused(["认不出这段对话的编号（环境里没有 CLAUDE_CODE_SESSION_ID）：在 Claude Code 的对话里跑"])
    running = F.agents()
    if running is None:
        raise tb.Refused(["查不到现在开着哪些对话（`claude agents --json` 没跑成），怕抢了别的窗口手上的。再跑一次"])
    if no := {tb.MARKING: "这个对话在走标注流程，只记毛病、不改工具", tb.DESK: "这个对话是客服，只查只问、不改工具"}.get(F.kind_of(me, main, running)):
        raise tb.Refused([f"{no}，不认领，也当不了维修窗口：他要改的跑 {F.OPEN} <编号> 交过去；他想自己开一个来改，请他另开一个对话说"])
    b = F.look(rounds, lambda: main, machine, running)
    others = [s for s in b.live if s != me]
    open_window = next((s for s in others if s in b.windows), None)
    if a.agreed and me not in b.windows:
        if open_window:
            raise tb.Refused([f"已经有一个维修窗口开着（「{F.name_of(open_window, running)}」），只留一个：请他去那边说，或先关掉它。他只想在这里改某一件的，"
                              "不用登记，带编号跑 here"])
        if not (pid := next((r.get("pid") for r in running.get(me, ())), None)):
            raise tb.Refused(["在开着的对话里没查到这一个，登记了也认不出它关没关。再跑一次"])
        with L.one_at_a_time():
            F.register(main, me, a.agreed, pid)
        b = F.look(rounds, lambda: main, machine, running)
        print(f"登记了。回话的第一句就写：**这个对话（「{F.name_of(me, running)}」）从现在起是维修窗口**：你标注时说的工具毛病会转到这里；关掉它就不再收。\n"
              "（不写给他）没打过 /annotation-fix 的，现在读 .claude/skills/annotation-fix/SKILL.md，全文照做；它开头「只照第 2 节」那句不管登记过的对话")
    window = me in b.windows
    if window and open_window:
        names = "；".join(F.what(e) for e in b.left if F.owner(e) == open_window)
        print(f"已经有一个维修窗口开着（「{F.name_of(open_window, running)}」，手上：{names or '没有没修完的'}）：先请他去那边说。他坚持就在这边做，各用各的副本")
    named = [tb.get(rounds, i) for i in dict.fromkeys(a.id)]
    big = [e for e in named if "tickets" in e and "aside" not in e]
    if big:
        print(f"拆成票在做的，不认领：{'；'.join(F.what(e) for e in big)}")
    L.own(rounds, [e for e in named if (F.owner(e) not in others or "aside" in e) and e not in big] + [e for e in b.free() if window and e["id"] not in a.id], me, machine)
    if taken := [e for e in named if F.owner(e) in others and "aside" not in e and e not in big]:
        print(f"在别的对话手上，没认到，不要改：{'；'.join(f'{F.what(e)}（「{b.where(e)}」）' for e in taken)}。请他去那边说；他要拿到这里来做，"
              f"先跑 {F.BUG} update <编号> --aside --note \"单独谈\"，照它打印的叫那边停手，再带编号跑这条")
    if a.redo:
        _mark(rounds, a.id)
    b = F.look(rounds, lambda: main, machine, running)
    mine = [e for e in b.left if F.owner(e) == me and "aside" not in e]
    if not window and mine:
        print("这个对话没登记成维修窗口，只做他在这里点名的，别的不收。" + (
            "告诉他：「这件在这里改；你标注时说的别的毛病不会转到这里」" if {e["id"] for e in mine} & {e["id"] for e in named} else ""))
    elif not window and not named:
        print("这个对话没登记成维修窗口，手上也没有要修的。他在问用法的，只答；他想从头看一遍、找没说出口的不顺的，照说明第 5 节；说到一处要修的，"
              + (f"请他去「{F.name_of(open_window, running)}」窗口说，或者就在这里做这一件" if open_window else "在这里做这一件")
              + f"（先 `{F.BUG} said` 记下）；他明确说以后工具毛病都收在这个对话的，才跑 {SELF} here --agreed \"<他的原话>\"")
    where = _where(main)
    copies = {br: d for br, d in _copies(main).items() if d.name.startswith(f"fix-{me[:8]}")}
    print(f"归这个窗口的 {len(mine)} 条（`{F.BUG} show <编号>` 看原话和当时的情况）：")
    for e in mine:
        now = {tb.LOOK: "在等他看", tb.ANSWER: "在等他定", tb.OK: "他点过头，还没合"}.get(F.waits(e))
        now = now or ("改过了，还没给他看" if e["id"] in where else "还没动")
        print(f"- {e['id']} {F.what(e)} | {now}" + (f" | 分支 {where[e['id']]}" if e["id"] in where else ""))
        if e.get("held"):
            print(f"  他因此放下的事：{e['held']}")
        if said_in := F.transcript_of(e.get("session")):
            print(f"  出自对话记录：{said_in}")
    if any(F.waits(e) in (tb.LOOK, tb.ANSWER) for e in mine) and all(F.waits(e) for e in mine):
        print("手上只剩等他的了：后台也没有测试、代理在跑，就用选择框问他（说明第 4 节末尾「怎么问他」）")
    for line in F.resume_lines(b):
        print(line)
    print(f"这个窗口的副本 {len(copies)} 份（都在副本里改，不在主目录里改）：")
    for br, d in copies.items():
        print(f"- {d} | 分支 {br} | " + ("；".join(F.what(e) for e in mine if where.get(e["id"]) == br) or "还没有带编号的提交"))
    base, used = main / ".claude" / "worktrees" / f"fix-{me[:8]}", {d.name for d in copies.values()}
    free = next(d for n in range(1, 100) if (d := base.with_name(base.name + (f"-{n}" if n > 1 else ""))).name not in used and not d.exists())
    print(f"新的一批另建一份：`git -C {main} worktree add {free} -b <分支> <从哪长出来>`（上一批的分支；没有上一批、或要和它分开合的，工作分支 "
          f"{tb.checked_out_branch(main)}），再照 CLAUDE.md「在 git worktree 里开发」补齐")
    now = open_now(rounds)
    print(f"有开着的轮（{'、'.join(now)}）：动到页面以外的，这一轮交还才合得进。和只改页面的各用一份副本，都从工作分支建"
          if now else "没有开着的轮")
    return 0


def _mark(rounds: Path, ids, **new) -> None:
    """换上这几条在等什么(tool_bugs 的 window.waits、beyond、tip,没给的去掉);没归过窗口的不标。"""
    for i in ids:
        if w := tb.get(rounds, i).get("window"):
            tb.put(rounds, [i], window={**{k: w[k] for k in ("session", "machine", "at")}, **new})


def _dropped(entries: list[dict]) -> list[str]:
    """他不要的、说先不修的、拆成票在做的、归别的对话的,提交却在分支上:每种一句。"""
    no = [F.what(e) for e in entries if e["status"] in (tb.UNFOUNDED, tb.DECLINED)]
    later = [e for e in entries if "aside" in e and e["status"] == tb.RECORDED]
    big = [f"{F.what(e)}（{e['tickets']['dir']}）" for e in entries if "tickets" in e and e not in later]
    me = os.environ.get("CLAUDE_CODE_SESSION_ID")
    here = config.machine_name(config.load_config())
    away = [f"{F.what(e)}（{'「' + F.name_of(F.owner(e)) + '」' if e['window']['machine'] == here else '在 ' + e['window']['machine'] + ' 上'}）" for e in entries if me and e not in later and F.owner(e) not in (None, me) and e["status"] == tb.RECORDED]
    out = []
    if no:
        out.append(f"他不要的，提交却还在分支上：{'；'.join(no)}。它的每个提交都要逐个 `git revert`")
    if later:
        out.append(f"他说先不修的，提交却还在分支上：{'；'.join(F.what(e) for e in later)}。它的每个提交都逐个 `git revert`；或者问他要不要修，"
                   f"他应了跑 {SELF} here {' '.join(e['id'] for e in later)}，再给他看")
    if big:
        out.append(f"拆成票在做的，这个分支的提交却写着它的编号：{'；'.join(big)}。票的事不在这里改，去掉提交说明里的那一行")
    if away:
        out.append(f"归别的对话的，提交却在这个分支上：{'；'.join(away)}。他拿去单独谈了的，它的每个提交都逐个 `git revert`；那个对话已经关了、"
                   f"改由这里做的，先带编号跑 {SELF} here")
    return out


def _my_name() -> str:
    """跑命令的这个对话现在叫什么。"""
    return F.name_of(os.environ.get("CLAUDE_CODE_SESSION_ID"))


def _show(a, main: Path, rounds: Path, machine: str) -> int:
    on = {br: _on_branch(main, br) for br in a.branch}
    ids = list(dict.fromkeys(i for xs in on.values() for i in xs))
    if not ids:
        raise tb.Refused(["分支上没有带 `Tool-Bug: <编号>` 的提交：没有编号就认不出给他看的是哪几条"])
    entries = {i: tb.get(rounds, i) for i in ids}
    if no := _dropped(list(entries.values())):
        raise tb.Refused(no)
    ids = [i for i in ids if F.waits(entries[i]) not in (tb.LOOK, tb.OK)] or ids
    L.own(rounds, [e for e in entries.values() if "window" not in e], os.environ.get("CLAUDE_CODE_SESSION_ID") or "?", machine)
    for br, xs in reversed(on.items()):
        _mark(rounds, [i for i in xs if i in ids], waits=tb.LOOK, **({"beyond": True} if _beyond_page(main, br) else {}))
    names = [F.what(entries[i]) for i in ids]
    L.notify(f"{len(ids)} 处改好了，请到「{_my_name()}」窗口看图（网页还没换）：{''.join(F.named(entries[i]) for i in ids)}")
    if bare := list(dict.fromkeys(ln for br in a.branch for ln in _bare(main, br))):
        print(f"分支上有没带编号的提交，合不进：{'；'.join(bare)}。{TAG}")
    print("标成在等他看了，桌面提醒也发了。这条消息照下面写（尖括号里的换成你的）：")
    look = ("请看图：对就回「好」，不用等测试；不对，说哪里不对" if len(ids) == 1 else
            "请看图：都对就回一个「好」，不用等测试；哪处不对，说第几处、哪里不对")
    # 几个分支各合各的:不对的那处在另一个分支上时,别的不用等它
    rest = "" if len(ids) == 1 else (
        f"只说其中一处不对，另外的就算你点过头；那处改好再给你看{'，一起换上' if len(a.branch) == 1 else ''}。")
    print(f"**{len(ids)} 处改好了，{look}。**{rest}\n"
          "网页上还是旧的：你回了「好」、测试也过了，我就换上。")
    for n, name in enumerate(names, 1):
        print(f"{n}. {name}。换上后，<现在是什么样>。<它那张图的链接，或消息原文>")
    later = [i for br, xs in on.items() if open_now(rounds) and _beyond_page(main, br) for i in xs if i in ids]
    if later:
        print(f"第 {'、'.join(str(ids.index(i) + 1) for i in later)} 处还改了出题的规矩，要等这一轮的新版 app 交给你以后才换；"
              "别的测试过了就换。")
    print("测试大约还要 <几> 分钟。中间可能再补旁边的小处：样子和用法不变，就不再叫你，换上时列给你。")
    print(f"（不写给他）先在后台开跑：派一个没参与的代理审（说明第 4 节第 2 条），和两遍测试（先把工作分支并进来；`python3 {SUITE}/run_suite.py run`、"
          f"`python3 {SUITE}/select_tests.py --manifest {F.PAGE_TESTS} --run`）。都派出去就把上面这条发给他，不用等它们的结果")
    return 0


def _ask(a, main: Path, rounds: Path, machine: str) -> int:
    entries = [tb.get(rounds, i) for i in a.id]
    _mark(rounds, a.id, waits=tb.ANSWER)
    L.notify(f"有 {len(entries)} 处要你定，请到「{_my_name()}」窗口回一句：{''.join(map(F.named, entries))}")
    print(f"标成在等他定了，桌面提醒也发了。他答了就跑 {SELF} here {' '.join(a.id)} --redo。别的几件照常改")
    return 0


def _ok(a, main: Path, rounds: Path, machine: str) -> int:
    entries = [tb.get(rounds, i) for i in _on_branch(main, a.branch)]
    left = _dropped(entries)
    entries = [e for e in entries if not _dropped([e])]
    where = _where(main)

    def of_this_batch(e: dict) -> bool:
        """没有更早的分支带着它;刚长出下一批、还没改时,两个分支末尾是同一个提交,也算。"""
        return not _git(main, "rev-list", "-1", f"{where[e['id']]}..{a.branch}").stdout
    look = [e for e in entries if F.waits(e) == tb.LOOK]
    seen = [e for e in look if of_this_batch(e)]
    _mark(rounds, [e["id"] for e in seen], waits=tb.OK, tip=_git(main, "rev-parse", a.branch).stdout.strip(),
          **({"beyond": True} if _beyond_page(main, a.branch) else {}))
    if seen:
        print(f"记下他点过头的 {len(seen)} 处：{'；'.join(F.what(e) for e in seen)}")
    for branch in dict.fromkeys(where[e["id"]] for e in look if e not in seen):
        left.append(f"前一批的、他还没点头的：{'；'.join(F.what(e) for e in look if where[e['id']] == branch)}。他那句「好」说的也有它，就跑 "
                    f"{SELF} ok {branch}；没说到，先问他")
    if unseen := [F.what(e) for e in entries if F.waits(e) not in (tb.LOOK, tb.OK)]:
        left.append(f"还没给他看过、或他看过又重改的：{'；'.join(unseen)}。他说的「好」不包括它，改好了跑 {SELF} show {a.branch}")
    print("还合不了：\n- " + "\n- ".join(left) if left else f"审查了结、测试跑过了就 {SELF} merge {a.branch} --reviewed \"<审查指出几处、各怎么了结>\"")
    return 1 if left else 0


def _up_to_date(main: Path, work: str, branch: str) -> None:
    if _git(main, "merge-base", "--is-ancestor", work, branch, check=False).returncode:
        raise tb.Refused([f"{work} 上有这个分支还没有的提交：先在副本里把它并进来，重新测过再合"])


def _merge(a, main: Path, rounds: Path, machine: str) -> int:
    work, on = tb.checked_out_branch(main), _on_branch(main, a.branch)
    entries = [tb.get(rounds, i) for i in on]
    if not entries:
        raise tb.Refused(["分支上没有带 `Tool-Bug: <编号>`、还算数的提交"])
    if no := _dropped(entries):
        raise tb.Refused(no)
    if unseen := [F.what(e) for e in entries if F.waits(e) != tb.OK]:
        raise tb.Refused([f"他还没点头的：{'；'.join(unseen)}。给他看过（{SELF} show {a.branch}）、他说了好，跑 {SELF} ok {a.branch} 再合"])
    if bare := _bare(main, a.branch):
        raise tb.Refused([f"有没带编号的提交：{'；'.join(bare)}。{TAG}"])
    _up_to_date(main, work, a.branch)
    count = subprocess.run([sys.executable, "-", "count", "--rev", a.branch], cwd=main, capture_output=True, text=True,
                           input=_git(main, "show", f"{a.branch}:{RULES}").stdout)       # 上限照这个分支上写的
    if count.returncode:
        raise tb.Refused([(count.stdout + count.stderr).strip()])
    if left := _untested(main, a.branch):
        raise tb.Refused(["测试还没过，不合：\n- " + "\n- ".join(left)])
    if not (a.reviewed or "").strip():
        raise tb.Refused([f"没写审查的结果。审查回来了、它指出的都了结了，再跑 `{SELF} merge {a.branch} --reviewed \"<指出几处、各怎么了结>\"`；"
                          "没回来就等它，它结束会叫醒你。跟他说一句：测试过了，等审查完就换"])
    if (now := open_now(rounds)) and (files := _beyond_page(main, a.branch)):
        print(f"先不合：有开着的轮（{'、'.join(now)}），这个分支动到页面以外（{'、'.join(files[:3])}{' 等' if len(files) > 3 else ''}）。"
              f"后台跑 `{F.STEP} open --wait`（timeout 给 7200000），它结束就是交还了，再跑这条；到时间没等到就再挂一次，"
              "不用他来说。这期间照常改下一件")
        return 1
    names, later = [F.what(e) for e in entries], _since_ok(main, a.branch, entries, on)
    with _locked(main):
        _up_to_date(main, work, a.branch)                 # 等锁的时候可能又合进来一张
        if _git(main, "rev-parse", "-q", "--verify", "MERGE_HEAD", check=False).returncode == 0:
            raise tb.Refused(["主目录里有人合到一半，还没提交：等那边弄完再合。不是你起的，别替他取消"])
        r = _git(main, "merge", "--no-ff", "-m", f"合并 {a.branch}：{'；'.join(names)}", "-m", f"审查：{a.reviewed}", a.branch, check=False)
        if r.returncode:
            if _git(main, "rev-parse", "-q", "--verify", "MERGE_HEAD", check=False).returncode == 0:         # 起合并之前没有:是这一次的
                _git(main, "merge", "--abort", check=False)
            raise tb.Refused([f"git 没合成，什么也没动：{(r.stderr or r.stdout).strip()}\n主目录里有没提交的改动挡着的，先查清是哪段对话"
                              "写的，带着推荐问他"])
    _mark(rounds, on)
    for e in entries:
        tb.update(rounds, e["id"], machine=machine, status=tb.FIXED)
    print(f"合好了，这几条标成修好了：{'；'.join(names)}")
    if (copy := _copies(main).get(a.branch)) and copy.is_relative_to(main / ".claude" / "worktrees"):
        dirty = _git(copy, "status", "--porcelain").stdout.strip()
        gone = not dirty and _git(main, "worktree", "remove", "--force", str(copy), check=False).returncode == 0
        print(f"副本 {copy} " + ("删了" if gone else f"没删：{'里面还有没提交的改动' if dirty else 'git 删不掉'}"))
    print(f"告诉他，第一句就写换上了哪几处（他平时那个空闲提醒只显示开头）：\n**修好换上了，刷新页面就是新的：**{''.join(map(F.named, entries))}\n"
          + "".join(f"你点头以后又补了（样子和用法没变，不用再看）：{x}\n" for x in later) + "还不对，在这里或标注对话里说都行。\n")
    # 这个窗口还没合的别的几批各差什么:工作分支刚变了,都得并一次、重测;只有开着轮、动到页面以外的才是在等交还
    rest: dict[str, list[dict]] = {}
    where = _where(main)
    for e in tb.open_entries(tb.read(rounds).entries):
        if e["id"] in where and "aside" not in e and F.owner(e) in {F.owner(x) for x in entries}:
            rest.setdefault(where[e["id"]], []).append(e)
    for branch, es in rest.items():
        left = [f"{word}{''.join(map(F.named, some))}" for waits, word in (
            (None, "还没给他看："), (tb.ANSWER, "等他定："), (tb.LOOK, "等他看了点头：")) if (some := [e for e in es if F.waits(e) == waits])]
        if not left and now and "beyond" in es[0]["window"]:
            print(f"{branch} 在等交还：现在就在它的副本里把 {work} 并进去、把测试重跑一遍，交还后直接能合。跟他说一句：{''.join(map(F.named, es))}"
                  "等这一轮交完，我自己换")
        else:
            print(f"{branch} 还没合，还差：{'；'.join([*left, f'把 {work} 并进它的副本、测试重跑一遍过了'])}")
    if held := [e["held"] for e in entries if e.get("held")]:
        L.notify(f"换上了，刷新页面就是新的。你放下的事现在能弄了：{'；'.join(held)}")
        print(f"他因此放下的事现在能弄了，也告诉他（提醒已发）：{'；'.join(held)}")
    return 0


def _dispatch(a, main: Path, rounds: Path, machine: str) -> int:
    ids = [x for x in dict.fromkeys(a.what) if tb.BUG_ID.fullmatch(x)]
    folders = [x for x in a.what if x not in ids]
    entries = [tb.get(rounds, i) for i in ids]
    if not folders:
        folders = list(dict.fromkeys(e["tickets"]["dir"] for e in entries if "tickets" in e))
    if not ids or len(folders) != 1:
        raise tb.Refused(["给毛病编号和它们的实施目录（一次一套；以前交过的，目录可以不写）"])
    folder = os.path.relpath(main / folders[0], main)
    (todo, done), _ = F.tickets_of(main, folder)
    if todo == done:
        raise tb.Refused([f"{main / folder}/issues 里没有要做的票：{'都做完了' if todo else '目录不对、还没拆，或都标了 wontfix'}"])
    sent = L.dispatch(rounds, main, machine, ids, folder)
    print("\n".join(sent.lines) if not sent.manual else f"没弹成。把这句告诉他：{sent.manual}")
    return 1 if sent.manual else 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="维修窗口:交给它、认领、给他看、问他、合")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("open", help="别的对话跑:交给维修窗口;不带编号另叫它从头看一遍标注时的对话")
    p.add_argument("--dry-run", action="store_true", help="只打印会怎么开,不弹窗、什么也不写")
    h = sub.add_parser("here", help="维修窗口跑:认领,打印每件到哪了")
    h.add_argument("--agreed", help="他明确要这个对话收工具毛病:他的原话。登记成维修窗口")
    h.add_argument("--redo", action="store_true", help="这几条要重改(他答了、他说不对、他看过又改了):不再算在等他")
    k = sub.add_parser("ask", help="有一处要他定,问之前跑")
    for x, n in ((p, "*"), (h, "*"), (k, "+")):
        x.add_argument("id", nargs=n, help="毛病编号")
    s = sub.add_parser("show", help="给他看之前跑:标成在等他看、发桌面提醒")
    s.add_argument("branch", nargs="+", help="改好的分支")
    o = sub.add_parser("ok", help="他点了头:当场跑,不再算在等他")
    m = sub.add_parser("merge", help="他点了头:核过测试就合进来")
    for x in (o, m):
        x.add_argument("branch", help="给他看过的分支")
    m.add_argument("--reviewed", metavar="结果", help="独立审查指出几处、各怎么了结的;写进合并说明,没写不合")
    d = sub.add_parser("dispatch", help="拆成票的大件:弹一个调度窗口去做")
    d.add_argument("what", nargs="+", help="毛病编号…,和实施目录(以前交过的可以不写)")
    for x in (p, h, k, s, o, m, d):
        x.add_argument("--rounds-dir", help="轮次目录(试跑用;缺省是主目录的 outputs/annotation_rounds)")
    a = ap.parse_args(argv)
    top = tb.main_checkout(_ROOT)
    rounds = Path(a.rounds_dir).resolve() if a.rounds_dir else tb.rounds_dir_of(top)
    run = {"open": _open, "here": _here, "show": _show, "ask": _ask, "ok": _ok, "merge": _merge, "dispatch": _dispatch}[a.cmd]
    try:
        return run(a, top, rounds, config.machine_name(config.load_config()))
    except tb.Refused as e:
        print("没做：" + "；".join(e.reasons))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
