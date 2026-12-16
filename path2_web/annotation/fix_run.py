"""修的运行:无人值守地起一次 claude -p,在它自己的 worktree 里跑修的模块(spec §5.4、§5.5);四道护栏让它碰不到他的
真标注,钩子让它碰不到他开着的页面。

annotation-round 经命令 .claude/skills/annotation-round/scripts/fix_run.py 用它:交还之后、两轮之间他报了一条毛病之后起
(start);每次被调起时补起(resume:有没修完的毛病、排着的对话记录,或上一次没跑完、没交出去的对话记录,又没有运行在跑)。
开头判断里修的运行那一行是 status_line;开轮的说明(tool_fixes.py brief)先 settle,再从这里取批次清单变了的那几次
(tainted_runs)与正在跑的那次起的时刻(running_since)。

一次运行
--------
起它的命令只起一个脱离的看守进程(新会话、无终端,spec D27 的 setsid)就返回:等到看守进程拿到锁,或被锁挡住为止。
看守进程依次:
1. 拿锁(下面「锁」),把本机上一次没跑完的补比掉(settle 同一件事);
2. 准备修的 worktree:主目录的 .claude/worktrees/<worktree 名>,检出修的分支(tool_fixes.FIX_BRANCH;本地没有就从远端
   跟踪分支、再没有就从工作分支建)。工作分支 = 主目录当前检出的分支。
   - 工作分支上没有修的模块(.claude/skills/<skill>/SKILL.md)不起:没东西可跑(起它的命令先查一遍,当场说没起来;
     这次的对话记录排上)。
   - 上一次留下没提交的改动:先把 diff 与状态存进本机运行目录,再丢掉(没提交的就是没修完、没验过的)。
   - 工作分支合进修的分支;合不进就照修的分支现有的跑,记一句(合不进的由修的模块按条处理,spec §5.5)。
   - 修的分支上的 store.py 里没有写之前拒的那道拦(store.FIX_RUN_ENV)不起。
   - 照修的分支上的 .worktree-prep 补齐(link / require / run,同 worktree-prep skill),但标注目录不链(第 ① 道):先记真标注
     的批次清单(只收批次文件,不收隐藏的临时文件;文件名与内容指纹),照清单拷一份进 worktree、一份进本机运行目录
     (运行前的样子),拷完核指纹。worktree 里的配置写的标注目录不在 worktree 里面的(绝对路径、带 .. 出去的)不起:
   worktree 里的代码会写到别处,也不能清掉它再拷。
3. 起 claude -p --worktree <名字>,工作目录是主目录,等它结束。给它的话固定三段(修的模块照它解析):「用 <skill> skill
   修标注工具的毛病。修的运行编号：<编号>。」、「轮次目录：<绝对路径>」(毛病记录、运行记录在它下面;试跑时是
   --rounds-dir 给的替身)、「交给找毛病代理的对话记录：」下每行「- <路径>」(没有时一行「- 无（…）」)。
   第 ② 道:--settings 注入 PreToolUse 钩子(fix_guard.py,拷进本机运行目录再跑,规则由 guard_rules 从主目录配置读);
   第 ③ 道:环境里带 store.FIX_RUN_ENV(值是真标注目录);不带浏览器工具:--strict-mcp-config --no-chrome(spec D35,claude 起来时报的工具与 MCP 记进运行记录)。环境里去掉
   发起会话专属的变量(_SESSION_ENV)和主目录 .venv(VIRTUAL_ENV 与它在 PATH 里那一项:worktree 里借用主目录的
   .venv 会悄悄导入主目录的代码)。给它的指令(RULES)写明:没人在场、被拒不绕、不碰代理节点和网络出口、不碰页面。
   环境里另带 BG_WAIT_ENV=BG_WAIT_MS:claude -p 派的代理在后台跑,它这一轮说完、代理还没交回时,缺省只再等 10 分钟就
   停掉代理收工(独立审查一条大改动常超过 10 分钟,那条就半途丢了)。放到一小时(待验证 · 检查),不设成不限:这个上限
   也管它放到后台的命令,留下一个不退出的(如临时后端),运行就一直不结束、锁一直不放。
4. 比批次清单(第 ④ 道):运行前就有的批次改了或没了 → 这一次交出的提交一个也不合(tainted),改了、没了的那几批运行前
   的样子拷进同步的地方,开轮说明里告诉他,要不要恢复由他定;多出来的批次不算(他照常在页面上存)。
5. 放锁。
看守进程中途死了(注销、关机):锁随进程放掉,运行记录还写着 running;下一次拿到锁的(看守进程、settle)照本机运行目录
里留的运行前那份补比,记成 interrupted。它没交出去的对话记录,补起时接着交(carried_by 记下由哪一次接)。

锁(spec D22)
-------------
两样:毛病记录目录下的 LOCK_NAME 是同步的告示,写 {run, machine, pid, started},两台机器都看得到;本机运行时目录下
的 flock 文件(_flock_path,不同步:同步来的新版本会整个换掉文件,旧文件上的 flock 就对不上)才是真锁。看守进程
独占 flock、写告示;起 claude 时把 flock 的文件描述符交给它,所以看守进程与 claude 都不在了才放开(看守进程单独被杀、
claude 还在跑时照样算在跑)——进程不在了,系统自动放开;正常结束时看守进程清掉自己的告示、放锁(claude 留下没关的
子进程也拿着这个描述符,放锁照样放开;看守进程死了的时候,它们不在了才放开)。读的人:告示是本机写的,试一下 flock
认真假;另一台机器写的那台的进程这边查不了,写下后 FOREIGN_LOCK_HOURS 小时内算在跑,过了算不在跑(待验证)。
运行在跑时再起:有对话记录就排成一份 `.wait`,下一次起运行时带上。

开着的轮(round_step.open_rounds:定格到交还)里不起,也不补起:skill 文字说起修的运行按开着的轮认,交还时连同这一轮
的对话记录一起起。

放在哪
------
- 同步的(毛病记录目录下的 RUNS_DIR,两台都看得到):`<编号>.json` 运行记录;`<编号>.before/` 批次清单变了时,改了、没了
  的那几批运行前的样子;`<编号>.wait` 排着的对话记录。编号 = 机器名-UTC 时刻到毫秒。扩展名都不是 .bug、.brief,
  毛病记录与说明记录的读法不认它们。对话记录只在写它的那台机器上有,排着的、没交出去的只由那台接。
- 本机的(主目录 LOCAL_DIR/<编号>/,不同步):看守进程的计划与日志、claude 的输出(stream-json)、钩子的规则与判定日志、
  运行前那份标注与批次清单(比完删掉)、上一次没提交的改动。

运行记录字段
    {schema, id, machine, pid, claude_pid, started, finished, status: running | done | failed | interrupted, reason,
     transcripts, taken_waits, carried_runs, carried_by, main_dir, local_dir, worktree, branch, base, tip_before,
     commits, note, tainted: null | {batches, before_dir}, exit_code, init, result}
- taken_waits:这一次带上的排着的对话记录(.wait 编号);carried_runs / carried_by:这一次接了哪几次没交出去的 / 这一次的
  由哪一次接;main_dir、local_dir:主目录、本机运行目录;
- commits:tip_before 之后修的分支上带 `Tool-Bug:` 那一行(tool_bugs.trailer_line)的提交,旧的在前;
- tainted.batches:改了或没了的批次(批次文件名去掉 .json);before_dir:它们运行前的样子放在运行目录下哪个子目录(kept_dir);
- init:claude 起来时报的像浏览器的工具(browser_tools)、MCP(mcp_servers)、权限模式;result:结束时报的 subtype、
  轮数、被拒几次。
"""
from __future__ import annotations

