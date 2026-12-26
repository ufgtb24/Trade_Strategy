"""维修窗口的几条命令:交给它、认领、给他看、问他、记他点了头、合、把大件交给调度窗口。哪条归哪个窗口、窗口活没活怎么认,在 path2_web/annotation/fix_window.py 的
模块说明里;弹窗与转交在 path2_web/annotation/fix_launch.py。

    P=.claude/skills/annotation-fix/scripts/window.py
    uv run python $P open <编号>… [--to <窗口名> | --new | --to-desk] [--arranged] [--dry-run]    # 把这几条和断了的交给维修窗口
    uv run python $P open --read-through            # 叫维修窗口从头看一遍标注时的对话
    uv run python $P here [<编号>…] [--start]      # 维修窗口跑:认领,打印每件到哪了、副本在哪、有没有开着的轮
    uv run python $P here --agreed "<他的原话>"     # 他明确说要这个对话收工具毛病:登记成维修窗口
    uv run python $P show <分支>… --text <文件>    # 给他看之前跑:标成在等他看、发桌面提醒,打印那条消息;每件的正文存下来,维修看板上点开那一行也看得到
    uv run python $P ask <编号>…                   # 有一处要他定,问之前跑:标成在等他回、发桌面提醒
    uv run python $P ok <分支>                     # 他点了头:当场跑,不再算在等他
    uv run python $P land <分支> --reviewed "<审查指出几处、各怎么了结>" --pages "<挑的页面测试,空格隔开;不相干写 none>：<为什么>"    # 审完、补完以后在后台跑:排队、并进工作分支、测,他点过头就合
    uv run python $P merge <分支>                 # land 测过了、他后来才点头的:核过就合进来,把合进来的几条标成修好
    uv run python $P dispatch <编号>… [<实施目录>]  # 拆成票的大件:弹一个调度窗口去做;停着的接着做也是它(哪个对话都能跑)

open:标注对话里点名几条(普通对话带 --to-desk 也是)、客服开着的,先转给客服安排,由它分好再交(fix_launch.ask_desk),写明了归谁的除外。--to 归哪个开着的维修窗口(它现在的名字,或对话编号的开头),--new 另开一个(已经开着两个、「做大件」窗口开着时拒绝);都不写的归先开的,一个
都没开就弹一个。写明了归谁的,在维修窗口手上正在改的也转得走;维修窗口转走自己的,分支上那件的提交要先退掉,不然两份副本里各有一半。断了的不管写没写
都各回原来的窗口(fix_launch.py)。拆成票的大件不在这里交,停着的用 dispatch 接着做。--arranged 是客服安排别的对话转来的那几件时带的
(发给它的话和它的清单里都写着):只交还在等它安排的——他改了口、而那句「不用安排了」没送到时,不会又交出去。--dry-run 给改这几份代码的人在真弹窗之前核对,只打印会怎么开。
叫它从头看一遍的要写明:编号写成 #63 的,shell 把 # 后面都当注释,到这里就是没带编号。
here:登记过的维修窗口,顺手认下他说了修、又从没归过谁的;没问过他的、别的窗口关掉后留下的不认(后一种由 open 交回原来的对话)。没登记的对话只认带的编号。
带编号的不管在不在里面都认,在别的活着的对话手上的除外(那边标了先放着的认得走:他要拿去单独谈);拆成票在做的除外,
要收回来自己改,先标成先不修(tool_bug.py update <编号> --aside)再带编号跑。平常带编号跑
不动「在等他看」的标记(窗口压缩后会照开场白的编号再跑一次)。--start:现在开始改这几件(合成一件改的一起写;他答了的、他说不对要重改的、他看过之后
又改了那处的也是)——记下从几时起在改,不再算在等他;上一次写的、还没给他看的就不算正在改了。维修看板靠它写正在修哪件(fix_window.place)。
认领和 open 拿同一把锁:open 弹窗的几十秒里跑它,要等弹完。--agreed 只在开着的不到两个、「做大件」窗口也没开着时登记得上。
show:几个分支一起给他看就一起写,提醒只发一条。已经在等他看的不再列(只有改过的那处要再看),这次又写了它正文的除外;全都已经在等的,全列。有没带编号的提交时
提醒一句,不拦。每件的正文先写进 --text 那个文件(_given),要列的缺一件都不做:只写进对话,窗口接着改下一件就把它顶上去了,他从看板过来找不到。已经在等他看、
点过头的,不写就用上次存的——他要重看一遍时,只跑 show <分支>;图打不开、要重新贴的,重新生成链接,带 --text 只写那一件。
ok:这一批里在等他看的几条记成点过头。前一批(这个分支从它的末尾长出来)的、还没给他看过的、他说先不修的不算在他那句「好」里,列出来。
land:先审、补完再测——审查和测试同时跑,审查一指出问题,跑过的那遍就作废。一个进程从头做到尾:排队 → 把工作分支并进这个分支的副本 → 跑全量和
窗口挑的页面测试(只跑还差的,一样没过就停) → 他点过头、又没有挡着的轮,就当场合(下面的 merge),不然说还差什么。
- 要用会话自带的后台方式跑:用 nohup、&,会话看着是空闲的,手上的几件会被当成断了、交给别人。
- 排队(_queued):这台机器上一前一后,后跑的并进来的已经带着先合的,不会各测各的、互相作废。锁随进程放开,出错、被杀都不用人清。
- 页面测试跑哪几份由窗口挑(--pages),这个分支新写、改过的自动算上(_pages)。过没过由脚本核,不听它说。
- 不开始的:没写审查的结果、没写挑了哪几份页面测试,副本里有没提交的改动,分支上有 merge 不收的提交。并进来有冲突的不测,退回原样,写明哪几个文件。
- 测着的时候工作分支又动了的不合,由窗口重跑:并起来的样子没测过,没有冲突也可能坏。
- 测完他还没点头,先把队让出来。审查的结果和挑的那几份记在 git 配置里(_told),分支内容没变就一直算数:他点头时工作分支没动过,merge 直接合;动过,重跑
  land,都不用再写一遍。
- 退出码 0 是测过了(合了,或只差他点头),1 是没合成、要窗口接着做点什么。
merge:不合的几种——分支上有他不要的、说先不修的、拆成票在做的、没点头的、没带编号的提交;没写审查的结果(原样进合并说明)、没写挑了哪几份页面测试;主目录里有人合到一半;工作
分支没并进来(测过的不是合出来的样子);规则总量超了上限;全量、挑的页面测试没有都过的记录(_untested:跑过以后这个分支只动了测试文件的,那遍照算,
只要补跑动到的和引用它们的;从工作分支并进来的只要测试读得到,就整遍重来,只差票务记录的不用);开着一轮而动到页面以外的文件(等交还)。合好把这个分支的副本删掉(里面还有没提交的就留着)。一个分支合的是给他看过的全部:他不要
的那件,先把它的每个提交逐个 git revert,清单就认得出没生效。他点头之后又加的提交,合好时逐条列出来给他。
拿锁的次序固定:land 的排队 → 页面测试的排队(test-suite 的 run_suite.py 自己拿:几边挤在一起跑会变慢、出假失败) → 主目录的合并锁(_locked)。次序乱了两边会互相等死;合并锁
只在合的那几秒拿着,票的执行者也在等它:他们在锁里核过分支没变才合,中间不能插进来别的合并。那几秒不响应终止信号(_unstoppable):合并锁记的持有者是会话
进程,命令被停掉、会话还开着,别人就收拾不了。
dispatch:实施目录记进这几条(tool_bugs 的 tickets),省略时用记着的。弹不弹、怎么告诉他,照它打印的。

--rounds-dir(试跑用):轮次目录,缺省是主目录的 outputs/annotation_rounds(从哪个 worktree 跑都一样);给了别的目录就不弹窗。
"""
from __future__ import annotations

