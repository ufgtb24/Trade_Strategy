"""交给维修窗口的毛病现在各到哪一步、给会话看的话怎么说:现查现算,只读,不拦。开窗、转交在 fix_launch.py。

一段对话是四种里的哪一种,只由 kind_of 认,别处都问它(by 记的也是它):
- 客服:登记过的(desks.json,和维修窗口的名单分开放:读那份的都当维修窗口)。他在那里说工具的事,它答、查原因、问修不修、交给维修窗口,不改工具。
  一台机器最多开一个(desk_of);关掉的不占名额,他接着开那段对话,仍是客服。
- 标注对话:正在走 annotation-round 的对话(找不到记录的也算)。它只走流程:他说到毛病,记一条(tool_bug.py said)、告诉客服一声,不查原因、不问
  修不修、不改工具;他说了修的,客服开着就转给它安排(下面「等客服安排」),没开着才由它直接交给维修窗口。照他想干什么分:想接着标的它答,想让工具变的记给
  客服;原因在哪边,说话那一刻往往还不知道,分不清的也记。信息只往客服那边走,什么都不往回递:不发消息,清单命令也不叫它接没有人在改的、停着的大件。
- 维修窗口:收新毛病的对话,一台机器最多开 MOST 个(用户 2026-12-23 定),各用各的副本同时修。登记过的才算(registered):fix_launch.py 弹出来的,
  和他明确同意的(window.py here --agreed;关掉以后就不算了,所以登记时连进程号一起记,他改天接着开那段对话也不会又收起毛病来)。打过
  /annotation-fix、归过它一条毛病、标题碰巧同名,都不算。
- 普通对话:以上都不是。他说到毛病,记下就归这个对话、当场改。只有客服已经在别处开着、他又在这里打了客服的命令时,聊出来的毛病转给那个客服(carry_lines,
  tool_bug.py said --to-desk):不归这个对话,从此和标注对话记的一样看待。

修不修由他定(2026-12-23):他说了要修的记下就交过去;没说的先攒着(piled),由客服问他现在修、先攒着、还是撤销,不回就是攒着。攒着的他说修才一次交
过去,好让有关联的几件放在一起想做法。三个选项摆没摆给过他,看那一条的 offered:还没问过的(unoffered)由客服一次摆出来(tool_bug.py offer),
标注对话记的、脚本数出来的、挪出这一轮的都在内,问过以后和他说的一样算(_he_knows)。
记下还是现在修,和标注走到哪一步无关;有关的只有改好了能不能马上换上(他 2026-12-24 定):没有开着的轮、或只动页面的能,动到页面以外的等交还。
问他时照要动的文件先估一句(Board.lands),真合的时候 window.py 的 merge 照改到的文件再核。

等客服安排(Board.arranging):他在标注对话里(或转给客服的普通对话里)说了修、客服开着的,记成 to_desk、发给客服一句,它查完原因、分好归哪个窗口就直接交,不再问他。没交出去以前
维修窗口不顺手认(两边会同修);客服关了、交之前就不在了的,照断了的算,here 认得走;那句话没送到、它查到一半被打断的,要等他去客服说句话,客服自己的清单命令
和 fix_waiting.py 才会再递,所以客服闲着、过了 DESK_QUIET 还没安排的,看板归到「等你」。转给的是另一台上的客服的,这台不碰。没查到客服开没开着的,不当成断了的往外交。

哪件归哪个维修窗口,由客服看 window_lines 打印的来判(怎么分写在 annotation-support 的说明里)。脚本只拦两样(Board.why_full),都是他定的:已经开着
MOST 个;调度窗口活着时只留一个。调度窗口弹出来时已经开着两个的,后开的不关,只是不再收新的(Board.taking)。没指明的归先开的。
维修窗口跑 here 时只顺手认他说了修、又从没归过谁的(Board.free):没问过他的要先征得他同意;别的窗口关掉后留下的,查好的都在原来那段对话里,由
fix_launch.py 交回去(各回各的)。

- 哪条归哪个对话,记在那一条的 window 字段(tool_bugs.py),按对话编号认:关了再重开,进程号、收信地址都变,编号不变。归着一件的不一定是维修
  窗口:他在普通对话里说「做」,就在那里只做那一件。活没活、在不在忙、叫什么名字(name_of),每次现查;别的机器上的查不到,只报机器和时刻。
- 大件:一个对话做不完、拆成了实施票的(tickets 字段),归调度窗口(跑 /parallel-tickets 的对话,由 fix_launch.dispatch 弹出来),
  不归维修窗口。票在主目录的那个目录里,做到哪了现读票上写的(tickets_of);一台机器至多一个调度窗口,在做哪个目录看它自己的对话
  记录(dispatching)。他关了那个窗口多半是有意停的(省额度、回头再说),所以不算断了、不自动重开,只在客服、维修
  窗口的清单里提一句还停着(halted)。

Board(look):清单命令、开轮、改工具前跑的 open、开窗的脚本、维修看板,都从这一份取,免得各认各的。
- left 还没修的:没修完(tool_bugs.open_entries),这台的代码里也没有带它编号的提交。
- done(e) 几时修好的:带编号的提交合进了这台,或状态已标成修好(在哪台标的都算)。大件只看票:不做的(wontfix)以外张张做完、至少做成
  一张;它的提交里误写了编号也不算。
- loose 断了的:他要修(他说的、或问过他的,没有 aside)、还没修好、又没有人在做——不在活着的窗口手上,或在那里停住了:窗口没在忙,这一件也没
  在等他(waits 为 look、answer),也不是在等开着的那一轮交还(waits 为 ok、那一批动到页面以外)。只看这一件自己在等什么:同一个窗口里别的
  在等他看,碍不着这件往下做。归着它的是没登记的对话时,开着就算在它手上(停着是在等他回话),关了才算断。大件不算。.claude/hooks/fix_waiting.py 只能用标准库,照抄了这几条、还没问过的(unoffered)、等客服安排的和客服的认法:改了这里,那边一起改。

每件现在轮到谁动,只由 place 认(by_turn 按组排好):归哪一组、什么状态、去哪个窗口、为什么停在这一步。维修看板、标注页头的「等你」几件、清单命令
里每条后面那句,用的都是它;状态有哪几种、各归哪组、叫什么,在 PLACES 一处。写给他看,所以「你」指他。不知道的照实写:窗口在忙、却没记正在改的是
哪件的(tool_bugs 的 window.since),不挑一件当正在修;没查到开着哪些对话的,不说成关了。

开轮前停下来问他的只有两种(before_opening):他因为工具的毛病放下的事没弄好(held),和改好了在等他看的。记开轮的命令写记号之前
跑它,记了就算开着轮,动到页面以外的修改要等到交还才能合。放下的事问过一次(raised)不再问,工具改好以后再问一次。这两种决定这一轮用哪套
工具、照什么改 app,所以由标注对话问,不挪给客服;其余没修好的开轮、交还都不提,归客服。另打印两样只给会话核、不给他看的:没写编号的提交(可能就是
修好了哪条的)、这段对话里像在说工具毛病的话(可能漏记了)。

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
SAY = (f'{BUG} said --round <P>/<R 去掉 .json> --step "<第几步，或两轮之间>" --quote "<他的原话>" --summary "<哪件事，用他看到的说，一句话>" '
       '--context "<他当时在看什么>" [--fix] [--held "<…>"]')              # 标注对话记一条
CARRY = (f'{BUG} said --to-desk --round 普通对话 --step "聊工具时" --quote "<他的原话>" --summary "<哪件事，用他看到的说，一句话>" '
         '--context "<他当时在看什么；已经查到的原因、要动哪几个文件>"')              # 普通对话里聊出来的,转给开着的客服
STEP = f"uv run python {_ROUND}/scripts/round_step.py"
TICKET_LOCK = "~/.claude/skills/parallel-tickets/scripts/ticket_lock.py"        # 谁在调度、谁拿着合并锁
STATES = WORKING, WAITING, STOPPED, CLOSED, ELSEWHERE, SPLIT = "working", "waiting", "stopped", "closed", "elsewhere", "split"    # Board.state
YOURS, GOING, HELD, LANDED = "yours", "going", "held", "landed"
GROUPS = {YOURS: "等你", GOING: "不用你管", HELD: "你说了才修", LANDED: "今天换上的"}      # 维修看板的四组,只按轮到谁动分(他 2026-12-24 定)
PLACES = {                                # 一件的状态:归哪组、叫什么;先后就是同一组里的先后(place)
    "review": (YOURS, "看改好的图"), "decide": (YOURS, "选改法"), "dialog": (YOURS, "点选择框"), "big_asks": (YOURS, "大件问你"),
    "reply": (YOURS, "等你回话"), "stalled": (YOURS, "没人在修"),
    "arranging": (GOING, "客服在安排"), "fixing": (GOING, "正在修"), "unnoted": (GOING, "在修或排队"), "queued": (GOING, "排队"), "agreed": (GOING, "等换上"),
    "big": (GOING, "大件在做"), "away": (GOING, "另一台在修"), "unsure": (GOING, "说不准"),
    "piled": (HELD, "攒着"), "unasked": (HELD, "还没问你"), "later": (HELD, "先放着"), "paused": (HELD, "大件停着"),
    "landed": (LANDED, "换上了")}
# 他又说到早就记过的(known_line)。这一回合交去修的,那一行后半截写的是交之前的样子,不贴
PASTE_KNOWN = "把它从 📝 起的那一行原样贴进给他的回话，单独成行（这一回合就交去修的：先交，那行只贴到「记的是#号「……」」，后面接上交的时候打印的、跟他说的那句）"
PAGE_DIR = "path2_web_ui/"                # 页面的代码与测试都在它下面:只动它的,开着轮也合得进
PAGE_TESTS = ".test-suite-e2e"            # 页面测试的清单,随页面测试生成,也算页面的
AFTER_ROUND = "等这一轮的新版 app 交给你以后"                 # 给他看的一律这么写:「等这一轮交还」会读成等他把题答完交回去
LANDS = {True: "马上换上", False: f"要{AFTER_ROUND}才换上", None: "还说不准能不能马上换上"}        # Board.lands 写给他看的(_after_his_ok)
# 客服每次打开,登记完先贴给他的,不等查完原因(introduced);字句是他 2026-12-24 看过原文定的,annotation-support 说明「不归这里的」改了,这里跟着核
INTRO = f"""**工具的事在这里说**：怎么用、为什么这样、哪里不对，都行。说不出具体哪里不顺，就说「从头看一遍」，会有{NAME}去翻你标注时的对话来找。

