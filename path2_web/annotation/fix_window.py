"""交给维修窗口的毛病现在各到哪一步、给会话看的话怎么说:现查现算,只读,不拦。开窗、转交在 fix_launch.py。

一段对话是四种里的哪一种,只由 kind_of 认,别处都问它(by 记的也是它):
- 客服:登记过的(desks.json,和维修窗口的名单分开放:读那份的都当维修窗口)。他在那里说工具的事,它答、查原因、问修不修、交给维修窗口,不改工具。
  一台机器最多开一个(desk_of);关掉的不占名额,他接着开那段对话,仍是客服。
- 标注对话:正在走 annotation-round 的对话(找不到记录的也算)。它只记毛病(tool_bug.py said),从不改工具。
- 维修窗口:收新毛病的对话,一台机器最多开 MOST 个(用户 2026-12-23 定),各用各的副本同时修。登记过的才算(registered):fix_launch.py 弹出来的,
  和他明确同意的(window.py here --agreed;关掉以后就不算了,所以登记时连进程号一起记,他改天接着开那段对话也不会又收起毛病来)。打过
  /annotation-fix、归过它一条毛病、标题碰巧同名,都不算。
- 普通对话:以上都不是。

修不修由他定(2026-12-23):他说了要修的记下就交过去;没说的先攒着(piled),问他现在修、先攒着、还是撤销,不回就是攒着。攒着的他说修才一次交
过去,好让有关联的几件放在一起想做法。三个选项摆没摆给过他,看那一条的 offered:还没问过的(unoffered)由客服一次摆出来(tool_bug.py offer),
脚本数出来的、挪出这一轮的也在内,问过以后和他说的一样算(_he_knows)。

哪件归哪个维修窗口,由客服看 window_lines 打印的来判(怎么分写在 annotation-support 的说明里)。脚本只拦两样(Board.why_full):已经开着 MOST 个;调度窗口
活着时只留一个。调度窗口弹出来时已经开着两个的,后开的不关,只是不再收新的(Board.taking)。没指明的归先开的。
维修窗口跑 here 时只顺手认他说了修、又从没归过谁的(Board.free):没问过他的要先征得他同意;别的窗口关掉后留下的,查好的都在原来那段对话里,由
fix_launch.py 交回去(各回各的)。

- 哪条归哪个对话,记在那一条的 window 字段(tool_bugs.py),按对话编号认:关了再重开,进程号、收信地址都变,编号不变。归着一件的不一定是维修
  窗口:他在普通对话里说「做」,就在那里只做那一件。活没活、在不在忙、叫什么名字(name_of),每次现查;别的机器上的查不到,只报机器和时刻。
- 大件:一个对话做不完、拆成了实施票的(tickets 字段),归调度窗口(跑 /parallel-tickets 的对话,由 fix_launch.dispatch 弹出来),
  不归维修窗口。票在主目录的那个目录里,做到哪了现读票上写的(tickets_of);一台机器至多一个调度窗口,在做哪个目录看它自己的对话
  记录(dispatching)。他关了那个窗口多半是有意停的(省额度、回头再说),所以不算断了、不自动重开,只在开轮、交还、清单命令里提
  一句还停着(halted)。

Board(look):清单命令、开轮、交还、改工具前跑的 open、开窗的脚本、页头的两个数(page_items),都从这一份取,免得各认各的。
- left 还没修的:没修完(tool_bugs.open_entries),这台的代码里也没有带它编号的提交。
- done(e) 几时修好的:带编号的提交合进了这台,或状态已标成修好(在哪台标的都算)。大件只看票:不做的(wontfix)以外张张做完、至少做成
  一张;它的提交里误写了编号也不算。
- loose 断了的:他要修(他说的、或问过他的,没有 aside)、还没修好、又没有人在做——不在活着的窗口手上,或在那里停住了:窗口没在忙,这一件也没
  在等他(waits 为 look、answer),也不是在等开着的那一轮交还(waits 为 ok、那一批动到页面以外)。只看这一件自己在等什么:同一个窗口里别的
  在等他看,碍不着这件往下做。归着它的是没登记的对话时,开着就算在它手上(停着是在等他回话),关了才算断。大件不算。.claude/hooks/fix_waiting.py 只能用标准库,照抄了这几条、还没问过的(unoffered)和客服的认法:改了这里,那边一起改。

开轮前停下来问他的只有两种(before_opening):他因为工具的毛病放下的事没弄好(held),和改好了在等他看的。记开轮的命令写记号之前
跑它,记了就算开着轮,动到页面以外的修改要等到交还才能合。放下的事问过一次(raised)不再问,工具改好以后再问一次。其余没修好的只在
开轮那条消息里报一句(standing_line),先不修的(aside)只报这一次;攒着的每次交还再提一次(handback_line)。另打印两样只给会话核、不给他看的:没写编号的提交(可能就是修好
了哪条的)、这段对话里像在说工具毛病的话(可能漏记了)。

一轮里新放下的事(还没有 raised)等不到下次开轮:记「答题完」时打印给会话,对着标注核过再改 app(held_lines),改到一半续跑的叫它再核一次
(round_checks.py),免得照着存错的改。

手上的规矩旧没旧(stale_rules):对话开着时 skill 的正文不会自己换新。对话记录里存着它调到的整份正文,拿来和主目录现在的
SKILL.md 比。取现在这条线上最近的一次(从最后一条顺着 parentUuid 往上找):他回退掉的那次也留在文件里,不能算。
"""
from __future__ import annotations

import datetime as dt
import json
import re
import subprocess
import sys
from dataclasses import dataclass, field
from functools import cached_property
from pathlib import Path
from typing import Callable, Iterable, Optional

from path2_web.annotation import internal_words
from path2_web.annotation import tool_bugs as tb
from path2_web.annotation.round_step import open_now