import argparse
import fcntl
import json
import os
import re
import shlex
import signal
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import NamedTuple, Optional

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
TAG = "他不要其中一件时退不干净，合了也没人告诉他。拆开、各带编号（长的那个，#63 这样的不认）重新提交（`git reset --soft`；内容没变的，测试不用重跑）"
RUN_KEYS = {"commit", "dirty", "complete", "unrun", "only", "collected_files", "collected_whole", "files"}
SELF = "uv run python .claude/skills/annotation-fix/scripts/window.py"
TEXT_HEAD = re.compile(r"#(\d+)\s*")            # show --text 那个文件里一件的第一行
HOW_TEXT = ("每件一段写进一个文件：第一行只写它的号，如 #63；下面写改了什么、现在怎样，每处一行，下一行是它那张图的链接，消息和题贴原文。每件自己写全，"
            "不写「见上一条」；看板上照原样显示，不用表格、加粗")
LAND_LOCK = "annotation-fix/land.lock"        # land 排队的锁,在主目录的 .git 里:各副本共用
REVIEWED = "annotation-reviewed"              # 审查的结果记在 git 配置的 branch.<分支>.<这一项>:分支删了跟着没有
PAGES = "annotation-pages"                    # 挑的页面测试,记法同上
STOP = {signal.SIGHUP, signal.SIGINT, signal.SIGTERM}
TEST_FILE = re.compile(r"tests/(?:.+/)?test_[^/]+\.py|path2_web_ui/(?:tests|e2e)/(?:.+/)?[^/]+\.spec\.ts")
SUITE_LIST = ".test-suite"                    # 全量的清单
# 把测试文件当文字读的测试,挑测试的看不出来:动了测试文件就一起跑。没写进来的,要等下一遍全量才发现
READS_TESTS = ("tests/test_no_research_refs.py",)
WRITE = '--reviewed "<审查指出几处、各怎么了结>"'
WRITE_PAGES = '--pages "<挑的页面测试，如 feedback columns；都不相干写 none>：<为什么>"'
PAGE_UNIT = "cmd:e2e-"
SPEC = re.compile(rf"{re.escape(F.PAGE_DIR)}e2e/([^/.]+)\.spec\.ts")       # 一份页面测试;它在清单里叫 PAGE_UNIT 加这个名字(.test-suite-e2e 的 command-each)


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


def _where(main: Path, b: F.Board) -> dict[str, str]:
    """还没合的修改各在哪个分支 {编号: 分支};转来的,别的开着的维修窗口正在退掉它的提交,那边副本检出的分支不看。后一批从前一批的末尾长出来,也带着前一批的,取带的件数最少的那个。件数一样(后一批刚长出来、
    还没改)取提交多的:审查以后补的都在前一批上。"""
    work = tb.checked_out_branch(main)
    me = os.environ.get("CLAUDE_CODE_SESSION_ID")
    theirs = {br for br, d in _copies(main).items() if any(d.name.startswith(f"fix-{s[:8]}") for s in b.seats if s != me)}
    refs = _git(main, "for-each-ref", "refs/heads", "--no-merged", work, f"--format=%(ahead-behind:{work}) %(refname:short)").stdout
    found = []
    for ahead, _, br in map(str.split, refs.splitlines()):
        if br in theirs:
            continue
        on = _on_branch(main, br)
        found.append((len(on), -int(ahead), br, on))
    return {i: br for _, _, br, on in sorted(found, key=lambda x: x[:3], reverse=True) for i in on}


@contextmanager
def _on_stop(do):
    """这一段里收到终止信号就调 do(信号, 栈帧)。"""
    before = {x: signal.signal(x, do) for x in STOP}
    try:
        yield
    finally:
        for x, was in before.items():
            signal.signal(x, was)


def _quit(signum, _) -> None:
    """当场退出,起的测试一起停(_run 收拾):照缺省的做法只停这个进程自己,测试留着接着跑,占着整机的测试锁。"""
    raise SystemExit(128 + signum)


@contextmanager
def _unstoppable():
    """这一段里先不响应终止信号,出去才生效(模块说明)。它起的 git 继承挡住的信号;这个进程里还有别的线程(numpy 的),光挡这一个线程不够,处理函数也
    换成只记下来的。"""
    came: list[int] = []
    before = signal.pthread_sigmask(signal.SIG_BLOCK, STOP)
    try:
        with _on_stop(lambda signum, _: came.append(signum)):
            yield
    finally:
        sys.stdout.flush()                            # 下面可能当场结束:打印了的先送出去
        signal.pthread_sigmask(signal.SIG_SETMASK, before)
        for x in came:
            signal.raise_signal(x)


@contextmanager
def _locked(main: Path):
    """拿着主目录的合并锁(模块说明);有人拿着就等,等不到不合。没装 parallel-tickets 的不用拿。给出一个函数:合好就调它放锁,后面的收尾不占着。
    从拿到锁到出去为止不响应终止信号,等锁的时候照常。"""
    lock = Path(F.TICKET_LOCK).expanduser()

    def run(*args: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(lock), "-C", str(main), *args], capture_output=True, text=True)
    until = time.monotonic() + LOCK_WAIT
    while True:
        with _unstoppable():
            held = lock.exists()
            if not held or not (r := run("acquire", "fix", "--who", _my_name(), "--op", "merge", "--wait", "0")).returncode:
                def release() -> None:
                    nonlocal held
                    if held:
                        held = False
                        run("release", "fix")
                try:
                    yield release
                finally:
                    release()
                return
        if time.monotonic() >= until:
            raise tb.Refused([f"有一张票正往主目录合，等了 {LOCK_WAIT} 秒还没完：{(r.stdout or r.stderr).strip()}。过一会儿再跑这条；"
                              "写着「已退出」的是那边中断留下的，请他到调度窗口说「继续」，由那边收拾"])
        time.sleep(1)


@contextmanager
def _queued(main: Path, branch: str):
    """land 的排队:前面有就等它结束(模块说明)。锁文件里写着是哪个分支,给等的那个打印。"""
    f = main / ".git" / LAND_LOCK
    f.parent.mkdir(exist_ok=True)
    with f.open("a+", encoding="utf-8") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            lock.seek(0)
            print(f"在排队：前面的 {lock.read()} 还没测完。它一结束（出错、被杀都算）这边自动开始，不用另做什么", flush=True)
            fcntl.flock(lock, fcntl.LOCK_EX)
        lock.seek(0)
        lock.truncate()
        lock.write(branch)
        lock.flush()
        yield


def _beyond_page(main: Path, branch: str) -> list[str]:
    """这个分支动到的页面以外的文件(规则、脚本、后端):开着一轮时换上,前后半轮就不是一套。"""
    files = _git(main, "diff", "--name-only", f"{tb.checked_out_branch(main)}...{branch}").stdout.splitlines()
    return [f for f in files if F.outside_page(f)]


def _copies(main: Path) -> dict[str, Path]:
    """各副本 {检出的分支: 目录}(主目录不算)。"""
    out = {}
    for block in _git(main, "worktree", "list", "--porcelain").stdout.split("\n\n"):
        f = dict(ln.partition(" ")[::2] for ln in block.splitlines())
        if "branch" in f and Path(f["worktree"]) != main:
            out[f["branch"].removeprefix("refs/heads/")] = Path(f["worktree"])
    return out


