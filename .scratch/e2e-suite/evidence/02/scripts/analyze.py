"""票 02：从 raw/ 下各遍的原始数据算出清点用的表，写成 analysis.md（同目录上一级）。

    python3 analyze.py            # 读 ../raw/，写 ../analysis.md

各遍（S 单进程、M1/M2 默认 14 个 worker、W7 七个 worker）的原始数据见 run_pass.sh；启动开销单测见 measure_startup.mjs。
口径：
- 用例的墙钟 = reporter 的 testEnd 时刻 − testBegin 时刻（含这一例分到的 beforeAll / afterAll、页面 fixture、
  浏览器启停）；Playwright 自报的 duration 不含 beforeAll，所以不用它求和。
- beforeAll / afterAll / beforeEach / Worker Cleanup 取 reporter 记下的同名步骤（第一层）。浏览器 fixture（Fixture "browser"）
  不分层取：落在同一例 Worker Cleanup 里的是关浏览器（已算在 Worker Cleanup 里），其余是起浏览器；起浏览器嵌在
  beforeAll / beforeEach 里的已算在那两项里，分解表只另减直接挂在 Before Hooks 下的那几次。
- 文件的墙钟 = 本文件第一例开始到最后一例结束（多进程下文件只在一个 worker 里跑，出错重起 worker 时接着跑）。
- 核数 = scope 的 cpu.stat usage_usec 增量 / 墙钟（不含挪出 scope 的 Chrome 浏览器主进程）；
  本遍以外的负载 = 整机忙碌 jiffies 增量 − scope 的 CPU 增量（含采样器自己与挪出 scope 的 Chrome 主进程）。
- 内存一律 PSS（共享页按份摊开，相加不重复）；scope 的 memory.peak 另列（含页缓存，不含挪出 scope 的进程）。
"""
from __future__ import annotations

import collections
import json
import os
import statistics as st

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(os.path.dirname(HERE), 'raw')
OUT = os.path.join(os.path.dirname(HERE), 'analysis.md')
PASSES = ['S', 'M1', 'M2', 'W7']
HZ = 100
UI_E2E = os.path.join(os.path.dirname(HERE), '../../../../path2_web_ui/e2e')


def load(p):
    rows = [json.loads(l) for l in open(os.path.join(RAW, p, 'timing.jsonl'))]
    samples = [json.loads(l) for l in open(os.path.join(RAW, p, 'samples.jsonl'))]
    state = open(os.path.join(RAW, p, 'state.txt')).read()
    return rows, samples, state


def serial_files():
    out = set()
    for f in os.listdir(UI_E2E):
        if f.endswith('.spec.ts') and "mode: 'serial'" in open(os.path.join(UI_E2E, f)).read():
            out.add(f)
    return out


SERIAL = serial_files()
lines: list[str] = []


def emit(s=''):
    lines.append(s)


def table(head, rows):
    emit('| ' + ' | '.join(head) + ' |')
    emit('|' + '---|' * len(head))
    for r in rows:
        emit('| ' + ' | '.join(str(x) for x in r) + ' |')
    emit()


def mb(kb):
    return round(kb / 1024)