import datetime as dt
import fcntl
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Iterable, Optional

from path2_web.annotation import round_step, tool_bugs, tool_fixes
from path2_web.annotation.store import FIX_RUN_ENV
from path2_web.config import MACHINE_PATTERN, load_config

SCHEMA = 1
FIX_SKILL = "annotation-fix"            # 修的模块的 skill 名(spec D22 候选名)
WORKTREE_NAME = "annotation-fix"        # 主目录 .claude/worktrees/ 下修的 worktree 的名字
RUNS_DIR = "fix_runs"                   # 毛病记录目录下放运行记录的子目录
LOCK_NAME = "fix_run.lock"
LOCAL_DIR = Path("outputs") / "annotation_fix_runs"     # 主目录下本机的运行目录(outputs 不进 git,也不同步)
FOREIGN_LOCK_HOURS = 12                 # 另一台机器的锁写下后多久内算在跑(待验证)
START_WAIT = 30.0                       # 起它的命令最多等看守进程拿锁几秒
BUSY = 3                                # 看守进程被锁挡住时的退出码
RUNNING, DONE, FAILED, INTERRUPTED = "running", "done", "failed", "interrupted"

GUARD_SCRIPT = Path(__file__).with_name("fix_guard.py")
RULES = """你是 annotation-round 起的一次无人值守的修的运行，没有人在场：不问人、不等人，提问、计划模式这类要人在场的机制一律不用。
- 被拒的调用不换写法绕过去。
- 不碰代理节点和网络出口：Clash 的分组、配置、订阅、端口都不碰，不跑 scripts/data/data_download.py；遇到要换出口只能停下报告。
- 他的真标注（主目录的标注目录）不碰；worktree 里的 annotations 是起运行时拷的副本，要试写只写副本。
- 他开着的页面不碰：不跑 scripts/path2/run_path2_web.py，不停页面端口上的进程，不往页面端口发请求；要起页面只起临时后端、随机端口、临时标注目录；关自己起的进程按进程号。"""

_BATCH_RE = re.compile(rf"(?:{MACHINE_PATTERN})-\d{{8}}T\d{{6}}\.\d{{3}}Z-[1-9]\d*\.json")    # 同 store 的批次文件名
_RUN_RE = re.compile(rf"(?:{MACHINE_PATTERN})-\d{{8}}T\d{{6}}\.\d{{3}}Z")
BG_WAIT_ENV = "CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS"     # claude -p 这一轮说完后等后台代理、后台命令的上限(毫秒)
BG_WAIT_MS = 60 * 60 * 1000                                # 待验证 · 检查:独立审查一条大改动超过 10 分钟的缺省
_SESSION_ENV = ("CLAUDECODE", "CLAUDE_CODE_SESSION_ID", "CLAUDE_CODE_BRIDGE_SESSION_ID", "CLAUDE_CODE_MESSAGING_SOCKET",
                "CLAUDE_CODE_MESSAGING_TOKEN", "CLAUDE_CODE_CHILD_SESSION", "CLAUDE_CODE_SESSION_ATTENDED",
                "CLAUDE_CODE_CHILD_NOTES_DIR", "CLAUDE_PID", "CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS",
                "CLAUDE_CODE_FORK_SUBAGENT", "CLAUDE_EFFORT", "CLAUDE_CODE_ENTRYPOINT")
_BROWSERISH = re.compile(r"^mcp__|browser|chrome|playwright|computer", re.IGNORECASE)


class Stop(Exception):
    """这一次不起 / 起不了:一句原因,记进运行记录。"""


@dataclass
class Plan:
    """一次运行要的全部参数(起它的命令写进本机运行目录,看守进程照它做)。试跑时改指主目录以外的各项。"""
    main: str                                   # 主目录
    rounds_dir: str                             # 轮次目录(毛病记录、锁、运行记录在它下面)
    annotation_dir: str                         # 他的真标注目录(测试里是替身)
    machine: str
    transcripts: list = field(default_factory=list)
    reason: str = ""
    worktree_name: str = WORKTREE_NAME
    branch: str = tool_fixes.FIX_BRANCH
    base: Optional[str] = None                  # 工作分支;缺省主目录当前检出的
    skill: str = FIX_SKILL
    claude: str = "claude"
    claude_args: list = field(default_factory=list)     # 额外给 claude 的参数(试跑用,如 --model)
    config: Optional[str] = None                # 读页面端口的配置;缺省主目录 configs/path2_web.yaml


@dataclass
class Started:
    """起它的结果:state 是 started / busy / failed;line 是给会话的一句。"""
    state: str
    run: Optional[str]
    line: str