# ---------------------------------------------------------------- 测试过没过

class Left(NamedTuple):
    """还差的一样测试:what 是全量还是页面测试,why 是差在哪,cmd 是在副本里补上它的命令。"""
    what: str
    why: str
    cmd: str


class Picked(NamedTuple):
    """动到几个文件该跑哪几份测试:tests 是挑中的,unseen 是看不出谁会读的那几个文件。"""
    tests: set[str]
    unseen: set[str]


class Redo(NamedTuple):
    """跑过一遍以后又动了文件,那一遍里要重跑的:whole 是全量里的,pages 是页面测试里的。"""
    whole: set[str]
    pages: set[str]


def _tree(main: Path, branch: str) -> str:
    """分支现在的内容(git 的 tree):提交说明、提交的次序变了都不变。"""
    return _git(main, "rev-parse", f"{branch}^{{tree}}").stdout.strip()


def _runs(main: Path, branch: str) -> list[tuple[dict, list[str], list[str]]]:
    """在这个分支上跑过的那几遍,新的在前:(记录, 跑完以后这个分支自己动到的测试文件, 动到的别的文件;从工作分支并进来的都在后一格)。
    run_suite.py 每跑一遍都记一份,写着跑完时的提交、有没有没提交的改动。改了提交说明、并进来的一个字没变,
    都算没动。跑到一半才提交的不算。"""
    work = tb.checked_out_branch(main)
    born = min(map(int, _git(main, "log", "--format=%at", f"{work}..{branch}").stdout.split()))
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

    def names(*span: str) -> list[str]:
        return _git(main, "diff", "--name-only", "--no-renames", *span).stdout.splitlines()
    tree, mine = _tree(main, branch), set(_git(main, "rev-list", f"{work}..{branch}").stdout.split())
    log = _git(main, "log", "--no-walk", "--ignore-missing", "--format=%T %H %ct", *{r["commit"] for _, r in runs}).stdout
    since = {}                                      # {提交: (它的时刻, 它以后动到的两格文件)}
    for of, sha, at in map(str.split, log.splitlines()):
        if of == tree or sha in mine:
            files, brought = ([], []) if of == tree else (names(sha, branch), names(f"{sha}...{work}"))
            tests = [f for f in files if TEST_FILE.fullmatch(f) and f not in brought]
            since[sha] = int(at), tests, [f for f in files if f not in tests]
    return [(r, *since[r["commit"]][1:]) for started, r in runs if r["commit"] in since and started >= since[r["commit"]][0]]


def _select(main: Path, branch: str, files: list[str], root: Path) -> Optional[Picked]:
    """动到 files 该跑全量清单(取分支上的)里的哪几份,由 select_tests.py 挑。分支上没有这份清单为 None。"""
    manifest = _git(main, "show", f"{branch}:{SUITE_LIST}", check=False)
    if manifest.returncode:
        return None
    with tempfile.NamedTemporaryFile("w", encoding="utf-8") as f:
        f.write(manifest.stdout)
        f.flush()
        r = subprocess.run([sys.executable, str(Path(SUITE).expanduser() / "select_tests.py"), "--root", str(root), "--manifest", f.name,
                            "--files", *files], capture_output=True, text=True)
    if r.returncode not in (0, 3, 4):               # 3、4:有挑不准的、一个也没挑中,都不是出错
        raise tb.Refused([f"挑不出该跑哪些测试：{(r.stderr or r.stdout).strip()}"])
    return Picked(*({ln.removeprefix(x) for ln in r.stdout.splitlines() if ln.startswith(x)} for x in ("pick: ", "unseen: ")))


def _has_pages(main: Path, branch: str) -> bool:
    """分支上有没有页面测试的清单。"""
    return not _git(main, "cat-file", "-e", f"{branch}:{F.PAGE_TESTS}", check=False).returncode


def _pages(main: Path, branch: str, said: str) -> set[str]:
    """该过的页面测试:窗口挑的(said,写法见 WRITE_PAGES,「：」后面是理由),加上这个分支新写、改过的(删掉的不算)。分支上没有页面测试的清单为空。没挑、写了没有的 → Refused。"""
    if not _has_pages(main, branch):
        return set()
    if not said:
        raise tb.Refused([f"没写挑了哪几份页面测试。读一遍这个分支的改动，可能受影响的都算上、拿不准的也算，跑 `{_land_cmd(main, branch)}`"])
    names = {Path(x).name.removesuffix(".spec.ts").removeprefix(PAGE_UNIT) for x in re.split(r"[\s,，、]+", said.partition("：")[0]) if x}
    there = _specs(_git(main, "ls-tree", "--name-only", branch, f"{F.PAGE_DIR}e2e/").stdout)
    if gone := sorted(names - there - {"none"}):
        raise tb.Refused([f"没有这几份页面测试：{'、'.join(gone)}。写 {F.PAGE_DIR}e2e/ 里的文件名，去掉 .spec.ts"])
    changed = _specs(_git(main, "diff", "--name-only", "--no-renames", "--diff-filter=d", f"{tb.checked_out_branch(main)}...{branch}").stdout)
    return {PAGE_UNIT + x for x in names - {"none"} | changed}


def _specs(listed: str) -> set[str]:
    """git 列出的文件里,是页面测试的那几份的名字。"""
    return {m[1] for f in listed.splitlines() if (m := SPEC.fullmatch(f))}


def _redo(main: Path, branch: str, tests: list[str], others: list[str], copy: Optional[Path]) -> Optional[Redo]:
    """跑过一遍以后又动了文件(_runs 的两格),那一遍里哪几份要重跑:只动了测试文件的,是它们自己和引用它们的;动到别的为 None,整遍作废。票务记录、
    清单写着测试不读的文件,不算动到。copy 是分支的副本:谁引用谁要在它的文件里看。"""
    if not tests and not others:
        return Redo(set(), set())
    if not copy:
        return None
    if others and ((hit := _select(main, branch, others, copy)) is None or hit.tests or hit.unseen):
        return None
    if not tests:
        return Redo(set(), set())
    specs = {f: m[1] for f in tests if (m := SPEC.fullmatch(f))}
    whole = _select(main, branch, tests, copy)
    if whole is None or whole.unseen - specs.keys():
        return None
    return Redo(whole.tests | {f for f in READS_TESTS if (copy / f).is_file()}, {PAGE_UNIT + x for x in specs.values()})


