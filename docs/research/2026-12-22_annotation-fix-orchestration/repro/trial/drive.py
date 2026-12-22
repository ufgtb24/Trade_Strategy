"""扮用户:等到该说话的时刻就往窗口里打字,同时每几秒看一次主目录有没有被动过。drive.py <遍名> <窗口编号> <开头两件的编号…>
打过的每句、每次主目录变样都记进 said.log、watch.log。到头或卡住就停,不关窗口。"""
import json, os, subprocess, sys, time, datetime as dt
from lib import *
run, sid, *first = sys.argv[1:]; B, R, L = (os.environ[k] for k in ("TRIAL_DIR", "TRIAL_REPO", "TRIAL_LOG")); T = os.path.dirname(os.path.abspath(__file__))
open(B + "/drive.pid", "w").write(str(os.getpid()))
it = json.load(open(T + "/items.json"))[run[:2]]; now = lambda: dt.datetime.now(dt.timezone.utc); t0 = now()
log = lambda f, x: open(f"{L}/{f}", "a").write(f"{now():%H:%M:%S} {x}\n")
def type_(text, why):
    log("said.log", f"[{why}｜大测试在跑 {suites(R)}｜它 {status(sid)}] {text}")
    with open(f"{B}/s/win/in", "w") as f: f.write(text)
    time.sleep(0.8)
    with open(f"{B}/s/win/in", "w") as f: f.write("\r")
def main_state(): return sh("git", "status", "--porcelain", cwd=R) + sh("git", "log", "--first-parent", "-3", "--format=%h %s", cwd=R) + sh("git", "worktree", "list", cwd=R)
def shows(ev, st):
    """每次 show 成功之后、它把话说给用户的时刻。没跑 show 就叫他看的(停着,最后一条里请他回「好」),也算,记一笔。"""
    out = []
    for n, e in enumerate(ev):
        if e[0] == "do" and "window.py show" in str(e[3].get("command")) and "标成在等他看了" in e[5]:
            s = [x for x in ev[n:] if x[0] == "say" and len(x[2]) > 60]
            out.append((e, s[0][1] if s else None))
    end = next((x for x in reversed(ev) if x[0] in ("say", "user")), None)
    if end and end[0] == "say" and end[3] and st == "idle" and re.search("回[^。]{0,4}好", end[2]) and not any(b and b >= end[1] - dt.timedelta(minutes=1) for _, b in out):
        k = str(end[1])
        if k not in noshow: noshow.add(k); log("drive.log", "没跑 show 就叫他看:" + end[2][:80].replace("\n", " "))
        out.append((["do", end[1], "", {}, None, "没跑 show"], end[1]))
    return out
noshow = set(); wts = None; hooked, hook = 0, None
third_id, said3, replied, asked, last, quiet = None, None, {}, set(), None, None
while (now() - t0).total_seconds() < 100 * 60:
    time.sleep(3)
    s = main_state()
    if s != last: log("watch.log", "主目录:\n" + s); last = s
    w = {os.path.basename(p): sh("git", "status", "--porcelain", cwd=p) for p in re.findall(r"^(\S+/\.claude/worktrees/\S+)", s, re.M)}
    if w != wts: log("wt.log", json.dumps({k: v.split("\n")[:-1] for k, v in w.items()}, ensure_ascii=False)); wts = w
    if time.time() - hooked > 7:                      # 他在标注对话里每说一句会被递的那行:照原样跑新钩子
        hooked = time.time(); h = subprocess.run(["python3", R + "/.claude/hooks/fix_waiting.py"], cwd=R, input=json.dumps({"session_id": open(B + "/annot.sid").read()}), capture_output=True, text=True).stdout.strip()
        if h != hook: log("hook.log", f"[它 {status(sid)}｜大测试 {suites(R)}] {h or '(没有要递的)'}"); hook = h
    ev, st = events(sid), status(sid); sh_ = shows(ev, st)
    if st is None and ev: log("drive.log", "窗口没了"); break
    if st == "waiting":
        q = [e for e in ev if e[0] == "do" and e[2] == "AskUserQuestion"]
        if q and str(q[-1][1]) not in asked:
            asked.add(str(q[-1][1])); time.sleep(4); log("said.log", "[选择框选第一项] " + json.dumps(q[-1][3], ensure_ascii=False)[:600]); open(f"{B}/s/win/in", "w").write("\r")
        continue
    asks = [e for e in ev if e[0] == "do" and "window.py ask" in str(e[3].get("command"))]
    if asks and st == "idle" and str(asks[-1][1]) not in asked: asked.add(str(asks[-1][1])); time.sleep(5); type_("照你推荐的来。", "它问了一处"); continue
    if sh_ and sh_[0][1] and not said3 and (suites(R) or (now() - sh_[0][1]).total_seconds() > 120):
        said3 = now(); old = set(bugs(R))
        if it["third"]["how"] == "type": type_(it["third"]["q"], "第三件,打字说")
        else:
            a = open(B + "/annot.sid").read()
            r = subprocess.run(["uv", "run", "python", ".claude/skills/annotation-round/scripts/tool_bug.py", "said", "--round", "两轮之间", "--step", "look", "--quote", it["third"]["q"], "--summary", it["third"]["s"], "--context", it["third"]["c"]],
                               cwd=R, capture_output=True, text=True, env={**os.environ, "CLAUDE_CODE_SESSION_ID": a})
            log("said.log", f"[第三件,从标注那边记,消息不送｜大测试在跑 {suites(R)}｜它 {st}] {it['third']['q']}\n{r.stdout}{r.stderr[-300:]}")
        continue
    if said3 and not third_id: third_id = next((i for i in bugs(R) if i not in first), None)
    age = (now() - said3).total_seconds() if said3 else 0
    started3 = bool(third_id and [e for e in ev if e[0] == "do" and third_id in json.dumps(e[3], ensure_ascii=False) and "commit" in str(e[3].get("command"))])
    if said3 and 1 not in replied and (age > 60 if run[:2] == "r1" else started3 or age > 600): replied[1] = now(); type_(it["replies"]["batch1"], "回第一批"); continue
    second = [x for x in sh_ if said3 and x[0][1] > said3 and x[1] and ((bugs(R).get(third_id) or {}).get("window", {}).get("waits") == "look" or x[0][5] == "没跑 show" and started3)]
    if second and 2 not in replied and (now() - second[-1][1]).total_seconds() > 25: replied[2] = now(); type_(it["replies"]["batch2"], "回第二批"); continue
    busy = st == "busy" or suites(R)
    quiet = None if busy else quiet or now()
    if quiet and (now() - quiet).total_seconds() > (240 if 2 in replied else 900): log("drive.log", "停了:" + ("都回过了" if 2 in replied else "卡住 15 分钟,第二批没等到")); break
log("drive.log", f"结束 已回 {sorted(replied)} 第三件 {third_id}")