NAME = "维修窗口"                         # 弹维修窗口时给它起的名字,第二个后面加「 2」;他会改名,给他看的话里写 name_of 查到的,查不到才用它
MOST = 2                                  # 一台机器最多开几个维修窗口;调度窗口活着时只留一个(模块说明)
DESK_NAME, DESK_SKILL = "客服", "annotation-support"
WINDOWS = "annotation-fix/windows.json"   # 登记过的维修窗口,在主目录的 .git 里:各副本共用、不进提交、不同步
LISTS = {tb.DESK: "annotation-fix/desks.json", tb.REPAIR: WINDOWS}        # 两种登记各一份,两份里都有的算前一种
LATER = "弹桌面提醒，请你去那边看图，你回「好」才换上"        # 交过去以后会怎样,给他看的
BIG = "做大件"                           # 调度窗口的名字
_ROUND = ".claude/skills/annotation-round"
_WINDOW = "uv run python .claude/skills/annotation-fix/scripts/window.py"
OPEN, DISPATCH = f"{_WINDOW} open", f"{_WINDOW} dispatch"
BUG = f"uv run python {_ROUND}/scripts/tool_bug.py"
STEP = f"uv run python {_ROUND}/scripts/round_step.py"
TICKET_LOCK = "~/.claude/skills/parallel-tickets/scripts/ticket_lock.py"        # 谁在调度、谁拿着合并锁
WORKING, WAITING, STOPPED, CLOSED, ELSEWHERE, SPLIT = "working", "waiting", "stopped", "closed", "elsewhere", "split"
PAGE_DIR = "path2_web_ui/"                # 页面的代码与测试都在它下面:只动它的,开着轮也合得进
PAGE_TESTS = ".test-suite-e2e"            # 页面测试的清单,随页面测试生成,也算页面的
RECENT_DAYS = 14                          # 「刚修好的」列多少天内的(待验证)
MAX_COMMITS, MAX_SAID = 10, 30            # 开轮前给会话核的提交、像漏记的话各最多几行(待验证)
_TOOL_PATHS = ("path2_web_ui/src", "path2_web", _ROUND)
_FILE = re.compile(r"(?<![A-Za-z0-9_./@-])[A-Za-z0-9_./@-]*[A-Za-z0-9_-]\.(?:py|ts|vue|md|css|html|json|ya?ml|sh)(?![A-Za-z0-9_])")
_ABOUT_TOOL = re.compile(r"❓|要不要记|要记吗|要修吗|要加吗|工具的毛病|我就(修|改|一起改|删)")
_RECORDED = re.compile("📝|" + re.escape("你回了我才修"))          # 已经记进清单的那几行(noted_line、choice_lines;后一种是以前问他的那句)
# 他(或弹窗时)起的名字,和自动起的标题;两样都有时窗口上显示前一种
_NAMES = [re.compile(rb'"type": ?"%s", ?"%s": ?("(?:[^"\\]|\\.)*")' % k) for k in ((b"agent-name", b"agentName"), (b"ai-title", b"aiTitle"))]
NAME_TAIL = 4 << 20                       # 找名字先读对话记录末尾多少字节
_TICKET_FIELD = re.compile(r"^(Status|Progress):\s*(\S+)", re.M)     # 票开头的两行(docs/agents/implementation-tickets.md)


# ---------------------------------------------------------------- 登记

def kind_of(session: Optional[str], main: Path, running: Optional[dict] = None) -> str:
    """这段对话是哪一种(tool_bugs.KINDS,认法见模块说明),依次认,先中先算。找不到对话记录的当标注对话:记下的照旧往外交,不会没人管。
    running 是 agents 的结果,不给的话要用时自己查。"""
    kind = registered_as(main, session)
    if kind == tb.REPAIR and session not in registered(main, agents() if running is None else running):
        kind = None                                   # 他同意当的那个关过了
    if kind:
        return kind
    f = transcript_of(session)
    return tb.MARKING if f is None or _skill_text(f, "annotation-round") is not None else tb.OTHER


def registered_as(main: Optional[Path], session: Optional[str]) -> Optional[str]:
    """登记成了哪一种(LISTS);没登记为 None。只看名单,不管开没开着。"""
    return next((kind for kind in LISTS if session in _known(main, kind)), None)


def desk_of(main: Path, running: dict) -> Optional[str]:
    """开着的客服(对话编号),没有为 None;他把关掉的旧客服又接着开、同时有两个的,取后登记的。"""
    known = _known(main, tb.DESK)
    return max((s for s in known if s in running), key=lambda s: known[s].get("at", ""), default=None)


def registered(main: Optional[Path], running: Optional[dict] = None) -> frozenset[str]:
    """登记过的维修窗口(对话编号),新毛病只交给它们;没有这份名单时一个都没有。running(agents 的结果)给了,他同意当的那种只认登记时的
    那个进程(模块说明)。"""
    return frozenset(s for s, v in _known(main).items() if running is None or "pid" not in v
                     or any(r.get("pid") == v["pid"] for r in running.get(s, ())))


def _known(main: Optional[Path], kind: str = tb.REPAIR) -> dict[str, dict]:
    """这一种的登记名单;没有、读不出、不是这个样子的当空的(下次登记就重写):坏了的话,一条也交不出去比多弹一个窗口更糟。"""
    try:
        known = json.loads((main / ".git" / LISTS[kind]).read_text(encoding="utf-8")) if main else {}
    except (OSError, ValueError):
        return {}
    return {s: v for s, v in known.items() if isinstance(v, dict)} if isinstance(known, dict) else {}


def register(main: Path, session: str, why: str, pid: Optional[int] = None, *, kind: str = tb.REPAIR) -> None:
    """登记一个维修窗口或客服(kind);pid 是他同意当维修窗口的那个对话现在的进程号,别的不给。先登记再弹:弹出来的几秒内就会跑第一条命令。"""
    f = main / ".git" / LISTS[kind]
    f.parent.mkdir(exist_ok=True)
    known = _known(main, kind)
    known[session] = {"why": why, "at": tb._iso(dt.datetime.now(dt.timezone.utc)), **({"pid": pid} if pid else {})}
    new = f.with_suffix(".tmp")
    new.write_text(json.dumps(known, ensure_ascii=False, indent=1), encoding="utf-8")
    new.replace(f)


# ---------------------------------------------------------------- 一眼看全

def agents() -> Optional[dict[str, list[dict]]]:
    """这台机器上活着的对话 {对话编号: `claude agents --json` 里它的几行}:同一段对话开着两个窗口时有两行。没查成为 None,和
    「一个都没开」分开:开窗的脚本当成没开,就会把开着的那个再开一遍。"""
    try:
        r = subprocess.run(["claude", "agents", "--json"], capture_output=True, text=True, timeout=10)
        rows = json.loads(r.stdout)
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return None
    if not isinstance(rows, list):                    # 报错也可能是合法的 JSON
        return None
    out: dict[str, list[dict]] = {}
    for x in rows:
        out.setdefault(x.get("sessionId"), []).append(x)
    return out


def name_of(session: Optional[str], running: Optional[dict] = None, unnamed: str = NAME) -> str:
    """这段对话现在叫什么:开着的照 agents 里的,关了的照对话记录里最后一次写的,都没有是 unnamed。他改了名,查到的就是新名字。"""
    rows = (agents() if running is None else running) or {}
    return next((r["name"] for r in rows.get(session, ()) if r.get("name")), None) or _last_name(transcript_of(session)) or unnamed


