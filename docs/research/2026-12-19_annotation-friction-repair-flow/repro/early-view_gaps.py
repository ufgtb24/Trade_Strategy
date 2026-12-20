"""量他的空档(只读):会话连续干活多久、他隔多久才说下一句、会话干活时他在别处(本机别的对话)说没说话。

用法:uv run python early-view_gaps.py
一回合 = 他说完一句(或答完一题) → 会话最后一条说的话 / 弹出选择题。别处说话:本机 ~/.claude/projects 下其余主会话里
他打的字(取 verbatim.texts,和毛病记录凭据关同一个函数),时刻落在这一回合里的条数。只打印时刻与条数,不打印别处的内容。
"""
import datetime as dt
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from split_segments import T, verbatim  # noqa: E402

BASE = Path.home() / ".claude/projects"
PROJ = BASE / "-home-yu-PycharmProjects-Trade-Strategy"
SRC = {"A": next(PROJ.glob("918b8520*.jsonl")), "B": next(PROJ.glob("4dbc3b78*.jsonl"))}


def items_of(src):
    reader = T._Reader(verbatim, [], 10 ** 9, None)
    words = T._his_words(src, verbatim)
    out = []
    for no, e in T._load(src):
        at = T._time(e.get("timestamp"))
        if not at:
            continue
        spot = T.Spot(f"[{no}]", at, (at.timestamp(), 1, no))
        out.extend(reader._items(e, spot, words.get(no, [])))
    return sorted(out, key=lambda it: it.order)


def said_elsewhere(skip, lo, hi):
    """本机别的主会话里他打的字的 (时刻, 哪份对话);同一 uuid 只算一次(分叉的会话带着分叉前的整段)。"""
    got, seen = [], set()
    for p in BASE.glob("*/*.jsonl"):
        if p == skip or dt.datetime.fromtimestamp(p.stat().st_mtime).astimezone() < lo:
            continue
        words = T._his_words(p, verbatim)
        if not words:
            continue
        for no, e in T._load(p):
            if no in words and e.get("uuid") not in seen:
                seen.add(e.get("uuid"))
                at = T._time(e.get("timestamp"))
                if at and lo <= at <= hi:
                    got.append((at, p.stem[:8]))
    return sorted(got)


for name, src in SRC.items():
    its = items_of(src)
    other = said_elsewhere(src, its[0].at, its[-1].at)
    print(f"== {name} 别处他说的话共 {len(other)} 条,来自 {len({o[1] for o in other})} 份对话")
    seg, start, last = 0, None, None
    for it in its:
        if it.who.startswith("他"):
            seg += 1
            if start and last:
                busy = (last - start).total_seconds() / 60
                wait = (it.at - last).total_seconds() / 60
                inside = [o for o in other if start <= o[0] <= last]
                if busy >= 3:
                    print(f"{name}{seg:03d} {start:%m-%d %H:%M}→{last:%H:%M} 会话干活 {busy:5.0f} 分 | 他隔 {wait:5.0f} 分再说 "
                          f"| 其间在别处说 {len(inside)} 条 {sorted({o[1] for o in inside})}")
            start, last = it.at, None
        elif it.who.startswith("会话") and not it.tool_call:
            last = it.at
