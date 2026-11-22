"""票 01：只读列出 new_step 的反馈 note、issue 与 pattern 定义（经 read_annotations），供摆出派发出现的地方。"""
import json, re
from path2_web.config import load_config
from path2_web.annotation.store import read_annotations

state = read_annotations(load_config())["state"]
pat = re.compile(r"派发|机构|获利|离场|套现|盈利|吐回|回吐|阴跌|拉升|放量")
for p in state["patterns"]:
    print("PATTERN", p["name"], "\n", p.get("definition"), "\n")
for f in state["features"]:
    print("FEATURE", f)
print()
for ch in state["charts"]:
    for fb in ch.get("feedback", []):
        txt = (fb.get("note") or "") + json.dumps(fb.get("issue"), ensure_ascii=False)
        if pat.search(txt):
            d = {k: fb.get(k) for k in ("id", "pattern", "app_id", "start", "end", "target", "source", "answer", "note", "issue", "nodes", "family_start", "reference")}
            print("===", ch["symbol"], json.dumps(d, ensure_ascii=False))
    for s in ch.get("samples", []):
        if pat.search(s.get("note") or ""):
            print("SAMPLE", ch["symbol"], json.dumps(s, ensure_ascii=False))
