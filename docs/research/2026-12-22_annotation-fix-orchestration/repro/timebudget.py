"""拆一段对话的墙上时间:每一刻归「某类命令在跑 / 模型在想在写 / 等用户」。一次性研究脚本。

timebudget.py <jsonl> [起 HH:MM:SS 或完整时刻] [止] [--slow 秒]
命令按内容归类;几条同时在跑时,一刻只归给排在前面的那类(CATS 的次序)。
"""
import json, re, sys, datetime as dt
from collections import defaultdict
a = [x for x in sys.argv[1:] if not x.startswith("--")]; slow = float(sys.argv[sys.argv.index("--slow")+1]) if "--slow" in sys.argv else 1e9
if "--slow" in sys.argv: a.remove(sys.argv[sys.argv.index("--slow")+1])
P = lambda s: dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
rec = [json.loads(l) for l in open(a[0], encoding="utf-8") if l.strip()]
rec = [d for d in rec if d.get("timestamp") and d.get("type") in ("user", "assistant", "attachment", "queue-operation", "system")]
CATS = [("等审查/首读(子代理)", r"__agent__"), ("顾问(advisor)", r"__advisor__"),
        ("页面测试·看页面", r"runSpec|playwright|look\.sh|look\.ts|\.test-suite-e2e|page_screenshot"),
        ("全量测试", r"run_suite|vue-tsc.*pytest|pytest.*vue-tsc"),
        ("单元测试", r"vitest|pytest|vue-tsc|tests/"), ("建副本·装依赖", r"worktree add|uv sync|npm ci|worktree_prep"),
        ("提交·合并", r"git (-C \S+ )?(commit|merge|cherry-pick|rebase)"), ("读写文件·查", r".")]
def cat(name, inp):
    if name in ("Agent", "Task"): return CATS[0][0]
    if name in ("SendMessage", "ToolSearch", "AskUserQuestion"): return {"AskUserQuestion": "等用户(选择框)"}.get(name, "读写文件·查")
    s = json.dumps(inp, ensure_ascii=False)
    if name != "Bash": return "读写文件·查"
    c = inp.get("command", "")
    # 只看会跑起来的那半:去掉 heredoc 正文
    c = re.sub(r"<<-?'?\"?(\w+)'?\"?.*?\n\1\b", "", c, flags=re.S)
    for k, r in CATS[2:]:
        if re.search(r, c): return k
    return "读写文件·查"
use, spans, bg = {}, [], {}
# 后台的命令与子代理:工具结果当场就回了,真正的结束看完成通知(里面有 tool-use-id)
for d in rec:
    x = json.dumps(d.get("content") or (d.get("message") or {}).get("content") or "", ensure_ascii=False)
    if "<task-notification>" in x:
        for m in re.findall(r"<tool-use-id>(toolu_\w+)</tool-use-id>", x): bg.setdefault(m, P(d["timestamp"]))
for d in rec:
    t = P(d["timestamp"]); c = (d.get("message") or {}).get("content")
    if d["type"] == "assistant":
        for b in c if isinstance(c, list) else []:
            if b["type"] == "tool_use": use[b["id"]] = (t, b["name"], b.get("input") or {})
            if b["type"] == "server_tool_use": use[b["id"]] = (t, "__advisor__", {})
            if b["type"].endswith("advisor_tool_result") or b["type"].startswith("advisor"):
                k = [i for i, v in use.items() if v[1] == "__advisor__"]
                if k: spans.append((use.pop(k[-1])[0], t, "顾问(advisor)", "advisor"))
    if d["type"] == "user" and isinstance(c, list):
        for b in c:
            if b["type"] == "tool_result" and b["tool_use_id"] in use:
                t = P(d["timestamp"]); s, n, i = use.pop(b["tool_use_id"]); t = max(t, bg.get(b["tool_use_id"], t)); spans.append((s, t, cat(n, i), (n + ": " + (i.get("description") or i.get("command") or json.dumps(i, ensure_ascii=False)))[:110], b["tool_use_id"] in bg))
# 等用户:模型一回合收尾(stop_reason end_turn)到下一条他打的字
human = [P(d["timestamp"]) for d in rec if d["type"] == "user" and (d.get("origin") or {}).get("kind") == "human" and not d.get("isMeta")]
ends = [P(d["timestamp"]) for d in rec if d["type"] == "assistant" and (d.get("message") or {}).get("stop_reason") == "end_turn"]
wake = sorted(P(d["timestamp"]) for d in rec if d["type"] == "user" and not isinstance((d.get("message") or {}).get("content"), list) or d["type"] == "user" and any(b.get("type") == "text" for b in d["message"]["content"]) and not d.get("isMeta"))
idle = [(e, next((w for w in wake if w > e), None)) for e in ends]
first, last = P(rec[0]["timestamp"]), P(rec[-1]["timestamp"])
day = first.date().isoformat()
at = lambda s: P((s if "T" in s else f"{day}T{s}") + "+00:00")
A, B = (at(a[1]) if len(a) > 1 else first), (at(a[2]) if len(a) > 2 else last)
for h in human:
    e = [x for x in ends if x < h]
    if e and not any(s < h and s > e[-1] for s, *_ in spans): spans.append((e[-1], h, "等用户", ""))
pts = sorted({A, B, *(max(A, min(B, x)) for s in spans + idle for x in s[:2] if x)})
order = ["等用户", "等用户(选择框)"] + [k for k, _ in CATS]
tot = defaultdict(float)
for x, y in zip(pts, pts[1:]):
    on = [s[2] for s in spans if s[0] <= x and s[1] >= y]
    off = any(e <= x and (w is None or w >= y) for e, w in idle)
    if on and off and "等用户" not in on: k = "干等后台:" + min(on, key=order.index)
    elif on and "等用户" in on: k = "等用户"
    else:
        fg = [s[2] for s in spans if s[0] <= x and s[1] >= y and not (s[4] if len(s) > 4 else False)]
        k = min(fg, key=order.index) if fg else "模型在想在写" + ("(后台同时在跑)" if on else "")
    tot[k] += (y - x).total_seconds()
T = (B - A).total_seconds()
print(f"{A:%m-%d %H:%M:%S} → {B:%H:%M:%S} 共 {T/60:.1f} 分")
for k, v in sorted(tot.items(), key=lambda x: -x[1]): print(f"  {v/60:6.1f} 分 {v/T*100:4.0f}%  {k}")
for s, e, k, x, *_ in sorted(spans, key=lambda s: s[:2]):
    if (e - s).total_seconds() >= slow and s >= A and e <= B and k != "等用户": print(f"  {s:%H:%M:%S} {(e-s).total_seconds():5.0f}s {k} | {x}")
