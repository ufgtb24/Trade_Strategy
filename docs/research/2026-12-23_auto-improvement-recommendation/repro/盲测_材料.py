"""盲测的材料:把某一时刻 T 之前的东西摆进一个单独的目录(只读原数据,只写 OUT)。
用法:uv run python 盲测_材料.py <OUT 目录> [时刻的 JSON]
每个 T 一个子目录:仓库/(T 时刻最近一次提交的文件,不带 .git)、对话/(调过标注 skill 或标注维修的对话,[T-10 天, T]
的时间线)、他在别的对话里说的话.txt、轮次记录/、摆着的题.md、毛病清单.md。"""
import datetime as dt, glob, json, os, shutil, subprocess, sys
from pathlib import Path
R = Path('/home/yu/PycharmProjects/Trade_Strategy')
sys.path[:0] = [str(R), str(R / '.claude/skills/annotation-round/scripts')]
import transcript
from path2_web.annotation import verbatim, store
from path2_web.config import load_config
OUT = Path(sys.argv[1]); P = Path.home() / '.claude/projects'
TS = {'T1': '2026-12-18 10:20', 'T2': '2026-12-20 09:45', 'T3': '2026-12-22 07:45', 'T4': '2026-12-23 01:50'}
if len(sys.argv) > 2: TS = json.loads(sys.argv[2])     # 换时刻:'{"T6": "2026-12-12 01:50"}'
FULL = {'918b8520': '标注', '0e13b4a0': '试走新流程', '69b532fd': '标注', '4dbc3b78': '标注', 'e658f67b': '标注',
        '526ed282': '修标注工具', '6a42d46e': '修标注工具'}
SKIP = {'85dfc80a', '458af8e6', '518638c1'}          # 简历两段、本次研究
ROUNDS = R / 'outputs/annotation_rounds/new_step'
loc = dt.datetime.now().astimezone().tzinfo
def when(s): return dt.datetime.fromisoformat(s.replace('Z', '+00:00')).astimezone(loc)
files = [Path(f) for f in glob.glob(str(P / '-home-yu-PycharmProjects-Trade-Strategy*/*.jsonl'))]
writes = store.answer_writes(load_config())
for name, s in TS.items():
    T = dt.datetime.strptime(s, '%Y-%m-%d %H:%M').replace(tzinfo=loc); lo = T - dt.timedelta(days=10)
    d = OUT / name; shutil.rmtree(d, ignore_errors=True); (d / '对话').mkdir(parents=True); (d / '轮次记录').mkdir()
    (d / '仓库').mkdir()
    c = subprocess.check_output(['git', '-C', str(R), 'log', 'annotation-path2', '-1', f'--before={T.isoformat()}', '--format=%H'], text=True).strip()
    a = subprocess.Popen(['git', '-C', str(R), 'archive', c], stdout=subprocess.PIPE)
    subprocess.check_call(['tar', '-x', '-C', str(d / '仓库')], stdin=a.stdout)
    others = []
    for f in files:
        k = f.stem[:8]
        if k in SKIP or dt.datetime.fromtimestamp(f.stat().st_mtime, loc) < lo: continue
        if k in FULL:
            keep = []
            for l in open(f):
                try: e = json.loads(l)
                except ValueError: continue
                if e.get('timestamp') and lo <= when(e['timestamp']) <= T: keep.append(l)
            if not keep: continue
            cut = d / f'{k}.jsonl'; cut.write_text(''.join(keep))
            first = when(json.loads(keep[0])['timestamp'])
            lines = transcript.timeline([cut], verbatim=verbatim, recorded=[], clip=600)
            cut.unlink()
            (d / '对话' / f'{first:%m-%d}_{FULL[k]}_{k}.txt').write_text('\n'.join(x for x in lines if '.jsonl' not in x))
        else:
            for w, t in verbatim.texts(f):
                if w.timestamp and lo <= when(w.timestamp) <= T: others.append((when(w.timestamp), k, t))
    seen = set(); rows = []
    for t, k, x in sorted(others):
        if (t, x) not in seen: seen.add((t, x)); rows.append(f'{t:%m-%d %H:%M} [{k}] {x}')
    (d / '他在别的对话里说的话.txt').write_text('\n'.join(rows))
    for f in ROUNDS.iterdir():
        if f.is_file() and f.suffix in ('.md', '.yaml') and dt.datetime.fromtimestamp(f.stat().st_mtime, loc) <= T:
            shutil.copy(f, d / '轮次记录' / f.name)
    qs = [json.loads(f.read_text()) for f in sorted((ROUNDS / 'questions').glob('*.json'))]
    ends = {q['question'] for q in qs if 'kind' in q and when(q['at']) <= T}
    ans = {}
    for (p, q), L in writes.items():
        L = [v for ref, k, v in L if when(ref.split('-')[1][:4] + '-' + ref.split('-')[1][4:6] + '-' + ref.split('-')[1][6:8] + 'T' + ref.split('-')[1][9:11] + ':' + ref.split('-')[1][11:13] + ':' + ref.split('-')[1][13:15] + '+00:00') <= T]
        if L: ans[q] = L[-1]
    md = [f'# {s} 页面上的题（new_step）', '']
    for q in sorted((q for q in qs if 'type' in q and when(q['created']) <= T and q['id'] not in ends), key=lambda q: (q.get('rank', 9), q['id'])):
        st = '答过' if q['id'] in ans else ('在对话里答过' if q['id'] in ('q-pc-6', 'q-pc-7', 'q-pc-8', 'q-pc-9') else '没答')
        body = {k: v for k, v in q.items() if k not in ('schema', 'pattern', 'transcripts', 'machine', 'id')}
        md += [f"## {q['id']}（{st}）", json.dumps(body, ensure_ascii=False), '']
    if len(md) == 2: md.append('（网页上这时还没有摆题的地方；问他的题都在对话和轮次记录里。）')
    (d / '摆着的题.md').write_text('\n'.join(md))
    bl = [f'# {s} 标注工具的毛病清单', '']
    for f in sorted((R / 'outputs/annotation_rounds/_tool_bugs').glob('*.bug')):
        b = json.loads(f.read_text())
        h = [x for x in b['history'] if when(x['at']) <= T]
        if not h: continue
        bl += [f"## {b['id']}（{h[-1]['status']}，来源 {b['source']}）", f"- 哪一步：{b['round']} · {b['step']}"] + [f"- 原话：{q['text']}" for q in b['quotes']]
        bl += [f"- 当时情况：{b['context']}"] if b.get('context') else []
        bl += [f"- 代价：{b['cost']}"] if b.get('cost') else []
        bl += ['']
    if len(bl) == 2: bl.append('（这时还没有这份清单，或一条都没有。）')
    (d / '毛病清单.md').write_text('\n'.join(bl))
    print(name, c[:8], [(x.name, x.stat().st_size) for x in sorted((d / '对话').iterdir())], (d / '他在别的对话里说的话.txt').stat().st_size, (d / '摆着的题.md').stat().st_size, sorted(x.name for x in (d / '轮次记录').iterdir()))