class Pass:
    def __init__(self, name):
        self.name = name
        self.rows, self.samples, self.state = load(name)
        r = self.rows
        self.begin = r[0]
        self.end = [x for x in r if x['ev'] == 'end'][0]
        self.ms = self.begin['mainStart']
        self.tb = {x['id'] + f"#{x['retry']}": x for x in r if x['ev'] == 'testBegin'}
        self.te = {x['id'] + f"#{x['retry']}": x for x in r if x['ev'] == 'testEnd'}
        self.final = [x for x in r if x['ev'] == 'final']
        self.steps = [x for x in r if x['ev'] == 'step']
        self.id2file = {x['id']: x['file'] for x in self.final}
        self.id2title = {x['id']: (x['line'], x['title']) for x in self.final}
        self.wall = float(self.state.split('wall_sec ')[1].split()[0])

    def rel(self, t_ms):
        return (t_ms - self.ms) / 1000

    def test_walls(self):
        out = []
        for k, b in self.tb.items():
            e = self.te.get(k)
            if e:
                out.append((b['id'], b['file'], (e['t'] - b['t']) / 1000, e['status'], b['worker'], b['par'], b['t'], e['t']))
        return out

    def steps_by(self, title, depth=1):
        return [s for s in self.steps if s['title'] == title and s['depth'] == depth]

    def browser_steps(self):
        """浏览器 fixture 的步骤分成起（launch）与关（close）：落在同一例 Worker Cleanup 时段里的是关。"""
        wc = collections.defaultdict(list)
        for s in self.steps_by('Worker Cleanup', 0):
            wc[s['id']].append((s['start'], s['start'] + s['dur']))
        launch, close = [], []
        for s in self.steps:
            if s['title'] != 'Fixture "browser"':
                continue
            inside = any(a <= s['start'] and s['start'] + s['dur'] <= b for a, b in wc.get(s['id'], []))
            (close if inside else launch).append(s)
        return launch, close

    def outcome_counts(self):
        c = collections.Counter()
        for f in self.final:
            if not f['results']:
                c['did not run'] += 1
            elif f['outcome'] == 'skipped':
                st_ = f['results'][-1]['status']
                c['skipped（串行文件前例失败，没跑）' if f['results'][-1]['dur'] == 0 else 'skipped（条件跳过）'] += 1
            else:
                c[f['outcome']] += 1
        return c

    def files(self):
        fs = collections.defaultdict(lambda: {'n': 0, 't0': 1e30, 't1': 0, 'walls': 0.0, 'workers': set(), 'par': set()})
        for tid, f, w, stt, wi, pi, t0, t1 in self.test_walls():
            d = fs[f]
            d['n'] += 1; d['t0'] = min(d['t0'], t0); d['t1'] = max(d['t1'], t1); d['walls'] += w
            d['workers'].add(wi); d['par'].add(pi)
        for s in self.steps_by('beforeAll hook'):
            fs[self.id2file[s['id']]].setdefault('ba', []).append(s['dur'] / 1000)
        for s in self.steps_by('afterAll hook'):
            fs[self.id2file[s['id']]].setdefault('aa', []).append(s['dur'] / 1000)
        for s in self.browser_steps()[0]:
            fs[self.id2file[s['id']]].setdefault('br', []).append(s['dur'] / 1000)
        for s in self.steps_by('Worker Cleanup', 0):
            fs[self.id2file[s['id']]].setdefault('wc', []).append(s['dur'] / 1000)
        return fs

    def cpu(self):
        s = [x for x in self.samples if x['cg_cpu_usec'] is not None]
        cores, other = [], []
        for a, b in zip(s, s[1:]):
            dt = b['t'] - a['t']
            if dt <= 0:
                continue
            c = (b['cg_cpu_usec'] - a['cg_cpu_usec']) / 1e6 / dt
            sysc = (b['sys_busy'] - a['sys_busy']) / HZ / dt
            cores.append(c); other.append(sysc - c)
        tot = (s[-1]['cg_cpu_usec'] - s[0]['cg_cpu_usec']) / 1e6
        return tot, cores, other

    def mem(self):
        peak_tot = (0, None)
        peak_mainvite = 0
        per_worker = {}
        out_scope = 0
        cg_peak = 0
        min_avail = 1e18
        for x in self.samples:
            tot = sum(v[0] for v in x['roles'].values())
            if tot > peak_tot[0]:
                peak_tot = (tot, {k: v[0] for k, v in x['roles'].items()}, len(x['workers']), x['t'])
            mv = x['roles'].get('main', [0])[0] + x['roles'].get('vite', [0])[0]
            peak_mainvite = max(peak_mainvite, mv)
            for k, w in x['workers'].items():
                if w['pss'] > per_worker.get(k, (0,))[0]:
                    per_worker[k] = (w['pss'], dict(w['by']), x['t'], w['par'])
            out_scope = max(out_scope, x['out_scope'][1])
            cg_peak = max(cg_peak, x['cg_peak'])
            if x['avail_kb']:
                min_avail = min(min_avail, x['avail_kb'])
        oom = max((x['cg_ev'].get('oom_kill', 0) for x in self.samples), default=0)
        return peak_tot, peak_mainvite, per_worker, out_scope, cg_peak, min_avail, oom