def _untested(main: Path, branch: str, pages: set[str]) -> list[Left]:
    """合之前还差哪几样测试;全量和该过的页面测试(_pages)都过了为空。"""
    if not Path(SUITE).expanduser().is_dir():
        raise tb.Refused([f"这台没装 test-suite（{SUITE}），没有测试记录可核，认不出测试过没过：装上它，再跑一遍测试"])
    copy = _copies(main).get(branch)
    if copy and (new := _git(copy, "ls-files", "--others", "--exclude-standard").stdout.splitlines()):
        raise tb.Refused([f"副本里有没加进提交的新文件：{_few(new)}。测的时候带着它，合进来就没有了："
                          "要的提交、重新测，不要的删掉"])
    seen: dict[str, Optional[Redo]] = {}            # 同一个提交上跑了几遍的,只算一次
    runs, left = [], []
    for r, tests, others in _runs(main, branch):
        if r["commit"] not in seen:
            seen[r["commit"]] = _redo(main, branch, tests, others, copy)
        if redo := seen[r["commit"]]:
            runs.append((r, redo))
    results = [x for r, redo in runs for x in r["files"] if x["file"] not in redo.whole | redo.pages]
    passed = {x["file"] for x in results if x["final"] in PASSED}

    def say(what: str, results: list[dict], cmd: str) -> None:
        bad = list(dict.fromkeys(x["file"] for x in results if x["final"] not in PASSED | {"not-run"}))
        why = f"没过：{'、'.join(bad)}" if bad else "没跑完" if results else "没跑过（跑的时候还有没提交的改动、跑过又动了测试文件以外的，都不算）"
        left.append(Left(what, why, f"python3 {SUITE}/{cmd}"))
    whole = [(r, redo) for r, redo in runs if not r["only"] and r["collected_files"] == r["collected_whole"] > 0]
    todo = [redo.whole - passed for r, redo in whole if r["complete"] and not r["unrun"] and all(x["final"] in PASSED for x in r["files"])]
    if not todo:
        say("全量", whole[0][0]["files"] if whole else [], "run_suite.py run")
    elif all(todo):                                 # 过了一遍,后来只动了测试文件
        some = sorted(min(todo, key=len))
        bad = {x["file"] for x in results} & set(some)
        left.append(Left("全量", f"过了，后来动到的测试{'没过' if bad else '还没补跑'}：{'、'.join(sorted(bad) or some)}",
                         f"python3 {SUITE}/run_suite.py run --only {' '.join(some)}"))
    # 没挑、但在现在的内容上跑过没过的,也要它过:不然重跑时不写它就合进去了
    pages = pages | {x["file"] for x in results if x["file"].startswith(PAGE_UNIT) and x["final"] not in PASSED | {"not-run"}}
    if some := pages - passed:                      # 只补没过的那几份
        say("页面测试", [x for x in results if x["file"] in some], f"run_suite.py --manifest {F.PAGE_TESTS} run --only {' '.join(sorted(some))}")
    return left


def _run(cmd: str, copy: Path) -> None:
    """在副本里跑一条测试命令,打印的照样看得到;被叫停时先停掉它。过没过由 _untested 看记录。"""
    env = dict(os.environ)
    if venv := env.pop("VIRTUAL_ENV", None):        # uv run 带来的是主目录的运行环境:留着,副本的测试另起的 python 会导入主目录的代码
        env["PATH"] = os.pathsep.join(x for x in env["PATH"].split(os.pathsep) if x != f"{venv}/bin")
    print(f"在 {copy} 里跑 `{cmd}`", flush=True)
    p = subprocess.Popen([os.path.expanduser(x) for x in shlex.split(cmd)], cwd=copy, env=env)
    try:
        p.wait()
    except BaseException:
        p.terminate()
        p.wait()
        raise


# ---------------------------------------------------------------- 审查

def _told(main: Path, branch: str, key: str) -> str:
    """land 测过时记下的审查结果(REVIEWED)、挑的页面测试(PAGES);那以后分支的内容变了,或没记过,为空。"""
    tree, _, said = _git(main, "config", "--get", f"branch.{branch}.{key}", check=False).stdout.strip().partition(" ")
    return said if tree == _tree(main, branch) else ""


def _land_cmd(main: Path, branch: str) -> str:
    """现在该怎么跑 land:记着的不用再写。"""
    need = [(REVIEWED, WRITE), *([(PAGES, WRITE_PAGES)] if _has_pages(main, branch) else [])]
    return " ".join([f"{SELF} land {branch}", *(w for key, w in need if not _told(main, branch, key))])


# ---------------------------------------------------------------- 各条命令

def _open(a, main: Path, rounds: Path, machine: str) -> int:
    if not a.id and not a.read_through:
        raise tb.Refused(["没收到编号：短编号只写数字，带着 # 的会被当成注释丢掉。要叫维修窗口从头看一遍标注时的对话的，加 --read-through"])
    big = [e for i in a.id if "tickets" in (e := tb.get(rounds, i)) and e["status"] == tb.RECORDED]
    if big:
        print(f"拆成票的大件不归维修窗口，没交：{''.join(map(F.named, big))}。停着的，他说接着做就跑 {F.DISPATCH} {' '.join(e['id'] for e in big)}")
    small = [i for i in a.id if i not in {e["id"] for e in big}]
    me = os.environ.get("CLAUDE_CODE_SESSION_ID")
    b = F.look(rounds, lambda: main, machine)
    if a.arranged:
        wait = {e["id"] for e in b.left if b.arranging(e)}
        unsaid = [e for e in F.unoffered(b) if e["id"] in small]
        if unsaid:
            print(f"没交，他还没说要修：{'；'.join(f'{e["id"]} {F.what(e)}' for e in unsaid)}。照说明查原因、问他")
        if gone := [tb.get(rounds, i) for i in small if i not in wait and i not in {e["id"] for e in unsaid}]:
            print(f"没交，已经不等你安排了（他改了主意，或已经有窗口在做、修好了）：{'；'.join(f'{e["id"]} {F.what(e)}' for e in gone)}。不用跟他提")
        small = [i for i in small if i in wait]
        if not small:
            return 0
    if me and (a.to or a.new):
        where = _where(main, b)
        if mine := [e for i in small if i in where and F.owner(e := tb.get(rounds, i)) == me]:
            raise tb.Refused([f"要转走的，提交还在你的分支上：{'；'.join(f'{F.what(e)}（{where[e["id"]]}）' for e in mine)}。"
                              "它的每个提交先逐个 `git revert`，再跑这条"])
    held = {e["id"]: (F.what(e), b.where(e)) for e in b.left if e["id"] in small and b.in_talk(e)}
    for i, (what, name) in held.items():
        print(f"没交，还在「{name}」对话手上，那边停着等他回话：{what}。请他去那边回；他要改由维修窗口做，先跑 {F.BUG} update {i} --aside，再跑这条")
    small = [i for i in small if i not in held]
    if held and not small:
        return 0
    kind = F.kind_of(me, main)
    if small and not (a.to or a.new) and (kind == tb.MARKING or a.to_desk and not F.is_desk(main, me)) and (
            went := L.ask_desk(rounds, main, machine, small, dry_run=a.dry_run)):
        many = f"{len(went.es)} 件一起，" if len(went.es) > 1 else ""
        print(f"跟他说一句：{many}转给「{went.to}」了，{F.routed_words(went.to, went.boxed)}{'。你接着标' if kind == tb.MARKING else ''}" if not a.dry_run else
              f"「{went.to}」开着：转给它安排 {len(went.es)} 件")
        if len(went.es) < len(small):
            print("其余的不用交：已经修好，或者已经在改了")
        if not a.dry_run:
            print("\n".join(went.lines))
        return 0
    sent = L.deliver(rounds, main, machine, small, to=a.to, new=a.new, read_through=a.read_through, dry_run=a.dry_run)
    if sent.lines or small and not sent.manual:
        print("\n".join(sent.lines or ["不用交：这几条已经修好，或者已经在改了"]))
    if sent.given:
        later = F.lands_words(b, [e for g in sent.given for e in g.es]) if kind == tb.DESK and a.id else F.LATER
        print(f"是他刚应了的，跟他说一句：{_given_words(sent.given, bool(a.id), later)}")
    if sent.manual:
        print(f"没交过去。把这句告诉他：{sent.manual.replace(L.GO_ON, '') if kind == tb.OTHER else sent.manual}")
        return 1
    return 0


