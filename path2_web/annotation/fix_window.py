"""另开窗口修标注工具的毛病:要现查现算的几样。只算、只拼给会话看的话,不拦、不写。

- 标注窗口:正在走 annotation-round 的对话。它只记毛病(tool_bug.py said),从不改工具。
- 维修窗口:调起 /annotation-fix 的对话,多半由 `.claude/skills/annotation-fix/scripts/window.py` 弹出来。一台机器最多一个,
  几处毛病在里面排队。哪条归它记在那一条的 window 字段(tool_bugs.py),按对话编号认:窗口关了再重开,进程号、收信地址
  都变,编号不变。活没活、是不是停着等他,每次现查 `claude agents --json`(agents);别的机器上的查不到,只报机器和时刻。

一眼看全(look → Board)
----------------------
清单命令、开轮前那一问、交还那句、改工具前看有没有开着的轮、开窗的脚本,都从这一份取,免得各认各的。
- left 还没修的:没修完(tool_bugs.open_entries),这台的代码里也没有带它编号的提交。只有这里认,列清单、数条数都用它。
- state(e):这一条归的窗口现在怎样(WORKING 还在做、WAITING 停着等他、CLOSED 关了、ELSEWHERE 在别的机器上、None 没归过)。
- lacking(e):标着修好、这台的代码里却没有,多半是另一台修的。本机自己标的不算:代码就在这台,只是提交没写编号。

推荐现在修还是先放着(noted_line)
--------------------------------
只看现在换不换得上:没有开着的轮,都推荐现在修;开着一轮,只改页面的(文件全在页面目录下)随时能合,推荐现在修,其余
推荐先放着——一轮走到一半换规矩,前后两半没法比。没写毛病在哪个文件的,当不是只改页面。

开轮前问一次(before_opening)
----------------------------
记开轮的那条命令写记号之前跑它:记了开轮,动规矩的修改就要等到交还才能合。要问的分几种情况(_kinds),推荐各不相同(_ASK);
问过的(raised)以后不再单独问,除非之后又交给过维修窗口、或那处修好了(他放下的事能弄了)。只问他说的那种(said):别的来源
写的是给修的人看的话。另有两样只给会话核、不给他看:没写编号的提交(可能就是修好了清单里哪条的)、这段对话里像在说
工具毛病的话(可能漏记了)。

手上的规矩旧没旧(stale_rules)
----------------------------
对话开着时 skill 的正文不会自己换新。对话记录里存着它调到的整份正文,拿来和主目录现在的 SKILL.md 比。取现在这条线上
最近的一次(从最后一条顺着 parentUuid 往上找):他回退掉的那次也留在文件里,按文件里最后一次算会错。
"""
from __future__ import annotations

import datetime as dt
import json
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable, Optional

from path2_web.annotation import tool_bugs as tb
from path2_web.annotation.tool_fixes import PAGE_DIR, PAGE_TESTS

NAME = "修标注工具"                       # 维修窗口的名字:他在窗口标题、手机的会话列表里按它找
_ROUND = ".claude/skills/annotation-round"
OPEN = "uv run python .claude/skills/annotation-fix/scripts/window.py open"
BUG = f"uv run python {_ROUND}/scripts/tool_bug.py"
STEP = f"uv run python {_ROUND}/scripts/round_step.py"
WORKING, WAITING, CLOSED, ELSEWHERE = "working", "waiting", "closed", "elsewhere"
RECENT_DAYS = 14                          # 「刚修好的」列多少天内的(待验证)
MAX_COMMITS, MAX_SAID = 10, 30            # 开轮前给会话核的提交、像漏记的话各最多几行(待验证)
_TOOL_PATHS = ("path2_web_ui/src", "path2_web", _ROUND)
_ABOUT_TOOL = re.compile(r"❓|要不要记|要记吗|工具的毛病|我就(修|改|一起改|删)")


# ---------------------------------------------------------------- 一眼看全

def agents() -> Optional[dict[str, list[dict]]]:
    """这台机器上活着的对话 {对话编号: `claude agents --json` 里它的几行}:同一段对话开着两个窗口时有两行。没查成为 None,和
    「一个都没开」分开:开窗的脚本当成没开,就会把开着的那个再开一遍。"""
    try:
        r = subprocess.run(["claude", "agents", "--json"], capture_output=True, text=True, timeout=10)
        rows = json.loads(r.stdout)
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return None
    out: dict[str, list[dict]] = {}
    for x in rows:
        out.setdefault(x.get("sessionId"), []).append(x)
    return out


