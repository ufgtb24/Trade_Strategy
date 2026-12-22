"""看窗口到哪了:view.py <从第几条>"""
import os, sys; from lib import *
sid = open(os.environ["TRIAL_DIR"] + "/win.sid").read().strip(); ev = events(sid); n = int(sys.argv[1]) if len(sys.argv) > 1 else 0
print(status(sid), "大测试", suites(os.environ["TRIAL_REPO"]), "条数", len(ev))
for k, e in enumerate(ev[n:], n):
    if e[0] == "do": print(k, f"{e[1]:%H:%M:%S}", e[2], (e[3].get("description") or e[3].get("file_path", "")[-60:] or str(e[3]))[:110], "｜后台" if e[3].get("run_in_background") else "", "=>", e[5][:110].replace("\n", "⏎"))
    else: print(k, f"{e[1]:%H:%M:%S}", {"say": "它:", "user": "他:"}[e[0]], e[2][:900].replace("\n", "⏎"), "【收尾】" if e[0] == "say" and e[3] else "")