def _last_name(transcript: Optional[Path]) -> Optional[str]:
    """对话记录里最后一次写的名字(_NAMES)。隔一阵就重写一次,先只读末尾一段:记录能有几十 MB,页头每次刷新都要问。"""
    if not transcript:
        return None
    with transcript.open("rb") as f:
        size = f.seek(0, 2)
        for start in dict.fromkeys((max(0, size - NAME_TAIL), 0)):
            f.seek(start)
            text = f.read()
            if found := next((x for kind in _NAMES if (x := kind.findall(text))), None):
                return json.loads(found[-1])
    return None


@dataclass
class Board:
    """清单与维修窗口现在的样子(模块说明)。fixed 是这台的代码里修好的 {编号: 那个提交的时刻};live 是这台上活着的
    维修窗口、手上有毛病的对话 {对话编号: agents 的几行};windows 是登记过的维修窗口;seats 是其中开着的,先开的在前;in_round 是有没有开着的轮;
    unreadable 是读不出的毛病记录 [(文件名, 原因)];main 是认生效看的仓库(清单空着、又没有给活着的对话时没有);tickets 是大件的票
    {编号: (要做的张数, 做完的张数)};running 是活着的全部对话(agents 的结果),没查、没查成为 None。"""
    machine: str
    entries: list[dict]
    left: list[dict]
    fixed: dict[str, str]
    live: dict[str, list[dict]]
    in_round: bool
    unreadable: list[tuple[str, str]]
    main: Optional[Path] = None
    tickets: dict[str, tuple[int, int]] = field(default_factory=dict)
    windows: frozenset[str] = frozenset()
    seats: list[str] = field(default_factory=list)
    running: Optional[dict[str, list[dict]]] = None

    def state(self, e: dict) -> Optional[str]:
        """这一件在窗口里怎样了;没归过为 None,大件是 SPLIT。"""
        if "tickets" in e:
            return SPLIT
        w = e.get("window")
        if not w:
            return None
        if w["machine"] != self.machine:
            return ELSEWHERE
        rows = self.live.get(w["session"])
        if not rows:
            return CLOSED
        now = {r.get("status") for r in rows}
        if "busy" in now:
            return WORKING
        if w["session"] not in self.windows:              # 没登记的对话:开着就还在它手上,停着是在等他回话,关了才算断
            return WAITING
        held_up = "waiting" in now or w.get("waits") in (tb.LOOK, tb.ANSWER) or self.in_round and w.get("beyond")
        return WAITING if held_up else STOPPED                                    # waiting:开着选择框

    def where(self, e: dict) -> str:
        """这一件归的那个对话叫什么(name_of);在别的机器上的查不到,是 NAME。"""
        w = e.get("window") or {}
        return name_of(w["session"], self.live) if w.get("machine") == self.machine else NAME

    def in_talk(self, e: dict) -> bool:
        """在一个没登记的对话手上、那边停着(没标在等他看、等他定,也不是先放着的):他不回那边,就没有人动它。"""
        return "aside" not in e and self.state(e) == WAITING and owner(e) not in self.windows and not waits(e)

    def boxed(self, session: str) -> bool:
        """这个对话正弹着选择框:发过去的话要等他点完才读得到。"""
        return {r.get("status") for r in self.live.get(session, ())} == {"waiting"}

    def done(self, e: dict) -> str:
        """几时修好的(模块说明);没修好为空。"""
        return self.fixed.get(e["id"]) or (e["history"][-1]["at"] if e["status"] == tb.FIXED else "")

    @property
    def loose(self) -> list[dict]:
        """断了的(模块说明)。"""
        return [e for e in self.left if _he_knows(e) and "aside" not in e
                and self.state(e) in (None, CLOSED, STOPPED)]

    def free(self) -> list[dict]:
        """维修窗口该顺手认下的(模块说明):他说了修、又从没归过谁的(比如上次没弹成的)。"""
        return [e for e in self.loose if self.state(e) is None]

    @cached_property
    def doing(self) -> Optional[str]:
        """这台的调度窗口在做什么(dispatching);没有活着的为 None。"""
        return dispatching(self.main, self.running) if self.main else None

    @property
    def doing_words(self) -> str:
        """调度窗口在做哪一套,写进打印里:它可能是给别的事开的、名字也不叫这个,只说开着会找不到是哪个。"""
        return f"在做 {self.doing}" if self.doing else "认不出在做哪一套"

    @property
    def limit(self) -> int:
        """现在最多开几个维修窗口(模块说明)。"""
        return MOST if self.doing is None else 1

    @property
    def taking(self) -> list[str]:
        """还收新毛病的维修窗口,先开的在前。"""
        return self.seats[:self.limit]

    @property
    def late(self) -> list[str]:
        """开着、不再收新的维修窗口(模块说明)。"""
        return self.seats[self.limit:]

    def why_full(self) -> Optional[str]:
        """不能再多一个维修窗口是为什么;能为 None。"""
        if len(self.seats) < self.limit:
            return None
        return f"维修窗口已经开着 {len(self.seats)} 个，最多 {MOST} 个" if self.doing is None else f"「{BIG}」窗口开着（{self.doing_words}），这时维修窗口只留一个"

    def hands(self, session: str) -> list[dict]:
        """这个窗口手上还没修完的,他说先不修的不算。"""
        return [e for e in self.left if owner(e) == session and e["window"]["machine"] == self.machine and "aside" not in e]

    def busy(self, session: str) -> bool:
        """再给这个窗口一件,要不要排队:手上有还没改好的(改好了等他看、等他定、等着合的不算),它正弹着选择框,或者手上没有、却在忙别的(和他说话、从头看对话)。"""
        es = self.hands(session)
        return self.boxed(session) or any(not waits(e) for e in es) or not es and any(
            r.get("status") == "busy" for r in self.live.get(session, ()))

    @cached_property
    def _changed(self) -> dict[str, list[str]]:
        """没修完的各改到了哪些文件,看还没合的分支上带编号的提交 {编号: 文件}。"""
        commits = tb.live_fix_commits(self.main, ["--branches", "^HEAD"]) if self.main and self.left else {}
        shown = _git(self.main, "-c", "core.quotepath=off", "show", "--format=%x1e%H", "--name-only", *commits) if commits else ""
        out: dict[str, list[str]] = {}
        for sha, *files in ([ln for ln in chunk.splitlines() if ln] for chunk in shown.split("\x1e")[1:]):
            for i in commits[sha]:
                out[i] = list(dict.fromkeys([*out.get(i, ()), *files]))
        return out

    def files(self, e: dict) -> list[str]:
        """这一件要动、已经动了哪些文件:查原因时写进 context 的,和带它编号的提交里的。同一个文件写了几种长短的,留最全的。"""
        names = dict.fromkeys([*_FILE.findall(e.get("context") or ""), *self._changed.get(e["id"], ())])
        return [n for n in names if not any(x.endswith(f"/{n}") for x in names)]

    @cached_property
    def halted(self) -> list[dict]:
        """停着的大件:在这台做、没做完,现在没有调度窗口在做它。认不出那个窗口在做什么的,不说停着。"""
        es = [e for e in self.left if self.state(e) == SPLIT and "aside" not in e and e["tickets"]["machine"] == self.machine]
        return [e for e in es if self.doing is None or self.doing and e["tickets"]["dir"] not in self.doing]