P = {n: Pass(n) for n in PASSES}

emit('# 票 02 清点：由 scripts/analyze.py 从 raw/ 算出（不手改）')
emit()
emit('时刻一律相对各遍 playwright 主进程起点（秒）。各遍原始数据：`raw/<遍名>/`（timing.jsonl 每例与 hook/fixture 时间，'
     'samples.jsonl 每秒采样，report.json Playwright 原样报告，state.txt 跑前跑后状态与总墙钟，run.log 日志）。')
emit()

# ---------- 1. 各遍总览 ----------
emit('## 1. 各遍总览')
emit()
rows = []
for n, p in P.items():
    c = p.outcome_counts()
    first = min(b['t'] for b in p.tb.values())
    last = max(e['t'] for e in p.te.values())
    rows.append([n, p.begin['workers'], round(p.wall, 1), round(p.end['dur'] / 1000, 1),
                 round(p.rel(first), 2), round(p.wall - p.rel(last), 2),
                 c.get('expected', 0), c.get('unexpected', 0), c.get('flaky', 0),
                 c.get('skipped（条件跳过）', 0), c.get('skipped（串行文件前例失败，没跑）', 0) + c.get('did not run', 0),
                 sum(c.values())])
table(['遍', 'worker 数', '总墙钟 s（state.txt）', 'Playwright 自报 s', '主进程起点→第一例开始 s', '最后一例结束→退出 s',
       '通过', '失败', '重试后过', '条件跳过', '没跑到', '合计'], rows)

# ---------- 2. 失败与没跑到 ----------
emit('## 2. 没过的与没跑到的（逐遍）')
emit()
rows = []
keys = {}
for n, p in P.items():
    for f in p.final:
        if f['outcome'] == 'expected':
            continue
        k = (f['file'], f['line'])
        keys.setdefault(k, {'title': f['title']})
        res = f['results'][-1] if f['results'] else None
        if not res:
            keys[k][n] = 'did not run'
        elif res['status'] == 'skipped':
            keys[k][n] = 'skipped' + ('（条件跳过）' if res['dur'] > 0 else '（前例失败）')
        else:
            keys[k][n] = res['status']
errs = {}
for n, p in P.items():
    for e in p.te.values():
        if e['status'] not in ('passed', 'skipped'):
            k = (e['file'], p.id2title[e['id']][0])
            errs.setdefault(k, {})[n] = (e.get('err') or '').split('\n')[0][:160]
for k, v in sorted(keys.items()):
    rows.append([f'`{k[0]}:{k[1]}`', v['title'][:60]] + [v.get(n, 'passed') for n in PASSES])
table(['用例', '标题（截断）'] + PASSES, rows)
emit('各遍首条错误（第一行，截断）：')
emit()
for k, v in sorted(errs.items()):
    for n, msg in v.items():
        emit(f'- `{k[0]}:{k[1]}` {n}：{msg}')
emit()