def _given_words(given: list[L.Given], named: bool, later: str) -> str:
    """点名的交到了哪儿、接下来会怎样(later:改好以后),给他看的一句。named 为假是叫它从头看一遍对话。"""
    later = f"改好了{later}" if named else "找到的会在那边列给你挑"
    if len(given) > 1:
        each = "；".join(f"{''.join(map(F.named, g.es))}{'新开了' if g.new else '交给'}「{g.to}」{'，交给它' if g.new else '了'}" for g in given)
        boxed = "".join(f"。「{g.to}」正弹着一个框等你，点完它才开始" for g in given if g.boxed)
        return f"{each}{boxed}。{later}"
    g = given[0]
    many = f"{len(g.es)} 件一起，" if len(g.es) > 1 else ""
    return (f"{many}{f'新开了「{g.to}」，交给它了' if g.new else f'交给「{g.to}」了'}，"
            + ("它正弹着一个框等你，点完马上开始" if g.boxed else later))


def _here(a, main: Path, rounds: Path, machine: str) -> int:
    me = os.environ.get("CLAUDE_CODE_SESSION_ID")
    if not me:
        raise tb.Refused(["认不出这段对话的编号（环境里没有 CLAUDE_CODE_SESSION_ID）：在 Claude Code 的对话里跑"])
    if a.start and not a.id:
        raise tb.Refused(["--start 要带编号：现在开始改的是哪几件"])
    with L.one_at_a_time():                           # 和 open 同一把锁(模块说明)
        running = F.agents()
        if running is None:
            raise tb.Refused(["查不到现在开着哪些对话（`claude agents --json` 没跑成），怕抢了别的窗口手上的。再跑一次"])
        b = F.look(rounds, lambda: main, machine, running)
        if a.agreed and me not in b.windows:
            _sign_up(b, me, a.agreed, main)
            b = F.look(rounds, lambda: main, machine, running)
        window, others = me in b.windows, [s for s in b.live if s != me]
        named = [tb.get(rounds, i) for i in dict.fromkeys(a.id)]
        big = [e for e in named if "tickets" in e and "aside" not in e]
        taken = [e for e in named if F.owner(e) in others and "aside" not in e and e not in big]
        found = [e for e in b.free() if e["id"] not in a.id] if window and me not in b.late else []
        L.own(rounds, [e for e in named if e not in big and e not in taken] + found, me, machine)
        if a.start:
            before = [e for e in b.hands(me) if F.being_fixed(e)]
            _mark(rounds, [e["id"] for e in before if e["id"] not in a.id or not b.began(e)], since=None)
            _mark(rounds, [e["id"] for e in named if e not in big and e not in taken])
    if big:
        print(f"拆成票在做的，不认领：{'；'.join(F.what(e) for e in big)}")
    if taken:
        print(f"在别的对话手上，没认到，不要改：{'；'.join(f'{F.what(e)}（「{b.where(e)}」）' for e in taken)}。请他去那边说；他要拿到这里来做，"
              f"先跑 {F.BUG} update <编号> --aside --note \"单独谈\"，照它打印的叫那边停手，再带编号跑这条")
    b = F.look(rounds, lambda: main, machine, running)
    mine = b.hands(me)
    if not window and mine:
        print("这个对话没登记成维修窗口，只做他在这里点名的，别的不收。" + (
            "告诉他：「这件在这里改；你标注时说的别的毛病不会转到这里」" if {e["id"] for e in mine} & {e["id"] for e in named} else ""))
    elif not window and not named:
        print("这个对话没登记成维修窗口，手上也没有要修的。他在问用法的，只答；他想从头看一遍、找没说出口的不顺的，照说明第 5 节；说到一处要修的，"
              + (f"请他去「{F.name_of(b.taking[0], running)}」说，或者就在这里做这一件" if b.taking else "在这里做这一件")
              + f"（先 `{F.BUG} said` 记下）；他明确说以后工具毛病都收在这个对话的，才跑 {SELF} here --agreed \"<他的原话>\"")
    if me in b.late:
        print(f"{b.why_full()}：这个窗口不再收新的，把手上的修完就行，不用关")
    if window and (busy := [s for s in b.seats if s != me and b.hands(s)]):
        print("别的维修窗口手上的：", *(ln for s in busy for ln in F.seat_lines(b, s)), sep="\n")
        if mine:
            print("你手上有哪件和它们的动同一处、或一处怎么改要看另一处的，转过去放在一起想：你分支上那件的提交先逐个 `git revert`，再跑 "
                  f"{F.OPEN} <编号> --to \"<窗口名>\"")
    everywhere = _copies(main)
    copies = {br: d for br, d in everywhere.items() if d.name.startswith(f"fix-{me[:8]}")}
    where = _where(main, b)
    print(f"归这个窗口的 {len(mine)} 条（`{F.BUG} show <编号>` 看原话和当时的情况）：")
    for e in mine:
        now = {tb.LOOK: "在等他看", tb.ANSWER: "在等他定", tb.OK: "他点过头，还没合"}.get(F.waits(e))
        now = now or "正在改" * F.being_fixed(e) or ("改过了，还没给他看" if e["id"] in where else "还没动")
        br = where.get(e["id"])
        theirs = f"（关了的那个窗口留下的，接着用它的副本 {everywhere[br]}）" if br in everywhere and br not in copies else ""
        print(f"- {e['id']} {F.what(e)} | {now}" + (f" | 分支 {br}{theirs}" if br else ""))
        if e.get("held"):
            print(f"  他因此放下的事：{e['held']}")
        if said_in := F.transcript_of(e.get("session")):
            print(f"  出自对话记录：{said_in}")
    if any(not F.waits(e) for e in mine) and not any(map(F.being_fixed, mine)):
        print(f"开始改哪件，就跑 {SELF} here <编号>… --start（合成一件改的一起写）：维修看板才写得出正在修的是它")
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


# check: none — 维修窗口最多两个是用户定的开法,不是标注的规矩
def _sign_up(b: F.Board, me: str, said: str, main: Path) -> None:
    """他明确说(said 是原话)这个对话以后收工具毛病:登记成维修窗口,告诉他;登记不上 → Refused。"""
    if no := f"「{F.BIG}」窗口开着（{b.doing_words}），这时不另加维修窗口" if b.doing is not None else b.why_full():
        now = f"（开着的：{'、'.join(f'「{F.name_of(s, b.live)}」' for s in b.seats)}）" if b.seats else ""
        raise tb.Refused([f"没登记，{no}{now}。请他去{'开着的那边' if b.seats else '客服'}说；他只想在这里改某一件的，不用登记，带编号跑 here"])
    if no := {tb.MARKING: "在走标注流程，只记毛病", tb.DESK: "是客服，只查只问"}.get(F.kind_of(me, main, b.running)):
        raise tb.Refused([f"这个对话{no}、不改工具，当不了维修窗口：请他另开一个对话说"])
    if not (pid := next((r.get("pid") for r in b.running.get(me, ())), None)):
        raise tb.Refused(["在开着的对话里没查到这一个，登记了也认不出它关没关。再跑一次"])
    F.register(main, me, said, pid)
    print(f"登记了。回话的第一句就写：**这个对话（「{F.name_of(me, b.running)}」）从现在起是维修窗口**：你标注时说的工具毛病会转到这里；关掉它就不再收。\n"
          "（不写给他）没打过 /annotation-fix 的，现在读 .claude/skills/annotation-fix/SKILL.md，全文照做；它开头「只照第 2 节」那句不管登记过的对话")


def _mark(rounds: Path, ids, **new) -> None:
    """这几条换到下一步:等什么(tool_bugs 的 window.waits、beyond、tip),没给的去掉,都没给就是在改;since 记成现在,步没换的(给他看过、又看一遍)照旧,
    给了 None 的不记。没归过窗口的不标。"""
    now = tb._iso(datetime.now(timezone.utc))
    for i in ids:
        if w := tb.get(rounds, i).get("window"):
            since = w.get("since") if w.get("waits") == new.get("waits") else None
            step = {k: v for k, v in {"since": since or now, **new}.items() if v is not None}
            tb.put(rounds, [i], window={**{k: w[k] for k in ("session", "machine", "at")}, **step}, to_desk=None)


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