def owner(e: dict) -> Optional[str]:
    """这一条归哪个维修窗口(对话编号);没归过为 None。"""
    return e.get("window", {}).get("session")


def waits(e: dict) -> Optional[str]:
    """这一条在窗口里等什么(tool_bugs.WAITS);在改、没归过为 None。"""
    return e.get("window", {}).get("waits")


def aside_why(e: dict) -> str:
    """先不修的缘由(tool_bugs 的 aside);没写、没有先不修为空。"""
    return e.get("aside", "").partition(" ")[2]


def _he_knows(e: dict) -> bool:
    """他知道的:他说的,和别的来源里三个选项摆给过他的;先不修、断了只对这些说得上。"""
    return e["source"] == tb.SAID or "offered" in e


def look(rounds_dir: Path, repo: Callable[[], Path], machine: str, running: Optional[dict] = None) -> Board:
    """现在的 Board。repo 给认生效看的仓库(主目录),清单空着时不问。running 是现在活着的对话(agents 的结果),不给就自己查:
    没有哪条归过这台的窗口时不查,没查成当成一个都没开——只读的打印照常;要据此开窗、认领的,先查好再给。"""
    reading = tb.read(rounds_dir)
    entries, main, fixed, tickets = reading.entries, None, {}, {}
    mine = {e["window"]["session"] for e in entries if e.get("window", {}).get("machine") == machine}
    if running is None and mine:
        running = agents()
    if entries or running:                            # 清单空着也要认得出开着的窗口,不然会弹第二个
        main = repo()
    if entries:
        fixed = _fixed_at(main, {e["id"] for e in entries if "tickets" not in e})
    for e in entries:
        if "tickets" in e:
            tickets[e["id"]], at = tickets_of(main, e["tickets"]["dir"])
            if tickets[e["id"]][0] == tickets[e["id"]][1] > 0:
                fixed[e["id"]] = at
    known, windows = _known(main), registered(main, running or None)
    live = {s: rows for s, rows in (running or {}).items() if s in mine or s in windows}

    def since(s: str) -> str:
        """几时起是开着的维修窗口:登记的时刻,和这个进程开起来的时刻里晚的那个(关掉以后他自己又接着开的,登记还是老早那次)。"""
        started = [tb._iso(dt.datetime.fromtimestamp(r["startedAt"] / 1000, dt.timezone.utc)) for r in live[s] if r.get("startedAt")]
        return max([known[s].get("at", ""), *started[:1]])
    seats = sorted(windows & live.keys(), key=since)
    return Board(machine, entries, [e for e in tb.open_entries(entries) if e["id"] not in fixed], fixed, live,
                 bool(open_now(rounds_dir)), reading.unreadable, main, tickets, windows, seats, running)


def tickets_of(main: Path, folder: str) -> tuple[tuple[int, int], str]:
    """实施目录里的票做到哪了:((要做的张数, 做完的张数), 最近一次改票的时刻)。标成 wontfix 的不算要做的;目录不在就是一张也没有。"""
    todo, done, at = 0, 0, 0.0
    for f in (main / folder / "issues").glob("[0-9]*-*.md"):
        head = dict(_TICKET_FIELD.findall(f.read_text(encoding="utf-8").partition("\n## ")[0].replace("**", "")))
        at = max(at, f.stat().st_mtime)
        if head.get("Status") != "wontfix":
            todo, done = todo + 1, done + (head.get("Progress") == "done")
    return (todo, done), tb._iso(dt.datetime.fromtimestamp(at, dt.timezone.utc))


def dispatching(main: Path, running: Optional[dict] = None) -> Optional[str]:
    """这台活着的调度窗口在做什么:它最近一次 /parallel-tickets 后面带的话(写着实施目录),认不出为空串;没有活着的(没装
    parallel-tickets 也算)为 None。running(agents 的结果)给了,刚弹出来、还没登记成调度的也认。"""
    shown = subprocess.run([sys.executable, str(Path(TICKET_LOCK).expanduser()), "-C", str(main), "dispatcher", "show"],
                           capture_output=True, text=True).stdout
    alive = re.match(r"进程 \d+(?:，会话 (\w+))?（(?:在跑|本进程)）", shown)
    sessions = [f"{alive[1]}*" if alive[1] else None] if alive else []           # 只印编号的开头
    sessions += [s for s, rows in (running or {}).items() if any(r.get("name") == BIG for r in rows)]
    if not sessions:
        return None
    f = transcript_of(sessions[0])
    said = re.findall(r"<command-name>/parallel-tickets</command-name>\\n<command-args>(.*?)</command-args>",
                      f.read_text(encoding="utf-8", errors="replace")) if f else []
    return said[-1] if said else ""


def _fixed_at(repo: Path, ids: set[str]) -> dict[str, str]:
    """ids 里这台的代码修好了的(tool_bugs.live_fix_commits),各是几时提交的。"""
    commits = {sha: hit for sha, xs in tb.live_fix_commits(repo, ["HEAD"]).items() if (hit := ids.intersection(xs))}
    if not commits:
        return {}
    when = dict(ln.split(" ", 1) for ln in _git(repo, "show", "-s", "--format=%H %cI", *commits).splitlines())
    return {i: tb._iso(dt.datetime.fromisoformat(when[sha])) for sha, hit in commits.items() for i in hit}


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=True).stdout


# ---------------------------------------------------------------- 拼给会话看的话

def what(e: dict) -> str:
    """一条记的是哪件事:那句话,没写就用原话。"""
    return " ".join((e["summary"] or f"「{tb.clip(e['quotes'][0]['text'])}」").split()).rstrip("。")


def named(e: dict) -> str:
    """给他看的话里点到一件毛病:加引号。记的多是坏样子(「拨不到 1-31」),直接接在「换上了」「在改」后面会读成现在的样子、或在问他。"""
    return f"「{what(e).translate({ord('「'): '『', ord('」'): '』'})}」" if e["summary"] else what(e)


def piled(b: Board) -> list[dict]:
    """他攒着的(模块说明):没说要修,或说了修又改口先攒着;写了缘由的(去单独谈了、等别的)、拆过票的不算。"""
    return [e for e in b.left if _he_knows(e) and "aside" in e and not (aside_why(e) or "tickets" in e)]


