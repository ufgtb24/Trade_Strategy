"""一次性只读：照 /feedback/status 的口径（当前 app × 当前标注 × 账本 verdicts/tags）算 10 条反馈现在的状态，
另按天列出 feedback_check 拆出的买点日；同时列 16 张样本现在买没买到。不写任何文件。"""
from path2_web.config import load_config
from path2_web.annotation import revision as rv
from path2_web.annotation import match
from path2_web.annotation.store import read_annotations
cfg = load_config()
reg = rv._registry()
m, mod = rv._mapping_of('new_step', reg)
state = read_annotations(cfg)['state']
samples, fbs = rv._pattern_objects(state, 'new_step')
buys, missing = rv._run_all(mod, cfg, rv._symbols(samples, fbs), m['reference'])
sess = m['session'] or {}
tags, verdicts = sess.get('tags') or {}, sess.get('verdicts') or {}
print('missing', missing)
for fid, fb in sorted(fbs.items()):
    if fb.get('source') != 'picked':
        continue
    st, days = match.feedback_check(fb, buys[fb['symbol']], verdicts.get(fid))
    print(fid, fb['symbol'], fb['start'], fb['end'], fb['target'], 'status=', st, 'shown=', match.shown_status(st),
          'red=', match.is_red(st, tags.get(fid)), 'tag=', tags.get(fid),
          {k: list(v) for k, v in days.items() if v})
for sid, s in sorted(samples.items(), key=lambda kv: (kv[1]['symbol'], kv[1]['date'])):
    b = buys[s['symbol']]
    alld = sorted({d for fam in b.families.values() for d in fam})
    r = match.sample_match(s['date'], s['judgment'], alld, b.dates) if hasattr(match, 'sample_match') else None
    print('S', s['symbol'], s['date'], s['judgment'], r)
