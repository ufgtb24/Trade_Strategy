"""一次性核对:正样本日与反馈买点日上的现有字段 + 几个候选量(不入库)。"""
import sys, json
import numpy as np, pandas as pd
from path2.eval import _resolve_end_events
from path2_web.annotation.revision import FIRST_DAY, LABEL_HORIZON
from path2_web.app_run import run_app
from path2_web.config import load_config
from path2_web.data import TRAIN_END
from path2_web.discovery import PatternRegistry

cfg = load_config(); mod = PatternRegistry('path2_apps').get('new_step'); params = mod.load_params()
items = json.load(open(sys.argv[1]))   # [[label, sym, [dates]]]
cache = {}
def run(sym):
    if sym not in cache:
        res, win, meta = run_app(mod, cfg, sym, FIRST_DAY, TRAIN_END, params, LABEL_HORIZON)
        day = pd.to_datetime(win['date']).dt.strftime('%Y-%m-%d').tolist()
        hit_ev = {}
        for h in res.hits:
            ev = dict(h.node_index)['plateau']
            hit_ev.setdefault(day[ev.end_idx], []).append(ev)
        cand = {}
        for e in res.events:
            if e.node_id == 'plateau':
                cand.setdefault(day[e.end_idx], []).append(e)
        cache[sym] = (win.reset_index(drop=True), day, hit_ev, cand)
    return cache[sym]
def f(x, n=2):
    return '-' if x is None else (f'{x:.{n}f}' if isinstance(x, float) else str(x))
print('label|sym|date|hit|step|bars|rise|volR|vol_days|days|keep|calm|lowAge|dump|ovh|ddPeak|tr10|dn10|bigDrop|oldSlope')
for label, sym, dates in items:
    win, day, hit_ev, cand = run(sym)
    c = win['close'].to_numpy(float); h = win['high'].to_numpy(float); v = win['volume'].to_numpy(float)
    for d in dates:
        evs = hit_ev.get(d) or cand.get(d) or []
        if not evs:
            print(f'{label}|{sym}|{d}|NONE'); continue
        ev = evs[-1]; is_hit = bool(hit_ev.get(d))
        st, nw, od = ev.step, ev.new, ev.old
        s, e, t = st.start_idx, st.end_idx, ev.end_idx
        height = ev.height
        peak = c[s:t].max()
        dd = np.log(peak / c[t]) / height if height else None
        k = 10; a = max(e + 1, t - k)
        tr = np.log(c[t] / c[a]) / height if height and t > a else None
        rets = np.diff(c[e:t + 1]) / c[e:t]
        dn = float((rets[-k:] < 0).mean()) if len(rets) else None
        big = (-rets.min() / st.max_ret) if len(rets) and st.max_ret else None
        os_, oe = od.start_idx, od.end_idx
        oslope = np.log(c[oe] / c[os_]) / od.range if od.range else None
        vd = int((v[s:e + 1] > 2 * od.vol_mean).sum()) if od.vol_mean else None
        print('|'.join(map(str, [label, sym, d, 'H' if is_hit else 'c', f'{day[s]}~{day[e]}', st.bars, f(st.rise), f(st.vol_ratio, 1),
              vd, ev.days, f(ev.keep_ratio), f(ev.calm_ratio), f(ev.low_age), f(ev.dump_ratio), f(ev.overhead),
              f(float(dd)) if dd is not None else '-', f(float(tr)) if tr is not None else '-', f(dn), f(float(big)) if big is not None else '-', f(float(oslope)) if oslope is not None else '-'])))
