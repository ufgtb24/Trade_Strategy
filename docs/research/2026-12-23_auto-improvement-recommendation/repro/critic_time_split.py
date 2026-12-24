"""数 2026-12-18～12-23 他打的话花在哪:标注对话、修工具的对话、别的。只读对话记录。

口径:只算他打的字和选择框里的回答;同一对话相邻两条相似度 >0.8 的算一条(他常改了重发)。时间=相邻两条话(不分对话)间隔,
每段最多算 CAP 分钟,记在后一条所在的对话上。会话编号的归类、「说的是维修机制本身」的时段是人读过以后定的。
"""
import collections, glob, json, os
from datetime import datetime
from difflib import SequenceMatcher

SINCE, UNTIL = "2026-12-18T09:00", "2026-12-23T09:20"
MARK = {"4dbc3b78", "e658f67b"}                                   # 标注对话
TOOL = {"e2e29642", "4bcb737d", "ce8ffe52", "526ed282", "6a42d46e"}  # 修工具的对话
# e2e29642 里谈维修机制本身怎么运作、怎么设计的时段(UTC)
META = [("12-19T05:36", "12-19T05:42"), ("12-19T06:01", "12-19T07:40"), ("12-19T08:13", "12-19T19:59"),
        ("12-20T15:10", "12-20T16:40"), ("12-21T13:42", "12-22T03:05"), ("12-22T03:29", "12-22T06:47"),
        ("12-22T07:05", "12-22T07:07"), ("12-22T07:23", "12-22T12:37"), ("12-22T14:17", "12-22T14:23")]


def human(d):
    if d.get("type") != "user" or d.get("isMeta") or d.get("isSidechain"):
        return None
    if (d.get("origin") or {"kind": "human"}).get("kind") != "human":
        return None
    c = d["message"]["content"]
    parts = [c] if isinstance(c, str) else []
    for b in c if isinstance(c, list) else []:
        if b.get("type") == "text":
            parts.append(b["text"])
        elif b.get("type") == "tool_result":
            r = b.get("content")
            r = " ".join(x.get("text", "") for x in r if x.get("type") == "text") if isinstance(r, list) else (r or "")
            if r.startswith(("Your questions have been answered", "The user answered")):
                parts.append("[选择框] " + r)
    t = "\n".join(parts).strip()
    skip = ("<task-notification", "<local-command", "<system-reminder", "[Request interrupted", "<teammate-message",
            "This session is being continued", "Another Claude session sent a message",  # 代理之间互发的,不是他打的
            "<command-name>/model", "<command-name>/ide", "<command-name>/mcp",
            "<command-name>/clear", "<command-name>/plugin", "<command-name>/voice", "<command-name>/config")
    return None if not t or t.startswith(skip) else t


rows, seen = [], set()
for f in glob.glob(os.path.expanduser("~/.claude/projects/-home-yu-PycharmProjects-Trade-Strategy/*.jsonl")):
    for line in open(f, errors="replace"):
        if '"user"' not in line:
            continue
        d = json.loads(line)
        ts = d.get("timestamp", "")
        if SINCE <= ts < UNTIL and d.get("uuid") not in seen and (t := human(d)):
            seen.add(d["uuid"])
            rows.append((ts, os.path.basename(f)[:8], t))
rows.sort()


def kind(ts, sid):
    if sid in MARK:
        return "标注对话"
    if sid not in TOOL:
        return "别的"
    return "修工具:机制本身" if sid == "e2e29642" and any(a <= ts[5:16] <= b for a, b in META) else "修工具:具体毛病"


keep = []
for ts, sid, t in rows:
    last = next((k for k in reversed(keep) if k[1] == sid), None)
    if last and len(t) > 12 and SequenceMatcher(None, last[2][:600], t[:600]).ratio() > .8:
        keep.remove(last)
    keep.append((ts, sid, t))
print("条数(去重后)", dict(collections.Counter(kind(a, b) for a, b, _ in keep)))
at = lambda ts: datetime.fromisoformat(ts.replace("Z", "+00:00"))
for cap in (5, 10):
    mins = collections.Counter()
    for a, b in zip(rows, rows[1:]):
        mins[kind(b[0], b[1])] += min((at(b[0]) - at(a[0])).total_seconds() / 60, cap)
    print(f"小时(每段最多 {cap} 分钟)", {k: round(v / 60, 1) for k, v in mins.items()})
