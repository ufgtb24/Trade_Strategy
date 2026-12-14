"""票 02 清点用的采样器：每秒记一次一遍 e2e 运行的内存与 CPU，按角色、按 worker 聚合后写 JSON 行。

    python3 sample_procs.py <scope 的 cgroup 目录> <输出文件> [<间隔秒>]

采样对象是 scope 里的全部进程（cgroup.procs），一遍运行套一个 systemd scope，所以脱离父进程的后端、被收养的
Chrome 崩溃处理进程也都算在内。每个进程按命令行归到一个角色：
  main（npx / npm / playwright 主进程及中间的 sh）、vite（vite 与 esbuild）、worker（workerProcessEntry.js）、
  chrome、backend（uv 与 annotationBackend.py 的 python，含其子进程）、fixture（夹具脚本等别的 python）、other。
并沿父进程链找到所属的 worker（取它环境变量里的 TEST_WORKER_INDEX / TEST_PARALLEL_INDEX）。

每行记：时刻；scope 的 memory.current、memory.peak、cpu usage_usec、memory.events 里的 oom/oom_kill；
整机的 CPU 忙碌 jiffies 与总 jiffies（/proc/stat，用来算本 scope 以外的负载）、MemAvailable、loadavg；
各角色的 PSS 合计（KiB，smaps_rollup）、RSS 合计、CPU jiffies 合计与进程数；
各 worker 子树（worker 本身 + Chrome + 后端）的 PSS、按角色拆开的 PSS、CPU jiffies。
PSS 把共享页按份摊开，相加不重复（RSS 相加会把 Chrome 各进程共享的部分算好几遍）。
系统 Chrome 启动后会把自己的浏览器主进程挪进它自己建的 systemd scope（app-com.google.Chrome-<进程号>.scope），
不在本遍的 scope 里；所以采样对象取「scope 里的进程」加上「父进程链通到它们的全部进程」，挪出去的记在
out_scope（个数与 PSS），scope 的 memory.current / memory.peak 里不含它们。
退出：scope 目录消失（运行结束、scope 被回收），或收到 SIGTERM。
"""
from __future__ import annotations

import json
import os
import signal
import sys
import time

CG, OUT = sys.argv[1], sys.argv[2]
IV = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
stop = False


def _term(*_):
    """收到 SIGTERM：本次采样写完就退出。"""
    global stop
    stop = True


signal.signal(signal.SIGTERM, _term)


def rd(p: str) -> str | None:
    """读一个 /proc 或 cgroup 文件的全文；读不到（进程已退出等）返回 None。"""
    try:
        with open(p, 'rb') as fh:
            return fh.read().decode('utf-8', 'replace')
    except OSError:
        return None


def role_of(cmd: str) -> str:
    """按命令行给进程归角色（见模块说明）；python 子进程的最终角色由调用方按祖先再定。"""
    if 'workerProcessEntry' in cmd:
        return 'worker'
    if 'annotationBackend.py' in cmd:
        return 'backend'
    if '/chrome' in cmd or 'chrome_crashpad' in cmd:
        return 'chrome'
    if 'vite' in cmd or 'esbuild' in cmd:
        return 'vite'
    if 'playwright' in cmd or cmd.startswith('npm ') or 'npx' in cmd:
        return 'main'
    if 'python' in cmd:
        return 'python'
    return 'other'


def stat_of(pid: int):
    """/proc/<pid>/stat 里的 (父进程号, 用户态加内核态 CPU jiffies, 启动时刻)；进程已退出返回 None。"""
    s = rd(f'/proc/{pid}/stat')
    if not s:
        return None
    r = s.rfind(')')
    f = s[r + 2:].split()
    # f[0]=state f[1]=ppid ... f[11]=utime f[12]=stime f[19]=starttime
    return int(f[1]), int(f[11]) + int(f[12]), int(f[19])


def pss_rss(pid: int):
    """进程的 (PSS, RSS)，单位 KiB，取自 smaps_rollup。"""
    s = rd(f'/proc/{pid}/smaps_rollup')
    pss = rss = 0
    if s:
        for line in s.splitlines():
            if line.startswith('Pss:'):
                pss = int(line.split()[1])
            elif line.startswith('Rss:'):
                rss = int(line.split()[1])
    return pss, rss


worker_env: dict[int, tuple] = {}


