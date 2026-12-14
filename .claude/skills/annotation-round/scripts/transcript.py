"""读对话记录:把 Claude Code 的一份或几份对话记录(.jsonl)按时间排成一条好读的时间线,给找毛病代理读。

    P=.claude/skills/annotation-round/scripts/transcript.py
    uv run python $P 对话记录.jsonl [对话记录.jsonl …] [--rounds-dir D] [--full N:A-B] [--clip K]

列什么
- 他打的字:整段原样列出,标「他」。哪些字算他的,和毛病记录的凭据关是同一个尺度(path2_web.annotation.verbatim
  的 texts):他发的消息、会话正忙时他打的字、选择题里他自己打的字;从这里照抄的引文,凭据关一定认。
- 会话的话:只列开头 K 字(--clip,缺省 CLIP),后面注明共几字;要看全文用 --full。
- 选择题:题面、选项全文,作答逐题写他点了哪个选项(选项标签是会话写的,不能当他的原话引)或他自己打了什么字,
  附从问到答隔了多久;他没作答的写出来。
- 他打断会话、拒绝一次工具调用、工具报错(只列头一行)、上下文压缩(压缩摘要是会话写的,不能当他的原话引)。
- 两条之间会话调了几次工具,合成一行。
- 他回退到先前某处重新发话的(和先前一条他的话挂在同一处):字和那一条差不多(相似度不低于 REWRITE)的标「改写重发」,
  那是同一句话改了再发,不是说了两遍;字不一样的标「回退重说」。
- 给了毛病记录所在的轮次目录(--rounds-dir;缺省是主目录的 outputs/annotation_rounds),他的话里已被某条记录
  引过的,标「已记 <编号>」。

几份记录里同一条(同一 uuid;分叉出来的会话带着分叉前的整段)只列一次,行号取命令行里排在前面的那份。
位置写成 [N:行号]:N 是命令行里第几份对话记录(从 1 数),行号从 1 数。时刻是本机时区。

--full N:A-B 只列第 N 份记录第 A～B 行里的条目,会话的话列全文,工具调用逐条列(工具名和输入的开头)。
只读:不写任何文件。
"""
from __future__ import annotations

import argparse
import datetime as dt
import difflib
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

CLIP = 300          # 会话的话缺省只列开头这么多字(待验证)
ERROR_CLIP = 200    # 报错只列头一行的这么多字
INPUT_CLIP = 120    # --full 里工具输入只列开头这么多字
REWRITE = 0.5       # 挂在同一处的两句他的话,相似度不低于它算改写重发(待验证)

_INTERRUPT = "[Request interrupted by user"
_REJECTED = "The user doesn't want to proceed with this tool use"
_FULL_RE = re.compile(r"^(\d+):(\d+)-(\d+)$")


@dataclass
class Event:
    """时间线上的一条:at 时刻、where「[N:行号]」、who 标签、body 正文各行。"""
    at: dt.datetime | None
    order: tuple
    where: str
    who: str
    body: list[str] = field(default_factory=list)


def _time(ts: str | None) -> dt.datetime | None:
    if not ts:
        return None
    try:
        return dt.datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone()
    except ValueError:
        return None


def _span(a: dt.datetime | None, b: dt.datetime | None) -> str:
    """两刻之间隔了多久,白话。"""
    if a is None or b is None:
        return "隔多久不知道"
    s = int((b - a).total_seconds())
    if s < 60:
        return f"隔 {s} 秒"
    m = s // 60
    if m < 60:
        return f"隔 {m} 分"
    return f"隔 {m // 60} 小时 {m % 60} 分"


def _first_line(text: str, n: int) -> str:
    line = next((x.strip() for x in text.splitlines() if x.strip()), "")
    return line if len(line) <= n else line[:n] + "…"


def _head(text: str, n: int) -> str:
    """会话的话截头:前 n 字原样,超出的注明共几字。"""
    t = text.strip()
    return t if len(t) <= n else t[:n] + f"…(共 {len(t)} 字)"


def _input_head(inp) -> str:
    """工具调用的输入,一行:命令或说明的开头。"""
    if isinstance(inp, dict):
        for key in ("command", "description", "file_path", "pattern", "skill", "prompt"):
            if isinstance(inp.get(key), str):
                return _first_line(inp[key], INPUT_CLIP)
    return _first_line(json.dumps(inp, ensure_ascii=False), INPUT_CLIP)