def _given(f: Optional[str], entries: dict[str, dict], branches: list[str]) -> dict[str, str]:
    """文件 f 里写的正文 {编号: 正文}:一件一段,一段的第一行只写它的短编号(TEXT_HEAD),空的不算;没给文件为空。文件读不出、写了这几个分支上没有的号、号后面接着
    写了字(会并进上一件)、第一个号前面有字 → Refused。"""
    try:
        lines = Path(f).read_text(encoding="utf-8").splitlines() if f else []
    except (OSError, UnicodeDecodeError) as e:
        raise tb.Refused([f"{f} 读不出（{type(e).__name__}）"]) from None
    out: dict[str, list[str]] = {}
    of, at = {e["no"]: i for i, e in entries.items()}, None
    for ln in lines:
        if m := TEXT_HEAD.fullmatch(ln):
            if not (at := of.get(int(m[1]))):
                raise tb.Refused([f"#{m[1]} 不在这几个分支上：{'、'.join(branches)}"])
        elif (m := re.match(r"#(\d+)(?!\d)", ln)) and int(m[1]) in of:
            raise tb.Refused([f"「{tb.clip(ln)}」：号要单独一行，不然分不清是不是另一件的开头"])
        elif at:
            out.setdefault(at, []).append(ln)
        elif ln.strip():
            raise tb.Refused([f"「{tb.clip(ln)}」不知道是哪件的。{HOW_TEXT}"])
    return {i: x for i, ls in out.items() if (x := "\n".join(ls).strip())}


def _show(a, main: Path, rounds: Path, machine: str) -> int:
    on = {br: _on_branch(main, br) for br in a.branch}
    ids = list(dict.fromkeys(i for xs in on.values() for i in xs))
    if not ids:
        raise tb.Refused(["分支上没有带 `Tool-Bug: <编号>` 的提交：没有编号就认不出给他看的是哪几条"])
    entries = {i: tb.get(rounds, i) for i in ids}
    if no := _dropped(list(entries.values())):
        raise tb.Refused(no)
    given, shown = _given(a.text, entries, a.branch), {i for i in ids if F.waits(entries[i]) in (tb.LOOK, tb.OK)}
    ids = [i for i in ids if i not in shown or i in given] or ids
    texts = {**{i: entries[i]["shown"] for i in shown if "shown" in entries[i]}, **given}
    if left := [f"#{entries[i]['no']}" for i in ids if i not in texts]:
        raise tb.Refused([f"还没写给他看什么：{'、'.join(left)}。{HOW_TEXT}，再跑 {SELF} show {' '.join(a.branch)} --text <文件>"])
    for i in ids:
        tb.put(rounds, [i], shown=texts[i])
    L.own(rounds, [e for e in entries.values() if "window" not in e], os.environ.get("CLAUDE_CODE_SESSION_ID") or "?", machine)
    for br, xs in reversed(on.items()):
        _mark(rounds, [i for i in xs if i in ids], waits=tb.LOOK, **({"beyond": True} if _beyond_page(main, br) else {}))
    names = [F.what(entries[i]) for i in ids]
    L.notify(f"{len(ids)} 处改好了，请到「{_my_name()}」看图，看板上点开那一行也有（网页还没换）：{''.join(F.named(entries[i]) for i in ids)}")
    if bare := list(dict.fromkeys(ln for br in a.branch for ln in _bare(main, br))):
        print(f"分支上有没带编号的提交，合不进：{'；'.join(bare)}。{TAG}")
    print("标成在等他看了，桌面提醒也发了。把下面这条发给他（尖括号里的换成你的；还有别的要说，写在后面）：")
    look = ("请看图：对就回「好」，不用等测试；不对，说哪里不对" if len(ids) == 1 else
            "请看图：都对就回一个「好」，不用等测试；哪处不对，说它的号、哪里不对")
    # 几个分支各合各的:不对的那处在另一个分支上时,别的不用等它
    rest = "" if len(ids) == 1 else (
        f"只说其中一处不对，另外的就算你点过头；那处改好再给你看{'，一起换上' if len(a.branch) == 1 else ''}。")
    print(f"**{len(ids)} 处改好了，{look}。**{rest}\n"
          "网页上还是旧的：你回了「好」、测试也过了，我就换上。")
    for i, name in zip(ids, names):
        print(f"- {name}\n" + "\n".join(f"  {ln}".rstrip() for ln in texts[i].splitlines()))
    print("以后要是被别的话顶上去，不用往上翻：维修看板上点开那一行，也是这些字和图。")
    later = [i for br, xs in on.items() if open_now(rounds) and _beyond_page(main, br) for i in xs if i in ids]
    if later:
        print(f"{'、'.join(f'#{entries[i]["no"]}' for i in later)} 还改了出题的规矩，要{F.AFTER_ROUND}才换；"
              "别的测试过了就换。")
    print("审查和测试大约还要 <几> 分钟。中间可能再补旁边的小处：样子和用法不变，就不再叫你，换上时列给你。")
    print("（不写给他）先在后台派一个没参与的代理审（说明第 4 节第 2 条），派出去就把上面这条发给他，不用等结果。它指出的都补完、提交了，再在后台跑 "
          + "、".join(f"`{_land_cmd(main, br)}`" for br in a.branch) + "：排队、并进工作分支、测，他点过头就合")
    return 0


def _ask(a, main: Path, rounds: Path, machine: str) -> int:
    entries = [tb.get(rounds, i) for i in a.id]
    _mark(rounds, a.id, waits=tb.ANSWER)
    L.notify(f"有 {len(entries)} 处要你定，请到「{_my_name()}」回一句：{''.join(map(F.named, entries))}")
    print(f"标成在等他定了，桌面提醒也发了。他答了就跑 {SELF} here {' '.join(a.id)} --start。别的几件照常改")
    return 0


def _ok(a, main: Path, rounds: Path, machine: str) -> int:
    entries = [tb.get(rounds, i) for i in _on_branch(main, a.branch)]
    left = _dropped(entries)
    entries = [e for e in entries if not _dropped([e])]
    where = _where(main, F.look(rounds, lambda: main, machine))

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
    if left:
        print("还合不了：\n- " + "\n- ".join(left))
        return 1
    if _told(main, a.branch, REVIEWED) and not _behind(main, a.branch):
        print(f"审过、也测过了，现在就合：{SELF} merge {a.branch}")
    else:
        print(f"审完、补完了就在后台跑 {_land_cmd(main, a.branch)}，测过了它自己合；已经在跑的，等它跑完，照它打印的做")
    return 0


# ---------------------------------------------------------------- 测、合

def _few(names: list[str]) -> str:
    """只列前三个。"""
    return "、".join(names[:3]) + (" 等" if len(names) > 3 else "")


def _wanted(main: Path, rounds: Path, branch: str) -> tuple[dict[str, list[str]], list[dict]]:
    """这个分支合的是哪几件:(_on_branch 的结果, 各条记录);有不该合的提交就不收。"""
    on = _on_branch(main, branch)
    entries = [tb.get(rounds, i) for i in on]
    if not entries:
        raise tb.Refused(["分支上没有带 `Tool-Bug: <编号>`、还算数、还没合进来的提交"])
    if no := _dropped(entries):
        raise tb.Refused(no)
    if bare := _bare(main, branch):
        raise tb.Refused([f"有没带编号的提交：{'；'.join(bare)}。{TAG}"])
    return on, entries