def widx(pid: int, kids: list[int]):
    """worker 的 TEST_WORKER_INDEX / TEST_PARALLEL_INDEX：worker 进程的初始环境里没有（Playwright fork 之后才设），
    它起的后端与 Chrome 的环境里有；读到了才缓存。"""
    if pid in worker_env:
        return worker_env[pid]
    for q in [pid, *kids]:
        env = rd(f'/proc/{q}/environ') or ''
        kv = dict(x.split('=', 1) for x in env.split('\0') if '=' in x)
        if 'TEST_WORKER_INDEX' in kv:
            worker_env[pid] = (kv['TEST_WORKER_INDEX'], kv.get('TEST_PARALLEL_INDEX'))
            return worker_env[pid]
    return (f'pid{pid}', None)


def sysstat():
    """整机 CPU 的 (忙碌 jiffies, 总 jiffies)，取 /proc/stat 第一行，空闲 = idle + iowait。"""
    s = rd('/proc/stat') or ''
    f = [int(x) for x in s.splitlines()[0].split()[1:]]
    idle = f[3] + f[4]
    return sum(f) - idle, sum(f)


def meminfo():
    """整机 MemAvailable（KiB）。"""
    for line in (rd('/proc/meminfo') or '').splitlines():
        if line.startswith('MemAvailable:'):
            return int(line.split()[1])
    return None


def cg_events():
    """scope 的 memory.events（含 oom、oom_kill 次数）。"""
    d = {}
    for line in (rd(CG + '/memory.events') or '').splitlines():
        k, v = line.split()
        d[k] = int(v)
    return d


with open(OUT, 'w') as out:
    while not stop and os.path.isdir(CG):
        t = time.time()
        members = {int(x) for x in (rd(CG + '/cgroup.procs') or '').split()}
        allst = {}
        for d in os.listdir('/proc'):
            if d.isdigit():
                st = stat_of(int(d))
                if st:
                    allst[int(d)] = st
        children: dict[int, list[int]] = {}
        for pid, st in allst.items():
            children.setdefault(st[0], []).append(pid)
        procs, stack = set(), [p for p in members if p in allst]
        while stack:  # scope 成员及其全部后代（含挪进 Chrome 自己 scope 的浏览器主进程）
            p = stack.pop()
            if p in procs:
                continue
            procs.add(p)
            stack.extend(children.get(p, []))
        info = {}
        for pid in procs:
            st = allst[pid]
            cmd = (rd(f'/proc/{pid}/cmdline') or '').replace('\0', ' ').strip()
            info[pid] = (st[0], st[1], role_of(cmd))
        out_scope = [0, 0]
        roles: dict[str, list] = {}
        workers: dict[str, dict] = {}
        for pid, (ppid, cpu, role) in info.items():
            pss, rss = pss_rss(pid)
            # 沿父进程链找所属 worker；后端子进程（uv 下的 python、扫描子进程）的角色随祖先里的 backend
            w, eff, p = None, role, pid
            for _ in range(30):
                if p not in info:
                    break
                r = info[p][2]
                if r == 'backend' and eff in ('python', 'other'):
                    eff = 'backend'
                if r == 'worker':
                    w = p
                    break
                p = info[p][0]
            if role == 'python' and eff == 'python':
                eff = 'fixture'
            if pid not in members:
                out_scope[0] += 1; out_scope[1] += pss
            a = roles.setdefault(eff, [0, 0, 0, 0])
            a[0] += pss; a[1] += rss; a[2] += cpu; a[3] += 1
            if w is not None:
                wi, pi = widx(w, children.get(w, []))
                k = f'{wi}'
                d = workers.setdefault(k, {'pid': w, 'par': pi, 'pss': 0, 'cpu': 0, 'by': {}})
                d['pss'] += pss; d['cpu'] += cpu
                d['by'][eff] = d['by'].get(eff, 0) + pss
        busy, total = sysstat()
        cpu_usec = None
        for line in (rd(CG + '/cpu.stat') or '').splitlines():
            if line.startswith('usage_usec '):
                cpu_usec = int(line.split()[1])
        rec = {
            't': round(t, 3), 'dt': round(time.time() - t, 3),
            'cg_cur': int(rd(CG + '/memory.current') or 0), 'cg_peak': int(rd(CG + '/memory.peak') or 0),
            'cg_cpu_usec': cpu_usec, 'cg_ev': cg_events(),
            'sys_busy': busy, 'sys_total': total, 'avail_kb': meminfo(),
            'load': (rd('/proc/loadavg') or '').split()[:3],
            'roles': roles, 'workers': workers, 'out_scope': out_scope,
        }
        out.write(json.dumps(rec, separators=(',', ':')) + '\n')
        out.flush()
        time.sleep(max(0.0, IV - (time.time() - t)))
