"""「只等他」的那些分钟里,他人在不在(在任何一个对话里打过字、点过框):前后两次输入隔过 15 分钟的整段算不在。只读,一次性。"""
import json, glob, os, datetime as dt
from items import I, T
TZ = dt.timezone(dt.timedelta(hours=-5)); H = set()
for f in glob.glob(os.path.expanduser("~/.claude/projects/-home-yu-PycharmProjects-Trade-Strategy/*.jsonl")):
    if os.path.getmtime(f) < dt.datetime(2026, 12, 20, tzinfo=TZ).timestamp(): continue
    for l in open(f, encoding="utf-8"):
        try: d = json.loads(l)
        except Exception: continue
        if d.get("type") != "user" or d.get("isMeta") or d.get("isSidechain"): continue
        c = (d.get("message") or {}).get("content")
        ans = isinstance(c, list) and any(b.get("type") == "tool_result" and any(k in str(b.get("content"))[:60] for k in ("questions have been answered", "The user answered")) for b in c)
        if ans or (d.get("origin") or {}).get("kind") == "human":
            H.add(dt.datetime.fromisoformat(d["timestamp"].replace("Z", "+00:00")).astimezone(TZ).replace(tzinfo=None))
H = sorted(H)
W = {"B2": ("12-20 10:42:06", "12-20 11:55:08"), "B6-8": ("12-21 22:54:33", "12-22 01:40:17"), "C1": ("12-22 02:04:26", "12-22 02:13:16"), "B3,4,9": ("12-22 05:42:13", "12-22 07:50:45"),
     "C2": ("12-22 09:40:42", "12-22 10:14:00"), "C3": ("12-22 11:26:33", "12-22 21:14:25"), "D1": ("12-23 03:34:53", "12-23 04:26:56")}
A = B = 0
for k, (s, e) in W.items():
    s, e = T(s), T(e); pts = [x for x in H if s < x < e]; before = max(x for x in H if x <= s); after = min(x for x in H if x >= e)
    seq = [before, *pts, after]; gone = sum((min(y, e) - max(x, s)).total_seconds() / 60 for x, y in zip(seq, seq[1:]) if (y - x).total_seconds() > 900)
    tot = (e - s).total_seconds() / 60; A += tot; B += tot - gone
    print(f"{k}: 只等他 {tot:.0f} 分,其中他在电脑前 {tot-gone:.0f} 分")
print(f"合计 {A:.0f} 分,在电脑前 {B:.0f} 分")
