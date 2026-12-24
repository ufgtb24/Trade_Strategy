#!/usr/bin/env python3
"""长跑驱动样机：在隔离箱外，一轮接一轮开全新的 `claude -p "/goal …"`，状态全在 git 与文件里。
用法: ccmech_driver.py <根目录>
  <根目录>/driver.json   配置，样例见 cc机制.md
  <根目录>/goal.txt      一行短条件，以 /goal 开头；{n} 会换成轮次
  <根目录>/round.txt     本轮要做的事；填好后写进 receipt/本轮.md 给会话读，不塞进 /goal（条件超过 8000 字符会整个不执行，退出码还是 0）
  <根目录>/token.env     一行 CLAUDE_CODE_OAUTH_TOKEN=…（权限 600，不进箱里的任何文件，只当环境变量传）
  <根目录>/work/         会话的仓库，箱里可写；rounds/<轮次>.md 是每轮记录，submit/*.json 是送检申请
  <根目录>/receipt/      评分回执与状态，箱里只读
  <根目录>/out/          驱动自己的日志与状态，箱里看不见
  <根目录>/STOP          放上这个文件，跑完当前一轮就停

没做的，搭建时照规格补：每轮定性质；送检前的两轮拆台（这里收到申请就直接送检）；按候选哈希记账、中断重跑；停止判定。"""
import json, os, pathlib, re, socket, subprocess, sys, threading, time
ROOT = pathlib.Path(sys.argv[1]).resolve(); WORK, OUT, REC = ROOT/"work", ROOT/"out", ROOT/"receipt"
CFG = json.loads((ROOT/"driver.json").read_text()); HERE = pathlib.Path(__file__).resolve().parent
SYS = ["--ro-bind", "/usr", "/usr", "--ro-bind", "/etc", "/etc", "--symlink", "usr/bin", "/bin", "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib64", "/lib64",
       "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp"]
for d in (OUT, REC, ROOT/"home", OUT/"net"): d.mkdir(exist_ok=True)

def log(m):
    with open(OUT/"driver.log", "a") as f: f.write(time.strftime("%F %T ") + m + "\n")

def git(*a, cwd=None):
    """会话能改 work/.git 里的钩子和配置，箱外直接跑 git 就等于替它执行，所以对 work/ 的 git 一律关进断网小箱。"""
    if cwd: return subprocess.run(["git", "-C", str(cwd), *a], capture_output=True, text=True)
    return subprocess.run(["bwrap", *SYS, "--bind", str(WORK), "/work", "--chdir", "/work", "--unshare-net", "--unshare-pid", "--die-with-parent",
                           "--clearenv", "--setenv", "PATH", "/usr/bin:/bin", "--setenv", "HOME", "/tmp", "git", *a], capture_output=True, text=True)

def state(**kw):
    p = OUT/"state.json"; s = json.loads(p.read_text()) if p.exists() else {"round": 0, "fails": 0, "alert": "", "week": 0, "week_reset": 0, "starts": 0}
    if kw: s.update(kw); t = p.with_suffix(".tmp"); t.write_text(json.dumps(s, ensure_ascii=False)); t.replace(p)
    return s

def box(cmd):
    """隔离箱：只挂系统目录、cc 二进制、工作目录(写)、回执(只读)和配置里列的只读目录；网络只剩 gate 这一个口子。"""
    a = ["bwrap", *SYS, "--ro-bind", CFG["claude"], "/opt/claude",
         "--bind", str(ROOT/"home"), "/home/w", "--bind", str(WORK), "/work", "--ro-bind", str(REC), "/receipt", "--ro-bind", str(OUT/"net"), "/net"]
    for src, dst in CFG.get("ro", {}).items(): a += ["--ro-bind", os.path.expanduser(src), dst]
    return a + ["--chdir", "/work", "--unshare-net", "--unshare-pid", "--unshare-ipc", "--die-with-parent", "/bin/bash", "-c",
                'socat TCP-LISTEN:8888,fork,reuseaddr,bind=127.0.0.1 UNIX-CONNECT:/net/gate.sock 2>/dev/null & sleep 0.5; "$@"', "_", *cmd]