def unoffered(b: Board) -> list[dict]:
    """还没问过他修不修的(模块说明):攒着、三个选项没摆给过他的,和脚本数出来的、挪出这一轮的里没归过谁、也没问过的。"""
    found = [e for e in b.left if e["source"] in (tb.MOVED_OUT, tb.COUNTED) and not {"window", "tickets", "offered"} & e.keys()]
    return [e for e in piled(b) if "offered" not in e] + found


def choice_lines(es: list[dict], pile: list[dict]) -> str:
    """记下之后问他的三选一(模块说明):es 是要问的,几件时各带一个字母,他能只点其中几件;pile 是早先攒着、问过的几件。"""
    more = "、".join(f"「{tb.clip(what(x), 20)}」" for x in pile[:3]) + (" 等" if len(pile) > 3 else "")
    first = f"**现在修，攒着的 {len(pile)} 件也一起**（{more}）" if pile else "**现在修**"
    if len(es) == 1:
        head, fix, drop = f"📝 **记下了，还没修**：{what(es[0])}", "交给维修窗口去改，你接着标" + ("；只修这件，回「只修这件」" if pile else ""), ""
    else:
        head = "\n".join([f"📝 **记下了 {len(es)} 件，还没修**：", *(f"- **{chr(65 + i)}** {what(e)}" for i, e in enumerate(es)), ""])
        fix, drop = "都交给维修窗口去改，你接着标；只修其中几件，回「修 A」这样", "；只撤其中几件，回「撤 A」这样"
    return (f"{head}\n1. {first}：{fix}\n2. **先攒着**：等你说「一起修」才修（不回就是攒着）\n3. **撤销**：不记了{drop}")


def noted_line(e: dict, manual: Optional[str] = None, *, to: str = NAME, new: bool = False, boxed: bool = False, pile: int = 0) -> str:
    """记下之后给他看的那一行。manual 是没交成时要他做的一句(fix_launch.deliver);None 就是交过去了:to 是那个窗口的名字,new 是刚弹出来
    的,boxed 是它正弹着选择框;pile 是另外攒着、没一起交的几件。"""
    text = what(e)
    text += "" if text[-1] in "？！?!" else "。"
    if manual is None:
        if boxed:
            return f"📝 **记下了，已经交给「{to}」，但它正弹着一个框等你**：{text}去那边点完，它马上开始这件。记错了说一声。"
        given = f"新开了「{to}」，已经交给它" if new else f"已经交给「{to}」"
        others = f"攒着的 {pile} 件没一起交，要修就说「一起修」。" if pile else ""
        return f"📝 **记下了，{given}**：{text}你接着标，改好了{LATER}。{others}记错了说一声。"
    return f"📝 **记下了，但窗口没弹出来**：{text}{manual}"


def _listed(texts: list[str]) -> str:
    """几件并成一句:多于一件时编号(每件自己常带分号)。"""
    return texts[0] if len(texts) == 1 else "；".join(f"{i}）{x}" for i, x in enumerate(texts, 1))


def _split_words(b: Board, e: dict) -> str:
    """大件的票做到哪了。"""
    (todo, done), t = b.tickets[e["id"]], e["tickets"]
    where = (f"在 {t['machine']} 上做" if t["machine"] != b.machine else "停着" if e in b.halted else
             f"在「{BIG}」窗口做" if b.doing else "等开着的那个调度窗口做完")                    # 认不出它在做哪一套
    return f"拆成 {todo} 张票，做完 {done} 张，{where}" if todo else f"没有要做的票（都标了 wontfix，或 {t['dir']} 不在这台）"


def halted_lines(b: Board) -> list[str]:
    """停着的大件各一句,给他看的(模块说明)。"""
    return [f"{named(e)}{_split_words(b, e)}；要接着做，在这里说一声。" for e in b.halted]


def _on(b: Board, e: dict) -> str:
    """在另一台机器的窗口手上的,写明是哪台:不写,他会在这台上找那个窗口。"""
    return f"（在 {e['window']['machine']} 上）" if b.state(e) == ELSEWHERE else ""


def resume_lines(b: Board) -> list[str]:
    """停着的大件,会话该怎么说、他应了跑什么。"""
    return [f"停着的，跟他带一句「{line}」，他说接着做：{DISPATCH} {e['id']}" for e, line in zip(b.halted, halted_lines(b))]


def _state_words(b: Board, e: dict) -> str:
    """这一条现在到哪了;别的来源、还没归过窗口的为空。"""
    s, w = b.state(e), waits(e)
    if "aside" in e:
        return f"（先放着：{why}）" if (why := aside_why(e)) else "（攒着，他说修才修）" if e in piled(b) else "（先不修，他应了才修）"
    if s == SPLIT:
        return f"（{_split_words(b, e)}）"
    if s == ELSEWHERE:
        at = dt.datetime.fromisoformat(e["window"]["at"]).astimezone()
        return f"（在 {e['window']['machine']} 上{'等他回话' if w in (tb.LOOK, tb.ANSWER) else '改'}，{at:%m-%d %H:%M} 开始）"
    if w:
        return {tb.LOOK: f"（改好了，在「{b.where(e)}」等他看图）", tb.ANSWER: f"（有一处要他定，在「{b.where(e)}」等他回）",
                tb.OK: "（他点过头了，审过、测试过了、又没有开着的轮就换上）"}[w]
    if s == WAITING and b.boxed(owner(e)):
        return f"（「{b.where(e)}」正弹着一个框等他，他点完才接着做这件）"
    if b.in_talk(e):
        return f"（在「{b.where(e)}」对话里，等他回话）"
    if s in (WORKING, WAITING):
        return f"（在「{b.where(e)}」改）"
    return "（没有人在改）" if e in b.loose else ""


def _rows(b: Board, entries: Iterable[dict]) -> list[str]:
    return [f"- {e['id']} | {e['source']} | {e['round']} · {e['step']} | {what(e)}{_state_words(b, e)}" for e in entries]


def seat_lines(b: Board, session: str) -> list[str]:
    """一个开着的维修窗口:叫什么、忙不忙(Board.busy)、手上几件各是什么、到哪了、动哪些文件。"""
    es = b.hands(session)
    now = "正弹着一个框等他，他点完才接着做" if b.boxed(session) else "忙" if b.busy(session) else "闲着"
    rows = [f"  - {e['id']} {what(e)}{_state_words(b, e)} | {'动 ' + '、'.join(fs) if (fs := b.files(e)) else '没写动哪些文件'}" for e in es]
    return [f"- 「{name_of(session, b.live)}」：{now}，手上{f' {len(es)} 件' if es else '没有'}", *rows]


