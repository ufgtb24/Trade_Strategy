"""49 道没答的逐天题:它们所属的反馈,他标的那几天 app 现在还买不买。还买的,那条反馈本来就没改好,这些题怎么答都不改变这一点。
只读:题(questions.read)与本轮定格文件里的买点(改版之前的 app)。从仓库根跑 uv run python <本文件>。"""
import json, collections
from pathlib import Path
from path2_web.annotation import questions as Q
rnd = json.load(open('outputs/annotation_rounds/new_step/2026-12-23-1.json'))
by = collections.defaultdict(list)
for q in Q.read(Path('outputs/annotation_rounds')).questions:
    if q['type'] == 'day': by[(q['feedback'], q['symbol'], json.dumps(q['marked']))].append(q['date'])
still = 0
for (fid, s, m), days in sorted(by.items()):
    m = json.loads(m); lo, hi = (m['start'], m['end']) if isinstance(m, dict) else (m[0], m[-1])
    buys = sorted({d for v in rnd['buys'][s]['families'].values() for d in v})
    on = [d for d in buys if lo <= d <= hi]
    still += len(days) if on else 0
    print(fid, s, f'标 {lo}～{hi}', f'还买 {len(on)} 天' if on else '标的那几天不买了', f'逐天题 {len(days)} 道')
print('属于「标的那几天还在买」的逐天题', still, '道 / 共', sum(map(len, by.values())))