def _load(path: Path) -> list[tuple[int, dict]]:
    """一份对话记录的 (行号, 条目);解析不了的行(还开着的会话最后一行可能写了一半)跳过。"""
    out = []
    with Path(path).open(encoding="utf-8") as fh:
        for no, raw in enumerate(fh, 1):
            try:
                e = json.loads(raw)
            except ValueError:
                continue
            if isinstance(e, dict):
                out.append((no, e))
    return out


def _his_words(path: Path, verbatim) -> dict[int, list[tuple[str, str]]]:
    """第几行 → 这一行里他打的字 [(哪部分, 字)],照凭据关的尺度。"""
    words: dict[int, list[tuple[str, str]]] = {}
    for loc, text in verbatim.texts(path, verbatim.WORDS):
        words.setdefault(loc.line, []).append((loc.part, text))
    return words


def _recorded_marks(entries: list[dict], verbatim) -> tuple[dict[str, list[str]], list[tuple[str, str]]]:
    """毛病记录里引过的话:按 uuid 认的(找毛病代理记的带位置)与按字认的(他说的、挪出去的,不带位置)。"""
    by_uuid: dict[str, list[str]] = {}
    by_text: list[tuple[str, str]] = []
    for e in entries:
        for q in e.get("quotes") or []:
            if q.get("kind") != verbatim.WORDS:
                continue
            locs = q.get("locations") or []
            for loc in locs:
                if loc.get("uuid"):
                    by_uuid.setdefault(loc["uuid"], []).append(e["id"])
            if not locs and len(verbatim.squeeze(q.get("text") or "")) >= verbatim.MIN_CHARS:
                by_text.append((verbatim.squeeze(q["text"]), e["id"]))
    return by_uuid, by_text


def _marks_for(uuid: str | None, text: str, marks, verbatim) -> list[str]:
    by_uuid, by_text = marks
    ids = list(by_uuid.get(uuid or "", []))
    t = verbatim.squeeze(text)
    ids += [i for q, i in by_text if q in t and i not in ids]
    return ids


def timeline(paths: list[Path], *, verbatim, recorded: list[dict] | None = None, clip: int = CLIP,
             full: tuple[int, int, int] | None = None) -> list[str]:
    """几份对话记录排成的时间线,一行一个字符串。full=(第几份, 起行, 止行) 时只列那一段、会话的话列全文。"""
    marks = _recorded_marks(recorded or [], verbatim)
    seen: set[str] = set()
    events: list[Event] = []
    asks: dict[str, tuple[dt.datetime | None, str]] = {}   # 选择题的 tool_use id → (问的时刻, 位置)
    tool_names: dict[str, tuple[str, str]] = {}            # tool_use id → (工具名, 输入开头)
    siblings: dict[str, list[tuple[str, str]]] = {}        # parentUuid → 挂在它下面的他的消息 [(位置, 字)]
    for n, path in enumerate(paths, 1):
        words = _his_words(path, verbatim)
        for no, e in _load(path):
            uid = e.get("uuid")
            if uid:
                if uid in seen:
                    continue
                seen.add(uid)
            if full is not None and (full[0] != n or not full[1] <= no <= full[2]):
                _remember_tools(e, tool_names, asks, n, no)
                continue
            where = f"[{n}:{no}]"
            at = _time(e.get("timestamp"))
            order = (at.timestamp() if at else float("inf"), n, no)
            events.extend(_events(e, where, at, order, words.get(no, []), marks, verbatim, clip, full is not None,
                                  asks, tool_names, siblings))
    events.sort(key=lambda ev: ev.order)
    return _render(paths, events, clip, full)


def _remember_tools(e: dict, tool_names, asks, n: int, no: int) -> None:
    """不列的条目里也记下工具调用,好在列出的那一段里认出作答属于哪道题、报错是哪个工具的。"""
    if e.get("type") != "assistant":
        return
    for b in (e.get("message") or {}).get("content") or []:
        if isinstance(b, dict) and b.get("type") == "tool_use":
            tool_names[b.get("id")] = (b.get("name") or "?", _input_head(b.get("input")))
            if b.get("name") == "AskUserQuestion":
                asks[b.get("id")] = (_time(e.get("timestamp")), f"[{n}:{no}]")