def window_lines(b: Board) -> list[str]:
    """维修窗口各怎样、还能不能再开一个、「做大件」窗口开没开着,给客服分活用(模块说明)。"""
    if b.running is None:
        return ["没查到开着哪些维修窗口（`claude agents --json` 没跑成）：要分给哪个窗口的，先再跑一次"]
    big = f"「{BIG}」窗口" + ("没开" if b.doing is None else f"开着，{b.doing_words}")
    if not b.seats:
        return [f"维修窗口一个也没开：要修就跑 {OPEN} <编号>…，它自己弹一个。{big}"]
    out = [f"维修窗口开着 {len(b.seats)} 个{'（先开的在前）' if len(b.seats) > 1 else ''}：", *(ln for s in b.seats for ln in seat_lines(b, s)),
           f"归其中一个：{OPEN} <编号>… --to \"<窗口名>\"；" + (f"不能再开：{no}" if (no := b.why_full()) else f"另开一个：{OPEN} <编号>… --new")]
    if b.late:
        out.append(f"不再收新的、只修完手上的：{'、'.join(f'「{name_of(s, b.live)}」' for s in b.late)}")
    return [*out, big]


def list_lines(b: Board, *, kind: str) -> list[str]:
    """`tool_bug.py list --open` 打印的几段:没修的各到哪了、刚修好的;在客服里另有维修窗口各怎样。kind 是跑它的对话是哪一种(kind_of)。"""
    out = [f"没修的 {len(b.left)} 条", *_rows(b, b.left)]
    if b.left and kind != tb.REPAIR:
        out.append("他说的就是其中哪条的：不另记，也不贴「📝 记下了」，告诉他这件早记着、现在到哪了")
        if new := unoffered(b) if kind == tb.DESK else []:
            out.append(f"还没问过他修不修的 {len(new)} 条（{' '.join(e['id'] for e in new)}）：先查原因、写进记录，再跑 {BUG} offer 一次摆给他（他在聊别的，等聊完）")
        if b.loose:
            out.append(f"没有人在改的，现在就交过去（各回原来的窗口）：{OPEN} {' '.join(e['id'] for e in b.loose)}")
        if pile := [e for e in piled(b) if e not in new]:
            out.append(f"攒着的，他说修、一起修：{OPEN} {' '.join(e['id'] for e in pile)}（他只要其中几件的，只写那几件）")
        if any("aside" in e and e not in pile and e not in new for e in b.left):
            out.append(f"别的先不修的，他应了、或直接说要改：{OPEN} <编号>")
    out += resume_lines(b)
    if kind == tb.DESK:
        out += window_lines(b)
    since = tb._iso(dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=RECENT_DAYS))
    done = [e for e in b.entries if b.done(e) > since]
    if done:
        out.append(f"{RECENT_DAYS} 天内修好的 {len(done)} 条（他还看到旧样子，就请他刷新页面；刷新了还是旧的，多半是这台没更新代码）")
    return out + [f"- {e['id']} | {tb.clip(what(e), 60)}" for e in done]


def repair_lines(b: Board) -> list[str]:
    """改标注工具之前给会话看的:清单里没修的各是哪条,和提交说明怎么写才算销了账。"""
    big = [e for e in b.left if b.state(e) == SPLIT and "aside" not in e]
    small = [e for e in b.left if e not in big]
    out = [f"清单里还没修的 {len(small)} 条：", *_rows(b, small),
           f"改的是其中哪条，提交说明里单独一行写 `{tb.TRAILER_KEY}: <编号>`，几条就写几行，合进来就自动算修好"] if small else []
    return out + ([f"拆成票在做的 {len(big)} 条，提交不写编号，票都做完了自动算修好：", *_rows(b, big)] if big else [])


# ---------------------------------------------------------------- 给页面的

def page_items(b: Board) -> dict:
    """页头的两个数各是哪几条(GET /progress 顶层的 fix_items):{fixing: [...], waiting: [...]},先后照 b.left(他说的在前),一条只在
    一边。一条是 {source, text, quote, cost},waiting 的另带 waits(look 改好了等他看图 / answer 有一处要他定)和 window(在哪个窗口等他,它现在的名字);fixing 里先不修的(他攒着的,
    或他说不急)另带 aside: true:没有人在改,他说要修才修;停着的大件带
    paused: true:也没有人在做,他说接着做才做。
    - text:显示的那句。还在修的是它说的事(_told);在等他的是记的哪件事那一句(summary),没写时同还在修的;
    - quote:text 是 summary 时,它说的事(悬停里给),否则 null;cost:让他多花了什么,记的时候没写为 null。
    他的原话照字面;别的原本写给会话看,去掉里面的记录编号。毛病编号、对话记录的位置不给页面。"""
    out: dict = {"fixing": [], "waiting": []}
    for e in b.left:
        told, asks = _told(e), waits(e) in (tb.LOOK, tb.ANSWER)
        summary = (e["summary"] or "").strip() if asks else ""
        out["waiting" if asks else "fixing"].append(
            {"source": e["source"], "text": summary or told, "quote": told if summary else None,
             "cost": internal_words.without_records(e["cost"] or "") or None, **({"waits": waits(e), "window": b.where(e)} if asks else {}),
             **({"aside": True} if "aside" in e else {"paused": True} if e in b.halted else {})})
    return out


def _told(e: dict) -> str:
    """这条毛病说的事:他说的、从对话里找出来的是他的原话(几段各一行;只引了报错时用 cost),挪出来的是为什么挪,数出来的是脚本写的说明。"""
    if e["source"] in (tb.MOVED_OUT, tb.COUNTED):                   # 没挪的那种可以不带为什么挪,写它引的话
        return internal_words.without_records(e["reason"] or "\n".join(q["text"] for q in e["quotes"]))
    words = [q["text"].strip() for q in e["quotes"] if q["kind"] == tb.WORDS]
    return "\n".join(words) or internal_words.without_records(e["cost"] or "")


# ---------------------------------------------------------------- 开轮前问一次

# 放下的事旁边,工具那处到哪了;%s 是那个窗口的名字
_TOOL_NOW = {tb.LOOK: "工具这处改好了，在「%s」等你看图", tb.ANSWER: "工具这处要你定一下，在「%s」等你回",
             tb.OK: "工具这处你点过头了，测试过了就换上", "done": "工具已经改好换上了，刷新页面就能弄（弄不了的话，多半是这台还没更新代码，先在这台拉一次代码）",
             "aside": "工具这处还没修，你说要修就修"}


