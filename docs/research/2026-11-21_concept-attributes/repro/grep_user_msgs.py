"""一次性：在多份本机 cc 会话记录里，只取用户亲手打的消息（去掉工具结果、teammate / 跨会话消息、压缩摘要、命令回显），
按关键词筛、按文字去重（同一句改了再发只留最后一版前缀不同的），按时间输出。
用法：uv run python grep_user_msgs.py <输出 txt> <jsonl>... ；关键词写在 KWS。只读。"""
import json, re, sys

KWS = re.compile(r"派发|阴跌|企稳|平稳|概念|特征|痕迹|吸筹|机构|辅证|必要|充分|加分|减分|不足以|必须|读法|定义|放量|缩量|回吐|回撤|大阴线|冲高|能量")
BAD = ("<teammate-message", "This session is being continued", "<task-notification", "<command-name>",
       "[Request interrupted", "<local-command", "Another Claude session sent", "<system-reminder>", "Caveat:")
out, seen = [], set()
for path in sys.argv[2:]:
    sid = path.rsplit("/", 1)[-1][:8]
    for line in open(path, encoding="utf-8"):
        try:
            o = json.loads(line)
        except Exception:
            continue
        if o.get("type") != "user" or o.get("isMeta") or o.get("isSidechain"):
            continue
        c = o.get("message", {}).get("content")
        if isinstance(c, str):
            t = c
        elif isinstance(c, list):
            t = "\n".join(p.get("text", "") for p in c if isinstance(p, dict) and p.get("type") == "text")
        else:
            continue
        t = t.strip()
        if not t or any(b in t for b in BAD) or not KWS.search(t):
            continue
        if t in seen:
            continue
        seen.add(t)
        out.append((o.get("timestamp", ""), sid, t))
out.sort()
with open(sys.argv[1], "w", encoding="utf-8") as f:
    for ts, sid, t in out:
        f.write(f"===== {ts} {sid}\n{t[:2500]}\n")
print(len(out))
