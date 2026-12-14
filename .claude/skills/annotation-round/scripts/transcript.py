"""读对话记录:把 Claude Code 的一份或几份对话记录(.jsonl)按时间排成一条好读的时间线,给找毛病代理读。

    P=.claude/skills/annotation-round/scripts/transcript.py
    uv run python $P 对话记录.jsonl [对话记录.jsonl …] [--rounds-dir D] [--full N:A-B]

列什么
- 他打的字:整段原样列出,标「他」。哪些字算他的,直接取毛病记录凭据关用的那个函数
  (path2_web.annotation.verbatim 的 texts):他发的消息、会话正忙时他打的字、选择题里他自己打的字;从这里照抄的
  引文,凭据关一定认。本脚本自己解析的只有不算他的话的那几样(会话的话、选择题、报错等)。
- 会话的话:只列开头 CLIP 字,后面注明共几字;要看全文用 --full。
- 选择题:题面、选项全文,作答逐题写他点了哪个选项(选项标签是会话写的,不能当他的原话引)或他自己打了什么字,
  附从问到答隔了多久;他没作答的写出来。
- 他打断会话、拒绝一次工具调用、工具报错(只列头一行,--full 列全文)、上下文压缩(压缩摘要是会话写的,不能当他
  的原话引)。
- 两条之间会话调了几次工具,合成一行。
- 他回退到先前某处重新发话的(和先前一条他的话挂在同一处):字和那一条差不多(相似度不低于 REWRITE)的标「改写重发」,
  那是同一句话改了再发,不是说了两遍;字不一样的标「回退重说」。
- 他的话里已被毛病记录某条引过的,标「已记 <编号>」:找毛病代理记的按位置(uuid)认,他说的、挪出去的按字认。
  毛病记录在 --rounds-dir 给的轮次目录下,缺省是主目录的 outputs/annotation_rounds。

几份记录里同一条(同一 uuid;分叉出来的会话带着分叉前的整段)只列一次,行号取命令行里排在前面的那份。
位置写成 [N:行号]:N 是命令行里第几份对话记录(从 1 数),行号从 1 数。时刻是本机时区。

--full N:A-B 只列第 N 份记录第 A～B 行里的条目:会话的话、报错列全文,工具调用逐条列(工具名和输入的开头)。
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
ERROR_CLIP = 200    # 报错缺省只列头一行的这么多字
INPUT_CLIP = 120    # --full 里工具输入只列开头这么多字
REWRITE = 0.5       # 挂在同一处的两句他的话,相似度不低于它算改写重发(待验证)

_INTERRUPT = "[Request interrupted by user"
_REJECTED = "The user doesn't want to proceed with this tool use"
_FULL_RE = re.compile(r"^(\d+):(\d+)-(\d+)$")


@dataclass
class Item:
    """时间线上的一条:at 时刻、order 排序键、where「[N:行号]」、who 标签、body 正文各行;
    tool_call 为真的只计数(会话调了一次工具),渲染时和相邻的合成一行。"""
    at: dt.datetime | None
    order: tuple
    where: str
    who: str = ""
    body: list[str] = field(default_factory=list)
    tool_call: bool = False


@dataclass
class Spot:
    """一条记录在时间线上的位置:where「[N:行号]」、at 时刻、order 排序键。"""
    where: str
    at: dt.datetime | None
    order: tuple


def timeline(paths: list[Path], *, verbatim, recorded: list[dict] | None = None, clip: int = CLIP,
             full: tuple[int, int, int] | None = None) -> list[str]:
    """几份对话记录排成的时间线,一行一个字符串。
    verbatim:path2_web.annotation.verbatim 模块(由调用方导入后传进来,脚本从仓库外调起时也找得到);
    recorded:毛病记录里已有的条目(tool_bugs.read(...).entries),用来标「已记」;clip:会话的话列开头几字;
    full=(第几份, 起行, 止行) 时只列那一段,会话的话、报错列全文,工具调用逐条列。"""
    return _Reader(verbatim, recorded or [], clip, full).read(paths)


class _Reader:
    """读一遍几份对话记录、攒出时间线的条目。跨条目要记住的:问过的选择题(作答时算隔了多久)、
    工具调用的名字(报错、拒绝时说是哪个工具)、挂在同一处的他的话(认改写重发与回退重说)。"""

    def __init__(self, verbatim, recorded: list[dict], clip: int, full: tuple[int, int, int] | None):
        self.v = verbatim
        self.clip = clip
        self.full = full
        self.marks_by_uuid, self.marks_by_text = _recorded_marks(recorded, verbatim)
        self.asks: dict[str, Spot] = {}                          # 选择题的 tool_use id → 问的位置
        self.tools: dict[str, tuple[str, str]] = {}              # tool_use id → (工具名, 输入开头)
        self.siblings: dict[str, list[tuple[str, str]]] = {}     # parentUuid → 挂在它下面的他的消息 [(位置, 字)]

    def read(self, paths: list[Path]) -> list[str]:
        seen: set[str] = set()
        items: list[Item] = []
        for n, path in enumerate(paths, 1):
            words = _his_words(path, self.v)
            for no, e in _load(path):
                uid = e.get("uuid")
                if uid:
                    if uid in seen:
                        continue
                    seen.add(uid)
                at = _time(e.get("timestamp"))
                spot = Spot(f"[{n}:{no}]", at, (at.timestamp() if at else float("inf"), n, no))
                if self.full is not None and (self.full[0] != n or not self.full[1] <= no <= self.full[2]):
                    self._remember_tools(e, spot)        # 不列的条目里的题与工具,列出的那段要认得
                    continue
                items.extend(self._items(e, spot, words.get(no, [])))
        items.sort(key=lambda it: it.order)
        return _render(paths, items, self.clip, self.full)

    # ------------------------------------------------------------ 一条记录 → 时间线条目

    def _items(self, e: dict, spot: Spot, his: list[tuple[str, str]]) -> list[Item]:
        """一条记录变成的时间线条目(可能没有,也可能几条)。his 是这一行里他打的字 [(哪部分, 字)]。"""
        kind = e.get("type")
        if kind == "assistant":
            return self._assistant(e, spot)
        if kind == "attachment":
            return [self._item(spot, "他(会话正忙时打的)", self._words(text, e.get("uuid")))
                    for part, text in his if part == "queued"]
        if kind != "user":
            return []
        if e.get("isCompactSummary"):
            return [self._item(spot, "上下文压缩", ["(摘要是会话写的,不能当他的原话引)"])]
        out = []
        msg = [t for part, t in his if part == "message"]
        if msg:
            text = "\n".join(msg)
            out.append(self._item(spot, self._speaker_label(e.get("parentUuid"), spot.where, text),
                                  self._words(text, e.get("uuid"))))
        content = (e.get("message") or {}).get("content")
        for b in [{"type": "text", "text": content}] if isinstance(content, str) else content or []:
            if not isinstance(b, dict):
                continue
            if b.get("type") == "text" and isinstance(b.get("text"), str) and b["text"].startswith(_INTERRUPT):
                out.append(self._item(spot, "他打断了会话", []))
            elif b.get("type") == "tool_result":
                out.extend(self._result(e, b, spot, his))
        return out

    def _assistant(self, e: dict, spot: Spot) -> list[Item]:
        """会话的一条:说的话(截头或全文)、选择题(全文)、其余工具调用(只计数,--full 时逐条列)。"""
        out = []
        self._remember_tools(e, spot)
        for b in (e.get("message") or {}).get("content") or []:
            if not isinstance(b, dict):
                continue
            if b.get("type") == "text" and (b.get("text") or "").strip():
                text = b["text"].strip() if self.full else _head(b["text"], self.clip)
                out.append(self._item(spot, "会话", text.splitlines()))
            elif b.get("type") == "tool_use":
                name, inp = self.tools[b.get("id")]
                if name == "AskUserQuestion":
                    out.append(self._item(spot, "会话·选择题", _questions(b.get("input"))))
                elif self.full:
                    out.append(self._item(spot, f"会话调工具 {name}", [inp]))
                else:
                    out.append(Item(spot.at, spot.order, spot.where, tool_call=True))
        return out

    def _result(self, e: dict, b: dict, spot: Spot, his) -> list[Item]:
        """一段工具输出:选择题的作答、拒绝、报错各成一条;其余不列。"""
        tid = b.get("tool_use_id")
        text = _result_text(b.get("content"))
        r = e.get("toolUseResult")
        asked = self.asks.get(tid)
        which = f"{asked.where} 那道,{_gap(asked.at, spot.at)}" if asked else "问的那条不在记录里"
        if isinstance(r, dict) and isinstance(r.get("answers"), dict):
            return [self._item(spot, f"他·作答({which})", self._answers(r, his, e.get("uuid")))]
        if asked:
            return [self._item(spot, f"他没作答({which})", [_first_line(text, ERROR_CLIP)])]
        name, inp = self.tools.get(tid, ("?", ""))
        if text.startswith(_REJECTED):
            return [self._item(spot, f"他拒绝了一次工具调用({name}:{inp})", [])]
        if b.get("is_error"):
            body = text.strip().splitlines() if self.full else [_first_line(text, ERROR_CLIP)]
            return [self._item(spot, f"工具报错({name})", body)]
        return []

    def _answers(self, r: dict, his, uuid) -> list[str]:
        """作答逐题一行:点了哪个选项,或他自己打的字(缩进列在下面);附的话同样列出。"""
        typed = {t for part, t in his if part == "answer"}
        lines = []
        for i, (question, answer) in enumerate(r["answers"].items(), 1):
            if not isinstance(answer, str):
                continue
            if answer in typed:
                lines.append(f"问 {i} → 他自己打的字:")
                lines.extend("  " + x for x in self._words(answer, uuid))
            else:
                lines.append(f"问 {i} → 点了选项「{answer}」")
        for note in (r.get("annotations") or {}).values():
            if isinstance(note, dict) and isinstance(note.get("notes"), str) and note["notes"] in typed:
                lines.append("附的话:")
                lines.extend("  " + x for x in self._words(note["notes"], uuid))
        return lines

    # ------------------------------------------------------------ 小件

    def _item(self, spot: Spot, who: str, body: list[str]) -> Item:
        return Item(spot.at, spot.order, spot.where, who, body)

    def _remember_tools(self, e: dict, spot: Spot) -> None:
        """记下这条会话里的工具调用(名字、输入开头)和选择题问的位置。"""
        if e.get("type") != "assistant":
            return
        for b in (e.get("message") or {}).get("content") or []:
            if isinstance(b, dict) and b.get("type") == "tool_use":
                self.tools[b.get("id")] = (b.get("name") or "?", _input_head(b.get("input")))
                if b.get("name") == "AskUserQuestion":
                    self.asks[b.get("id")] = spot

    def _speaker_label(self, parent: str | None, where: str, text: str) -> str:
        """他的一条消息的标签:挂在先前某条他的话同一处的,认改写重发或回退重说;其余就是「他」。"""
        if not parent:
            return "他"
        earlier = list(self.siblings.get(parent, []))
        self.siblings.setdefault(parent, []).append((where, text))
        if not earlier:
            return "他"
        t = self.v.squeeze(text)
        best, best_where = max((difflib.SequenceMatcher(None, self.v.squeeze(x), t).ratio(), w) for w, x in earlier)
        if best >= REWRITE:
            return f"他(改写重发:和 {best_where} 是同一句话改了再发,不算说了两遍)"
        return f"他(回退重说:回到 {earlier[0][0]} 发出之前那处,改说了这句)"

    def _words(self, text: str, uuid) -> list[str]:
        """他的一段字,按行;已被毛病记录引过的,末尾加一行「已记 <编号>」。"""
        ids = list(self.marks_by_uuid.get(uuid or "", []))
        t = self.v.squeeze(text)
        ids += [i for q, i in self.marks_by_text if q in t and i not in ids]
        body = text.strip().splitlines() or [""]
        if ids:
            body.append(f"(已记 {'、'.join(ids)})")
        return body


def _recorded_marks(entries: list[dict], verbatim) -> tuple[dict[str, list[str]], list[tuple[str, str]]]:
    """毛病记录里引过的他的话:按 uuid 认的(找毛病代理记的带位置)与按字认的(他说的、挪出去的,不带位置;
    去掉空白后不到 verbatim.MIN_CHARS 个字的不认,太短的字到处都有)。"""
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


def _his_words(path: Path, verbatim) -> dict[int, list[tuple[str, str]]]:
    """第几行 → 这一行里他打的字 [(哪部分, 字)],取凭据关用的同一个函数。"""
    words: dict[int, list[tuple[str, str]]] = {}
    for loc, text in verbatim.texts(path, verbatim.WORDS):
        words.setdefault(loc.line, []).append((loc.part, text))
    return words


def _load(path: Path) -> list[tuple[int, dict]]:
    """一份对话记录的 (行号, 条目);解析不了的行(还开着的会话最后一行可能写了一半)跳过,和 verbatim.texts 一样。"""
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


def _questions(inp) -> list[str]:
    """选择题的题面与选项全文,一题一段。"""
    lines = []
    for i, q in enumerate((inp or {}).get("questions") or [], 1):
        if not isinstance(q, dict):
            continue
        lines.append(f"问 {i}:{q.get('question', '')}")
        for o in q.get("options") or []:
            if isinstance(o, dict):
                lines.append(f"  - 选项「{o.get('label', '')}」:{o.get('description', '')}")
    return lines


def _render(paths: list[Path], items: list[Item], clip: int, full) -> list[str]:
    """条目排成文字:开头列各份记录的编号,按日分段,每条「时刻 位置 谁: 正文」,连着的工具调用合成一行计数。"""
    out = ["对话记录:"]
    out += [f"  {n} = {p}" for n, p in enumerate(paths, 1)]
    if full is None:
        out.append(f"(时刻是本机时区。「他」后面的字是他自己打的,可以照抄当原话引;会话的话只列开头 {clip} 字,"
                   "看全文用 --full N:A-B)")
    else:
        out.append(f"(只列第 {full[0]} 份第 {full[1]}～{full[2]} 行;会话的话、报错列全文)")
    day, calls = None, 0
    for it in items:
        if it.tool_call:
            calls += 1
            continue
        if calls:
            out.append(f"      (会话调了 {calls} 次工具)")
            calls = 0
        d = it.at.strftime("%Y-%m-%d") if it.at else "?"
        if d != day:
            out.append(f"── {d} ──")
            day = d
        hm = it.at.strftime("%H:%M") if it.at else "--:--"
        out.append(f"{hm} {it.where} {it.who}:" + (f" {it.body[0]}" if it.body else ""))
        out.extend("      " + x for x in it.body[1:])
    if calls:
        out.append(f"      (会话调了 {calls} 次工具)")
    return out


def _time(ts: str | None) -> dt.datetime | None:
    """记录里的 UTC 时刻换成本机时区;没有或认不出 → None。"""
    if not ts:
        return None
    try:
        return dt.datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone()
    except ValueError:
        return None


def _gap(a: dt.datetime | None, b: dt.datetime | None) -> str:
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
    """第一行不空的字,超过 n 字截断。"""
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


def _result_text(content) -> str:
    """tool_result 的内容(字符串,或若干 {type: text} 块)拼成一段字。"""
    if isinstance(content, str):
        return content
    return "\n".join(b.get("text", "") for b in content or [] if isinstance(b, dict) and b.get("type") == "text")


def _parse_full(s: str | None, count: int) -> tuple[int, int, int] | None:
    """--full 的「N:A-B」→ (N, A, B);写错或超出份数 → ValueError。"""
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
    """命令行入口:打印时间线;毛病记录里读不出的文件在末尾报出。对话记录读不到、--full 写错 → 打印「读不出」,退出码 1。"""
    here = Path(__file__).resolve()
    root = here.parents[4]
    if str(root) not in sys.path:      # 从仓库根以外的目录调起时也找得到 path2_web
        sys.path.insert(0, str(root))
    from path2_web.annotation import tool_bugs as tb
    from path2_web.annotation import verbatim
    ap = argparse.ArgumentParser(description="把对话记录排成好读的时间线(只读)")
    ap.add_argument("transcripts", nargs="+", help="对话记录 .jsonl(可给几份)")
    ap.add_argument("--rounds-dir", help="毛病记录所在的轮次目录(缺省是主目录的 outputs/annotation_rounds)")
    ap.add_argument("--full", help="只列第 N 份第 A～B 行,会话的话、报错列全文:N:A-B")
    a = ap.parse_args(argv)
    paths = [Path(t) for t in a.transcripts]
    try:
        full = _parse_full(a.full, len(paths))
        rounds = Path(a.rounds_dir) if a.rounds_dir else tb.rounds_dir_of(tb.main_checkout(here.parent))
        reading = tb.read(rounds)
        lines = timeline(paths, verbatim=verbatim, recorded=reading.entries, full=full)
    except (OSError, ValueError, tb.NotInRepo) as e:
        print(f"读不出:{e}")
        return 1
    print("\n".join(lines))
    for p in reading.problems:
        print(f"毛病记录里读不出:{p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