# ---------- 3. 单进程那遍的时间花在哪 ----------
S = P['S']
emit('## 3. 单进程（S）一遍的时间分解')
emit()
walls = S.test_walls()
sum_walls = sum(w[2] for w in walls)
ba = sum(s['dur'] for s in S.steps_by('beforeAll hook')) / 1000
aa = sum(s['dur'] for s in S.steps_by('afterAll hook')) / 1000
be = sum(s['dur'] for s in S.steps_by('beforeEach hook')) / 1000
launch, close = S.browser_steps()
br = sum(s['dur'] for s in launch if s['depth'] == 1) / 1000   # 嵌在 beforeAll / beforeEach 里的已算在那两项
wcl = sum(s['dur'] for s in S.steps_by('Worker Cleanup', 0)) / 1000
first = min(b['t'] for b in S.tb.values())
last = max(e['t'] for e in S.te.values())
gaps = (last - first) / 1000 - sum_walls
table(['项', '秒', '占总墙钟'], [
    ['总墙钟', round(S.wall, 1), '100%'],
    ['主进程起点→第一例（含起前端开发服务、起 worker）', round(S.rel(first), 1), f'{S.rel(first) / S.wall:.1%}'],
    ['各例墙钟之和', round(sum_walls, 1), f'{sum_walls / S.wall:.1%}'],
    ['　其中 beforeAll（起临时后端与各文件的准备）', round(ba, 1), f'{ba / S.wall:.1%}'],
    ['　其中 afterAll（关临时后端）', round(aa, 1), f'{aa / S.wall:.1%}'],
    ['　其中 beforeEach', round(be, 1), f'{be / S.wall:.1%}'],
    ['　其中起浏览器（直接挂在 Before Hooks 下的几次）', round(br, 2), f'{br / S.wall:.1%}'],
    ['　其中 Worker Cleanup（关浏览器）', round(wcl, 1), f'{wcl / S.wall:.1%}'],
    ['　其余（用例本身，含页面 fixture）', round(sum_walls - ba - aa - be - br - wcl, 1), f'{(sum_walls - ba - aa - be - br - wcl) / S.wall:.1%}'],
    ['例与例之间的空隙（换文件、重起 worker 等）', round(gaps, 1), f'{gaps / S.wall:.1%}'],
    ['最后一例结束→退出（收尾、关开发服务）', round(S.wall - S.rel(last), 1), f'{(S.wall - S.rel(last)) / S.wall:.1%}'],
])
nba = len(S.steps_by('beforeAll hook'))
emit(f'beforeAll 共 {nba} 次。起浏览器 {len(launch)} 次，合计 {sum(s["dur"] for s in launch) / 1000:.2f} s'
     f'（各次 {", ".join(str(s["dur"]) for s in launch)} ms；其中 {sum(1 for s in launch if s["depth"] > 1)} 次嵌在 '
     f'beforeAll / beforeEach 里）；关浏览器 {len(close)} 次（各次 {", ".join(str(s["dur"]) for s in close)} ms，'
     f'在 Worker Cleanup 里）。浏览器是 worker 级的，出错后重起 worker、或文件换了 worker 级选项时才重起。')
emit()

emit('### 3.1 最长的 15 例（S，墙钟含分到的 beforeAll）')
emit()
ba_by_id = collections.defaultdict(float)
for s in S.steps_by('beforeAll hook'):
    ba_by_id[s['id']] += s['dur'] / 1000
rows = []
for tid, f, w, stt, wi, pi, t0, t1 in sorted(walls, key=lambda x: -x[2])[:15]:
    rows.append([f'`{f}:{S.id2title[tid][0]}`', S.id2title[tid][1][:50], round(w, 1), round(ba_by_id.get(tid, 0), 1), stt])
table(['用例', '标题（截断）', '墙钟 s', '其中 beforeAll s', '结果'], rows)
emit(f'用例墙钟分布（S，{len(walls)} 次执行）：中位数 {st.median(w[2] for w in walls):.1f} s，'
     f'最长 5% 占用例总墙钟的 {sum(sorted((w[2] for w in walls), reverse=True)[:max(1, len(walls) // 20)]) / sum_walls:.1%}。')
emit()

# ---------- 4. 每个文件 ----------
emit('## 4. 每个文件（按 S 的墙钟排序）')
emit()
fsS = S.files()
fsM = {n: P[n].files() for n in ['M1', 'M2', 'W7']}
rows = []
for f, d in sorted(fsS.items(), key=lambda x: -(x[1]['t1'] - x[1]['t0'])):
    rows.append([f'`{f}`', d['n'], '是' if f in SERIAL else '', round((d['t1'] - d['t0']) / 1000, 1),
                 round(sum(d.get('ba', [])), 1), len(d.get('ba', [])), len(d['workers'])]
                + [round((fsM[n][f]['t1'] - fsM[n][f]['t0']) / 1000, 1) for n in ['M1', 'M2', 'W7']])