def _to_settle(b: Board) -> tuple[list[dict], list[dict]]:
    """开轮前要停下来问他的(模块说明):(他放下的事没弄好的, 改好了等他看的)。"""
    held, look = [], []
    left = {e["id"] for e in b.left}
    for e in b.entries:
        if e["source"] != tb.SAID or e["status"] in (tb.UNFOUNDED, tb.DECLINED):
            continue
        if "held" in e and (b.done(e) or e["id"] in left and ("raised" not in e or e.get("window", {}).get("at", "") > e["raised"])):
            held.append(e)
        elif e["id"] in left and waits(e) == tb.LOOK:
            look.append(e)
    return held, look


def held_lines(entries: Iterable[dict]) -> list[str]:
    """记「答题完」之后给会话看的:这一轮里他新放下、还没了结的事,改 app 之前怎么核、核完怎么办;没有为空。只看有没有 raised:有的开轮前问过,
    他选了照现在存的走。工具那处修没修好不管,他存的可能还是错的。"""
    held = [e for e in entries if "held" in e and "raised" not in e and e["status"] not in (tb.UNFOUNDED, tb.DECLINED)]
    return ["这一轮里工具的毛病让他没存成要的（只给你看，写的是记的时候的样子）。改 app 之前逐条从标注里重新读出现在存的，看是不是他要的，不去问他：",
            *(f"    {e['id']} {e['held']}" for e in held),
            f"- 已经是了：跑 {BUG} update <编号> --held-done，照它打印的读那一处，照常改",
            "- 还不是：跟它有关的地方这一轮不改，照上一版；别处照改"] if held else []


def settle_on_opening(b: Board) -> tuple[list[str], list[str]]:
    """照旧开轮之后要改的几条:(工具已经换上、他还没去弄的——说了照现在存的走,就此了结, 提过一次、不再提的)。"""
    held, _ = _to_settle(b)
    return ([e["id"] for e in held if b.done(e)],
            [e["id"] for e in held if not b.done(e)] + [e["id"] for e in unanswered(b)])


def unanswered(b: Board) -> list[dict]:
    """先不修的里还没跟他提过的(放下了事的另问,不在这里)。"""
    return [e for e in b.left if "aside" in e and "raised" not in e and "held" not in e]


def _aside_lines(b: Board, *, all_piled: bool = False) -> list[str]:
    """先不修的里还没跟他提过的,给他看的话:他攒着的(all_piled 时提过的也算),和他说了先放着的(交过窗口、拆过票以后才放下的,或写着
    缘由)。"""
    new, pile = unanswered(b), piled(b)
    put = [named(e) + (f"（{why}）" if (why := aside_why(e)) else "") for e in new if e not in pile]
    pile = [e for e in pile if all_piled or e in new]
    say = "要修就说「一起修」，只修其中几件就说哪几件" if len(pile) > 1 else "要修就说「修」"
    return ([f"攒着 {len(pile)} 件没修：{_listed([named(e) for e in pile])}；{say}，不回就接着攒着。"] if pile else []) + (
        [f"先放着：{_listed(put)}；要接着弄就说一声。"] if put else [])


def standing_line(b: Board) -> Optional[str]:
    """开轮那条消息里报的一句现状;都修好了为 None。"""
    doing = [e for e in b.left if e["source"] == tb.SAID and "aside" not in e and e not in b.halted]
    idle = {b.where(e): e for e in doing if b.in_talk(e)}
    parts = [("在改", [e for e in doing if waits(e) not in (tb.LOOK, tb.ANSWER) and not b.in_talk(e)]),
             *((f"停在「{name}」对话里，等你回话", [e for e in doing if b.in_talk(e) and b.where(e) == name]) for name in idle),
             ("等你看图", [e for e in doing if waits(e) == tb.LOOK]), ("等你定", [e for e in doing if waits(e) == tb.ANSWER])]
    n = sum(len(es) for _, es in parts) + len(unanswered(b)) + len(b.halted)
    if not n:
        return None
    said = [f"{k}：{_listed([named(e) + (_state_words(b, e) if b.state(e) == SPLIT else _on(b, e)) for e in es])}。" for k, es in parts if es]
    return f"工具还有 {n} 件没好，不耽误开轮。{''.join([*said, *_aside_lines(b), *halted_lines(b)])}"


def handback_line(b: Board) -> str:
    """交还那几句里工具的事:攒着的每次都提、别的先不修的提一次、停着的大件提一句,再问要不要从头看一遍。"""
    lines = [*_aside_lines(b, all_piled=True), *halted_lines(b)]
    ask = "要不要我把这一轮的对话从头看一遍，找出工具让你不顺、你却没提的地方？要就回「看一遍」，我列给你挑。"
    return "\n- ".join(["标注工具（不急）：", *lines, ask]) if lines else ask