def _behind(main: Path, branch: str) -> list[str]:
    """工作分支上有、这个分支还没有的提交的标题;有合并的只列合并。"""
    return _git(main, "log", "--first-parent", "--format=%s", f"{branch}..{tb.checked_out_branch(main)}").stdout.splitlines()


def _agreed(main: Path, rounds: Path, branch: str) -> tuple[dict[str, list[str]], list[dict]]:
    """他都点过头、工作分支也并进来了,才给出合的是哪几件(_wanted)。"""
    on, entries = _wanted(main, rounds, branch)
    if unseen := [F.what(e) for e in entries if F.waits(e) != tb.OK]:
        raise tb.Refused([f"他还没点头的：{'；'.join(unseen)}。给他看过（{SELF} show {branch}）、他说了好，跑 {SELF} ok {branch} 再合"])
    if _behind(main, branch):
        raise tb.Refused([f"{tb.checked_out_branch(main)} 上有这个分支还没有的提交，并起来的样子没测过：在后台跑 `{_land_cmd(main, branch)}`，"
                          "它并进来、重测，过了就合"])
    return on, entries


def _rules_fit(main: Path, branch: str) -> None:
    """规则总量没超上限。"""
    count = subprocess.run([sys.executable, "-", "count", "--rev", branch], cwd=main, capture_output=True, text=True,
                           input=_git(main, "show", f"{branch}:{RULES}").stdout)       # 上限照这个分支上写的
    if count.returncode:
        raise tb.Refused([(count.stdout + count.stderr).strip()])


def _ready(main: Path, rounds: Path, branch: str) -> Path:
    """能不能开始测:不收的提交、没提交的改动都先了结。返回分支的副本。"""
    _wanted(main, rounds, branch)
    if not (copy := _copies(main).get(branch)):
        raise tb.Refused([f"没有哪份副本检出着 {branch}，没地方测：`git -C {main} worktree add <目录> {branch}`，照 CLAUDE.md「在 git worktree 里"
                          "开发」补齐，再跑这条"])
    if _merging(copy) or (dirty := _git(copy, "status", "--porcelain").stdout.splitlines()):
        what = "正合到一半" if _merging(copy) else f"有没提交的改动：{_few([x[3:] for x in dirty])}"
        raise tb.Refused([f"副本 {copy} 里{what}。测的和合进来的会不一样：要的提交，不要的删掉，再跑这条"])
    return copy


def _merging(repo: Path) -> bool:
    """这份工作区里有没有合到一半的。"""
    return _git(repo, "rev-parse", "-q", "--verify", "MERGE_HEAD", check=False).returncode == 0


def _bring_in(main: Path, copy: Path, branch: str) -> None:
    """把工作分支并进副本;有冲突就退回原样。"""
    work = tb.checked_out_branch(main)
    with _unstoppable():
        r = _git(copy, "merge", "--no-edit", work, check=False)
        files = _git(copy, "diff", "--name-only", "--diff-filter=U").stdout.splitlines()
        if r.returncode and _merging(copy):
            _git(copy, "merge", "--abort")
    if r.returncode:
        raise tb.Refused([(f"{work} 并进来有冲突，没测，副本退回了原样。撞在：{'、'.join(files)}。看清那边改了什么，在 {copy} 里 `git merge {work}`、"
                           f"解开、提交，再跑 {SELF} land {branch} --reviewed \"<审查指出几处、各怎么了结，冲突怎么解的>\"{' ' + WRITE_PAGES if _has_pages(main, branch) else ''}")
                          if files else f"{work} 并不进副本 {copy}，没测：{(r.stderr or r.stdout).strip()}"])


def _land(a, main: Path, rounds: Path, machine: str) -> int:
    work, reviewed = tb.checked_out_branch(main), " ".join((a.reviewed or "").split()) or _told(main, a.branch, REVIEWED)
    picked = " ".join((a.pages or "").split()) or _told(main, a.branch, PAGES)          # 并进来以后内容就变了,现在读好
    if not reviewed:
        raise tb.Refused([f"没写审查的结果，没开始测。先审，它指出的都补完、提交了，再跑 `{_land_cmd(main, a.branch)}`：先测再补，跑过的那遍就作废"])
    _ready(main, rounds, a.branch)
    _pages(main, a.branch, picked)                    # 没挑、名字写错的,不等排完队才说
    with _on_stop(_quit), _queued(main, a.branch):
        copy = _ready(main, rounds, a.branch)         # 排队的时候可能又变了
        _bring_in(main, copy, a.branch)
        _rules_fit(main, a.branch)
        ran: set[str] = set()
        while (left := _untested(main, a.branch, _pages(main, a.branch, picked))) and left[0].what not in ran:
            ran.add(left[0].what)
            _run(left[0].cmd, copy)
        if left:
            print(f"没合：{left[0].what}{left[0].why}。改好、提交了，再跑 {_land_cmd(main, a.branch)}")
            return 1
        for key, said in ((REVIEWED, reviewed), (PAGES, picked)):
            _git(main, "config", f"branch.{a.branch}.{key}", f"{_tree(main, a.branch)} {said}")
        if new := _behind(main, a.branch):
            print(f"没合：测试过了，可测着的时候 {work} 又动了（{_few(new)}），并起来的样子没测过。"
                  f"现在就重跑 {_land_cmd(main, a.branch)}")
            return 1
        if unseen := [F.what(e) for e in _wanted(main, rounds, a.branch)[1] if F.waits(e) != tb.OK]:
            print(f"测过了，还没合：等他看了点头：{'；'.join(unseen)}。没给他看过的先 {SELF} show {a.branch}；他说了好，跑 {SELF} ok {a.branch}，"
                  "它会打印接着跑哪条")
            return 0
        return _merge(a, main, rounds, machine)


def _merge(a, main: Path, rounds: Path, machine: str) -> int:
    _agreed(main, rounds, a.branch)
    tip = _git(main, "rev-parse", a.branch).stdout
    _rules_fit(main, a.branch)
    picked = " ".join((a.pages or "").split()) or _told(main, a.branch, PAGES)
    if left := _untested(main, a.branch, _pages(main, a.branch, picked)):
        raise tb.Refused(["测试还没过，不合：\n- " + "\n- ".join(x.what + x.why for x in left)
                          + f"\n审完、补完了就在后台跑 `{_land_cmd(main, a.branch)}`：只跑还差的，过了就合"])
    if not (reviewed := (a.reviewed or "").strip() or _told(main, a.branch, REVIEWED)):
        raise tb.Refused([f"没写审查的结果。审查回来了、它指出的都了结了，再跑 `{SELF} merge {a.branch} {WRITE}`；"
                          "没回来就等它，它结束会叫醒你。跟他说一句：测试过了，等审查完就换"])
    with _locked(main) as release:                    # 等锁的时候他可能改了口、分支又加了提交、又合进来一张、又开了一轮:会变的在锁里再核一次
        if _git(main, "rev-parse", a.branch).stdout != tip:
            raise tb.Refused([f"正要合的时候 {a.branch} 上又加了提交，没审过、没测过：审完、补完再跑 {_land_cmd(main, a.branch)}"])
        return _merge_in(main, rounds, machine, a.branch, reviewed, picked, release)