@dataclass
class Board:
    """清单与维修窗口现在的样子(模块说明)。fixed 是这台的代码里修好的 {编号: 那个提交的时刻};live 是这台上活着的
    维修窗口 {对话编号: agents 的几行}。"""
    machine: str
    entries: list[dict]
    left: list[dict]
    fixed: dict[str, str]
    live: dict[str, list[dict]]

    def state(self, e: dict) -> Optional[str]:
        w = e.get("window")
        if not w:
            return None
        if w["machine"] != self.machine:
            return ELSEWHERE
        rows = self.live.get(w["session"])
        if not rows:
            return CLOSED
        return WORKING if any(r.get("status") == "busy" for r in rows) else WAITING

    def lacking(self, e: dict) -> bool:
        return (e["status"] == tb.FIXED and e["id"] not in self.fixed
                and e["history"][-1].get("machine") != self.machine)

    def is_window(self, session: Optional[str]) -> bool:
        """session 是不是一个维修窗口(有哪条归过它)。"""
        return bool(session) and any(e.get("window", {}).get("session") == session for e in self.entries)


def look(rounds_dir: Path, repo: Callable[[], Path], machine: str) -> Board:
    """现在的 Board。repo 给认生效看的仓库(主目录),清单空着时不问;没有哪条归过这台的窗口时不查活着的对话。"""
    entries = tb.read(rounds_dir).entries
    fixed = _fixed_at(repo(), {e["id"] for e in entries}) if entries else {}
    mine = {e["window"]["session"] for e in entries if e.get("window", {}).get("machine") == machine}
    live = {s: rows for s, rows in (agents() or {}).items() if s in mine} if mine else {}
    return Board(machine, entries, [e for e in tb.open_entries(entries) if e["id"] not in fixed], fixed, live)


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


def noted_line(e: dict, rounds_open: bool, in_window: bool = False) -> str:
    """记下之后给他看的那一行:记的是哪件事、推荐现在修还是先放着(模块说明)、怎么撤。在维修窗口里记的不推荐开窗口。"""
    files = e.get("files") or []
    now = not rounds_open or bool(files) and all(PAGE_DIR in f or f == PAGE_TESTS for f in files)
    if in_window:
        then = "记错了说「不算」。"
    elif now:
        then = "推荐现在修，回「修」就另开窗口改，你接着标；不回先放着，记错了说「不算」。"
    else:
        then = "推荐先放着，这一轮交还之前换不上，交还时我再提；一定要现在改就回「修」，记错了说「不算」。"
    text = what(e)
    return f"📝 **记下了**：{text}{'' if text[-1] in '？！?!' else '。'}{then}"


def _listed(texts: list[str]) -> str:
    """几件并成一句:多于一件时编号(每件自己常带分号)。"""
    return texts[0] if len(texts) == 1 else "；".join(f"{i}）{x}" for i, x in enumerate(texts, 1))


def _state_words(b: Board, e: dict) -> str:
    """这一条归的窗口现在怎样;没归过的为空。"""
    s = b.state(e)
    if s == ELSEWHERE:
        at = dt.datetime.fromisoformat(e["window"]["at"]).astimezone()
        return f"（在 {e['window']['machine']} 上修着，{at:%m-%d %H:%M} 开始）"
    return {None: "", CLOSED: "（修它的窗口关了，再回「修」接着改）", WORKING: "（维修窗口里还在做）",
            WAITING: "（维修窗口停着等他回话）"}[s]


def _rows(b: Board, entries: Iterable[dict]) -> list[str]:
    return [f"- {e['id']} | {e['source']} | {e['round']} · {e['step']} | {what(e)}{_state_words(b, e)}" for e in entries]


def list_lines(b: Board, *, in_window: bool, now: Optional[dt.datetime] = None) -> list[str]:
    """`tool_bug.py list --open` 打印的几段:没修的、在维修窗口里的、刚修好的。"""
    busy = [e for e in b.left if b.state(e) in (WORKING, WAITING, ELSEWHERE)]
    idle = [e for e in b.left if e not in busy]
    out = [f"没修的 {len(idle)} 条"] + _rows(b, idle)
    if idle and not in_window:
        out.append("他说的就是其中哪条的，把那条和「回『修』就另开窗口改」再跟他说一遍，不另记；他回了「修」，或本来就是叫你改："
                   f"{OPEN} <编号>")
    if busy:
        out += [f"在维修窗口里的 {len(busy)} 条"] + _rows(b, busy)
    since = tb._iso((now or dt.datetime.now(dt.timezone.utc)) - dt.timedelta(days=RECENT_DAYS))
    done = [e for e in b.entries if (b.fixed.get(e["id"]) or (e["history"][-1]["at"] if e["status"] == tb.FIXED else "")) > since]
    if done:
        out.append(f"{RECENT_DAYS} 天内修好的 {len(done)} 条（他还看到旧样子，就请他存好、刷新页面）")
        out += [f"- {e['id']} | {tb.clip(what(e), 60)}" + (f"（{e['history'][-1]['machine']} 上修的，这台的代码里还没有）" if b.lacking(e) else "")
                for e in done]
    return out


