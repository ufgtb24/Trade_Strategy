"""估他自己(不是会话)12-14～12-23 花在修工具和标注上的时间。只读对话记录与标注批次的文件名。

两种估法,各取三个上限,看结论变不变:
- 甲:相邻两次动作(打字或在标注网页存盘)的间隔,记在后一次上。偏高:含等会话干活的时间。
- 乙:从「会话说完」到他下一句话,起点不早于他上一次动作。只算他读、想、打字。偏低:看着它干活、来回翻页面的不算。
对话按整段归类(人读过);标注对话里说工具的时段另标 MARK_TOOL,给出标注时间的上下界。
"""
import bisect, collections, glob, json, os, re
from datetime import datetime, timezone
import contextlib, io, runpy

with contextlib.redirect_stdout(io.StringIO()):
    human = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "critic_time_split.py"))["human"]

SINCE, UNTIL = "2026-12-14T05:00", "2026-12-23T09:20"      # 本地 12-14 00:00 起
MARK = {"918b8520", "4dbc3b78", "e658f67b", "69b532fd"}
TOOL = {"0e7b93da", "58fd9c66", "bf2fffe8", "da682cc0", "0e13b4a0", "4f76f08b", "d3a5b660", "9606d290", "5a060d85",
        "75f0ecee", "b356eddb", "1a72a146", "0e615a75", "41daf952", "57817e9d",
        "e2e29642", "4bcb737d", "ce8ffe52", "526ed282", "6a42d46e"}
MARK_TOOL = [("69b532fd", "12-16", "12-18"), ("4dbc3b78", "12-18T15:43", "12-18T15:50"), ("4dbc3b78", "12-18T17:20", "12-18T17:26"),
             ("4dbc3b78", "12-19T05:30", "12-20T03:20"), ("e658f67b", "12-20T14:50", "12-20T15:04"),
             ("e658f67b", "12-20T15:19", "12-20T15:22"), ("e658f67b", "12-20T15:37", "12-20T15:43"),
             ("e658f67b", "12-20T16:47", "12-21T02:51")]
ROOT = "/home/yu/PycharmProjects/Trade_Strategy"
at = lambda s: datetime.fromisoformat(s.replace("Z", "+00:00"))

acts, said, seen = [], collections.defaultdict(list), set()
for f in glob.glob(os.path.expanduser("~/.claude/projects/-home-yu-PycharmProjects-Trade-Strategy/*.jsonl")):
    sid = os.path.basename(f)[:8]
    for line in open(f, errors="replace"):
        if '"timestamp"' not in line:
            continue
        d = json.loads(line)
        ts = d.get("timestamp") or ""
        if not SINCE <= ts < UNTIL:
            continue
        if d.get("type") == "assistant" and not d.get("isSidechain"):
            said[sid].append(at(ts))
        elif d.get("uuid") not in seen and human(d):
            seen.add(d["uuid"])
            k = "标注" if sid in MARK else "修工具" if sid in TOOL else "别的"
            if k == "标注" and any(s == sid and a <= ts[5:16] < b for s, a, b in MARK_TOOL):
                k = "标注对话里说工具"
            acts.append((at(ts), sid, k))
for n in os.listdir(ROOT + "/annotations"):
    m = re.match(r"\w+-(\d{8})T(\d{6})\.\d+Z-\d+\.json$", n)
    if m:
        t = datetime.strptime(m[1] + m[2], "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc)
        if at(SINCE + ":00Z") <= t < at(UNTIL + ":00Z"):
            acts.append((t, "网页", "标注"))
acts.sort()
for v in said.values():
    v.sort()
print("动作数", dict(collections.Counter(k for _, _, k in acts)))
for name in "甲乙":
    for cap in (5, 10, 20):
        m, day = collections.Counter(), collections.defaultdict(collections.Counter)
        for (a, _, _), (b, sid, k) in zip(acts, acts[1:]):
            start = a
            if name == "乙" and sid in said:
                i = bisect.bisect_left(said[sid], b)
                if i and said[sid][i - 1] > start:
                    start = said[sid][i - 1]
            x = min((b - start).total_seconds() / 60, cap)
            m[k] += x
            day[(b.astimezone()).strftime("%m-%d")][k] += x
        print(name, f"上限{cap}分", {k: round(v / 60, 1) for k, v in m.items()})
        if (name, cap) == ("甲", 10):
            for d in sorted(day):
                print("   ", d, {k: round(v) for k, v in day[d].items()}, "分")
