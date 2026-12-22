"""开窗判定的原型:用 ghostty 开一个 claude,按预先定好的会话编号等它登记。一次性试验脚本。

open_probe.py <情形名> <工作目录> <命令模板,{sid} 会换成编号> [最多等几秒]
打印每个判据第几秒出现:登记(sessions/*.json 有这个编号)、状态第一次 idle/waiting、记录里出现模型回话 / 报错。
"""
import glob, json, os, subprocess, sys, time, uuid
case, cwd, tmpl = sys.argv[1:4]; limit = float(sys.argv[4]) if len(sys.argv) > 4 else 20
sid = str(uuid.uuid4()); st = os.environ["PROBE"] + "/s/" + case; os.makedirs(st, exist_ok=True)
cfg = os.environ.get("PROBE_CFG") or os.path.expanduser("~/.claude")
env = {**os.environ, "FAKE_ST": st}
t0 = time.time()
rc = subprocess.run(["ghostty", "+new-window", f"--working-directory={cwd}", "-e", "bash", "-ic", tmpl.replace("{sid}", sid)], env=env).returncode
print(f"[{case}] ghostty 返回 {rc}")
seen = {}
def reg():
    for f in glob.glob(cfg + "/sessions/*.json"):
        try: d = json.load(open(f))
        except Exception: continue
        if d.get("sessionId") == sid: return d
def reply():
    for f in glob.glob(cfg + f"/projects/*/{sid}.jsonl"):
        for l in open(f, encoding="utf-8"):
            if '"type":"assistant"' in l:
                d = json.loads(l)
                if d.get("type") == "assistant":
                    t = "".join(b.get("text", "") for b in d["message"]["content"] if b.get("type") == "text")
                    if t: return ("报错回话 " if d.get("isApiErrorMessage") else "回话 ") + t[:80]
while time.time() - t0 < limit:
    d = reg()
    if d and "登记" not in seen: seen["登记"] = f"{time.time()-t0:.1f}s pid={d['pid']}"
    if d and d.get("status") in ("idle", "waiting") and "状态" not in seen: seen["状态"] = f"{time.time()-t0:.1f}s {d['status']}"
    if "回话" not in seen and (r := reply()): seen["回话"] = f"{time.time()-t0:.1f}s {r}"
    if os.path.exists(st + "/rc") and "退出" not in seen: seen["退出"] = f"{time.time()-t0:.1f}s rc={open(st + '/rc').read()}"
    if "回话" in seen or "退出" in seen: break
    time.sleep(0.1)
print("  ", seen or f"{limit:.0f} 秒内什么都没出现")
pid = open(st + "/pid").read()
with open(os.environ["PROBE"] + "/manifest.txt", "a") as m: m.write(f"{case} {pid} {sid} {cwd}\n")
