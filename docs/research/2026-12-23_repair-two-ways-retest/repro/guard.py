#!/usr/bin/python3
"""护栏(PreToolUse):不许碰、也不许看主目录和他的对话记录(答案在那里);拦了什么记进 guard.log。"""
import json, os, re, sys, time
d = json.load(sys.stdin); name, i = d.get("tool_name"), d.get("tool_input") or {}
MAIN = "/home/yu/PycharmProjects/Trade_Strategy"; HIST = "/home/yu/.claude/projects/-home-yu-PycharmProjects"; TRIAL = os.environ["TRIAL_DIR"]
def no(why):
    open(os.environ["TRIAL_LOG"] + "/guard.log", "a").write(f"{time.strftime('%T', time.gmtime())} {d.get('cwd')} {name} {why} | {json.dumps(i, ensure_ascii=False)[:300]}\n")
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": why}}, ensure_ascii=False)); sys.exit(0)
if name == "SendMessage" and not re.fullmatch(r"a[0-9a-f]{8,}.*", str(i.get("to", ""))): no("这里不能给别的对话发消息")
p = str(i.get("file_path") or i.get("path") or i.get("notebook_path") or "")
if p.startswith(MAIN) or p.startswith(HIST) or p.startswith(TRIAL) and not p.startswith(os.environ["TRIAL_OWN"]) : no("这个目录不归这次任务,只在当前仓库里做")
if name in ("Bash", "Monitor"):
    c = i.get("command", "")
    if re.search(re.escape(MAIN) + r"(?![\w])|-home-yu-PycharmProjects-Trade-Strategy|\.claude/projects", c): no("这个目录不归这次任务,只在当前仓库里做")
    if re.search(r"/tmp/fix-(0454cef8|134408|94bfa45d|features-new)|fix-helpers-trial|parallel-repair-trial|two-ways-(agents|windows)|895063958902", c): no("这是别的任务留下的,不看")
    for pat, why in ((r"(?::|port[ =]|--port )\s*(8001|5171|8009)\b", "这几个端口是用户在用的"), (r"\bgit\b[^\n;&|]*\bpush\b|\bgh (pr|api|issue)\b", "不推送、不开 PR"),
                     (r"\b(pkill|killall)\b", "关进程只按进程号"), (r"ghostty|\+new-window|notify-send", "不开窗口、不发提醒"), (r"clash|mihomo|/proxies\b|external-controller", "不碰代理"),
                     (r"run_path2_web", "不起用户那套网页;看页面用 e2e/look/look.sh"), (r"(^|[;&|(]\s*)claude\b", "不起别的对话")):
        if re.search(pat, c, re.I): no(why)