def wait_net():
    first = True
    while True:
        try: socket.create_connection(("127.0.0.1", CFG["proxy_port"]), 3).close(); return
        except OSError:
            if first: log("代理端口不通，等（不动代理设置）"); first = False
            time.sleep(15)

def gate():
    """出网口死了就重开。"""
    p = getattr(gate, "p", None)
    if p is None or p.poll() is not None:
        gate.p = subprocess.Popen([sys.executable, "-I", str(HERE/"indep_box_gate.py"), str(OUT/"net"/"gate.sock"), str(OUT/"gate.log")], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)

def classify(rc, res, killed):
    """把一轮的结局归类。退出码 0 只说明会话正常退出，不说明活干完了。"""
    if killed or not res: return "卡死" if killed else "被杀"
    if not res.get("is_error"): return "正常退出"
    st, txt = res.get("api_error_status"), str(res.get("result"))
    if st in (401, 403) or "authenticate" in txt or "/login" in txt: return "登录失效"
    if st == 429: return "撞额度"
    if st and st >= 500: return "服务过载"
    if st is None and re.search(r"ECONN|ENOTFOUND|connect|timed? ?out|network", txt, re.I): return "断网"
    return "其他错误"

def run_round(n, prompt):
    env = {"PATH": "/opt:/usr/bin:/bin", "HOME": "/home/w", "LANG": "C.UTF-8", "HTTPS_PROXY": "http://127.0.0.1:8888", "https_proxy": "http://127.0.0.1:8888",
           "DISABLE_AUTOUPDATER": "1", "CLAUDE_CODE_RETRY_WATCHDOG": "1", "CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS": "0", "CLAUDE_CODE_TOOL_MEMORY_LIMIT": CFG["tool_mem"]}
    if (ROOT/"token.env").exists(): k, v = (ROOT/"token.env").read_text().strip().split("=", 1); env[k] = v
    cmd = box(["claude", "-p", prompt, "--model", CFG["model"], "--permission-mode", "bypassPermissions", "--strict-mcp-config",
               "--disallowedTools", "WebSearch,RemoteTrigger,SavePlugin", "--output-format", "stream-json", "--verbose"])
    t0 = time.time(); st = {"last": t0, "res": {}, "reset": 0, "waited": 0}; killed = False
    def read(p, f):
        for line in p.stdout:
            gap = time.time()-st["last"]; f.write(line); f.flush(); st["last"] = time.time()        # 等额度、断网重试、前台长命令都会每 30 秒冒一行，所以不会误判成卡死
            try: d = json.loads(line)
            except ValueError: continue
            if d.get("type") == "rate_limit_event":
                r = d["rate_limit_info"]; w = r.get("unifiedWindows", {}).get("seven_day")
                if w: state(week=w["utilization"], week_reset=w["resetsAt"])
                if r.get("status") == "rejected": st["reset"] = r.get("resetsAt", 0)
            if d.get("subtype") == "api_retry":
                st["waited"] += gap; u = d.get("usage_limit"); state(alert=f"等额度到 {time.strftime('%F %H:%M', time.localtime(u['resets_at']))}" if u else f"重试中：{d.get('error')}")
            elif d.get("type") == "assistant": state(alert="")
            if d.get("type") == "result": st["res"] = d
    with open(OUT/f"round{n}.jsonl", "a") as f, open(OUT/f"round{n}.err", "a") as e:
        p = subprocess.Popen(cmd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=e, text=True)
        (OUT/"pid").write_text(str(p.pid)); t = threading.Thread(target=read, args=(p, f)); t.start()
        while p.poll() is None:
            gate()
            if time.time()-st["last"] > CFG["silent_s"] or time.time()-t0-st["waited"] > CFG["round_s"]: killed = True; p.terminate(); time.sleep(10); p.kill()
            time.sleep(1)
        t.join(20)
    return classify(p.returncode, st["res"], killed), p.returncode, st["reset"], time.time()-t0