table(['文件', '例数', "serial 模式", 'S 墙钟 s', 'S beforeAll s', 'beforeAll 次数', 'S 用到的 worker 数（>1 = 出错重起）',
       'M1 墙钟 s', 'M2 墙钟 s', 'W7 墙钟 s'], rows)
tot_files = sum((d['t1'] - d['t0']) / 1000 for d in fsS.values())
emit(f'S 各文件墙钟之和 {tot_files:.1f} s；serial 模式文件 {sum(1 for f in fsS if f in SERIAL)} 个，墙钟之和 '
     f'{sum((d["t1"] - d["t0"]) / 1000 for f, d in fsS.items() if f in SERIAL):.1f} s。')
emit()

# ---------- 5. 多进程 ----------
emit('## 5. 多进程：用了几个核、worker 忙闲、关键路径')
emit()
rows = []
for n, p in P.items():
    tot, cores, other = p.cpu()
    fs = p.files()
    longest = max(fs.items(), key=lambda x: x[1]['t1'] - x[1]['t0'])
    lastf = max(fs.items(), key=lambda x: x[1]['t1'])
    busy = sum(w[2] for w in p.test_walls())
    par = len({w[5] for w in p.test_walls() if w[5] >= 0})  # 串行文件里前例失败没跑的例 parallelIndex 为 -1
    first = min(b['t'] for b in p.tb.values())
    last = max(e['t'] for e in p.te.values())
    span = (last - first) / 1000
    q = sorted(cores)
    rows.append([n, p.begin['workers'], round(p.wall, 1), round(tot, 0), round(tot / p.wall, 1),
                 round(q[int(len(q) * 0.95)], 1), round(max(cores), 1),
                 round(st.mean(other), 2), round(max(other), 1),
                 f'{busy / (par * span):.0%}', f'`{longest[0]}` {(longest[1]["t1"] - longest[1]["t0"]) / 1000:.0f} s',
                 f'`{lastf[0]}` 结束于 {p.rel(lastf[1]["t1"]):.0f} s（起于 {p.rel(lastf[1]["t0"]):.0f} s）'])
table(['遍', 'worker 数', '总墙钟 s', 'scope CPU 秒', '平均核数', '核数 95 分位', '核数最高', '本遍以外的负载（平均核）',
       '本遍以外的负载（最高）', 'worker 忙碌占比（用例墙钟之和 / worker 数×跑用例的时段）', '最长的文件', '最后结束的文件'], rows)

for n in ['M1', 'M2', 'W7']:
    p = P[n]
    first = min(b['t'] for b in p.tb.values())
    # 每 10 秒里同时在跑用例的 worker 数
    walls_ = p.test_walls()
    pts = []
    t = first
    lastt = max(w[7] for w in walls_)
    while t < lastt:
        pts.append(sum(1 for w in walls_ if w[6] <= t < w[7]))
        t += 10_000
    emit(f'- {n} 每 10 秒同时在跑用例的 worker 数：' + ' '.join(map(str, pts)))
emit()
emit('### 5.1 同时跑的越多、每个文件越慢：各文件墙钟之和与理想排布的下限')
emit()
sumS = sum((d['t1'] - d['t0']) / 1000 for d in P['S'].files().values())
rows = []
for n, p in P.items():
    fs = p.files()
    tot = sum((d['t1'] - d['t0']) / 1000 for d in fs.values())
    longest = max((d['t1'] - d['t0']) / 1000 for d in fs.values())
    w = p.begin['workers']
    lb = max(longest, tot / w)
    rows.append([n, w, round(tot, 1), f'{tot / sumS:.2f}', round(longest, 1), round(tot / w, 1), round(lb, 1), round(p.wall, 1),
                 round(p.wall - lb, 1)])
table(['遍', 'worker 数', '各文件墙钟之和 s', '相对 S 的倍数（拥挤放慢）', '最长文件 s', '之和 / worker 数 s',
       '理想排布下限 s（两者取大）', '实际总墙钟 s', '实际比下限多 s'], rows)