def before_opening(b: Board, pattern: str, *, repo: Callable[[], Path], transcript: Optional[Path],
                   last_round: Optional[Path]) -> list[str]:
    """写开轮记号之前给会话看的;没有要核、要问的为空(直接开)。transcript 是这段对话的记录,last_round 是上一轮的 round
    文件(定格时写的,之后不再改):只捞那次定格之后说的话。"""
    held, look = _to_settle(b)
    unsaid = _unrecorded(transcript, dt.datetime.fromtimestamp(last_round.stat().st_mtime, dt.timezone.utc) if last_round
                         else None)
    if not held and not look and not unsaid:
        return []
    again = f"重跑 {STEP} opened {pattern}"
    go = f"跑 {STEP} opened {pattern} --go"
    check = []
    if unsaid:
        check += [f"- 这段对话里像在说工具毛病的话。是毛病、清单里却没有的，先用 {BUG} said 补记（原话照抄，他因此放下的事写进 --held）：",
                *(f"    {x}" for x in unsaid)]
    if held:
        check += [f"- 他放下的事，对着标注看现在弄好没有。弄好了的不跟他提，跑 {BUG} update <编号> --held-done：",
                *(f"    {e['id']} {e['held']}" for e in held)]
    # 大件的不列:它的票合进来本来就不写编号,照着标就把还没做完的整件标成修好了
    if (left := [e for e in held if not b.done(e) and "tickets" not in e]) and (commits := _untagged(repo(), min(e["created"] for e in left))):
        check += ["- 记下之后动过标注工具、没写编号的提交。哪条其实就是它修好的，不跟他提，"
                f"跑 {BUG} update <编号> --status fixed --summary \"<改成了什么>\"：", *(f"    {x}" for x in commits)]
    out = ["先停一下，还没记开轮。" + ("先核（只给你看，不给他看）：" if check else ""), *check]
    if not held and not look:
        return out + [f"没有要问他的：补记了的，{again}；都不用补的，直接{go}"]
    asked = []
    if held:
        one = [f"{e['held']}（写明现在存的是什么），照现在的开会改错。{_tool_now(b, e)}" for e in held]
        asked.append(f"有 {len(held)} 件要先弄好：{_listed(one)}。")
        todo = [e for e in held if not b.done(e)]
        big = [e for e in todo if "tickets" in e]
        # 没有人在做的,他选了先弄好就得有人去做:先不修的(他说过不急的也算)交过去,大件接着做
        aside = [e["id"] for e in todo if "aside" in e and e not in big]
        start = [f"{OPEN} {' '.join(aside)}"] * bool(aside) + [f"{DISPATCH} {e['id']}" for e in big if "aside" in e or e in b.halted]
        called = f"改好会叫你{'（拆成票的大件要等一阵）' if big else ''}，" if todo else ""
        if talks := list(dict.fromkeys(f"「{b.where(e)}」" for e in todo if b.in_talk(e))):
            called = f"先去{'、'.join(talks)}对话回一句，{called}"
        first = f"先弄好再开（推荐）——{called}弄完回来说「新一轮」" + (f" → 他选了就跑：{'；'.join(start)}" if start else "")
        second = (f"直接开——照现在存的走 → {go}" if not todo else
                  f"用绕法存好就开——存好回来说「新一轮」 → 他回来后对着标注逐条核 {'、'.join(e['id'] for e in held)}：都弄好了的，各跑一次 {BUG} "
                  f"update <编号> --held-done，再{go}；有没弄好的，{again}。没有绕法的，这一项写「直接开——照现在存的走」 → {go}")
    if look:
        asked.append(f"{'、'.join(dict.fromkeys(f'「{b.where(e)}」' for e in look))}有 {len(look)} 处改好了，等你看图：{_listed([named(e) + _on(b, e) for e in look])}。")
        if not held:
            rules = sum("beyond" in e["window"] for e in look)
            first = "先看再开（推荐）——去那边看图、回「好」，等它说换上了，再回来说「新一轮」，这一轮就用新的"
            which = "其中改到出题规矩的" if rules < len(look) else f"{'它' if rules == 1 else '都'}改到出题的规矩"
            second = (f"直接开——{which}，要等这一轮交完才换得上" if rules else
                      "直接开——这一轮里你看过、说了好，它照样换上") + f" → {go}"
    return out + [f"{f'核完有变的，{again}，照新打印的来。没变的，' if check else ''}用选择框问他这一次（→ 后面是他选了你跑什么，不写给他）：",
                  f"题面（太长的缩成半句）：开下一轮之前，{''.join(asked)}", f"- {first}", f"- {second}"]


def _tool_now(b: Board, e: dict) -> str:
    """他放下的事旁边那半句:工具这处到哪了。"""
    if not b.done(e) and aside_why(e):
        return f"工具这处先放着（{aside_why(e)}）"
    if not b.done(e) and b.in_talk(e):
        return f"工具这处停在「{b.where(e)}」对话里，等你回话。"
    key = "done" if b.done(e) else "aside" if "aside" in e else waits(e)
    if b.state(e) == SPLIT:
        return _TOOL_NOW.get(key, f"工具这处{_split_words(b, e)}")
    return _TOOL_NOW.get(key, "工具这处还在改").replace("%s", b.where(e)) + (_on(b, e) if key not in ("done", "aside") else "")


def _untagged(repo: Path, since: str) -> list[str]:
    """since 之后动过标注工具、说明里没写毛病编号的提交,新的在前,至多 MAX_COMMITS 行。"""
    out = []
    for chunk in _git(repo, "log", "--no-merges", f"--since={since}", "--format=%h %s%x1f%b%x1e", "--", *_TOOL_PATHS).split("\x1e"):
        head, _, body = chunk.strip().partition("\x1f")
        if head and not tb.ids_in_message(body):
            out.append(head)
    return out[:MAX_COMMITS]


# ---------------------------------------------------------------- 对话记录

def transcript_of(session: Optional[str]) -> Optional[Path]:
    """这段对话的记录;找不到为 None。按编号在各项目目录里找:进过 worktree 的对话,记录会搬到另一个项目目录。"""
    found = Path.home().glob(f".claude/projects/*/{session}.jsonl") if session else ()
    return max(found, key=lambda p: p.stat().st_mtime, default=None)


def _records(transcript: Optional[Path]) -> list[dict]:
    """对话记录逐行读出来的对象;写了一半的行跳过。"""
    out = []
    for line in transcript.read_text(encoding="utf-8", errors="replace").splitlines() if transcript else ():
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out


def _text(d: dict) -> str:
    """一条记录里的字(工具调用与结果不算)。"""
    c = (d.get("message") or {}).get("content") or ""
    return c if isinstance(c, str) else "\n".join(x.get("text", "") for x in c if x.get("type") == "text")


def _unrecorded(transcript: Optional[Path], since: Optional[dt.datetime]) -> list[str]:
    """会话在 since 之后说过的话里,像在说工具毛病的那几行(连他回退掉的也算),至多最后 MAX_SAID 行。"""
    start = tb._iso(since) if since else ""
    out = [f"{d.get('timestamp', '')[5:16]} {ln.strip()[:150]}" for d in _records(transcript)
           if d.get("type") == "assistant" and d.get("timestamp", "") > start
           for ln in _text(d).splitlines() if _ABOUT_TOOL.search(ln) and not _RECORDED.search(ln)]
    return list(dict.fromkeys(out))[-MAX_SAID:]


def _skill_text(transcript: Optional[Path], skill: str) -> Optional[str]:
    """这段对话最近一次调起 skill 时拿到的整份正文(模块说明);没调过、找不到记录为 None。"""
    records = [d for d in _records(transcript) if d.get("uuid") and not d.get("isSidechain")]
    by_id = {d["uuid"]: d for d in records}
    d = records[-1] if records else None
    seen = set()
    while d is not None and d["uuid"] not in seen:
        seen.add(d["uuid"])
        head, _, body = _text(d).partition("\n") if d.get("isMeta") else ("", "", "")
        if head.startswith("Base directory for this skill:") and head.rstrip().endswith(f"/skills/{skill}"):
            return body
        d = by_id.get(d.get("parentUuid") or d.get("logicalParentUuid"))      # 压缩处 parentUuid 为空
    return None


def stale_rules(transcript: Optional[Path], repo: Callable[[], Path], skill: str = "annotation-round") -> bool:
    """这段对话手上的 skill 是不是旧的(模块说明)。没调过的、找不到记录的不算。"""
    body = _skill_text(transcript, skill)
    return body is not None and (
        repo() / ".claude/skills" / skill / "SKILL.md").read_text(encoding="utf-8").split("---\n", 2)[2].strip() not in body