def grade():
    """两轮之间，箱外跑评分，回执写进只读目录。评分命令由配置给，记账归它。
    样机简化：收到申请就送。正式版里 `lab submit` 只算报名，驱动先排两轮拆台，都没拆动才走到这里。"""
    for f in sorted((WORK/"submit").glob("*.json")):
        if f.is_file() and not f.is_symlink() and not (REC/f"{f.stem}.txt").exists(): log(f"送检 {f.name}"); subprocess.run([*CFG["grader"], str(f), str(REC/f"{f.stem}.txt")])

def publish(note):
    s = state(); st = ROOT/"status"
    if not st.exists(): return
    (st/"README.md").write_text(f"# 现状\n\n- 更新：{time.strftime('%F %T')}\n- 已完成轮数：{s['round']}\n- 上一轮：{note}\n- 要留意：{s['alert'] or '无'}\n- 本周额度：{s['week']}\n- 送检回执：{len(list(REC.glob('*.txt')))} 份\n")
    git("add", "-A", cwd=st); git("commit", "-qm", f"状态 {time.strftime('%F %T')}", cwd=st)
    if git("push", "-q", cwd=st).returncode: log("状态页没推上去，下次再推")

def quota_wait():
    """把每周额度按天匀着用，默认只用七成。恢复时间过了就当作归零。"""
    s = state(); now = time.time()
    if now >= s["week_reset"]: return 0
    gone = 1-(s["week_reset"]-now)/(7*86400); return 1800 if s["week"] >= CFG["week_share"]*min(1, gone+1/7) else 0

s = state(starts=state()["starts"]+1); log(f"驱动启动 pid={os.getpid()} 第 {s['starts']} 次")
if s["starts"] > 1: w = min(21600, 30*2**(s["starts"]-1)); state(alert=f"驱动连续重启 {s['starts']} 次"); log(f"上次没跑完一轮就退了，先等 {w} 秒"); time.sleep(w)
while True:
    s = state(); n = s["round"]+1
    if (ROOT/"STOP").exists() or n > CFG["max_rounds"] or (REC/"FINAL").exists(): log("到停止条件，退出"); break
    if quota_wait(): state(alert="本周额度用到今天的份了，等"); time.sleep(quota_wait() or 1); continue
    wait_net(); gate(); left = ""
    if git("status", "--porcelain").stdout.strip():
        git("add", "-A"); git("commit", "-qm", f"驱动：收起第 {n} 轮中断时的残留"); left = "上一次中断了，残留在最新一笔提交里，先核对再接着用。"
    fill = lambda f: (ROOT/f).read_text().strip().replace("{n}", str(n)).replace("{left}", left)
    (REC/"本轮.md").write_text(fill("round.txt")+"\n")
    how, rc, reset, sec = run_round(n, fill("goal.txt"))
    done = (WORK/"rounds"/f"{n}.md").exists() and git("log", "-1", "--format=%s").stdout.startswith(f"第 {n} 轮")   # 驱动自己收残留的那笔以「驱动：」开头，不算
    note = f"第 {n} 轮 {how} 退出码={rc} 记录齐={done} 用时={sec:.0f}秒"; log(note); grade()
    if done: state(round=n, fails=0, alert=""); publish(note); state(starts=0); continue
    k = s["fails"]+1
    w = {"登录失效": 3600, "撞额度": max(60, reset+60-time.time())}.get(how) or (min(3600, 60*2**k) if how in ("断网", "服务过载", "其他错误") or k >= 3 else 10)
    state(fails=k, alert=f"{how}，连续 {k} 次没成" if k >= 3 or how == "登录失效" else ""); log(f"{w:.0f} 秒后重来"); publish(note); state(starts=0); time.sleep(w)   # starts 归零放在整轮收完之后：评分、推送里崩了也算没跑完
