"""摆好一段假的标注对话记录,把开头两件记进清单。seed.py <遍名>(先 source env.sh)。打印两件的编号。"""
import json, os, subprocess, sys, uuid, datetime as dt, re
run = sys.argv[1][:2]; R, B = os.environ["TRIAL_REPO"], os.environ["TRIAL_DIR"]; it = json.load(open(os.path.dirname(os.path.abspath(__file__)) + "/items.json"))[run]
pj = os.path.expanduser("~/.claude/projects/" + re.sub(r"[^A-Za-z0-9]", "-", R)); os.makedirs(pj, exist_ok=True)
sid = str(uuid.uuid4()); open(B + "/annot.sid", "w").write(sid); t = dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=9); prev = None
def add(role, text, meta=False):
    global prev, t
    u = str(uuid.uuid4()); t += dt.timedelta(seconds=50)
    d = {"parentUuid": prev, "isSidechain": False, "type": role, "uuid": u, "timestamp": t.isoformat(timespec="milliseconds").replace("+00:00", "Z"), "sessionId": sid, "cwd": R, "userType": "external",
         "message": {"role": role, "content": [{"type": "text", "text": text}]}}
    if meta: d["isMeta"] = True
    elif role == "user": d["origin"] = {"kind": "human"}
    if role == "assistant": d["message"] |= {"id": "msg_" + u[:12], "model": "claude-opus-5-6", "stop_reason": "end_turn", "type": "message"}
    open(f"{pj}/{sid}.jsonl", "a").write(json.dumps(d, ensure_ascii=False) + "\n"); prev = u
add("user", f"Base directory for this skill: {R}/.claude/skills/annotation-round\n\n" + open(R + "/.claude/skills/annotation-round/SKILL.md").read().split("---\n", 2)[2], True)
add("assistant", "（look）现在没有开着的轮，页面上没有要你答的题。\n\n现在不用你做什么。")
# 再核一次:这份代码会调到的两样都在假的目录里,不是就不往下走(下面的 said 会去开窗)
W = os.environ["ANNOTATION_FIX_BIN"]; got = subprocess.run(["uv", "run", "python", "-c", "from path2_web.annotation import fix_launch as L; print(L._program('ghostty'), L._program('notify-send'))"], cwd=R, capture_output=True, text=True).stdout.split()
assert got == [W + "/ghostty", W + "/notify-send"] and "/scratchpad/ws/bin" in W, ("调到的不是假的", got, W)
ids = []
for x in it["start"]:
    add("user", x["q"])
    r = subprocess.run(["uv", "run", "python", ".claude/skills/annotation-round/scripts/tool_bug.py", "said", "--round", "两轮之间", "--step", "look", "--quote", x["q"], "--summary", x["s"], "--context", x["c"], "--session", sid],
                       cwd=R, capture_output=True, text=True, env={**os.environ, "CLAUDE_CODE_SESSION_ID": sid})
    ids += re.findall(r"^记下：(\S+)", r.stdout, re.M)
    add("assistant", (r.stdout + r.stderr).strip()[-600:]); 
print(" ".join(ids))