def plan_for(main: Path, *, machine: str, transcripts: Iterable = (), reason: str = "",
             rounds_dir: Optional[Path] = None, annotation_dir: Optional[Path] = None, **kw) -> Plan:
    """主目录的缺省计划:轮次目录是主目录的,真标注目录照主目录配置解析。"""
    main = Path(main)
    adir = Path(annotation_dir) if annotation_dir else _real_annotation_dir(main)
    return Plan(main=str(main), rounds_dir=str(rounds_dir or tool_bugs.rounds_dir_of(main)), annotation_dir=str(adir),
                machine=machine, transcripts=[str(t) for t in transcripts], reason=reason, **kw)


def _real_annotation_dir(main: Path) -> Path:
    raw = Path(load_config(main / "configs" / "path2_web.yaml")["annotation_dir"])
    return raw if raw.is_absolute() else main / raw


# ---------------------------------------------------------------- 起、补起

def start(plan: Plan, *, wait: float = START_WAIT) -> Started:
    """起一次:有运行在跑就不起(有对话记录就排上);否则起脱离的看守进程,等它拿到锁。"""
    rounds = Path(plan.rounds_dir)
    h = holder(rounds, plan.machine)
    if h is not None:
        return Started("busy", None, _busy_line(h, _queue(rounds, plan)))
    rounds_open = _open_rounds(rounds)
    if rounds_open:
        return Started("deferred", None, f"有开着的轮({'、'.join(rounds_open)}):一轮进行中不起,交还时和这一轮一起起")
    missing = _skill_missing(plan)
    if missing:
        queued = _queue(rounds, plan)
        return Started("failed", None, f"没起:{missing}" + (f";这次的对话记录排上了({queued}),装上后补起时带上"
                                                             if queued else ""))
    run_id = _new_id(plan.machine)
    local = Path(plan.main) / LOCAL_DIR / run_id
    local.mkdir(parents=True)
    (local / "plan.json").write_text(json.dumps(asdict(plan), ensure_ascii=False, indent=1), encoding="utf-8")
    root = Path(__file__).resolve().parents[2]
    boot = ("import sys; sys.path.insert(0, sys.argv[1]); from path2_web.annotation import fix_run; "
            "raise SystemExit(fix_run.supervise_main(sys.argv[2:]))")
    with open(local / "supervise.log", "w", encoding="utf-8") as log:
        proc = subprocess.Popen([sys.executable, "-c", boot, str(root), str(local / "plan.json"), run_id],
                                cwd=plan.main, env=_clean_env(os.environ), stdin=subprocess.DEVNULL, stdout=log,
                                stderr=subprocess.STDOUT, start_new_session=True)
    deadline = time.monotonic() + wait
    while time.monotonic() < deadline:
        if (_lock_info(rounds) or {}).get("run") == run_id:
            return Started("started", run_id, f"起了修的运行 {run_id}(看守进程 {proc.pid},在后台跑,不用等)")
        rc = proc.poll()
        if rc is not None:
            if rc == BUSY:
                shutil.rmtree(local)
                h = holder(rounds, plan.machine) or {"machine": "?", "started": "?", "run": "?"}
                return Started("busy", None, _busy_line(h, _queue(rounds, plan)))
            tail = (local / "supervise.log").read_text(encoding="utf-8").strip().splitlines()[-3:]
            return Started("failed", run_id, f"修的运行没起来(看守进程退出码 {rc}):{' / '.join(tail)}")
        time.sleep(0.2)
    return Started("started", run_id, f"看守进程 {proc.pid} {wait:.0f} 秒内还没拿到锁,可能还在等;日志 {local}/supervise.log")


def resume_reason(rounds_dir: Path, machine: str) -> Optional[str]:
    """要不要补起:没有运行在跑、没有开着的轮,又有没修完的毛病、本机排着的对话记录、本机上一次没跑完或没交出去的
    对话记录时,返回一句为什么;否则 None。"""
    rounds_dir = Path(rounds_dir)
    if holder(rounds_dir, machine) is not None or _open_rounds(rounds_dir):
        return None
    parts = []
    n = len(tool_bugs.open_entries(tool_bugs.read(rounds_dir).entries))
    if n:
        parts.append(f"没修完的毛病 {n} 条")
    waits = [w for w in _waits(rounds_dir) if w["machine"] == machine]
    if waits:
        parts.append(f"排着的对话记录 {len(waits)} 份")
    left = [r for r in _records(rounds_dir) if r["machine"] == machine and _carry(r)]
    if left:
        parts.append(f"上一次没跑完、对话记录没交出去的运行 {len(left)} 次")
    dead = [r for r in _records(rounds_dir) if r["machine"] == machine and r["status"] == RUNNING]
    if dead and not left:
        parts.append(f"上一次没跑完的运行 {len(dead)} 次(补比批次清单)")
    return "、".join(parts) or None


def status_line(rounds_dir: Path, machine: str) -> str:
    """开头判断里修的运行那一行(给会话看,不发给他)。"""
    rounds_dir = Path(rounds_dir)
    h = holder(rounds_dir, machine)
    if h is not None:
        return f"修的运行:在跑({h.get('machine')} 上,{_local_time(h.get('started'))} 起,编号 {h.get('run')})"
    why = resume_reason(rounds_dir, machine)
    mine = [r for r in _records(rounds_dir) if r["machine"] == machine and r["status"] != RUNNING]
    last = ""
    if mine:
        r = mine[-1]
        last = f";上一次 {r['id']} {r['status']}" + (f"({r['note']})" if r.get("note") else "")
    rounds_open = _open_rounds(rounds_dir)
    if rounds_open:
        return f"修的运行:没在跑;有开着的轮({'、'.join(rounds_open)}),交还时起{last}"
    if why:
        return f"修的运行:没在跑;{why} → 先补起:fix_run.py resume{last}"
    return f"修的运行:没在跑,没有要补起的{last}"


def _open_rounds(rounds_dir: Path) -> list[str]:
    """开着的轮(认法在 round_step.open_rounds:定格到交还;开轮记号不算),写成「<pattern>/<round 文件名>」。"""
    return [f"{f.parent.name}/{f.name}" for f in round_step.open_rounds(Path(rounds_dir))]