def repair_lines(b: Board) -> list[str]:
    """改标注工具之前给会话看的:清单里没修的各是哪条,和提交说明怎么写才算销了账。"""
    if not b.left:
        return []
    return [f"清单里还没修的 {len(b.left)} 条：", *_rows(b, b.left),
            f"改的是其中哪条，提交说明里单独一行写 `{tb.TRAILER_KEY}: <编号>`，几条就写几行，合进来就自动算修好"]


# ---------------------------------------------------------------- 开轮前问一次

BLOCKED, READY, LACKING, UNFIXED = "blocked", "ready", "lacking", "unfixed"
# 推荐谁,按这个先后取第一种有的(BLOCKED 排在 READY 前:他等着修的时候,能弄的那件可以先弄)。每种:推荐项、它的说明、另一项、
# 它的说明;说明里的 {ids}、{pattern} 换成编号、pattern,→ 后面是他选了之后会话跑什么
_GO = "→ 跑 " + STEP + " opened {pattern} --go"
_ASK = {
    BLOCKED: ("先修这一处再开", "另开窗口修，合好你弄完那件，回来说「新一轮」 → 跑 " + OPEN + " {ids}",
              "用绕法存好就开", "存好回来说「新一轮」（没有绕法的，这一项写「直接开——照现在存的走」" + _GO + "）"),
    READY: ("先弄好再开", "弄好回来说「新一轮」", "直接开", "照现在存的走，这几处以后开轮不再单独问 " + _GO),
    WAITING: ("先去回一句再开", f"「{NAME}」那个窗口，回完来说「新一轮」", "直接开", "动到流程的，等这一轮交还再合 " + _GO),
    LACKING: ("先更新代码再开", "那台推、这台拉，好了说「新一轮」", "直接开", "照这台现在的样子走一整轮 " + _GO),
    UNFIXED: ("直接开", "照现在的样子走这一轮，这几处不再单独问你，想改随时说「修」 " + _GO,
              "先修再开", "另开窗口修，合好你回来说「新一轮」 → 跑 " + OPEN + " {ids}"),
}


def _kinds(b: Board) -> dict[str, list[dict]]:
    """开轮前要跟他说的,按情况分;WORKING 是维修窗口还在做的,只提一句、不拦。"""
    out: dict[str, list[dict]] = {k: [] for k in (*_ASK, WORKING)}
    left = {e["id"] for e in b.left}
    for e in b.entries:
        if e["source"] != tb.SAID or e["status"] in (tb.UNFOUNDED, tb.DECLINED):
            continue
        fixed, s = b.fixed.get(e["id"], ""), b.state(e)
        if fixed or e["status"] == tb.FIXED and not b.lacking(e):
            kind = READY if e.get("held") else None
        elif b.lacking(e):
            kind = LACKING
        elif e["id"] not in left:
            kind = None
        elif s == WAITING:
            kind = WAITING
        elif e.get("held"):
            kind = BLOCKED
        else:
            kind = WORKING if s == WORKING else UNFIXED
        asked = e.get("raised", "")
        if kind and (kind == WORKING or not asked or max(fixed, e.get("window", {}).get("at", "")) > asked):
            out[kind].append(e)
    return out


def to_ask(b: Board) -> list[str]:
    """开轮前要问他的那几条的编号:他选了「直接开」就记成问过了。"""
    return [e["id"] for k, es in _kinds(b).items() if k != WORKING for e in es]


def working_line(b: Board) -> Optional[str]:
    """维修窗口还在做、没在等他的:开轮那条消息里带的一句;没有为 None。"""
    es = _kinds(b)[WORKING]
    return f"开轮那条消息里带一句：{_listed([what(e) for e in es])}，维修窗口还在改，改好会在那边叫你" if es else None


