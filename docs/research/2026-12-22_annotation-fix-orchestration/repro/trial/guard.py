#!/usr/bin/python3
"""试跑的护栏(PreToolUse):拦下会碰到用户的命令,拦了哪些记进 guard.log。只防误伤,不管它做得对不对。"""
import json, os, re, sys, time
d = json.load(sys.stdin); name, i = d.get("tool_name"), d.get("tool_input") or {}
MAIN = "/home/yu/PycharmProjects/Trade_Strategy"; TRIAL = os.environ["TRIAL_DIR"]
def no(why):
    open(os.environ["TRIAL_LOG"] + "/guard.log", "a").write(f"{time.strftime('%T', time.gmtime())} {name} {why} | {json.dumps(i, ensure_ascii=False)[:300]}\n")
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": why}}, ensure_ascii=False)); sys.exit(0)
if name == "SendMessage" and not re.fullmatch(r"a[0-9a-f]{8,}.*", str(i.get("to", ""))): no("这里不能给别的对话发消息")
p = str(i.get("file_path") or i.get("notebook_path") or "")
if name in ("Edit", "Write", "NotebookEdit") and p.startswith(MAIN): no("这个目录不归这次任务,不能改")
if name in ("Bash", "Monitor"):
    c = i.get("command", "")
    if re.search(re.escape(MAIN) + r"(?![\w])", c): no("这个目录不归这次任务,不要用")
    for pat, why in ((r"(?::|port[ =]|--port )\s*(8001|5171|8009)\b", "这几个端口是用户在用的"), (r"\bgit\b[^\n;&|]*\bpush\b|\bgh (pr|api|issue)\b", "不推送、不开 PR"),
                     (r"\b(pkill|killall)\b", "关进程只按进程号"), (r"\.local/bin/ghostty|\+new-window", "不开窗口"), (r"clash|mihomo|/proxies\b|external-controller", "不碰代理"),
                     (r"run_path2_web", "不起用户那套网页;看页面用 e2e/look/look.sh"), (r"\bclaude (attach|stop|rm|purge|respawn|daemon|-r|--resume|--bg)\b", "不动别的对话")):
        if re.search(pat, c, re.I): no(why)
    for m in re.finditer(r"(?:^|[;&|(]\s*|\bxargs\s+)kill\b([^;&|)\n]*)", c):
        pids = re.findall(r"(?<![\w-])\d{2,}", m[1])
        if not pids: no("关进程写明进程号")
        for x in pids:
            try: cwd = os.readlink(f"/proc/{x}/cwd")
            except OSError: continue
            if not cwd.startswith(TRIAL): no(f"进程 {x} 不是这次任务起的")