def _events(e, where, at, order, his, marks, verbatim, clip, full, asks, tool_names, siblings):
    """一条记录变成的时间线条目(可能没有,也可能几条)。"""
    kind = e.get("type")
    if kind == "assistant":
        return _assistant(e, where, at, order, clip, full, asks, tool_names)
    out = []
    if kind == "attachment":
        for part, text in his:
            if part == "queued":
                out.append(Event(at, order, where, "他(会话正忙时打的)", _words(text, e.get("uuid"), marks, verbatim)))
        return out
    if kind != "user":
        return out
    if e.get("isCompactSummary"):
        return [Event(at, order, where, "上下文压缩", ["(摘要是会话写的,不能当他的原话引)"])]
    msg_parts = [t for part, t in his if part == "message"]
    if msg_parts:
        text = "\n".join(msg_parts)
        out.append(Event(at, order, where, _resent(e.get("parentUuid"), where, text, siblings, verbatim),
                         _words(text, e.get("uuid"), marks, verbatim)))
    content = (e.get("message") or {}).get("content")
    blocks = [{"type": "text", "text": content}] if isinstance(content, str) else content or []
    for b in blocks:
        if not isinstance(b, dict):
            continue
        if b.get("type") == "text" and isinstance(b.get("text"), str) and b["text"].startswith(_INTERRUPT):
            out.append(Event(at, order, where, "他打断了会话", []))
        elif b.get("type") == "tool_result":
            out.extend(_result(e, b, where, at, order, his, marks, verbatim, asks, tool_names))
    return out


def _resent(parent, where: str, text: str, siblings, verbatim) -> str:
    """他的一条消息的标签:挂在先前某条他的话同一处的,认改写重发或回退重说。"""
    if not parent:
        return "他"
    earlier = list(siblings.get(parent, []))
    siblings.setdefault(parent, []).append((where, text))
    if not earlier:
        return "他"
    t = verbatim.squeeze(text)
    best, best_where = max((difflib.SequenceMatcher(None, verbatim.squeeze(x), t).ratio(), w) for w, x in earlier)
    if best >= REWRITE:
        return f"他(改写重发:和 {best_where} 是同一句话改了再发,不算说了两遍)"
    return f"他(回退重说:回到 {earlier[0][0]} 发出之前那处,改说了这句)"


def _words(text: str, uuid, marks, verbatim) -> list[str]:
    ids = _marks_for(uuid, text, marks, verbatim)
    body = text.strip().splitlines() or [""]
    if ids:
        body.append(f"(已记 {'、'.join(ids)})")
    return body


def _assistant(e, where, at, order, clip, full, asks, tool_names):
    out = []
    for b in (e.get("message") or {}).get("content") or []:
        if not isinstance(b, dict):
            continue
        if b.get("type") == "text" and (b.get("text") or "").strip():
            out.append(Event(at, order, where, "会话",
                             (b["text"].strip() if full else _head(b["text"], clip)).splitlines()))
        elif b.get("type") == "tool_use":
            name = b.get("name") or "?"
            tool_names[b.get("id")] = (name, _input_head(b.get("input")))
            if name == "AskUserQuestion":
                asks[b.get("id")] = (at, where)
                out.append(Event(at, order, where, "会话·选择题", _questions(b.get("input"))))
            elif full:
                out.append(Event(at, order, where, f"会话调工具 {name}", [_input_head(b.get("input"))]))
            else:
                out.append(Event(at, order, where, "", ["·"]))   # 只计数,渲染时合成一行
    return out


def _questions(inp) -> list[str]:
    lines = []
    for i, q in enumerate((inp or {}).get("questions") or [], 1):
        if not isinstance(q, dict):
            continue
        lines.append(f"问 {i}:{q.get('question', '')}")
        for o in q.get("options") or []:
            if isinstance(o, dict):
                lines.append(f"  - 选项「{o.get('label', '')}」:{o.get('description', '')}")
    return lines


def _result(e, b, where, at, order, his, marks, verbatim, asks, tool_names):
    """一段工具输出:选择题的作答、拒绝、报错各成一条;其余不列。"""
    tid = b.get("tool_use_id")
    text = _result_text(b.get("content"))
    name, inp = tool_names.get(tid, ("?", ""))
    if tid in asks:
        asked_at, asked_where = asks[tid]
        r = e.get("toolUseResult")
        if isinstance(r, dict) and isinstance(r.get("answers"), dict):
            return [Event(at, order, where, f"他·作答({asked_where} 那道,{_span(asked_at, at)})",
                          _answers(r, his, e.get("uuid"), marks, verbatim))]
        return [Event(at, order, where, f"他没作答({asked_where} 那道,{_span(asked_at, at)})",
                      [_first_line(text, ERROR_CLIP)])]
    if text.startswith(_REJECTED):
        return [Event(at, order, where, f"他拒绝了一次工具调用({name}:{inp})", [])]
    if b.get("is_error"):
        return [Event(at, order, where, f"工具报错({name})", [_first_line(text, ERROR_CLIP)])]
    return []