def before_opening(b: Board, pattern: str, *, repo: Callable[[], Path], transcript: Optional[Path],
                   last_round: Optional[Path]) -> list[str]:
    """写开轮记号之前给会话看的;没有要核、要问的为空(直接开)。transcript 是这段对话的记录,last_round 是上一轮的 round
    文件(定格时写的,之后不再改):只捞那次定格之后说的话。"""
    kinds = {k: es for k, es in _kinds(b).items() if es and k != WORKING}
    held = [e for es in kinds.values() for e in es if e.get("held")]
    unsaid = _unrecorded(transcript, dt.datetime.fromtimestamp(last_round.stat().st_mtime, dt.timezone.utc) if last_round
                         else None)
    if not kinds and not unsaid:
        return []
    out = ["先停一下，还没记开轮。先核（只给你看，不给他看）："]
    if unsaid:
        out += [f"- 这段对话里像在说工具毛病的话。是毛病、清单里却没有的，先用 {BUG} said 补记（原话照抄，他因此放下的事写进 --held）：",
                *(f"    {x}" for x in unsaid)]
    if held:
        out += [f"- 他放下的事，对着标注看现在弄好没有。弄好了的不跟他提，跑 {BUG} update <编号> --held-done：",
                *(f"    {e['id']} {e['held']}" for e in held)]
    open_ = kinds.get(UNFIXED, []) + kinds.get(BLOCKED, [])
    if open_ and (commits := _untagged(repo(), min(e["created"] for e in open_))):
        out += ["- 记下之后动过标注工具、没写编号的提交。哪条其实就是它修好的，不跟他提，"
                f"跑 {BUG} update <编号> --status fixed --summary \"<改成了什么>\"：", *(f"    {x}" for x in commits)]
    if not kinds:
        return out + [f"没有要问他的：补记了的，重跑 {STEP} opened {pattern}；都不用补的，直接跑 {STEP} opened {pattern} --go"]
    lead = next(k for k in _ASK if k in kinds)
    rec, why, other, then = (x.format(ids=" ".join(e["id"] for e in kinds[lead]), pattern=pattern) for x in _ASK[lead])
    return out + [f"核完有变的，重跑 {STEP} opened {pattern}，照新打印的来。没变的，用选择框问他这一次（→ 后面是他选了你跑什么，不写给他）：",
                  f"题面（太长的缩成半句）：开下一轮之前，{''.join(_said_of(k, kinds[k], k == lead) for k in _ASK if k in kinds)}",
                  f"- {rec}（推荐）——{why}", f"- {other}——{then}"]


def _said_of(kind: str, es: list[dict], lead: bool) -> str:
    """题面里说一种情况的那句。"""
    names, held = _listed([what(e) for e in es]), _listed([e.get("held") or "" for e in es])
    if kind == BLOCKED:
        return (f"有 {len(es)} 件要先弄好：{held}（写明现在存着的是什么），照现在的开会改错。工具的毛病还没修：{names}。"
                "（不等修也能存对的，把绕法写进来）")
    if kind == READY:
        return f"有 {len(es)} 件现在就能弄好：{held}（写明现在存着的是什么），照现在的开会改错。"
    if kind == WAITING:
        return f"维修窗口停着等你回话：{names}。开了轮再合，动到流程的要等这一轮交还。"
    if kind == LACKING:
        return f"在 {es[0]['history'][-1]['machine']} 上修好的 {len(es)} 处这台还没有：{names}。照现在的开会按旧的走一整轮。"
    return f"标注工具还有 {len(es)} 处没修{'' if lead else '，不急'}：{names}。"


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
            d = json.loads(line)
        except ValueError:
            continue
        if isinstance(d, dict):
            out.append(d)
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
           for ln in _text(d).splitlines() if _ABOUT_TOOL.search(ln) and "📝" not in ln]      # 📝:已经记进清单的
    return list(dict.fromkeys(out))[-MAX_SAID:]


def stale_rules(transcript: Optional[Path], repo: Callable[[], Path]) -> bool:
    """这段对话手上的 annotation-round 是不是旧的(模块说明)。没调过的(如维修窗口)、找不到记录的不算。"""
    records = [d for d in _records(transcript) if d.get("uuid") and not d.get("isSidechain")]
    by_id = {d["uuid"]: d for d in records}
    d = records[-1] if records else None
    seen = set()
    while d is not None and d["uuid"] not in seen:
        seen.add(d["uuid"])
        head, _, body = _text(d).partition("\n") if d.get("isMeta") else ("", "", "")
        if head.startswith("Base directory for this skill:") and head.rstrip().endswith("/skills/annotation-round"):
            return (repo() / _ROUND / "SKILL.md").read_text(encoding="utf-8").split("---\n", 2)[2].strip() not in body
        d = by_id.get(d.get("parentUuid") or d.get("logicalParentUuid"))      # 压缩处 parentUuid 为空
    return False