def running_since(rounds_dir: Path, machine: str) -> Optional[dt.datetime]:
    """正在跑的那次起的时刻(给 tool_fixes.brief 的 running_since);没有在跑的为 None。"""
    h = holder(Path(rounds_dir), machine)
    return _parse_time(h.get("started")) if h else None


def brief_inputs(rounds_dir: Path, machine: str) -> dict:
    """开头说明(tool_fixes.brief)与 GET /progress 的两个数(tool_fixes.standing)要的、修的运行这一侧的两样:
    {tainted: 批次清单变了的那几次, running_since: 本机正在跑的那次起的时刻}。只读;没跑完的那次要不要先补比(settle)
    由调用方定(开轮的命令先补比,/progress 不补)。"""
    return {"tainted": [as_tainted(r) for r in tainted_runs(rounds_dir)],
            "running_since": running_since(rounds_dir, machine)}


def tainted_runs(rounds_dir: Path) -> list[dict]:
    """批次清单变了的那几次运行的记录(两台机器的都算,按编号排)。"""
    return [r for r in _records(Path(rounds_dir)) if r.get("tainted")]


def as_tainted(rec: dict) -> tool_fixes.Tainted:
    """运行记录 → 交给 tool_fixes.brief 的 Tainted。"""
    return tool_fixes.Tainted(batches=tuple(rec["tainted"]["batches"]), commits=tuple(rec.get("commits") or ()))


def kept_dir(rounds_dir: Path, rec: dict) -> Path:
    """批次清单变了的那次,改了、没了的那几批运行前的样子在哪(同步的运行目录下,哪台机器读都拼得出)。"""
    return _runs_dir(Path(rounds_dir)) / rec["tainted"]["before_dir"]


def restore_notes(rounds_dir: Path, runs: Iterable[dict], brief_record: Optional[dict]) -> list[str]:
    """开轮说明这一次新说到的批次清单变了的那几次:各一句给会话看的「运行前的样子在哪」(他说恢复时转告他)。"""
    told = {tuple(t["batches"]) for t in (brief_record or {}).get("tainted", [])}
    return [f"修的运行 {r['id']} 期间改了或没了的那几批,运行前的样子在 {kept_dir(rounds_dir, r)}:他说恢复,告诉他"
            "这个位置、请他自己照着放回去,你不动标注" for r in runs if tuple(r["tainted"]["batches"]) in told]


def settle(rounds_dir: Path, machine: str) -> list[str]:
    """没有运行在跑时,把本机上一次没跑完的运行补比掉(记成 interrupted);返回补比了的几句。有运行在跑时什么也不做。"""
    rounds_dir = Path(rounds_dir)
    fd = os.open(_flock_path(rounds_dir), os.O_RDWR | os.O_CREAT, 0o600)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return []
        out = _settle_dead(rounds_dir, machine, exclude=None)
        info = _lock_info(rounds_dir)
        if info and info.get("machine") == machine:     # 本机死掉的那次留下的告示
            _write_notice(rounds_dir, b"")
        return out
    finally:
        os.close(fd)


# ---------------------------------------------------------------- 看守进程

def supervise_main(argv: list[str]) -> int:
    """看守进程入口:argv = [计划文件, 运行编号]。"""
    plan = Plan(**json.loads(Path(argv[0]).read_text(encoding="utf-8")))
    return supervise(plan, argv[1])


def supervise(plan: Plan, run_id: str) -> int:
    """一次运行的全部(模块说明「一次运行」)。被锁挡住返回 BUSY,否则 0(成败记在运行记录里)。"""
    rounds, main = Path(plan.rounds_dir), Path(plan.main)
    local = main / LOCAL_DIR / run_id
    lock = _Lock.acquire(rounds, run_id, plan.machine)
    if lock is None:
        print("被锁挡住:已有一个修的运行在跑", flush=True)
        return BUSY
    try:
        for line in _settle_dead(rounds, plan.machine, exclude=run_id):
            print(line, flush=True)
        rec = _new_record(rounds, plan, run_id, local)
        try:
            _prepare(plan, rec, local)
            _write_record(rounds, rec)
            _run_claude(plan, rec, local, lock)
        except Stop as e:
            rec["status"], rec["note"] = FAILED, str(e)
            print(f"没起:{e}", flush=True)
        except Exception as e:      # noqa: BLE001 —— 记下再放锁,不让锁和记录卡在半路
            rec["status"], rec["note"] = FAILED, f"{type(e).__name__}: {e}"
            print(f"出错:{e}", flush=True)
            raise
        finally:
            _finalize(rounds, rec, local, Path(plan.annotation_dir))
            rec["finished"] = _iso(_now())
            _write_record(rounds, rec)
            print(f"结束:{rec['status']}" + (f";批次清单变了:{rec['tainted']['batches']}" if rec.get("tainted") else ""),
                  flush=True)
    finally:
        lock.release()
    return 0


def _new_record(rounds: Path, plan: Plan, run_id: str, local: Path) -> dict:
    """新运行记录:对话记录 = 这次给的 + 本机排着的 + 本机上一次没交出去的(排着的删掉,没交出去的记下由这一次接)。"""
    transcripts = list(plan.transcripts)
    waits = [w for w in _waits(rounds) if w["machine"] == plan.machine]
    carried = [r for r in _records(rounds) if r["machine"] == plan.machine and _carry(r)]
    for x in waits + carried:
        transcripts += x["transcripts"]
    rec = {"schema": SCHEMA, "id": run_id, "machine": plan.machine, "pid": os.getpid(), "started": _iso(_now()),
           "finished": None, "status": RUNNING, "reason": plan.reason,
           "transcripts": list(dict.fromkeys(transcripts)), "taken_waits": [w["id"] for w in waits],
           "carried_runs": [r["id"] for r in carried], "carried_by": None, "main_dir": plan.main,
           "local_dir": str(local),
           "worktree": None, "branch": plan.branch, "base": None, "tip_before": None, "commits": [], "note": None,
           "tainted": None, "exit_code": None, "init": None, "result": None}
    _write_record(rounds, rec)
    for w in waits:
        (_runs_dir(rounds) / f"{w['id']}.wait").unlink(missing_ok=True)
    for r in carried:
        r["carried_by"] = run_id
        _write_record(rounds, r)
    return rec