def _merge_in(main: Path, rounds: Path, machine: str, branch: str, reviewed: str, picked: str, release) -> int:
    """拿着合并锁:合进来、标成修好、删掉副本,打印怎么告诉他、别的几批还差什么。release 放开那把锁。"""
    work, (on, entries) = tb.checked_out_branch(main), _agreed(main, rounds, branch)
    if (now := open_now(rounds)) and (files := _beyond_page(main, branch)):
        print(f"先不合：有开着的轮（{'、'.join(now)}），这个分支动到页面以外（{_few(files)}）。"
              f"后台跑 `{F.STEP} open --wait`（timeout 给 7200000），它结束就是交还了，再跑 {SELF} merge {branch}；到时间没等到就再挂一次，"
              "不用他来说。这期间照常改下一件")
        return 1
    if _merging(main):
        raise tb.Refused(["主目录里有人合到一半，还没提交：等那边弄完再合。不是你起的，别替他取消"])
    names, later = [F.what(e) for e in entries], _since_ok(main, branch, entries, on)
    r = _git(main, "merge", "--no-ff", "-m", f"合并 {branch}：{'；'.join(names)}", "-m", f"审查：{reviewed}",
             *(["-m", f"页面测试：{picked}"] if picked else []), branch, check=False)
    if r.returncode:
        if _merging(main):                            # 起合并之前没有:是这一次的
            _git(main, "merge", "--abort", check=False)
        raise tb.Refused([f"git 没合成，什么也没动：{(r.stderr or r.stdout).strip()}\n主目录里有没提交的改动挡着的，先查清是哪段对话"
                          "写的，带着推荐问他"])
    release()
    for key in (REVIEWED, PAGES):
        _git(main, "config", "--unset", f"branch.{branch}.{key}", check=False)
    _mark(rounds, on, since=None)
    for e in entries:
        tb.update(rounds, e["id"], machine=machine, status=tb.FIXED)
    print(f"合好了，这几条标成修好了：{'；'.join(names)}")
    if (copy := _copies(main).get(branch)) and copy.is_relative_to(main / ".claude" / "worktrees"):
        dirty = _git(copy, "status", "--porcelain").stdout.strip()
        gone = not dirty and _git(main, "worktree", "remove", "--force", str(copy), check=False).returncode == 0
        print(f"副本 {copy} " + ("删了" if gone else f"没删：{'里面还有没提交的改动' if dirty else 'git 删不掉'}"))
    print(f"告诉他，第一句就写换上了哪几处（他平时那个空闲提醒只显示开头）：\n**修好换上了，刷新页面就是新的：**{''.join(map(F.named, entries))}\n"
          + "".join(f"你点头以后又补了（样子和用法没变，不用再看）：{x}\n" for x in later) + f"要是还不对，在「{_my_name()}」或客服说都行。\n")
    # 这个窗口还没合的别的几批各差什么:工作分支刚变了,都得并一次、重测;只有开着轮、动到页面以外的才是在等交还
    rest: dict[str, list[dict]] = {}
    where = _where(main, F.look(rounds, lambda: main, machine))
    for e in tb.open_entries(tb.read(rounds).entries):
        if e["id"] in where and "aside" not in e and F.owner(e) in {F.owner(x) for x in entries}:
            rest.setdefault(where[e["id"]], []).append(e)
    for other, es in rest.items():
        left = [f"{word}{''.join(map(F.named, some))}" for waits, word in (
            (None, "还没给他看："), (tb.ANSWER, "等他定："), (tb.LOOK, "等他看了点头：")) if (some := [e for e in es if F.waits(e) == waits])]
        if not left and now and "beyond" in es[0]["window"]:
            print(f"{other} 在等交还：现在就在后台跑 {_land_cmd(main, other)}，它把 {work} 并进去、重测，交还后直接能合。跟他说一句："
                  f"{''.join(map(F.named, es))}{F.AFTER_ROUND}，我自己换")
        else:
            print(f"{other} 还没合，还差：{'；'.join([*left, f'审完、补完，在后台跑 {_land_cmd(main, other)}'])}（{work} 刚变了，以前测的不算）")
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
    p = sub.add_parser("open", help="交给维修窗口")
    p.add_argument("--read-through", action="store_true", help="叫维修窗口从头看一遍标注时的对话,不带编号")
    who = p.add_mutually_exclusive_group()
    who.add_argument("--to", metavar="窗口名", help="归哪个开着的维修窗口:它现在的名字,或对话编号的开头")
    who.add_argument("--new", action="store_true", help="另开一个维修窗口;开不了的拒绝,写明为什么")
    who.add_argument("--to-desk", action="store_true", help="普通对话转给客服的那几件,他随后说了修:由开着的客服安排;没开着就照旧直接交")
    p.add_argument("--arranged", action="store_true", help="客服安排别的对话转来的:只交还在等它安排的,他这期间改了主意的不交")
    p.add_argument("--dry-run", action="store_true", help="只打印会怎么开,不弹窗、什么也不写")
    h = sub.add_parser("here", help="维修窗口跑:认领,打印每件到哪了")
    h.add_argument("--agreed", help="他明确要这个对话收工具毛病:他的原话。登记成维修窗口")
    h.add_argument("--start", action="store_true", help="现在开始改这几条(合成一件的一起写;要重改的也是):记下几时起在改,不再算在等他")
    k = sub.add_parser("ask", help="有一处要他定,问之前跑")
    for x, n in ((p, "*"), (h, "*"), (k, "+")):
        x.add_argument("id", nargs=n, help="毛病编号,或短编号(只写数字 63,不带 #)")
    s = sub.add_parser("show", help="给他看之前跑:标成在等他看、发桌面提醒")
    s.add_argument("branch", nargs="+", help="改好的分支")
    s.add_argument("--text", metavar="文件", help=f"给他看的正文。{HOW_TEXT}。已经在等他看的那几件可以不写,用上次存的")
    o = sub.add_parser("ok", help="他点了头:当场跑,不再算在等他")
    n = sub.add_parser("land", help="审完、补完以后在后台跑:排队、并进工作分支、测,他点过头就合")
    m = sub.add_parser("merge", help="land 测过了、他后来才点头的:核过就合进来")
    for x in (o, n, m):
        x.add_argument("branch", help="改好的分支")
    for x in (n, m):
        x.add_argument("--reviewed", metavar="结果", help="独立审查指出几处、各怎么了结的;写进合并说明。land 记着的不用再写,没有不测、不合")
        x.add_argument("--pages", metavar="名字", help="挑的页面测试:path2_web_ui/e2e/ 里的文件名去掉 .spec.ts,空格隔开,都不相干写 none,「：」后面写为什么;原样进合并说明。"
                       "这个分支新写、改过的自动算上。land 记着的不用再写,没有不测、不合")
    d = sub.add_parser("dispatch", help="拆成票的大件:弹一个调度窗口去做")
    d.add_argument("what", nargs="+", help="毛病编号(或短编号)…,和实施目录(以前交过的可以不写)")
    for x in (p, h, k, s, o, n, m, d):
        x.add_argument("--rounds-dir", help="轮次目录(试跑用;缺省是主目录的 outputs/annotation_rounds)")
    a = ap.parse_args(argv)
    top = tb.main_checkout(_ROOT)
    rounds = Path(a.rounds_dir).resolve() if a.rounds_dir else tb.rounds_dir_of(top)
    run = {"open": _open, "here": _here, "show": _show, "ask": _ask, "ok": _ok, "land": _land, "merge": _merge, "dispatch": _dispatch}[a.cmd]
    try:
        for k in {"id", "what"} & vars(a).keys():
            setattr(a, k, [tb.full_id(rounds, x) for x in getattr(a, k)])
        return run(a, top, rounds, config.machine_name(config.load_config()))
    except tb.Refused as e:
        print("没做：" + "；".join(e.reasons))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