# ---------- 6. 内存 ----------
emit('## 6. 内存（PSS，MiB）')
emit()
rows = []
for n, p in P.items():
    (pt, comp, nw, tt), mv, pw, outs, cgp, mina, oom = p.mem()
    wmax = max(pw.values(), key=lambda x: x[0])
    rows.append([n, mb(pt), ', '.join(f'{k} {mb(v)}' for k, v in sorted(comp.items(), key=lambda x: -x[1])),
                 nw, mb(mv), mb(wmax[0]), ', '.join(f'{k} {mb(v)}' for k, v in sorted(wmax[1].items(), key=lambda x: -x[1])),
                 mb(outs), round(cgp / 2**20), round(mina / 1024), oom])
table(['遍', '整遍 PSS 峰值', '峰值时的构成', '峰值时的 worker 数', '主进程 + 前端开发服务 峰值', '单个 worker 子树峰值',
       '它的构成', '挪出 scope 的 Chrome 主进程 PSS 峰值', 'scope memory.peak MiB（含页缓存）', '整机可用内存最低 MiB', 'oom_kill'], rows)

emit('### 6.1 各文件跑时它那个 worker 子树的 PSS 峰值（S，单 worker，最高的 12 个）')
emit()
per_file = []
fs = S.files()
for f, d in fs.items():
    t0, t1 = d['t0'] / 1000, d['t1'] / 1000
    pk = 0; comp = {}
    for x in S.samples:
        if t0 <= x['t'] <= t1:
            for w in x['workers'].values():
                if w['pss'] > pk:
                    pk, comp = w['pss'], w['by']
    mv = max((x['roles'].get('main', [0])[0] + x['roles'].get('vite', [0])[0] for x in S.samples if t0 <= x['t'] <= t1), default=0)
    per_file.append((f, pk, comp, mv))
rows = [[f'`{f}`', mb(pk), ', '.join(f'{k} {mb(v)}' for k, v in sorted(c.items(), key=lambda x: -x[1])), mb(pk + mv)]
        for f, pk, c, mv in sorted(per_file, key=lambda x: -x[1])[:12]]
table(['文件', 'worker 子树峰值', '构成', '加上同时刻主进程 + 开发服务'], rows)
pk_all = sorted(x[1] for x in per_file)
emit(f'全部 {len(per_file)} 个文件：worker 子树峰值中位数 {mb(st.median(pk_all))} MiB，最高 {mb(pk_all[-1])} MiB。')
emit()

# ---------- 7. 启动开销单测 ----------
emit('## 7. 启动开销单测（raw/startup.json）')
emit()
su = json.load(open(os.path.join(RAW, 'startup.json')))
rows = []
for how in ['uv', 'venv']:
    v = [x['sec'] for x in su['backend'] if x['how'] == how]
    rows.append([f'起临时后端（{"uv run python" if how == "uv" else ".venv/bin/python"}）到答 200', len(v), round(st.mean(v), 2), round(max(v), 2)])
for lab in ['warm', 'cold']:
    v = [x for x in su['vite'] if x['label'] == lab]
    rows.append([f'前端开发服务到答 200（依赖预构建缓存{"在" if lab == "warm" else "不在"}）', len(v), round(st.mean(x['ready'] for x in v), 2), round(max(x['ready'] for x in v), 2)])
    rows.append([f'首次打开首页到股票输入框出现（缓存{"在" if lab == "warm" else "不在"}）', len(v), round(st.mean(x['firstLoad'] for x in v), 2), round(max(x['firstLoad'] for x in v), 2)])
    rows.append([f'同一开发服务上再开一个页面（缓存{"在" if lab == "warm" else "不在"}）', len(v), round(st.mean(x['secondLoad'] for x in v), 2), round(max(x['secondLoad'] for x in v), 2)])
table(['项', '次数', '平均 s', '最长 s'], rows)

with open(OUT, 'w') as fh:
    fh.write('\n'.join(lines) + '\n')
print(OUT)