def _settle_dead(rounds: Path, machine: str, exclude: Optional[str]) -> list[str]:
    """本机还写着 running 的运行(调用方已拿到 flock,它们的看守进程一定不在了):补比、记成 interrupted。"""
    out = []
    for rec in _records(rounds):
        if rec["machine"] != machine or rec["status"] != RUNNING or rec["id"] == exclude:
            continue
        rec["status"], rec["note"] = INTERRUPTED, "看守进程不在了(注销、关机或被杀),没跑完"
        _finalize(rounds, rec, Path(rec["local_dir"]), None)
        rec["finished"] = rec["finished"] or _iso(_now())
        _write_record(rounds, rec)
        out.append(f"补比了上一次没跑完的 {rec['id']}" + (f":批次清单变了 {rec['tainted']['batches']}"
                                                       if rec.get("tainted") else ""))
    return out


# ---------------------------------------------------------------- 准备修的 worktree

def worktree_path(main: Path, name: str) -> Path:
    """claude --worktree <name> 认的位置。"""
    return Path(main) / ".claude" / "worktrees" / name


# check: verdict
def _prepare(plan: Plan, rec: dict, local: Path) -> None:
    """准备修的 worktree(模块说明「一次运行」第 2 步),把 worktree、工作分支、修的分支起点记进 rec;不起 → Stop。"""
    main, real = Path(plan.main), Path(plan.annotation_dir)
    wt = worktree_path(main, plan.worktree_name)
    rec["worktree"] = str(wt)
    base = plan.base or tool_bugs.checked_out_branch(main)
    base_sha = _git(main, "rev-parse", "--verify", f"{base}^{{commit}}").stdout.strip()
    rec["base"] = f"{base} {base_sha[:10]}"
    missing = _skill_missing(plan)
    if missing:
        raise Stop(missing)
    _checkout(main, wt, plan.branch, base_sha, local)
    if _git(main, "merge-base", "--is-ancestor", base_sha, plan.branch, check=False).returncode:
        r = _git(wt, "merge", "--no-edit", base_sha, check=False)
        if r.returncode:
            _git(wt, "merge", "--abort", check=False)
            rec["note"] = f"工作分支 {base} 合不进修的分支,照修的分支现有的跑:{_head_line(r.stderr or r.stdout)}"
    if FIX_RUN_ENV not in _git(main, "show", f"{plan.branch}:path2_web/annotation/store.py", check=False).stdout:
        raise Stop("修的分支上的 store.py 没有写之前拒的那道拦,不起")
    rec["tip_before"] = _git(main, "rev-parse", plan.branch).stdout.strip()
    raw = load_config(wt / "configs" / "path2_web.yaml")["annotation_dir"]
    if Path(raw).is_absolute() or wt.resolve() not in (wt / raw).resolve().parents:
        raise Stop(f"修的分支上配置的标注目录 {raw} 不在 worktree 里面:worktree 里的代码会写到别处,也不能清掉它再拷")
    _provision(main, wt, raw, local)
    before = copy_annotations(real, [wt / raw, local / "before"])
    (local / "before.json").write_text(json.dumps(before, indent=0), encoding="utf-8")


def _skill_missing(plan: Plan) -> Optional[str]:
    """工作分支上没有修的模块时返回一句原因(没东西可跑);有就 None。"""
    base = plan.base or tool_bugs.checked_out_branch(Path(plan.main))
    path = f".claude/skills/{plan.skill}/SKILL.md"
    if _git(Path(plan.main), "cat-file", "-e", f"{base}:{path}", check=False).returncode:
        return f"工作分支 {base} 上还没有修的模块({path})"
    return None


# check: verdict
def _checkout(main: Path, wt: Path, branch: str, base_sha: str, local: Path) -> None:
    """修的 worktree 检出修的分支:已有就接着用(上一次没提交的改动先存一份再丢掉),没有就建。"""
    listed = {p.resolve(): b for p, b in _worktrees(main).items()}
    if wt.resolve() in listed:
        if listed[wt.resolve()] != branch:
            raise Stop(f"{wt} 检出的是 {listed[wt.resolve()]},不是修的分支 {branch}")
        dirty = _git(wt, "status", "--porcelain").stdout
        if dirty.strip():
            (local / "leftover.status").write_text(dirty, encoding="utf-8")
            (local / "leftover.diff").write_text(_git(wt, "diff", "HEAD").stdout, encoding="utf-8")
            _git(wt, "reset", "--hard", "--quiet", "HEAD")
            _git(wt, "clean", "-fd", "--quiet")
        return
    if wt.exists():
        raise Stop(f"{wt} 被不是修的 worktree 的东西占着")
    if _git(main, "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}", check=False).returncode == 0:
        _git(main, "worktree", "add", "--quiet", str(wt), branch)
    else:
        remote = f"refs/remotes/{tool_fixes.REMOTE}/{branch}"
        start_at = remote if _git(main, "rev-parse", "--verify", "--quiet", remote, check=False).returncode == 0 \
            else base_sha
        _git(main, "worktree", "add", "--quiet", "-b", branch, str(wt), start_at)


def _worktrees(main: Path) -> dict:
    """{worktree 路径: 检出的分支名(分离头指针为空串)}。"""
    out, cur = {}, None
    for line in _git(main, "worktree", "list", "--porcelain").stdout.splitlines():
        if line.startswith("worktree "):
            cur = Path(line[len("worktree "):])
            out[cur] = ""
        elif line.startswith("branch refs/heads/") and cur is not None:
            out[cur] = line[len("branch refs/heads/"):]
    return out