**在别处也能报：**
- **标注对话里顺口说**：它记下，转到这里。
- **{NAME}里看图时想起的**：直接说，它记下就改。
- **别的对话里聊着发现的**：在那里打 `/{DESK_SKILL}`，就带过来，不用重说。

**修不修**：想修就说「修」；只修其中几件，照维修看板上每件前面的号说，如「修 61、63」。同一处还有话没说完、或还没想清楚要改成什么样，才先攒着。改好了弹提醒，去「{NAME}」看图，你回「好」才换上。

**不在这里说的：**
- 股票走势（这天该不该买、平台到哪天结束），和这一轮怎么标（反馈挂哪个 node、题还要不要答）：回标注对话，app 是它改的。
- 客服或维修窗口坏了用不了，或想讨论报修这套办法该怎么设计：另开一个普通对话谈。"""
DESK_QUIET = dt.timedelta(minutes=3)       # 转给客服安排的,客服闲着、过了这么久还没安排,就请他去说一声(待验证)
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


def is_desk(main: Path, session: Optional[str]) -> bool:
    """这段对话就是现在的客服:登记过,也没有别的客服开着。"""
    return registered_as(main, session) == tb.DESK and desk_of(main, agents() or {}) in (None, session)


def desk_of(main: Path, running: dict) -> Optional[str]:
    """开着的客服(对话编号),没有为 None;他把关掉的旧客服又接着开、同时有两个的,取后登记的。"""
    known = _known(main, tb.DESK)
    return max((s for s in known if s in running), key=lambda s: known[s].get("at", ""), default=None)


def introduced(main: Path, session: str, running: dict) -> bool:
    """这次打开以后,INTRO 已经贴给他了:压缩过、重读说明以后重跑 desk 的不再贴。看对话记录里会话这次开起来以后说过的话(查不到几时开的,从登记那刻算起);
    分不准的当成没贴——多贴一次不碍事,漏了他就不知道。"""
    since, head = _opened(running.get(session, ())) or _known(main, tb.DESK).get(session, {}).get("at", ""), INTRO.partition("：")[0]
    return bool(since) and any(d.get("type") == "assistant" and d.get("timestamp", "") >= since and head in _text(d) for d in _records(transcript_of(session)))


def talked_before(session: str) -> bool:
    """打客服的命令以前,这段对话里已经聊过:可能有聊出来、还没记的毛病。"""
    said = before = False
    for d in _records(transcript_of(session)):
        if d.get("type") == "user" and f"<command-name>/{DESK_SKILL}" in _text(d):
            before = said
        said = said or d.get("type") == "assistant" and bool(_text(d).strip())
    return before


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
        if _at(e) not in (None, self.machine):
            return ELSEWHERE
        if not w:
            return None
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

    def session_of(self, to: str) -> Optional[str]:
        """place 说的去处是哪段对话(编号);没开着的客服、认不出的调度窗口为 None。"""
        return self.desk if to == tb.DESK else self.dispatcher if to == BIG else to

    def called(self, to: str) -> str:
        """place 说的去处现在叫什么。"""
        session, plain = self.session_of(to), {tb.DESK: DESK_NAME, BIG: BIG}.get(to, NAME)
        return name_of(session, self.running or self.live, plain) if session else plain

    def began(self, e: dict) -> Optional[str]:
        """现在这一步从几时起(tool_bugs 的 window.since);没记为 None。正在改的,那个窗口后来关掉又开过,也算没记:中间停了多久不知道。"""
        since = e.get("window", {}).get("since")
        return None if since and not waits(e) and _opened(self.live.get(owner(e), ())) > since else since

    def in_talk(self, e: dict) -> bool:
        """在一个没登记的对话手上、那边停着(没标在等他看、等他定,也不是先放着的):他不回那边,就没有人动它。"""
        return "aside" not in e and self.state(e) == WAITING and owner(e) not in self.windows and not waits(e)

    def boxed(self, session: str) -> bool:
        """这个对话正弹着选择框:发过去的话要等他点完才读得到。"""
        return _boxed(self.live.get(session, ()))

    def done(self, e: dict) -> str:
        """几时修好的(模块说明);没修好为空。"""
        return self.fixed.get(e["id"]) or _marked_fixed(e)

    def landed(self, e: dict) -> str:
        """几时换上的:标成修好的时刻;还没标、只看得到带编号的提交的,是提交的时刻。没换上为空。"""
        return _marked_fixed(e) or self.fixed.get(e["id"], "")

    def arranging(self, e: dict) -> bool:
        """等客服安排、还没有人在做(模块说明):归着一个窗口也算,那是先放下以前归的,谁接手就把 to_desk 去掉。没查到客服开没开着的也算:这时谁都不该
        把它交出去。"""
        return ("to_desk" in e and "aside" not in e and self.state(e) not in (ELSEWHERE, SPLIT)
                and (self.running is None or self.desk is not None))

    @property
    def loose(self) -> list[dict]:
        """断了的(模块说明)。"""
        return [e for e in self.left if _he_knows(e) and "aside" not in e
                and self.state(e) in (None, CLOSED, STOPPED) and not self.arranging(e)]

    def free(self) -> list[dict]:
        """维修窗口该顺手认下的(模块说明):他说了修、又从没归过谁的(比如上次没弹成的)。"""
        return [e for e in self.loose if self.state(e) is None]

    @cached_property
    def doing(self) -> Optional[str]:
        """这台的调度窗口在做什么(dispatching);没有活着的为 None。"""
        return dispatching(self.main, self.running) if self.main else None

    @cached_property
    def desk(self) -> Optional[str]:
        """这台开着的客服(desk_of)。"""
        return desk_of(self.main, self.running) if self.main and self.running else None

    @property
    def desk_boxed(self) -> bool:
        """开着的客服正弹着选择框:发过去的话要等他点完才读得到。"""
        return bool(self.desk) and _boxed(self.running[self.desk])

    @cached_property
    def dispatcher(self) -> Optional[str]:
        """这台的调度窗口是哪段对话(编号);没有活着的、认不出是哪段的为 None。"""
        return next(iter(dispatchers(self.main, self.running)), None) if self.main else None

    def big_asks(self, e: dict) -> int:
        """这个大件有几处停下来等他定(实施目录 questions/ 里开着的)。"""
        files = (self.main / e["tickets"]["dir"] / "questions").glob("Q*.md")
        return sum(_head(f).get("Status") == "open" for f in files)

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
        """这个窗口手上还没修完的,他说先不修的、等客服重新安排的不算。"""
        return [e for e in self.left if owner(e) == session and e["window"]["machine"] == self.machine and "aside" not in e
                and not self.arranging(e)]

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
        names = dict.fromkeys([*map(self._from_root, _FILE.findall(e.get("context") or "")), *self._changed.get(e["id"], ())])
        return [n for n in names if not any(x.endswith(f"/{n}") for x in names)]

    def _from_root(self, name: str) -> str:
        """查原因时写的路径,换成从仓库根写起的:主目录的、某个副本里的绝对路径,开头带 ./ 的。"""
        return re.sub(r"^\.claude/worktrees/[^/]+/", "", name.removeprefix(f"{self.main}/")).removeprefix("./")

    @cached_property
    def _tracked(self) -> list[str]:
        return _git(self.main, "-c", "core.quotepath=off", "ls-files").splitlines() if self.main else []

    def _outside(self, name: str) -> Optional[bool]:
        """一个文件是不是页面以外的。查原因时常只写文件名:照主目录里有的那几个认,页面里外都有、一个也找不到的为 None。"""
        if name.startswith(PAGE_DIR) or name == PAGE_TESTS:
            return False
        sides = {outside_page(f) for f in self._tracked if f == name or f.endswith(f"/{name}")}
        if sides:
            return sides.pop() if len(sides) == 1 else None
        top = name.partition("/")[0] + "/"                # 要新建的:写全了路径才认得出;顶层目录 git 不管的是数据、或在仓库外面
        return True if "/" in name and any(f.startswith(top) for f in self._tracked) else None

    def lands(self, e: dict) -> Optional[bool]:
        """改好以后能不能马上换上(预计,模块说明):能;不能,要等开着的这一轮交还;说不准(还没写要动哪些文件)为 None。"""
        if not self.in_round:
            return True
        sides = {self._outside(f) for f in self.files(e)} or {None}
        return False if True in sides else None if None in sides else True

    @cached_property
    def halted(self) -> list[dict]:
        """停着的大件:在这台做、没做完,现在没有调度窗口在做它。认不出那个窗口在做什么的,不说停着。"""
        es = [e for e in self.left if self.state(e) == SPLIT and "aside" not in e and e["tickets"]["machine"] == self.machine]
        return [e for e in es if self.doing is None or self.doing and e["tickets"]["dir"] not in self.doing]


def outside_page(f: str) -> bool:
    """页面以外的(规则、脚本、后端):开着一轮时换上,前后半轮就不是一套,要等交还。"""
    return not f.startswith(PAGE_DIR) and f != PAGE_TESTS


def _marked_fixed(e: dict) -> str:
    """几时标成修好的;现在没标成修好为空。标好以后再补的备注也记在 history 里,不能看最后一笔。"""
    marked = ""
    for h in reversed(e["history"]):
        if h["status"] != tb.FIXED:
            break
        marked = h["at"]
    return marked


def _opened(rows: Iterable[dict]) -> str:
    """一段对话(agents 的几行)这次是几时开起来的;查不到为空。"""
    return next((tb._iso(dt.datetime.fromtimestamp(r["startedAt"] / 1000, dt.timezone.utc)) for r in rows if r.get("startedAt")), "")


def _boxed(rows: Iterable[dict]) -> bool:
    """这段对话(agents 的几行)正弹着选择框。"""
    return {r.get("status") for r in rows} == {"waiting"}


def owner(e: dict) -> Optional[str]:
    """这一条归哪个维修窗口(对话编号);没归过为 None。"""
    return e.get("window", {}).get("session")


def _at(e: dict) -> Optional[str]:
    """这一条在哪台机器上:转给了那台的客服,或归那台的窗口;都没有为 None。"""
    return e.get("to_desk", e.get("window", {})).get("machine")


def waits(e: dict) -> Optional[str]:
    """这一条在窗口里等什么(tool_bugs.WAITS);在改、没归过为 None。"""
    return e.get("window", {}).get("waits")


def being_fixed(e: dict) -> bool:
    """维修窗口记了正在改它(tool_bugs 的 window.since)。"""
    return "since" in e.get("window", {}) and not waits(e)


def aside_why(e: dict) -> str:
    """先不修的缘由(tool_bugs 的 aside);没写、没有先不修为空。"""
    return e.get("aside", "").partition(" ")[2]


def _he_knows(e: dict) -> bool:
    """他知道的:他说的,和别的来源里三个选项摆给过他的;先不修、断了只对这些说得上。"""
    return e["source"] == tb.SAID or "offered" in e


def look(rounds_dir: Path, repo: Callable[[], Path], machine: str, running: Optional[dict] = None) -> Board:
    """现在的 Board。repo 给认生效看的仓库(主目录),清单空着时不问。running 是现在活着的对话(agents 的结果),不给就自己查:
    没有哪条归过这台的窗口、转给过客服时不查,没查成当成一个都没开——只读的打印照常;要据此开窗、认领的,先查好再给。"""
    reading = tb.read(rounds_dir)
    entries, main, fixed, tickets = reading.entries, None, {}, {}
    mine = {e["window"]["session"] for e in entries if e.get("window", {}).get("machine") == machine}
    if running is None and (mine or any("to_desk" in e for e in entries)):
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
        return max(known[s].get("at", ""), _opened(live[s]))
    seats = sorted(windows & live.keys(), key=since)
    return Board(machine, entries, [e for e in tb.open_entries(entries) if e["id"] not in fixed], fixed, live,
                 bool(open_now(rounds_dir)), reading.unreadable, main, tickets, windows, seats, running)


def tickets_of(main: Path, folder: str) -> tuple[tuple[int, int], str]:
    """实施目录里的票做到哪了:((要做的张数, 做完的张数), 最近一次改票的时刻)。标成 wontfix 的不算要做的;目录不在就是一张也没有。"""
    todo, done, at = 0, 0, 0.0
    for f in (main / folder / "issues").glob("[0-9]*-*.md"):
        head = _head(f)
        at = max(at, f.stat().st_mtime)
        if head.get("Status") != "wontfix":
            todo, done = todo + 1, done + (head.get("Progress") == "done")
    return (todo, done), tb._iso(dt.datetime.fromtimestamp(at, dt.timezone.utc))


def _head(f: Path) -> dict[str, str]:
    """一张票、一个问题开头的 Status、Progress。"""
    return dict(_TICKET_FIELD.findall(f.read_text(encoding="utf-8").partition("\n## ")[0].replace("**", "")))


def _dispatchers(main: Path, running: Optional[dict]) -> list[Optional[str]]:
    """这台活着的调度窗口的对话编号:登记过的只印得出编号的开头(后面带 *),没写编号的为 None。running 给了,刚弹出来、还没登记的也认。"""
    shown = subprocess.run([sys.executable, str(Path(TICKET_LOCK).expanduser()), "-C", str(main), "dispatcher", "show"],
                           capture_output=True, text=True).stdout
    alive = re.match(r"进程 \d+(?:，会话 (\w+))?（(?:在跑|本进程)）", shown)
    sessions = [f"{alive[1]}*" if alive[1] else None] if alive else []           # 只印编号的开头
    return sessions + [s for s, rows in (running or {}).items() if any(r.get("name") == BIG for r in rows)]


def dispatchers(main: Path, running: Optional[dict]) -> list[str]:
    """running(agents 的结果)里哪几段对话是这台活着的调度窗口;登记里没写是哪段的认不出。"""
    found = [x.rstrip("*") for x in _dispatchers(main, running) if x]
    return [s for x in found for s in running or {} if s and s.startswith(x)]


def dispatching(main: Path, running: Optional[dict] = None) -> Optional[str]:
    """这台活着的调度窗口在做什么:它最近一次 /parallel-tickets 后面带的话(写着实施目录),认不出为空串;没有活着的(没装
    parallel-tickets 也算)为 None。running(agents 的结果)给了,刚弹出来、还没登记成调度的也认。"""
    sessions = _dispatchers(main, running)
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
    """一条是哪件:短编号,记的是哪件事(没写就用原话)。"""
    return f"{_no(e)} {_noted(e) if e['summary'] else f'「{_noted(e)}」'}".strip()


def named(e: dict) -> str:
    """给他看的话里点到一件毛病:加引号。记的多是坏样子(「拨不到 1-31」),直接接在「换上了」「在改」后面会读成现在的样子、或在问他。"""
    return f"{_no(e)}「{_noted(e).translate({ord('「'): '『', ord('」'): '』'})}」"


def _no(e: dict) -> str:
    """写在一件前面的短编号。看板上也是它(fix_jump.page):他照着说「修 63」。"""
    return f"#{e['no']}"


def _noted(e: dict) -> str:
    """记的是哪件事:那句话,没写就用原话。"""
    return " ".join((e["summary"] or tb.clip(e["quotes"][0]["text"])).split()).rstrip("。")


def piled(b: Board) -> list[dict]:
    """他攒着的(模块说明):没说要修,或说了修又改口先攒着;写了缘由的(去单独谈了、等别的)、拆过票的不算。"""
    return [e for e in b.left if _he_knows(e) and "aside" in e and not (aside_why(e) or "tickets" in e)]


def unoffered(b: Board) -> list[dict]:
    """还没问过他修不修的(模块说明):攒着、三个选项没摆给过他的,和脚本数出来的、挪出这一轮的里没归过谁、也没问过的。"""
    found = [e for e in b.left if e["source"] in (tb.MOVED_OUT, tb.COUNTED) and not {"window", "tickets", "offered"} & e.keys()]
    return [e for e in piled(b) if "offered" not in e] + found


def _short(pile: list[dict]) -> str:
    """攒着的几件各写几个字,最多列三件。"""
    return "、".join(f"{_no(x)}「{tb.clip(_noted(x), 20)}」" for x in pile[:3]) + (" 等" if len(pile) > 3 else "")


def swap_words(b: Board, es: list[dict], pile: list[dict]) -> str:
    """「现在修」那一项末尾:改好、他看图点过头以后,能不能马上换上(Board.lands)。都一样的只写一句,不一样的各写各的;都说不准的只说这个。es、pile 同
    choice_lines。"""
    groups: dict[Optional[bool], tuple[list[str], list[dict]]] = {}
    for e in es:
        groups.setdefault(b.lands(e), ([], []))[0].append(_no(e))
    for e in pile:
        groups.setdefault(b.lands(e), ([], []))[1].append(e)
    if groups.keys() == {None}:
        return LANDS[None]

    def who(numbers: list[str], old: list[dict]) -> str:
        new = "、".join(numbers) + " " if len(es) > 1 else "这件"
        return "和".join([new] * bool(numbers) + [f"攒着的{_short(old)}"] * bool(old))
    return _after_his_ok("改好了请你看图", {k: who(*g) for k, g in groups.items()})


def _after_his_ok(look_at: str, who: dict[Optional[bool], str]) -> str:
    """请他看图以后会怎样:who 是 Board.lands 的每一种各是哪几件。少了「你回「好」后」,会读成改好它自己就换了。"""
    if who.keys() == {None}:
        return f"{look_at}；{LANDS[None]}"
    each = "；".join(f"{who[k] if len(who) > 1 else ''}{LANDS[k]}" for k in LANDS if k in who)
    return f"{look_at}，你回「好」后，{each}"


def lands_words(b: Board, es: list[dict]) -> str:
    """客服交出去以后告诉他的那半句,代替 LATER:这几件改好了会怎样、能不能马上换上(Board.lands)。都一样的只写一句,不一样的各带名字。"""
    groups: dict[Optional[bool], list[str]] = {}
    for e in es:
        groups.setdefault(b.lands(e), []).append(named(e))
    return _after_his_ok(LATER.partition("，你回")[0], {k: "".join(names) for k, names in groups.items()})


def choice_lines(es: list[dict], pile: list[dict], swap: str = "") -> str:
    """记下之后问他的三选一(模块说明):es 是要问的,几件时他能照短编号只点其中几件;pile 是早先攒着、问过的几件;swap 是改好了能不能马上
    换上(swap_words),没查成的不写。两个选项里写着选的依据,字句是他 2026-12-24 看过原文定的:不分走到哪一步,想修就修。"""
    more = _short(pile)
    first = f"**现在修（一般选这个），攒着的 {len(pile)} 件也一起**（{more}）" if pile else "**现在修（一般选这个）**"
    if len(es) == 1:
        head, fix, drop = f"📝 **记下了，还没修**：{what(es[0])}", "交给维修窗口去改，你接着标" + ("；只修这件，回「只修这件」" if pile else ""), ""
    else:
        head = "\n".join([f"📝 **记下了 {len(es)} 件，还没修**：", *(f"- {what(e)}" for e in es), ""])
        one = es[0]["no"]
        fix, drop = f"都交给维修窗口去改，你接着标；只修其中几件，回「修 {one}」这样", f"；只撤其中几件，回「撤 {one}」这样"
    fix += f"。{swap}" if swap else ""
    return (f"{head}\n1. {first}：{fix}\n2. **先攒着**：同一处还有话没说完，或还没想清楚要改成什么样时选它；等你说「一起修」才修（不回就是攒着）\n3. **撤销**：不记了{drop}")


def noted_line(e: dict, manual: Optional[str] = None, *, to: str = NAME, new: bool = False, boxed: bool = False, pile: int = 0, later: str = LATER) -> str:
    """记下之后给他看的那一行。manual 是没交成时要他做的一句(fix_launch.deliver);None 就是交过去了:to 是那个窗口的名字,new 是刚弹出来
    的,boxed 是它正弹着选择框;pile 是另外攒着、没一起交的几件;later 是改好了会怎样,客服交的换成 lands_words。"""
    text = what(e)
    text += "" if text[-1] in "？！?!" else "。"
    if manual is None:
        if boxed:
            return f"📝 **记下了，已经交给「{to}」，但它正弹着一个框等你**：{text}去那边点完，它马上开始这件。记错了说一声。"
        given = f"新开了「{to}」，已经交给它" if new else f"已经交给「{to}」"
        others = f"攒着的 {pile} 件没一起交，要修就说「一起修」。" if pile else ""
        return f"📝 **记下了，{given}**：{text}你接着标，改好了{later}。{others}记错了说一声。"
    return f"📝 **记下了，但窗口没弹出来**：{text}{manual}"


def kept_line(e: dict, desk: Optional[str], *, unsure: bool = False) -> str:
    """标注对话记下、没说要修的,给他看的那一行:修不修由客服问他。desk 是开着的客服现在叫什么,没开着为 None;unsure 是没查到开没开着。"""
    pops = f"有空时在这里打 `/{DESK_SKILL}` 就弹出来（弹不出来的，粘贴它给你的那行命令）"         # 刚弹过没弹成的,看到的也是这句
    asks = (f"「{desk}」窗口会查出原因，在那边问你修不修，有空再过去看。你接着标。" if desk else
            (f"「{DESK_NAME}」会查出原因、问你修不修；没查到它现在开没开着，没开着的话，{pops}。" if unsure else
             f"「{DESK_NAME}」没开着，{pops}，它会查出原因、问你修不修。") + "你接着标；想现在就修，在这里说「修」。")
    text = what(e)
    return f"📝 **记下了，还没修**：{text}{'' if text[-1] in '？！?!' else '。'}{asks}"


def routed_words(desk: str, boxed: bool) -> str:
    """标注对话里说了修、转给客服(desk 是它现在叫什么)以后会怎样,给他看的一句;boxed 是它正弹着选择框。"""
    return ("它查出原因就安排去修，不用再说一遍「修」" + (f"（「{desk}」正弹着一个框等你，点完它才看得到这件）" if boxed else ""))


def routed_line(e: dict, desk: str, boxed: bool) -> str:
    """标注对话记下、他说了修的,转给客服以后给他看的那一行;参数同 routed_words。"""
    text = what(e)
    return f"📝 **记下了，已经转给「{desk}」**：{text}{'' if text[-1] in '？！?!' else '。'}{routed_words(desk, boxed)}。你接着标。记错了说一声。"


def carried_line(b: Board, ask: list[dict], fix: list[dict], given: list[dict], desk: Optional[str], *, manual: str = "", twice: bool = False) -> str:
    """普通对话里聊出来的几件转给客服以后,给他看的一段,每件写它到哪了:ask 没说修的,fix 等客服安排的,given 说了修、客服没开着就直接往外交的(没交成的在
    b.loose 里,manual 是要他做的一句)。desk 是开着的客服现在叫什么,没有为 None;twice 是它开着两处、发不了消息。"""
    def how(e: dict) -> str:
        if e in ask:
            return "它查出原因，在那边问你修不修" if desk else f"还没修，等「{DESK_NAME}」查出原因、问你修不修"
        if e in fix:
            return "你说了修，它查出原因就安排去修，不再问你" if desk else f"你说了修，等「{DESK_NAME}」安排"
        if e in b.loose:
            return "你说了修，还没交成"
        return f"你说了修，已经交给「{b.where(e)}」，{'它正弹着一个框等你，点完它才开始' if b.boxed(owner(e)) else f'改好了{LATER}'}"
    each = "\n".join(f"- {named(e)}：{how(e)}" for e in [*fix, *given, *ask])
    if desk and (ask or fix):
        head, tail = f"转给「{desk}」了", f"它会先读这段对话（关掉了也读得到），不用重说。接下来在「{desk}」窗口说，这个对话可以关掉。" + (
            "它开着两处，发不了消息，你去那边说句话它才看得到。" if twice else "那边正弹着一个框等你，点完它才看得到。" if b.desk_boxed else "")
    else:
        closed = f"没查到「{DESK_NAME}」开没开着" if b.running is None else f"「{DESK_NAME}」这会儿没开着"
        head, tail = "记下了", manual + (f"{closed}，有空时打 `/{DESK_SKILL}`，接着跟它说，不用重说。" if ask or fix else "" if manual else "这个对话可以关掉。")
    return f"📝 **{head}**：\n{each}\n{tail}"


def _listed(texts: list[str]) -> str:
    """几件并成一句:多于一件时编号(每件自己常带分号)。"""
    return texts[0] if len(texts) == 1 else "；".join(f"{i}）{x}" for i, x in enumerate(texts, 1))


def _split_words(b: Board, e: dict) -> str:
    """大件的票做到哪了。"""
    (todo, done), t = b.tickets[e["id"]], e["tickets"]
    where = (f"在 {t['machine']} 上做" if t["machine"] != b.machine else "停着" if e in b.halted else
             f"在「{BIG}」窗口做" if b.doing else "等开着的那个调度窗口做完")                    # 认不出它在做哪一套
    return f"拆成 {todo} 张票，做完 {done} 张，{where}" if todo else f"没有要做的票（都标了 wontfix，或 {t['dir']} 不在这台）"


def _on(b: Board, e: dict) -> str:
    """在另一台机器的窗口手上的,写明是哪台:不写,他会在这台上找那个窗口。"""
    return f"（在 {_at(e)} 上）" if b.state(e) == ELSEWHERE else ""


def resume_lines(b: Board) -> list[str]:
    """停着的大件(模块说明),会话该怎么说、他应了跑什么。"""
    return [f"停着的，跟他带一句「{named(e)}{_split_words(b, e)}；要接着做，在这里说一声。」，他说接着做：{DISPATCH} {e['id']}" for e in b.halted]


def _state_words(b: Board, e: dict) -> str:
    """这一条轮到谁动、停在哪一步(place)。"""
    p = place(b, e)
    return f"（{PLACES[p.kind][1]}{f'，在「{b.called(p.to)}」' if p.to not in (None, tb.DESK) else ''}：{p.why}）"


def known_line(b: Board, e: dict) -> str:
    """他又说到早就记过的一件时,给他看的那一行:单独成行、📝 打头,和刚记下的(noted_line)差在「早就」两个字,他看得出它记着、又不是新记了一件。
    等他开口才修的,写明怎么开口。记的事加引号(named):有的写坏样子、有的写修好以后的样子,直接接在「还没修」后面会读成现在就这样。"""
    kind = place(b, e).kind
    idle = kind in ("piled", "unasked", "later")
    now = "还没修" if idle else {"review": "改好了，等你看过再换上", "agreed": "还没换上"}.get(kind, "还没修好")
    return f"📝 **早就记下了，{now}**：记的是{named(e)}{_state_words(b, e)}{'。要修就说「修」' if idle and 'tickets' not in e else ''}"


def _rows(b: Board, entries: Iterable[dict], *, known: bool = False) -> list[str]:
    """每件一行给会话看;known 为真时末尾是能原样贴给他的那一行(known_line)。"""
    return [f"- {e['id']} | {e['source']} | {e['round']} · {e['step']} | {known_line(b, e) if known else what(e) + _state_words(b, e)}" for e in entries]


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


def list_lines(b: Board, *, kind: str, board: str = "") -> list[str]:
    """`tool_bug.py list --open` 打印的几段:没修的各到哪了、刚修好的;在客服里没修的按轮到谁动分好(by_turn),另有维修窗口各怎样,在标注对话里另有
    记一条的那行命令。kind 是跑它的对话是哪一种(kind_of),board 是维修看板的地址(客服里才用)。"""
    if kind == tb.DESK and b.left:
        out = [f"没修的 {len(b.left)} 条，按轮到谁动分：", *(
            ln for g, rows in by_turn(b).items() if g != LANDED and rows for ln in [f"{GROUPS[g]} {len(rows)} 件：", *_rows(b, [e for e, _ in rows], known=True)])]
        out.append(f"他问到哪了，照这几组答，末尾带一句：一眼看全的在维修看板 {board}（标注页面开着才打得开）")
    else:
        out = [f"没修的 {len(b.left)} 条", *_rows(b, b.left, known=kind != tb.REPAIR)]
    if b.left and kind != tb.REPAIR:
        out.append(f"他说的就是其中哪条的（说号的照 # 后面的数认；命令里也认这个号，只写 {b.left[0]['no']} 这样的数字，带着 # 会被当成注释丢掉）：不另记，{PASTE_KNOWN}。只问记了几件、到哪了的，不贴 📝 那行（括号里的「你」指他）")
    if b.left and kind == tb.MARKING:
        pile = f"；说「一起修」的是攒着的：{' '.join(e['id'] for e in piled(b))}" if piled(b) else ""
        out.append(f"他说了修的才交：{OPEN} <编号>{pile}。没说的不问，由客服问他")
    elif b.left and kind != tb.REPAIR:
        if new := unoffered(b) if kind == tb.DESK else []:
            out.append(f"还没问过他修不修的 {len(new)} 条（{' '.join(e['id'] for e in new)}）：先查原因、写进记录，再跑 {BUG} offer 一次摆给他（他在聊别的，等聊完）；他这次说到的就是其中的，只贴 offer 打印的，不再贴「早就记下了」那行")
        if kind == tb.DESK and (told_fix := [e for e in b.left if b.arranging(e)]):
            out.append(f"他在别的对话里说了修、等你安排的 {len(told_fix)} 条：照说明「别的对话发来消息」查完、分好就交，不问他：{OPEN} {' '.join(e['id'] for e in told_fix)} --arranged")
        if idle := b.free() if b.running is None else b.loose:       # 没查到开着哪些窗口的:归过谁的说不准
            out.append(f"没人在修的，现在就交过去（各回原来的窗口）：{OPEN} {' '.join(e['id'] for e in idle)}")
        if pile := [e for e in piled(b) if e not in new]:
            out.append(f"攒着的，他说修、一起修：{OPEN} {' '.join(e['id'] for e in pile)}（他只要其中几件的，只写那几件）")
        if any("aside" in e and e not in pile and e not in new for e in b.left):
            out.append(f"别的先不修的，他应了、或直接说要改：{OPEN} <编号>")
    if kind != tb.MARKING:
        out += resume_lines(b)
    if kind == tb.DESK:
        out += window_lines(b)
    out += recent_lines(b)
    return out + ([f"都不是、没记过的，现在就记（原因由客服去代码里查）：{SAY}"] if kind == tb.MARKING else [])


def recent_lines(b: Board) -> list[str]:
    """刚修好的几件:他没刷新页面时,看到的还是旧样子。没有为空。"""
    since = tb._iso(dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=RECENT_DAYS))
    done = [e for e in b.entries if b.done(e) > since]
    return [f"{RECENT_DAYS} 天内修好的 {len(done)} 条（他还看到旧样子，就请他刷新页面；刷新了还是旧的，多半是这台没更新代码）",
            *(f"- {e['id']} | {tb.clip(what(e), 60)}" for e in done)] if done else []


def carry_lines(b: Board, desk: str) -> list[str]:
    """客服(desk 是它现在叫什么)在别处开着、又没有别的活的对话里打了它的命令:叫会话把这段对话里聊出来的毛病转过去(模块说明)。"""
    out = [f"没登记：客服已经开着一个（「{desk}」窗口），这个对话不当客服。annotation-support 的说明别的都不照做，只把这段对话里聊出来的工具毛病转给它，他不用过去重说：",
           "- 他说哪里不对、想让它变的，和聊着聊着查出来确实坏了的，一件记一条（分不清的也算）。只问了怎么用、为什么这样的，不记",
           f"- 记一条：{CARRY}（原话照抄，几句就给几次 --quote；他说了「修」「改掉」的加 --fix）",
           "- 不止一件的，先都记完；只有最后一次打印的才贴给他、发给客服，前面几件都在里面"]
    if b.left:
        out += [f"- 清单里早有的不另记，{PASTE_KNOWN}；还没在修、他在这里说了「修」「改掉」的，跑 {OPEN} <编号> --to-desk：",
                *(f"  {ln}" for ln in _rows(b, b.left, known=True))]
    if recent := recent_lines(b):
        out += [f"- 刚修好的也不另记。{recent[0]}：", *(f"  {ln}" for ln in recent[1:])]
    return [*out, f"没有要转的，什么都不记，告诉他：客服在「{desk}」窗口，工具的事到那边说，这个对话可以关掉",
            "以后他在这里又说到工具毛病，也照这样转"]


def repair_lines(b: Board) -> list[str]:
    """改标注工具之前给会话看的:清单里没修的各是哪条,和提交说明怎么写才算销了账。"""
    big = [e for e in b.left if b.state(e) == SPLIT and "aside" not in e]
    small = [e for e in b.left if e not in big]
    out = [f"清单里还没修的 {len(small)} 条：", *_rows(b, small),
           f"改的是其中哪条，提交说明里单独一行写 `{tb.TRAILER_KEY}: <编号>`（开头那个长的，#63 这样的不认），几条就写几行，合进来就自动算修好"] if small else []
    return out + ([f"拆成票在做的 {len(big)} 条，提交不写编号，票都做完了自动算修好：", *_rows(b, big)] if big else [])


# ---------------------------------------------------------------- 轮到谁动

@dataclass(frozen=True)
class Place:
    """一件现在的状态(PLACES 的键)、为什么停在这一步(写给他看的一句)、去哪个窗口:一段对话的编号,或 tb.DESK(客服)、BIG(调度窗口);没有要去的
    为 None。"""
    kind: str
    why: str
    to: Optional[str] = None


def place(b: Board, e: dict) -> Place:
    """这一件现在轮到谁动(模块说明)。b.left 里的每一件恰好有一种;不在里面的当已经换上。"""
    s, w, on, since = b.state(e), waits(e), owner(e), b.began(e)
    if e not in b.left:
        return Place("landed", f"{_when(b.landed(e))}换上，刷新标注页面就是新的")
    here = f"「{b.called(on)}」" if on else ""
    unsure = s == CLOSED and b.running is None                    # 没查到开着哪些对话,不等于关了
    nobody = s in (None, STOPPED) or s == CLOSED and not unsure
    # 还没征得他同意:没人在动的才说得上,已经有窗口在改的照它到哪一步说
    if e in unoffered(b) or not (_he_knows(e) or w or "tickets" in e) and ("aside" in e or nobody):
        return Place("unasked", _noted_how(e), tb.DESK)
    if "aside" in e:
        if e in piled(b):
            return Place("piled", f"{_when(e['aside'].split()[0], day=True)}起先攒着", tb.DESK)
        return Place("later", f"因为{why}" if (why := aside_why(e)) else "你说过先不修", tb.DESK)
    if s == SPLIT:
        return _place_big(b, e)
    if s == ELSEWHERE and "to_desk" in e:
        return Place("away", f"转给了 {_at(e)} 上的客服，等它安排")
    if b.arranging(e):
        desk = f"「{b.called(tb.DESK)}」"
        if b.running is None:
            return Place("unsure", f"你说了修，转给了{desk}；没查到它开没开着", tb.DESK)
        if b.desk_boxed:
            return Place("dialog", f"{desk}弹着一个框，你点完它才安排这件", tb.DESK)
        if (not any(r.get("status") == "busy" for r in b.running[b.desk])
                and dt.datetime.now(dt.timezone.utc) - dt.datetime.fromisoformat(e["to_desk"]["at"]) > DESK_QUIET):
            return Place("stalled", f"转给{desk}后没动静，去那边随便说一句，它就接着安排", tb.DESK)
        return Place("arranging", f"你说了修，{_when(e['to_desk']['at'])}转给了它，它查出原因就交给维修窗口", tb.DESK)
    if w in (tb.LOOK, tb.ANSWER) and not nobody:
        kind, plain = ("review", "改好了，等你看图") if w == tb.LOOK else ("decide", "有几种改法，等你选")
        return Place(kind, (_for("等了", since) or plain) + (f"，在 {e['window']['machine']} 上" if s == ELSEWHERE else ""), on)
    if s == ELSEWHERE:
        return Place("away", f"在 {e['window']['machine']} 上{'，你点过头了' if w == tb.OK else ''}")
    if nobody:
        return Place("stalled", f"{'原来修它的窗口关了' if s == CLOSED else f'{here}停住了' if on else '还没交到维修窗口'}，去「{b.called(tb.DESK)}」说一声接着修", tb.DESK)
    if w == tb.OK:
        rest = f"{AFTER_ROUND}换上" if b.in_round and e["window"].get("beyond") else "在等测试"
        return Place("agreed", f"{_when(since) if since else ''}你点过头，{rest}", on)
    if unsure:
        return Place("unsure", f"没查到{here}开没开着", on)
    if s == WAITING and b.boxed(on):
        return Place("dialog", "那边弹着一个框，你点完它才接着做", on)
    if b.in_talk(e):
        return Place("reply", "停在那个对话里，你回一句才接着做", on)
    if being_fixed(e):
        return Place("fixing", _for("修了", since) or "那个窗口关掉又开过，没记这次修了多久", on)
    if e["id"] in b._changed:
        return Place("fixing", "改过了，还没给你看", on)
    if now := [x for x in b.hands(on) if being_fixed(x)]:
        return Place("queued", f"排在「{tb.clip(title(now[0]), 10)}」{f'等 {len(now)} 件' if len(now) > 1 else ''}后面", on)
    return Place("unnoted", "那个窗口在忙，没记是哪件在修", on)


def _place_big(b: Board, e: dict) -> Place:
    """拆成票的大件轮到谁动。"""
    (todo, done), t = b.tickets[e["id"]], e["tickets"]
    how = f"{todo} 张票做完 {done} 张" if todo else "没有要做的票（都标了不做，或目录不在这台）"
    if t["machine"] != b.machine:
        return Place("away", f"在 {t['machine']} 上做，{how}")
    if e in b.halted:
        return Place("paused", how, tb.DESK)
    if n := b.big_asks(e):
        return Place("big_asks", f"有 {n} 处等你定，{how}", BIG)
    if b.dispatcher and b.dispatcher in b.running and _boxed(b.running[b.dispatcher]):
        return Place("big_asks", f"那边弹着一个框等你，{how}", BIG)
    return Place("big", how if b.doing else f"{how}；认不出开着的那个窗口做的是不是它", BIG)


def by_turn(b: Board) -> dict[str, list[tuple[dict, Place]]]:
    """维修看板的四组(GROUPS):没修完的每件恰好在一组,今天换上的另一组;一组里照 PLACES 的先后,同一种的照 b.left(他说的在前)。"""
    today = [e for e in b.entries if b.done(e) and _local(b.landed(e)).date() == dt.datetime.now().astimezone().date()]
    rows = [(e, place(b, e)) for e in [*b.left, *today]]
    kinds = list(PLACES)
    return {g: sorted((r for r in rows if PLACES[r[1].kind][0] == g), key=lambda r: kinds.index(r[1].kind)) for g in GROUPS}


def title(e: dict) -> str:
    """看板上写的那句:记的是哪件事,没写就写它说的事。"""
    return " ".join(((e["summary"] or "").strip() or told(e)).split())


def _noted_how(e: dict) -> str:
    """还没问过他的这一件是怎么记下的。"""
    if e["source"] == tb.SAID:
        return f"{_when(e['created'], day=True)}你说到的，没说要不要修"
    return {tb.COUNTED: "开轮时数出来的", tb.MOVED_OUT: "标注时自动记下的", tb.SPOTTED: "从对话记录里找出来的"}[e["source"]]


def _local(iso: str) -> dt.datetime:
    """记录里的时刻换成这台的钟。"""
    return dt.datetime.fromisoformat(iso).astimezone()


def _when(iso: str, *, day: bool = False) -> str:
    """几时,后面直接接话:今天的写几点几分(day 为真时写日子),昨天的写「昨天」,更早的写月日。"""
    at = _local(iso)
    ago = (dt.datetime.now().astimezone().date() - at.date()).days
    return f"{at:%m-%d} " if day or ago > 1 else "昨天" if ago == 1 else f"{at:%H:%M} "


def _for(did: str, since: Optional[str]) -> str:
    """did 了多久;没记几时起的为空。两台机器的钟有出入,算出来是负的当成刚刚。"""
    if not since:
        return ""
    mins = max(0, int((dt.datetime.now(dt.timezone.utc) - dt.datetime.fromisoformat(since)).total_seconds() // 60))
    if mins < 1:
        return f"{did}不到 1 分钟"
    if mins < 60:
        return f"{did} {mins} 分钟"
    return f"{did} {mins // 60} 小时" if mins < 24 * 60 else f"{did} {mins // (24 * 60)} 天"


def told(e: dict) -> str:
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
    """照旧开轮之后,他放下的事里要改的:(工具已经换上、他还没去弄的——说了照现在存的走,就此了结, 提过一次、不再提的)。"""
    held, _ = _to_settle(b)
    return [e["id"] for e in held if b.done(e)], [e["id"] for e in held if not b.done(e)]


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
        check += [f"- 这段对话里像在说工具毛病的话。是毛病、清单里却没有的，先补记（原话照抄，他因此放下的事写进 --held）：{SAY}",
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
            second = (f"直接开——{which}，要{AFTER_ROUND}才换得上" if rules else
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