def _answers(r: dict, his, uuid, marks, verbatim) -> list[str]:
    typed = {t for part, t in his if part == "answer"}
    lines = []
    for i, (question, answer) in enumerate(r["answers"].items(), 1):
        if not isinstance(answer, str):
            continue
        if answer in typed:
            lines.append(f"问 {i} → 他自己打的字:")
            lines.extend("  " + x for x in _words(answer, uuid, marks, verbatim))
        else:
            lines.append(f"问 {i} → 点了选项「{answer}」")
    for note in (r.get("annotations") or {}).values():
        if isinstance(note, dict) and isinstance(note.get("notes"), str) and note["notes"] in typed:
            lines.append("附的话:")
            lines.extend("  " + x for x in _words(note["notes"], uuid, marks, verbatim))
    return lines


def _result_text(content) -> str:
    if isinstance(content, str):
        return content
    return "\n".join(b.get("text", "") for b in content or [] if isinstance(b, dict) and b.get("type") == "text")


def _render(paths, events: list[Event], clip: int, full) -> list[str]:
    out = ["对话记录:"]
    out += [f"  {n} = {p}" for n, p in enumerate(paths, 1)]
    if full is None:
        out.append(f"(时刻是本机时区。「他」后面的字是他自己打的,可以照抄当原话引;会话的话只列开头 {clip} 字,"
                   "看全文用 --full N:A-B)")
    else:
        out.append(f"(只列第 {full[0]} 份第 {full[1]}～{full[2]} 行;会话的话列全文)")
    day, tools = None, 0
    for ev in events:
        if ev.who == "":
            tools += 1
            continue
        if tools:
            out.append(f"      (会话调了 {tools} 次工具)")
            tools = 0
        d = ev.at.strftime("%Y-%m-%d") if ev.at else "?"
        if d != day:
            out.append(f"── {d} ──")
            day = d
        hm = ev.at.strftime("%H:%M") if ev.at else "--:--"
        out.append(f"{hm} {ev.where} {ev.who}:" + (f" {ev.body[0]}" if ev.body else ""))
        out.extend("      " + x for x in ev.body[1:])
    if tools:
        out.append(f"      (会话调了 {tools} 次工具)")
    return out


def _parse_full(s: str | None, count: int) -> tuple[int, int, int] | None:
    if s is None:
        return None
    m = _FULL_RE.match(s.strip())
    if not m:
        raise ValueError(f"--full 要写成 N:A-B(第 N 份记录第 A～B 行):{s!r}")
    n, a, b = (int(x) for x in m.groups())
    if not 1 <= n <= count or a > b:
        raise ValueError(f"--full {s}:第几份要在 1～{count} 之间,起行不大于止行")
    return n, a, b


def main(argv=None) -> int:
    here = Path(__file__).resolve()
    root = here.parents[4]
    if str(root) not in sys.path:      # 从仓库根以外的目录调起时也找得到 path2_web
        sys.path.insert(0, str(root))
    from path2_web.annotation import tool_bugs as tb
    from path2_web.annotation import verbatim
    ap = argparse.ArgumentParser(description="把对话记录排成好读的时间线(只读)")
    ap.add_argument("transcripts", nargs="+", help="对话记录 .jsonl(可给几份)")
    ap.add_argument("--rounds-dir", help="毛病记录所在的轮次目录(缺省是主目录的 outputs/annotation_rounds)")
    ap.add_argument("--full", help="只列第 N 份第 A～B 行、会话的话列全文:N:A-B")
    ap.add_argument("--clip", type=int, default=CLIP, help=f"会话的话列开头几字(缺省 {CLIP})")
    a = ap.parse_args(argv)
    paths = [Path(t) for t in a.transcripts]
    try:
        full = _parse_full(a.full, len(paths))
        rounds = Path(a.rounds_dir) if a.rounds_dir else tb.rounds_dir_of(tb.main_checkout(here.parent))
        reading = tb.read(rounds)
        lines = timeline(paths, verbatim=verbatim, recorded=reading.entries, clip=a.clip, full=full)
    except (OSError, ValueError, tb.NotInRepo) as e:
        print(f"读不出:{e}")
        return 1
    print("\n".join(lines))
    for p in reading.problems:
        print(f"毛病记录里读不出:{p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