# check: verdict
def _provision(main: Path, wt: Path, annotation_rel: str, local: Path) -> None:
    """照修的 worktree 里的 .worktree-prep 补齐(link / require / run);标注目录那一项跳过(另拷副本)。"""
    prep_file = wt / ".worktree-prep"
    if not prep_file.exists():
        return
    skip = Path(annotation_rel).as_posix().strip("/")
    log = []
    for n, line in enumerate(prep_file.read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        verb, _, arg = line.partition(" ")
        arg = arg.strip()
        if verb in ("link", "require"):
            rel = arg.rstrip("/")
            if not rel or rel.startswith("/") or ".." in Path(rel).parts:
                raise Stop(f".worktree-prep 第 {n} 行要一个仓库内的相对路径:{arg!r}")
            if verb == "require":
                if not (wt / rel).exists():
                    raise Stop(f".worktree-prep 要求 {rel} 存在")
                continue
            if rel == skip:
                continue
            target, src = wt / rel, main / rel
            if target.is_symlink():
                if Path(os.readlink(target)) != src:
                    raise Stop(f"{target} 是指向别处的软链")
            elif target.exists():
                raise Stop(f"{target} 已有、不是软链")
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                os.symlink(src, target)
        elif verb == "run":
            r = subprocess.run(["bash", "-c", arg], cwd=wt, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                               env={**_clean_env(os.environ), "WORKTREE_MAIN": str(main), "WORKTREE_ROOT": str(wt)})
            log.append(f"$ {arg}\n{r.stdout}{r.stderr}")
            if r.returncode:
                raise Stop(f".worktree-prep 第 {n} 行 run 失败:{arg}")
        else:
            raise Stop(f".worktree-prep 第 {n} 行不认识的指令 {verb!r}")
    (local / "prep.log").write_text("\n".join(log), encoding="utf-8")


# ---------------------------------------------------------------- 批次清单

def manifest(adir: Path) -> dict[str, str]:
    """标注目录的批次清单 {批次文件名: 内容的 sha256};只收批次文件,隐藏的临时文件、别的文件不收。"""
    out = {}
    for f in sorted(Path(adir).iterdir()):
        if _BATCH_RE.fullmatch(f.name) and f.is_file():
            out[f.name] = _sha(f)
    return out


def compare(before: dict, after: dict) -> tuple[list[str], list[str]]:
    """运行前就有的批次:(改了的, 没了的),都按文件名排。多出来的不算。"""
    changed = sorted(n for n in before if n in after and after[n] != before[n])
    missing = sorted(n for n in before if n not in after)
    return changed, missing


# check: verdict
def copy_annotations(real: Path, dsts: Iterable[Path]) -> dict[str, str]:
    """照真标注的批次清单拷进各个目标(目标原来的东西先拿掉:软链只删链接,目录整个删),拷完逐个核指纹。
    返回清单。目标就是真标注、拷的时候真标注里的批次变了 → Stop。"""
    real = Path(real)
    before = manifest(real)
    for dst in dsts:
        dst = Path(dst)
        if dst.is_symlink():
            dst.unlink()
        elif dst.exists():
            if dst.resolve() == real.resolve():
                raise Stop(f"要拷进的 {dst} 就是真标注")
            shutil.rmtree(dst)
        dst.mkdir(parents=True)
        for name, sha in before.items():
            shutil.copy2(real / name, dst / name)
            if _sha(dst / name) != sha:
                raise Stop(f"拷的时候真标注里的批次 {name} 变了")
    return before


def _finalize(rounds: Path, rec: dict, local: Path, real: Optional[Path]) -> None:
    """比批次清单、记下这一次交出的提交;运行前那份比完删掉。real 为 None 时照计划文件取。"""
    if real is None:
        plan_file = local / "plan.json"
        real = Path(json.loads(plan_file.read_text(encoding="utf-8"))["annotation_dir"]) if plan_file.exists() else None
    before_file = local / "before.json"
    if real is not None and before_file.exists():
        before = json.loads(before_file.read_text(encoding="utf-8"))
        changed, missing = compare(before, manifest(real))
        if changed or missing:
            kept = _runs_dir(rounds) / f"{rec['id']}.before"
            kept.mkdir(parents=True, exist_ok=True)
            for name in changed + missing:
                shutil.copy2(local / "before" / name, kept / name)
            rec["tainted"] = {"batches": [n[:-len(".json")] for n in sorted(changed + missing)], "before_dir": kept.name}
        shutil.rmtree(local / "before", ignore_errors=True)
        before_file.unlink()
    if rec.get("tip_before"):
        rec["commits"] = _fix_commits(Path(rec["main_dir"]), rec["tip_before"], rec["branch"])


def _fix_commits(repo: Path, since: str, branch: str) -> list[str]:
    """since 之后 branch 上带 Tool-Bug 那一行的提交,旧的在前(在主目录查:修的 worktree 删了也查得到)。
    分支没了为 []。"""
    r = _git(repo, "log", "--reverse", "--format=%H%x1f%B%x1e", f"{since}..refs/heads/{branch}", check=False)
    out = []
    for chunk in r.stdout.split("\x1e"):
        sha, sep, body = chunk.strip("\n").partition("\x1f")
        if sep and tool_bugs.ids_in_message(body):
            out.append(sha)
    return out


# ---------------------------------------------------------------- 起 claude

def guard_rules(main: Path, annotation_dir: Path, *, config: Optional[Path] = None,
                log: Optional[Path] = None) -> dict:
    """钩子的规则:真标注目录(给的路径与解析软链后的路径)、页面端口(主目录配置的后端、前端、调试后端三个)、
    home 与本机名(认 ~ 写法与本机地址)、标记的变量名(命令里展开它也拦)。"""
    cfg = load_config(Path(config) if config else Path(main) / "configs" / "path2_web.yaml")
    adir = Path(annotation_dir).absolute()
    dirs = list(dict.fromkeys([os.path.normpath(adir), os.path.realpath(adir)]))
    ports = [str(cfg[k]) for k in ("backend_port", "frontend_port", "backend_port_dbg")]
    return {"annotation_dirs": dirs, "ports": list(dict.fromkeys(ports)), "home": str(Path.home()),
            "hostname": os.uname().nodename, "marker_env": FIX_RUN_ENV, **({"log": str(log)} if log else {})}


def hook_settings(rules_file: Path, guard_file: Path) -> dict:
    """注入给这次运行的设置:每次调工具前跑钩子(只加这一个,用户级的钩子照旧生效)。"""
    cmd = f"{shlex.quote(sys.executable)} -I {shlex.quote(str(guard_file))} {shlex.quote(str(rules_file))}"
    return {"hooks": {"PreToolUse": [{"matcher": "*", "hooks": [{"type": "command", "command": cmd, "timeout": 30}]}]}}


def claude_command(plan: Plan, rec: dict, settings_file: Path) -> list[str]:
    """起 claude 的命令行(不带浏览器工具:不加载任何 MCP、不开 Chrome)。"""
    ts = "\n".join(f"- {t}" for t in rec["transcripts"]) or "- 无（两轮之间他报的毛病，或补起时没有要交的对话记录）"
    prompt = (f"用 {plan.skill} skill 修标注工具的毛病。修的运行编号：{rec['id']}。\n"
              f"轮次目录：{Path(plan.rounds_dir).resolve()}\n"
              f"交给找毛病代理的对话记录：\n{ts}\n")
    return [plan.claude, "-p", prompt, "--worktree", plan.worktree_name, "--settings", str(settings_file),
            "--strict-mcp-config", "--no-chrome", "--output-format", "stream-json", "--verbose",
            "--no-session-persistence", "--append-system-prompt", RULES, *plan.claude_args]


def _run_claude(plan: Plan, rec: dict, local: Path, lock: "_Lock") -> None:
    """起 claude 并等它结束(模块说明「一次运行」第 3 步):写好钩子的规则与设置,带标记、交给它锁的文件描述符;
    结束后把退出码、起来时与结束时报的摘要、done / failed 记进 rec。"""
    main, real = Path(plan.main), Path(plan.annotation_dir)
    rules = guard_rules(main, real, config=Path(plan.config) if plan.config else None, log=local / "guard.log")
    (local / "guard.json").write_text(json.dumps(rules, ensure_ascii=False, indent=1), encoding="utf-8")
    shutil.copy2(GUARD_SCRIPT, local / "fix_guard.py")
    settings = local / "settings.json"
    settings.write_text(json.dumps(hook_settings(local / "guard.json", local / "fix_guard.py")), encoding="utf-8")
    env = {**_clean_env(os.environ), FIX_RUN_ENV: str(real.resolve()), BG_WAIT_ENV: str(BG_WAIT_MS)}
    with open(local / "claude.jsonl", "w", encoding="utf-8") as out, \
            open(local / "claude.err", "w", encoding="utf-8") as err:
        proc = subprocess.Popen(claude_command(plan, rec, settings), cwd=main, env=env, stdin=subprocess.DEVNULL,
                                stdout=out, stderr=err, pass_fds=(lock.fd,))
        rec["claude_pid"] = proc.pid
        _write_record(Path(plan.rounds_dir), rec)
        rc = proc.wait()
    rec["exit_code"] = rc
    rec["init"], rec["result"] = read_stream(local / "claude.jsonl")
    ok = rc == 0 and (rec["result"] or {}).get("subtype") == "success"
    rec["status"] = DONE if ok else FAILED
    if not ok and not rec.get("note"):
        rec["note"] = f"claude 退出码 {rc}" + (f",{rec['result']['subtype']}" if rec.get("result") else "")


def read_stream(path: Path) -> tuple[Optional[dict], Optional[dict]]:
    """claude -p 的 stream-json 输出:(起来时报的,结束时报的) 摘要。init 里列出像浏览器的工具与 MCP(核 D35)。"""
    init = result = None
    if not Path(path).exists():
        return None, None
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        if ev.get("type") == "system" and ev.get("subtype") == "init" and init is None:
            tools = ev.get("tools") or []
            init = {"browser_tools": [t for t in tools if _BROWSERISH.search(t)], "tools": len(tools),
                    "mcp_servers": [m.get("name") for m in ev.get("mcp_servers") or []],
                    "permission_mode": ev.get("permissionMode"), "cwd": ev.get("cwd")}
        elif ev.get("type") == "result":
            result = {"subtype": ev.get("subtype"), "is_error": ev.get("is_error"), "num_turns": ev.get("num_turns"),
                      "denials": len(ev.get("permission_denials") or []), "cost_usd": ev.get("total_cost_usd")}
    return init, result


def _clean_env(env) -> dict:
    """去掉发起会话专属的变量,和主目录 .venv(VIRTUAL_ENV 及它在 PATH 里的 bin)。"""
    out = {k: v for k, v in env.items() if k not in _SESSION_ENV}
    venv = out.pop("VIRTUAL_ENV", None)
    if venv:
        drop = os.path.join(venv, "bin")
        out["PATH"] = os.pathsep.join(p for p in out.get("PATH", "").split(os.pathsep) if p and p != drop)
    return out


# ---------------------------------------------------------------- 锁

class _Lock:
    """看守进程持有的锁(模块说明「锁」):fd 是本机 flock 文件的描述符(起 claude 时交给它)。"""

    def __init__(self, fd: int, rounds: Path, run_id: str):
        self.fd, self.rounds, self.run_id = fd, rounds, run_id

    @classmethod
    def acquire(cls, rounds: Path, run_id: str, machine: str) -> Optional["_Lock"]:
        """拿到返回锁;本机有活着的持有者,或另一台机器的锁还算在跑 → None。"""
        flock = _flock_path(rounds)
        flock.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(flock, os.O_RDWR | os.O_CREAT, 0o600)
        for _ in range(20):         # 读的人只短暂拿共享锁
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                time.sleep(0.1)
        else:
            os.close(fd)
            return None
        info = _lock_info(rounds)
        if info and info.get("machine") != machine and _fresh(info):
            fcntl.flock(fd, fcntl.LOCK_UN)
            os.close(fd)
            return None
        _write_notice(rounds, json.dumps({"run": run_id, "machine": machine, "pid": os.getpid(),
                                          "started": _iso(_now())}).encode())
        return cls(fd, rounds, run_id)

    def release(self) -> None:
        """清掉自己的告示(另一台机器同步来的不动)、放开 flock。"""
        if (_lock_info(self.rounds) or {}).get("run") == self.run_id:
            _write_notice(self.rounds, b"")
        fcntl.flock(self.fd, fcntl.LOCK_UN)
        os.close(self.fd)


def holder(rounds_dir: Path, machine: str) -> Optional[dict]:
    """正在跑的那次的锁信息 {run, machine, pid, started};没有在跑的为 None。"""
    rounds_dir = Path(rounds_dir)
    info = _lock_info(rounds_dir)
    if not info:
        return None
    if info.get("machine") != machine:
        return info if _fresh(info) else None
    flock = _flock_path(rounds_dir)
    if not flock.exists():
        return None
    fd = os.open(flock, os.O_RDONLY)
    try:
        fcntl.flock(fd, fcntl.LOCK_SH | fcntl.LOCK_NB)
        fcntl.flock(fd, fcntl.LOCK_UN)
        return None                 # 拿得到:写告示的看守进程与 claude 都不在了
    except BlockingIOError:
        return info
    finally:
        os.close(fd)


def _lock_info(rounds: Path) -> Optional[dict]:
    """同步的告示里写的锁信息;空、读不出为 None。"""
    path = _lock_path(rounds)
    return _parse_lock(path.read_bytes()) if path.exists() else None


def _write_notice(rounds: Path, data: bytes) -> None:
    """改写同步的告示:先写隐藏的临时文件再原子改名(另一台机器读不到写了一半的)。"""
    path = _lock_path(rounds)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_bytes(data)
    os.replace(tmp, path)


def _flock_path(rounds: Path) -> Path:
    """本机真正上 flock 的文件(不放同步目录:同步来的新版本整个换掉文件,旧文件上的 flock 就对不上了)。
    放在本机的运行时目录(XDG_RUNTIME_DIR;没设这个变量的会话取 /run/user/<uid>,同一个地方),按毛病记录目录的
    真实路径区分。"""
    key = hashlib.sha256(str(tool_bugs.bug_dir(Path(rounds)).resolve()).encode()).hexdigest()[:16]
    run_dir = Path(f"/run/user/{os.getuid()}")
    base = Path(os.environ.get("XDG_RUNTIME_DIR") or (run_dir if run_dir.is_dir() else tempfile.gettempdir()))
    return base / f"annotation-fix-run-{key}.lock"


def _parse_lock(data: bytes) -> Optional[dict]:
    try:
        info = json.loads(data.decode("utf-8")) if data.strip() else None
    except (UnicodeDecodeError, ValueError):
        return None
    return info if isinstance(info, dict) else None


def _fresh(info: dict) -> bool:
    t = _parse_time(info.get("started"))
    return t is not None and _now() - t < dt.timedelta(hours=FOREIGN_LOCK_HOURS)


def _lock_path(rounds: Path) -> Path:
    return tool_bugs.bug_dir(rounds) / LOCK_NAME


def _busy_line(h: dict, queued: Optional[str]) -> str:
    where = f"{h.get('machine')} 上,{_local_time(h.get('started'))} 起"
    return (f"修的运行已在跑({where}),这次不另起" +
            (f";这次的对话记录排上了({queued}),下一次起运行时带上" if queued else ""))


# ---------------------------------------------------------------- 运行记录

def _runs_dir(rounds: Path) -> Path:
    return tool_bugs.bug_dir(rounds) / RUNS_DIR


def _records(rounds: Path) -> list[dict]:
    """全部运行记录,按编号排;读不出的跳过。"""
    return _read_all(rounds, ".json")


def _write_record(rounds: Path, rec: dict) -> None:
    _write_json(rounds, f"{rec['id']}.json", rec)


def _read_all(rounds: Path, suffix: str) -> list[dict]:
    """运行目录里某种扩展名的 JSON(编号与文件名对得上、格式版本是这一版的),按编号排;读不出的跳过。"""
    folder = _runs_dir(rounds)
    out = []
    for f in sorted(folder.glob(f"*{suffix}")) if folder.is_dir() else []:
        stem = f.name[:-len(suffix)]
        if not _RUN_RE.fullmatch(stem):
            continue
        try:
            obj = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(obj, dict) and obj.get("schema") == SCHEMA and obj.get("id") == stem:
            out.append(obj)
    return out


def _write_json(rounds: Path, name: str, obj: dict) -> None:
    """写进运行目录:先写隐藏的临时文件,再原子改名(同步的那台机器读不到写了一半的)。"""
    folder = _runs_dir(rounds)
    folder.mkdir(parents=True, exist_ok=True)
    tmp = folder / f".{name}.{os.getpid()}.tmp"
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    os.replace(tmp, folder / name)


def _carry(rec: dict) -> bool:
    """这次运行没跑完或没跑成、对话记录还没交给后来的哪一次。"""
    return rec["status"] in (FAILED, INTERRUPTED) and not rec.get("carried_by") and bool(rec.get("transcripts"))


def _waits(rounds: Path) -> list[dict]:
    """排着的对话记录(两台机器的都在,调用方按机器挑)。"""
    return _read_all(rounds, ".wait")


def _queue(rounds: Path, plan: Plan) -> Optional[str]:
    """运行在跑时排上这次的对话记录;没有对话记录不排。返回排的编号。"""
    if not plan.transcripts:
        return None
    wid = _new_id(plan.machine)
    _write_json(rounds, f"{wid}.wait", {"schema": SCHEMA, "id": wid, "machine": plan.machine, "created": _iso(_now()),
                                        "reason": plan.reason, "transcripts": plan.transcripts})
    return wid


# ---------------------------------------------------------------- 小工具

# check: none — git 命令失败时停,不是规矩
def _git(repo: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    if check and r.returncode:
        raise Stop(f"git {' '.join(args)} 出错:{_head_line(r.stderr)}")
    return r


def _head_line(text: str) -> str:
    return (text or "").strip().splitlines()[0] if (text or "").strip() else ""


def _sha(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _new_id(machine: str) -> str:
    t = _now()
    time.sleep(0.002)               # 同一台机器接连两次取编号不撞
    return f"{machine}-{t.strftime('%Y%m%dT%H%M%S')}.{t.microsecond // 1000:03d}Z"


def _now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def _iso(t: dt.datetime) -> str:
    return t.astimezone(dt.timezone.utc).isoformat(timespec="milliseconds")


def _parse_time(text) -> Optional[dt.datetime]:
    try:
        return dt.datetime.fromisoformat(text) if text else None
    except ValueError:
        return None


def _local_time(text) -> str:
    t = _parse_time(text)
    return t.astimezone().strftime("%m-%d %H:%M") if t else "?"
