"""PlateauDetector:旧平台 → 一串最高价或收盘不断创新高的阶跃 → 新平台,逐天产截到当天的复合事件。

只直接调用 PlateauDetector(...).detect(df),不经 app 的 dag_spec。期望值按字段定义用纯 Python
(math / statistics)独立重算,不复用 detector 的 numpy 实现。合成 K 线里旧平台、新平台的最高价
一律压平,免得交替的收盘让最高价「每隔一根抬高一次」、被往前找起点吸进阶跃。
"""
import math
import statistics

import numpy as np
import pandas as pd
import pytest

from path2.debug import current_symbol
from path2.runner import run
from path2_apps.new_step.plateau import (
    NewPlatform, OldPlatform, PlateauDetector, PlateauEvent, Step, Today,
)

L = 15
OVERHEAD_W = 60
CALM_W = 10
STAND_W = 5
TREND_W = 10
KW = dict(old_window=L, strong_k=3.0, back_k=1.0, close_k=1.0, max_step_bars=30, max_pause=3,
          max_days=40, overhead_window=OVERHEAD_W, calm_window=CALM_W, stand_window=STAND_W, trend_window=TREND_W)


def make_df(closes, highs=None, lows=None, opens=None, vols=None):
    n = len(closes)
    return pd.DataFrame({
        'open': opens or list(closes),
        'high': highs or [c + 0.1 for c in closes],
        'low': lows or [c - 0.1 for c in closes],
        'close': list(closes),
        'volume': vols or [1000.0] * n,
    })


def old_closes(n=20):
    return [10.0 if j % 2 == 0 else 10.05 for j in range(n)]


def base_bars():
    """主样例(42 根):
    0..19  旧平台,收盘 10.0 / 10.05 交替,最高价一律 10.2,量 1000
    20, 21 两根大阳线 12.0、14.0(最高价 12.1、14.5),量 5000、8000 → 阶跃 [20, 21]
    22..34 新平台,收盘 13.9 / 14.0 交替(偶数 13.9),开盘一律 13.95,最高价一律 14.1,量 2000
    35     跌回 10.0(≤ 旧平台价位 10.05),最高价 10.1
    36..41 10.1 / 10.15 交替,最高价一律 10.3,回到旧平台价位之上但不构成新阶跃
    """
    closes = old_closes() + [12.0, 14.0]
    closes += [13.9 if j % 2 == 0 else 14.0 for j in range(22, 35)]
    closes += [10.0]
    closes += [10.1 if j % 2 == 0 else 10.15 for j in range(36, 42)]
    opens = list(closes)
    for j in range(22, 35):
        opens[j] = 13.95
    highs = [10.2] * 20 + [12.1, 14.5] + [14.1] * 13 + [10.1] + [10.3] * 6
    vols = [1000.0] * 20 + [5000.0, 8000.0] + [2000.0] * 20
    return dict(closes=closes, opens=opens, highs=highs, vols=vols)


def resume_bars():
    """停一下又续上(41 根):0..19 旧平台;20、21 阶跃(最高 12.1、14.5);22、23 停顿(最高 14.2、
    14.0,没再抬高);24 猛涨到 17.0、最高 17.5(创新高)→ 续上;25 18.0、最高 18.5;26 起不再创新高,
    26..40 在 17.8 / 17.9 交替,最高 18.0。量:阶跃 5000、8000,停顿 1500,续上 9000、7000,新平台 2000。"""
    closes = old_closes() + [12.0, 14.0, 13.6, 13.7, 17.0, 18.0]
    closes += [17.8 if j % 2 == 0 else 17.9 for j in range(26, 41)]
    highs = [10.2] * 20 + [12.1, 14.5, 14.2, 14.0, 17.5, 18.5] + [18.0] * 15
    vols = [1000.0] * 20 + [5000.0, 8000.0, 1500.0, 1500.0, 9000.0, 7000.0] + [2000.0] * 15
    return dict(closes=closes, opens=list(closes), highs=highs, vols=vols)


def pause_strong_bars():
    """停顿窗里有猛涨、但没创新高(41 根):20、21 阶跃(最高 14.5);22 跌到 12.5(最高 13.0);
    23 猛涨回 13.9(r 远超门槛)但最高 14.2 < 14.5 → 既不算续上、也不另开阶跃;24.. 13.9 / 14.0 交替。"""
    closes = old_closes() + [12.0, 14.0, 12.5, 13.9]
    closes += [13.9 if j % 2 == 0 else 14.0 for j in range(24, 41)]
    highs = [10.2] * 20 + [12.1, 14.5, 13.0, 14.2] + [14.1] * 17
    return dict(closes=closes, opens=list(closes), highs=highs, vols=[1000.0] * len(closes))


def close_rise_bars(tail):
    """旧平台 0..19;20、21 阶跃(收 12.0、14.0,最高 12.1、15.0:21 留了长上影);22 起照 tail 给的
    [(收盘, 最高价), …],之后在最后一根收盘的 0.98 / 0.985 倍交替、最高价压到最后一根收盘以下,不再创新高。"""
    closes = old_closes() + [12.0, 14.0] + [c for c, _ in tail]
    highs = [10.2] * 20 + [12.1, 15.0] + [h for _, h in tail]
    last = closes[-1]
    n = len(closes)
    closes += [last * (0.98 if j % 2 == 0 else 0.985) for j in range(n, 41)]
    highs += [last * 0.99] * (41 - n)
    return dict(closes=closes, opens=list(closes), highs=highs, vols=[1000.0] * len(closes))


def df_of(bars):
    return make_df(bars["closes"], highs=bars["highs"], opens=bars["opens"], vols=bars["vols"])


def detect(bars, **over):
    det = PlateauDetector(**{**KW, **over})
    return list(run(det, df_of(bars)))


def detect_with_gates(bars, **over):
    det = PlateauDetector(**{**KW, **over})
    got = []
    det.on_gate = got.append
    return list(run(det, df_of(bars))), got


def key(ev):
    """(阶跃起点, 阶跃末根, 当天)。"""
    return (ev.step.start_idx, ev.step.end_idx, ev.today.start_idx)


def ref_sigma(xs):
    """波动:中位数,为 0 时取平均数。"""
    xs = list(xs)
    m = statistics.median(xs)
    return m if m != 0 else sum(xs) / len(xs)


def ref_low_age(c, e, t):
    """距 [e+2, t] 里最近一次严格创新低(低于 [e+1, j-1] 全部收盘)的根数;没有为 None。"""
    last = None
    for j in range(e + 2, t + 1):
        if c[j] < min(c[e + 1:j]):
            last = j
    return None if last is None else t - last


def ref_climb_top2(c, s, e, L):
    """左侧那一路上涨里最大两根的占比:旧平台起的最低收盘(并列取最早)→ 阶跃最高收盘(并列取最早)。"""
    m = min(j for j in range(s, e + 1) if c[j] == max(c[s:e + 1]))
    lo = min(range(s - L, m), key=lambda j: (c[j], j))
    rs = sorted(math.log(c[j] / c[j - 1]) for j in range(lo + 1, m + 1))
    climb = math.log(c[m] / c[lo])
    return sum(rs[-2:]) / climb if climb > 0 else None


def ref_dump(c, o, s, e, t):
    """派发:阶跃里实体顶最高那根起到 t 的最低收盘吃掉了阶跃涨幅的几成,和之后最多反弹了多少。"""
    tops = [max(o[j], c[j]) for j in range(s, e + 1)]
    at = s + tops.index(max(tops))
    low = min(c[at:t + 1])
    low_at = at + c[at:t + 1].index(low)
    return dict(dump_ratio=max(0.0, (max(tops) - low) / (max(tops) - c[s - 1])),
                dump_rebound=max(c[low_at:t + 1]) / low - 1)


def ref_wave(c, e, t):
    """新平台里最近一波:刚站上时的价位 stand = 头 STAND_W 根最低收盘;从最近一次收盘 ≤ stand 起算。"""
    stand = min(c[e + 1:min(e + STAND_W, t) + 1])
    a = max(j for j in range(e + 1, t + 1) if c[j] <= stand)
    b = a
    while b - 1 >= e + 1 and c[b - 1] <= stand:
        b -= 1
    top = max(c[a:t + 1])
    top_at = max(j for j in range(a, t + 1) if c[j] == top)
    return dict(over_rise=top / stand - 1, surge=top / min(c[b:a + 1]) - 1,
                surge_drop=1 - min(c[top_at:t + 1]) / top,
                past_over_rise=max(c[e + 1:a]) / stand - 1 if a > e + 1 else 0.0)


def ref_wave_top(c, e, t):
    """最近一次跌回 stand 起到 t 的最高收盘。"""
    stand = min(c[e + 1:min(e + STAND_W, t) + 1])
    return max(c[max(j for j in range(e + 1, t + 1) if c[j] <= stand):t + 1])


def ref_fall(c, t):
    """到当天为止还在跌的那一段的对数跌幅(当天没跌就算到前一天)。"""
    end = t if c[t] < c[t - 1] else t - 1
    q = end
    while c[q] < c[q - 1]:
        q -= 1
    return math.log(c[q] / c[end])


def ref_fields(bars, s, e, t, lw=L):
    """按字段定义独立重算一个实例的全部字段(lw = 旧平台根数)。"""
    L = lw
    c, o, h, v = bars["closes"], bars["opens"], bars["highs"], bars["vols"]
    r = lambda j: math.log(c[j] / c[j - 1])
    old_c = c[s - L:s]
    level = statistics.median(old_c)
    old_sigma = ref_sigma(abs(r(j)) for j in range(s - L, s))
    vol_mean = sum(v[s - L:s]) / L
    top = max(c[s:e + 1])
    height = math.log(top / level)
    max_ret = max(r(j) for j in range(s, e + 1))
    ne = max(t - 1, e + 1)                  # 新平台末根:阶跃完成当天取当天这一根
    new_c = c[e + 1:ne + 1]
    new_sigma = ref_sigma(abs(r(j)) for j in range(e + 1, ne + 1))
    new_range = math.log(max(new_c) / min(new_c))
    recent = new_c[-CALM_W:]
    recent_range = math.log(max(recent) / min(recent))
    new_vols = [x for x in v[e + 1:ne + 1] if math.isfinite(x) and x >= 0]
    new_vol_mean = sum(new_vols) / len(new_vols) if new_vols else None
    step_vol_max = max(v[s:e + 1])
    old_range = math.log(max(old_c) / min(old_c))
    return {
        "old": dict(level=level, range=old_range, sigma=old_sigma, vol_mean=vol_mean),
        "step": dict(bars=e - s + 1, rise=top / c[s - 1] - 1, max_ret=max_ret,
                     vs_left=max_ret / old_sigma,
                     vol_ratio=step_vol_max / vol_mean if vol_mean > 0 else None,
                     vol_mean=sum(v[s:e + 1]) / (e - s + 1), vol_max=step_vol_max,
                     climb_top2=ref_climb_top2(c, s, e, L)),
        "new": dict(bars=ne - e, low=min(new_c), range=new_range, recent_range=recent_range,
                    sigma=new_sigma, vol_mean=new_vol_mean),
        "today": dict(body=c[t] / o[t] - 1, change=c[t] / c[t - 1] - 1),
        "plateau": dict(days=t - e, height=height, old_flat_ratio=old_range / height,
                        vs_right=max_ret / new_sigma if new_sigma > 0 else None,
                        calm_ratio=recent_range / height,
                        keep_ratio=math.log(c[t] / level) / height,
                        vs_high=c[t] / max(h[s:t]),
                        overhead=max(h[max(0, s - OVERHEAD_W):s]) / max(h[s:e + 1]),
                        pullback=math.log(max(c[s:t + 1]) / c[t]) / height,
                        vol_shrink=(new_vol_mean / step_vol_max
                                    if new_vol_mean is not None and step_vol_max > 0 else None),
                        low_age=ref_low_age(c, e, t),
                        recent_rise=math.log(c[t] / c[max(e + 1, t - TREND_W)]) / height,
                        fall_depth=ref_fall(c, t) / height,
                        fresh_pullback=math.log(max(top, ref_wave_top(c, e, t)) / c[t]) / height,
                        **ref_dump(c, o, s, e, t), **ref_wave(c, e, t)),
    }


def assert_fields(obj, expected):
    for name, want in expected.items():
        got = getattr(obj, name)
        if want is None:
            assert got is None, name
        else:
            assert got == pytest.approx(want, rel=1e-12, abs=1e-15), name


def assert_all_fields(bars, evs, lw=L):
    for ev in evs:
        ref = ref_fields(bars, *key(ev), lw=lw)
        assert_fields(ev.old, ref["old"])
        assert_fields(ev.step, ref["step"])
        assert_fields(ev.new, ref["new"])
        assert_fields(ev.today, ref["today"])
        assert_fields(ev, ref["plateau"])


# ── 实例集合 ──

def test_one_step_one_family():
    evs = detect(base_bars())
    # 阶跃 [20, 21]:22 不再创新高、阶跃完成,当天就产;不再按前缀各成一族;35 跌回旧平台价位不收族
    assert {key(ev) for ev in evs} == {(20, 21, t) for t in range(22, 42)}
    assert len(evs) == 20
    assert all(type(ev) is PlateauEvent for ev in evs)


def test_step_completion_day_is_produced_with_one_bar_new_platform():
    """阶跃完成当天(22,第一根没再创新高的那天)也产:新平台还一根都没有,取当天这一根 [22, 22];
    它与第二天(23)的新平台是同一段、同一个对象。"""
    bars = base_bars()
    by_t = {ev.today.start_idx: ev for ev in detect(bars)}
    assert min(by_t) == 22
    a, b = by_t[22], by_t[23]
    assert a.days == 1 and b.days == 2
    assert (a.new.start_idx, a.new.end_idx, a.new.confirm_idx) == (22, 22, 22)
    assert a.new is b.new
    assert a.new.bars == 1 and a.new.range == 0.0 and a.new.recent_range == 0.0
    assert a.new.sigma == pytest.approx(math.log(14.0 / 13.9))     # 只有 |r_22| 一根
    assert a.vs_right == pytest.approx(math.log(12.0 / 10.05) / math.log(14.0 / 13.9))
    assert a.calm_ratio == 0.0
    assert a.vol_shrink == pytest.approx(2000.0 / 8000.0)            # 当天一根的量 / 阶跃最大量
    assert a.low_age is None                                          # 新平台第一天不算创新低
    assert a.vs_high == pytest.approx(13.9 / 14.5)                   # 相对阶跃段 [20, 21] 的最高价
    assert a.keep_ratio == pytest.approx(math.log(13.9 / 10.05) / math.log(14.0 / 10.05))
    assert a.dump_ratio == pytest.approx((14.0 - 13.9) / (14.0 - 10.05))
    assert a.dump_rebound == a.over_rise == a.surge == a.surge_drop == a.recent_rise == 0.0
    assert a.fall_depth == pytest.approx(math.log(14.0 / 13.9) / math.log(14.0 / 10.05))   # 当天收跌,算到当天
    assert a.today.change == pytest.approx(13.9 / 14.0 - 1)
    assert a.today.start_idx == a.end_idx == a.confirm_idx == 22
    assert_all_fields(bars, [a, b])


def test_completion_day_vs_right_none_when_flat_jump():
    """阶跃完成当天收盘与阶跃末根同价:新平台那一根的波动为 0,vs_right 为 None。"""
    bars = base_bars()
    bars["closes"][22] = 14.0
    by_t = {ev.today.start_idx: ev for ev in detect(bars)}
    assert by_t[22].new.sigma == 0.0 and by_t[22].vs_right is None


def test_falling_back_to_old_level_does_not_end_family():
    """35 那天收盘跌回旧平台价位:照样产(keep_ratio < 0,由 where 判不买);36..41 站回来后照样产。"""
    bars = base_bars()
    by_t = {ev.today.start_idx: ev for ev in detect(bars)}
    assert by_t[35].keep_ratio < 0
    assert all(by_t[t].keep_ratio > 0 for t in range(36, 42))
    assert max(by_t) == 41


def test_spans_and_confirm():
    for ev in detect(resume_bars()) + detect(base_bars()):
        s, e, t = key(ev)
        assert (ev.start_idx, ev.end_idx, ev.confirm_idx) == (s - L, t, t)
        assert (ev.old.start_idx, ev.old.end_idx, ev.old.confirm_idx) == (s - L, s - 1, s - 1)
        assert (ev.step.start_idx, ev.step.end_idx, ev.step.confirm_idx) == (s, e, e)
        ne = max(t - 1, e + 1)
        assert (ev.new.start_idx, ev.new.end_idx, ev.new.confirm_idx) == (e + 1, ne, ne)
        assert (ev.today.start_idx, ev.today.end_idx, ev.today.confirm_idx) == (t, t, t)
    assert Today.is_point and not PlateauEvent.is_point


# ── 起点、终点、续上 ──

# 旧平台收盘 10.0 / 10.05 交替,开段那根(20)的旧平台波动 σ = |r| 的中位数 = ln(10.05/10.0)(奇数根那一跳)。

def walk_bars(c18, h18, c19, h19):
    bars = base_bars()
    bars["closes"][18], bars["highs"][18] = c18, h18
    bars["closes"][19], bars["highs"][19] = c19, h19
    return bars


def test_start_walks_back_over_bars_rising_more_than_old_wobble():
    """猛涨那根(20)之前 18、19 两根最高价一根比一根高、各涨约 2σ(超过旧平台日常波动、不到开段倍数):
    往前找把它们算进阶跃,17 最高价没抬高,停在 18;旧平台随之前移到 [3, 17]。"""
    bars = walk_bars(10.15, 10.3, 10.25, 10.4)
    evs = detect(bars)
    assert {(ev.step.start_idx, ev.step.end_idx) for ev in evs} == {(18, 21)}
    ev = evs[0]
    assert (ev.old.start_idx, ev.old.end_idx) == (3, 17)
    assert ev.step.bars == 4
    assert ev.step.rise == pytest.approx(14.0 / bars["closes"][17] - 1)
    assert_all_fields(bars, evs)


def test_start_walk_back_stops_at_small_bar():
    """18、19 最高价都抬高,但 18 只涨 ln(10.1/10.05) < σ(涨得少):往前找停在 19,18 及更早归旧平台;
    18、19 都涨得少时起点就是开段那根 20。back_k 取 -inf 即往前找只看最高价抬高,吸到 18。"""
    bars = walk_bars(10.1, 10.3, 10.2, 10.4)
    evs = detect(bars)
    assert {(ev.step.start_idx, ev.step.end_idx) for ev in evs} == {(19, 21)}
    assert (evs[0].old.start_idx, evs[0].old.end_idx) == (4, 18)
    assert_all_fields(bars, evs)
    small = walk_bars(10.1, 10.3, 10.15, 10.4)        # 19 只涨 ln(10.15/10.1) < σ
    assert {(ev.step.start_idx, ev.step.end_idx) for ev in detect(small)} == {(20, 21)}
    old_way = detect(bars, back_k=-math.inf)
    assert {(ev.step.start_idx, ev.step.end_idx) for ev in old_way} == {(18, 21)}


def test_start_walk_back_tie_counts_as_small():
    """19 收盘照旧 10.05(从 10.0 涨 ln(10.05/10.0),恰好等于开段那根的 σ),只把最高价抬高:
    涨幅恰好等于旧平台日常波动也算涨得少,不纳入;back_k 略小于 1 时纳入。"""
    bars = base_bars()
    bars["highs"][19] = 10.3
    c = np.array(bars["closes"], dtype=float)
    absr = np.abs(np.log(c[1:] / c[:-1]))
    sigma20 = float(np.median(absr[4:19]))            # r_5..r_19
    assert sigma20 == float(np.log(c[19] / c[18]))     # 19 那一跳恰好等于 σ
    assert {(ev.step.start_idx, ev.step.end_idx) for ev in detect(bars)} == {(20, 21)}
    assert {(ev.step.start_idx, ev.step.end_idx) for ev in detect(bars, back_k=0.99)} == {(19, 21)}


def test_back_k_only_moves_start_later():
    """back_k 越大起点只会越靠后(往前找是同一条路上截得更短),阶跃末根不变。
    r_18 = ln(10.08/10.05) ≈ 0.6σ、r_19 = ln(10.2/10.08) ≈ 2.4σ。"""
    bars = walk_bars(10.08, 10.3, 10.2, 10.4)
    starts = []
    for k in (-math.inf, 0.0, 0.5, 1.0, 1.5, 2.5, 10.0):
        evs = detect(bars, back_k=k)
        assert {ev.step.end_idx for ev in evs} == {21}
        starts.append(min(ev.step.start_idx for ev in evs))
        assert_all_fields(bars, evs)
    assert starts == [18, 18, 18, 19, 19, 20, 20]


def test_end_by_high_and_height_by_close():
    """22 收盘回落到 13.5 但最高价冲到 15.0(上影线):最高价还在抬高,22 仍是阶跃;阶跃抬了多少按
    收盘算,取段内最高收盘 14.0(21),不取末根收盘 13.5,也不取最高价。"""
    bars = base_bars()
    bars["closes"][22], bars["highs"][22] = 13.5, 15.0
    evs = detect(bars)
    assert {(ev.step.start_idx, ev.step.end_idx) for ev in evs} == {(20, 22)}
    ev = evs[0]
    assert ev.height == pytest.approx(math.log(14.0 / 10.05))
    assert ev.step.rise == pytest.approx(14.0 / 10.05 - 1)
    assert ev.vs_high == pytest.approx(bars["closes"][ev.today.start_idx] / 15.0)
    assert_all_fields(bars, evs)


def test_step_goes_on_while_close_makes_big_new_highs_under_the_top():
    """21 最高 15.0 之后 22、23 最高价都没过它、收盘一根比一根高且都涨得不少:还是阶跃,收在收盘最高的 23
    (「最高点」按收盘看);24 最高价、收盘都没创新高,阶跃完成。"""
    bars = close_rise_bars([(14.5, 14.6), (14.9, 14.95)])
    evs = detect(bars)
    assert {(ev.step.start_idx, ev.step.end_idx) for ev in evs} == {(20, 23)}
    ev = evs[0]
    assert ev.today.start_idx == 24 and ev.days == 1          # 22、23 还在阶跃里,不产
    assert ev.step.rise == pytest.approx(14.9 / 10.05 - 1)
    assert ev.overhead == pytest.approx(10.2 / 15.0)          # 阶跃段最高价仍是 21 的上影
    assert_all_fields(bars, evs)


def test_step_goes_on_to_a_later_new_high_after_close_only_bars():
    """22、23 只有收盘创新高,24 最高价又过了 15.0:一路并进同一次阶跃,不用靠停顿后续上(max_pause = 0)。"""
    bars = close_rise_bars([(14.5, 14.6), (14.9, 14.95), (17.0, 17.5)])
    evs = detect(bars, max_pause=0)
    assert (20, 24) in {(ev.step.start_idx, ev.step.end_idx) for ev in evs}
    assert min(ev.today.start_idx for ev in evs) == 25
    assert_all_fields(bars, evs)


def test_small_close_rise_ends_the_step():
    """收盘虽创新高但涨幅不超过旧平台日常波动(σ = ln(10.05/10.0)):小 K 线,不算还在大涨,阶跃收在 21;
    close_k 调小就并进来。"""
    bars = close_rise_bars([(14.05, 14.2)])
    assert {(ev.step.start_idx, ev.step.end_idx) for ev in detect(bars)} == {(20, 21)}
    assert {(ev.step.start_idx, ev.step.end_idx) for ev in detect(bars, close_k=0.5)} == {(20, 22)}


def test_big_rise_without_new_high_close_ends_the_step():
    """涨得够多但收盘没创新高不算:21 收 14.0、22 冲高到 16.0 收回 13.0(最高价创新高,并入),
    23 涨回 13.8(涨得不少),没过段内最高收盘 14.0,最高价也没过 16.0 → 阶跃收在 22。"""
    evs = detect(close_rise_bars([(13.0, 16.0), (13.8, 13.9)]))
    assert {(ev.step.start_idx, ev.step.end_idx) for ev in evs} == {(20, 22)}


def test_higher_high_is_judged_against_the_whole_step_not_the_previous_bar():
    """22 靠收盘创新高并进来、最高价 14.6 低于阶跃最高点 15.0;23 最高价 14.8 比前一根高、但没过 15.0,
    收盘也没创新高 → 不算最高价创新高,阶跃收在 22。"""
    evs = detect(close_rise_bars([(14.5, 14.6), (14.3, 14.8)]))
    assert {(ev.step.start_idx, ev.step.end_idx) for ev in evs} == {(20, 22)}


def test_infinite_close_k_reads_highs_only():
    """close_k 取 +inf:只看最高价,最高价一回落阶跃就完成。"""
    evs = detect(close_rise_bars([(14.5, 14.6), (14.9, 14.95)]), close_k=math.inf)
    assert {(ev.step.start_idx, ev.step.end_idx) for ev in evs} == {(20, 21)}


def test_resume_still_needs_a_new_high_not_only_a_new_close():
    """停顿(22 回落)之后 23 猛涨、收盘 14.6 创新高,最高价 14.7 没过 15.0:续上只认最高价,阶跃仍收在 21。"""
    evs = detect(close_rise_bars([(13.5, 13.9), (14.6, 14.7)]))
    assert {(ev.step.start_idx, ev.step.end_idx) for ev in evs} == {(20, 21)}


def test_resume_after_pause_overrides_forward_only():
    bars = resume_bars()
    evs = detect(bars)
    keys = {key(ev) for ev in evs}
    # 第一个版本 [20,21]:完成当天(22)起产、停顿那几天照旧产(23),续上那天(24)起换版本;
    # 第二个版本 [20,25] 含停顿两根,完成当天(26)起产
    assert keys == {(20, 21, 22), (20, 21, 23)} | {(20, 25, t) for t in range(26, 41)}
    assert len({id(ev.old) for ev in evs}) == 1                      # 同一个起点一个旧平台
    v2 = next(ev for ev in evs if ev.step.end_idx == 25)
    assert v2.step.bars == 6
    assert v2.step.vol_max == 9000.0
    assert v2.step.max_ret == pytest.approx(math.log(17.0 / 13.7))
    assert v2.step.rise == pytest.approx(18.0 / 10.05 - 1)
    assert_all_fields(bars, evs)


def test_strong_bar_in_pause_without_new_high_is_neither_resume_nor_new_step():
    evs = detect(pause_strong_bars())
    assert {(ev.step.start_idx, ev.step.end_idx) for ev in evs} == {(20, 21)}
    assert {ev.today.start_idx for ev in evs} == set(range(22, 41))


def test_pause_longer_than_max_pause_starts_no_resume():
    """停顿 2 根才续上:max_pause = 1 时不算续上(那一根在停顿窗外,另开一次阶跃)。"""
    evs = detect(resume_bars(), max_pause=1)
    assert (20, 25) not in {(ev.step.start_idx, ev.step.end_idx) for ev in evs}
    assert 21 in {ev.step.end_idx for ev in evs if ev.step.start_idx == 20}


@pytest.mark.parametrize("make,over", [
    (resume_bars, {}),
    (resume_bars, {"max_step_bars": 4}),       # 续上之后太长:这次阶跃从续上那天起不再产
    (pause_strong_bars, {}),
    (base_bars, {}),
    (lambda: close_rise_bars([(14.5, 14.6), (14.9, 14.95)]), {}),
    (lambda: close_rise_bars([(14.5, 14.6), (14.9, 14.95), (17.0, 17.5)]), {}),
])
def test_causal_truncation(make, over):
    """数据只给到第 T 根时产出的(当天 ≤ T)实例,与给全数据时当天 ≤ T 的实例逐字段相等:
    续上、停顿窗都只往后覆盖,不拿后来的行情改当时的判断。"""
    bars = make()
    full = detect(bars, **over)
    n = len(bars["closes"])
    for T in range(L + 2, n):
        cut = {k: v[:T + 1] for k, v in bars.items()}
        assert detect(cut, **over) == [ev for ev in full if ev.end_idx <= T], T


def test_too_long_resume_stops_the_step_at_resume():
    evs = detect(resume_bars(), max_step_bars=4)
    assert {key(ev) for ev in evs} == {(20, 21, 22), (20, 21, 23)}


# ── 字段值 ──

def test_fields_match_hand_calculation():
    for make in (base_bars, resume_bars, pause_strong_bars):
        bars = make()
        assert_all_fields(bars, detect(bars))


def test_fields_literal_spot_checks():
    by_key = {key(ev): ev for ev in detect(base_bars())}
    a = by_key[(20, 21, 23)]          # 新平台只有 22 那根
    assert a.old.level == pytest.approx(10.05)
    assert a.old.vol_mean == pytest.approx(1000.0)
    assert a.step.rise == pytest.approx(14.0 / 10.05 - 1)
    assert a.step.vol_ratio == pytest.approx(8.0)
    assert a.step.vol_max == 8000.0
    assert a.step.vs_left == pytest.approx(math.log(12 / 10.05) / math.log(10.05 / 10.0))
    assert a.new.bars == 1 and a.new.low == pytest.approx(13.9) and a.new.range == 0.0
    assert a.height == pytest.approx(math.log(14 / 10.05))
    assert a.keep_ratio == pytest.approx(1.0)
    assert a.vs_high == pytest.approx(14.0 / 14.5)
    assert a.vol_shrink == pytest.approx(2000.0 / 8000.0)
    b = by_key[(20, 21, 25)]
    assert b.step.bars == 2
    assert b.days == 4 and b.new.bars == 3
    assert b.calm_ratio == pytest.approx(math.log(14.0 / 13.9) / math.log(14.0 / 10.05))
    assert b.today.body == pytest.approx(14.0 / 13.95 - 1)


def new_plat_bars(tail):
    """旧平台 0..19;20、21 阶跃(收 12.0、14.0);22 起新平台收盘照 tail,最高价压到 14.4(不过阶跃最高价 14.5,
    涨过去的那几根最高价 = 收盘,仍不超过停顿窗、不续上),开盘 = 收盘。"""
    closes = old_closes() + [12.0, 14.0] + list(tail)
    highs = [10.2] * 20 + [12.1, 14.5] + [max(14.4, x) for x in tail]
    return dict(closes=closes, opens=list(closes), highs=highs, vols=[1000.0] * len(closes))


def by_day(bars, **over):
    return {ev.today.start_idx: ev for ev in detect(bars, **over) if ev.step.start_idx == 20}


def test_dump_reads_deepest_giveback_and_rebound_after_it():
    """吃掉几成只看最深的那次、不管跌得快慢;反弹从最低收盘量起,再创新低就从新低重新算。"""
    evs = by_day(new_plat_bars([13.0, 12.0, 11.0, 12.1, 11.55, 10.5, 10.71, 11.55, 11.0]))
    base, top = 10.05, 14.0
    assert evs[22].dump_ratio == pytest.approx((top - 13.0) / (top - base)) and evs[22].dump_rebound == 0.0
    assert evs[25].dump_ratio == pytest.approx((top - 11.0) / (top - base))
    assert evs[25].dump_rebound == pytest.approx(0.1)
    assert evs[26].dump_rebound == pytest.approx(0.1)                    # 反弹过的不因回落变小
    assert evs[27].dump_ratio == pytest.approx((top - 10.5) / (top - base)) and evs[27].dump_rebound == 0.0
    assert evs[29].dump_rebound == evs[30].dump_rebound == pytest.approx(0.1)


def test_dump_top_is_the_highest_body_not_the_highest_close():
    """阶跃末根高开低走(开 16.0 收 14.0):从实体顶 16.0 量起,阶跃当天跌掉的也算。"""
    bars = new_plat_bars([13.9] * 4)
    bars["opens"][21], bars["highs"][21] = 16.0, 16.5
    assert by_day(bars)[22].dump_ratio == pytest.approx((16.0 - 13.9) / (16.0 - 10.05))


def test_climb_top2_tells_spike_from_gradual_rise():
    """两根冲到顶的占比接近 1;五根匀着涨上去的,最大两根只占四成左右。"""
    assert by_day(base_bars())[23].step.climb_top2 > 0.95
    closes = old_closes() + [11.0, 12.1, 13.3, 14.6, 16.1] + [15.9] * 6
    gradual = dict(closes=closes, opens=list(closes), highs=[10.2] * 20 + [x + 0.1 for x in closes[20:25]] + [16.0] * 6,
                   vols=[1000.0] * len(closes))
    [step] = {ev.step for ev in detect(gradual)}
    assert (step.start_idx, step.end_idx) == (20, 24)
    assert 0.38 < step.climb_top2 < 0.45


def test_over_rise_holds_until_price_is_back_to_where_it_first_stood():
    """超涨按刚站上时的价位(头 5 根最低收盘 12.5)量;涨过之后回落一半不变小,跌回 12.5 才从头算。"""
    evs = by_day(new_plat_bars([13.0, 12.5, 13.0, 13.2, 13.0, 15.0, 20.0, 16.0, 13.0, 12.5, 12.6, 13.0]))
    assert evs[28].over_rise == pytest.approx(20.0 / 12.5 - 1)
    assert evs[29].over_rise == evs[30].over_rise == evs[28].over_rise
    assert evs[31].over_rise == 0.0
    assert evs[33].over_rise == pytest.approx(13.0 / 12.5 - 1)
    assert evs[30].past_over_rise == pytest.approx(13.0 / 12.5 - 1)      # 还没跌回:只算上一次跌回之前的
    assert evs[31].past_over_rise == evs[33].past_over_rise == pytest.approx(20.0 / 12.5 - 1)
    assert evs[33].pullback == pytest.approx(math.log(20.0 / 13.0) / evs[33].height)
    assert evs[33].fresh_pullback == pytest.approx(math.log(14.0 / 13.0) / evs[33].height)


def test_surge_starts_from_the_dip_and_drop_clears_at_a_new_top():
    """先跌深再涨回来的一波:底取跌破刚站上价位那一段里最低的收盘;跌下来的幅度到涨回波顶(含持平)归 0。"""
    evs = by_day(new_plat_bars([13.0, 13.0, 13.0, 13.0, 13.0, 11.0, 10.4, 12.0, 15.6, 14.0, 15.0, 15.6, 16.0]))
    assert evs[30].surge == pytest.approx(15.6 / 10.4 - 1) and evs[30].surge_drop == 0.0
    assert evs[30].over_rise == pytest.approx(15.6 / 13.0 - 1)
    assert evs[31].surge_drop == evs[32].surge_drop == pytest.approx(1 - 14.0 / 15.6)
    assert evs[33].surge_drop == 0.0 and evs[34].surge == pytest.approx(16.0 / 10.4 - 1)


def test_recent_rise_and_fall_depth():
    """近期涨跌按最近 trend_window 根、不越过新平台首根;还在跌的那一段算到当天(当天收跌)或前一天。"""
    evs = by_day(new_plat_bars([13.0, 13.2, 13.4, 13.6, 13.2, 12.8, 12.9, 12.7]), trend_window=3)
    h = math.log(14.0 / 10.05)
    assert evs[23].recent_rise == pytest.approx(math.log(13.2 / 13.0) / h)
    assert evs[29].recent_rise == pytest.approx(math.log(12.7 / 13.2) / h)
    assert evs[25].fall_depth == 0.0                                     # 前一天、当天都在涨
    assert evs[27].fall_depth == pytest.approx(math.log(13.6 / 12.8) / h)
    assert evs[28].fall_depth == evs[27].fall_depth                      # 当天收涨:算到前一天
    assert evs[29].fall_depth == pytest.approx(math.log(12.9 / 12.7) / h)


def test_new_fields_match_hand_calculation():
    for tail in ([13.0, 12.0, 11.0, 12.1, 11.55, 10.5, 10.71, 11.55, 11.0],
                 [13.0, 12.5, 13.0, 13.2, 13.0, 15.0, 20.0, 16.0, 13.0, 12.5, 12.6, 13.0],
                 [13.0, 13.0, 13.0, 13.0, 13.0, 11.0, 10.4, 12.0, 15.6, 14.0, 15.0, 15.6, 16.0]):
        bars = new_plat_bars(tail)
        assert_all_fields(bars, detect(bars))


# ── 对象共用 ──

def test_shared_objects():
    evs = detect(resume_bars())
    assert len({id(ev.old) for ev in evs}) == 1                       # 同一 s 一个旧平台
    by_version = {}
    for ev in evs:
        by_version.setdefault(ev.step.end_idx, set()).add(id(ev.step))
    assert {k: len(v) for k, v in by_version.items()} == {21: 1, 25: 1}   # 一个版本一个阶跃
    today_ids = {}
    for ev in evs:
        today_ids.setdefault(ev.today.start_idx, set()).add(id(ev.today))
    assert all(len(v) == 1 for v in today_ids.values())
    # 新平台逐实例新造,只有阶跃完成当天与第二天共用同一段 [e+1, e+1](两个版本各一对)
    assert len({id(ev.new) for ev in evs}) == len(evs) - 2
    for ev in evs:
        twin = [o for o in evs if o.new is ev.new]
        assert len(twin) in (1, 2)
        if len(twin) == 2:
            assert {o.days for o in twin} == {1, 2}
    assert len({id(ev) for ev in evs}) == len(evs)


def test_child_slots_and_child():
    ev = detect(base_bars())[0]
    slots = ev.child_slots()
    assert list(slots) == ["old", "step", "new", "today"]
    assert slots["old"] is ev.old and slots["step"] is ev.step
    assert slots["new"] is ev.new and slots["today"] is ev.today
    assert all(not isinstance(v, tuple) and v is not None for v in slots.values())
    for name in slots:
        assert ev.child(name) is slots[name]
    with pytest.raises(KeyError):
        ev.child("first_bo")
    for sub in (ev.old, ev.step, ev.new, ev.today):
        assert sub.child_slots() == {}
    assert isinstance(ev.old, OldPlatform) and isinstance(ev.step, Step)
    assert isinstance(ev.new, NewPlatform) and isinstance(ev.today, Today)


# ── 流顺序 ──

def two_step_bars():
    """主样例前 30 根 + 30 收 17.0(最高 17.5,第二次阶跃),31..41 在 16.9 / 17.0 交替(最高 17.1)。"""
    bars = base_bars()
    c = bars["closes"][:30] + [17.0] + [16.9 if j % 2 == 0 else 17.0 for j in range(31, 42)]
    h = bars["highs"][:30] + [17.5] + [17.1] * 11
    return dict(closes=c, opens=list(c), highs=h, vols=bars["vols"])


def test_stream_sorted_across_steps():
    """两次阶跃的族交错:后一次的实例 end 可能早于前一次的晚期实例。"""
    bars = two_step_bars()
    evs = detect(bars)
    assert {ev.step.start_idx for ev in evs} == {20, 30}
    keys = [(ev.end_idx, ev.start_idx) for ev in evs]
    assert keys == sorted(keys)
    by_key = {key(ev): ev for ev in evs}
    at30 = by_key[(20, 21, 30)]                      # 30 那根对第一次阶跃来说是新平台上的一天
    assert at30.vs_high == pytest.approx(17.0 / 14.5)  # [20, 29] 最高价 14.5,当天收 17.0 → 追高
    assert (20, 21, 33) in by_key
    ends = {}
    for ev in evs:
        ends.setdefault(ev.end_idx, set()).add(ev.start_idx)
    assert any(len(v) > 1 for v in ends.values())
    assert_all_fields(bars, evs)


def test_sort_key_includes_start_idx():
    """把各次阶跃的收集顺序倒过来(后一次先进),输出仍按 (end_idx, start_idx) 排——
    只按 end_idx 的稳定排序在这里会把起点大的排在前面,两种排法结果不同。"""
    class Prepend(PlateauDetector):
        def _emit_step(self, s, versions, tail, *args):
            out = args[-2]
            tmp = []
            super()._emit_step(s, versions, tail, *args[:-2], tmp, args[-1])
            out[:0] = tmp
            self.collected = list(out)

    det = Prepend(**KW)
    evs = list(run(det, df_of(two_step_bars())))
    keys = [(ev.end_idx, ev.start_idx) for ev in evs]
    assert keys == sorted(keys)
    end_only = [(ev.end_idx, ev.start_idx) for ev in sorted(det.collected, key=lambda e: e.end_idx)]
    assert end_only != keys


# ── on_gate ──

def gate_bars():
    """旧平台每天跌 1%,第 20 根涨 5%(最高价抬高):开得了阶跃,但收盘仍低于旧平台收盘中位数。
    之后最高价压在 20 之下,阶跃只有 20 一根。"""
    closes = [12.0 * 0.99 ** j for j in range(20)]
    c20 = closes[-1] * 1.05
    closes += [c20 if j % 2 == 0 else c20 * 1.001 for j in range(20, 30)]
    highs = [x + 0.1 for x in closes[:21]] + [c20 + 0.05] * 9
    return dict(closes=closes, opens=list(closes), highs=highs, vols=[1000.0] * 30)


def test_gate_step_not_above_old():
    bars = gate_bars()
    got = []
    det = PlateauDetector(**KW)
    det.on_gate = got.append
    tok = current_symbol.set("TEST")
    try:
        evs = list(run(det, df_of(bars)))
    finally:
        current_symbol.reset(tok)
    assert evs == []
    assert len(got) == 1
    g = got[0]
    level = statistics.median(bars["closes"][5:20])
    height = math.log(bars["closes"][20] / level)
    assert height < 0
    assert g.gate_name == "step_not_above_old"
    assert g.failure_event_window == (20, 20)
    assert (g.start_idx, g.gate_idx, g.anchor_bar) == (20, 20, 20)
    assert g.measured.kind == "log_ratio" and g.measured.label == "height"
    assert g.measured.value == pytest.approx(height)
    assert g.threshold == 0.0 and g.op == ">" and g.threshold_param is None
    assert g.evaluation_lookback == (5, 19)
    assert g.symbol == "TEST"
    assert g.stream is None


def three_step_bars():
    """旧平台 + 三根大阳线 12 / 14 / 16(20..22,最高价逐根抬高),23..34 在 15.9 / 16.0 交替(最高 16.05)。"""
    closes = old_closes() + [12.0, 14.0, 16.0]
    closes += [15.9 if j % 2 == 0 else 16.0 for j in range(23, 35)]
    highs = [10.2] * 20 + [12.1, 14.1, 16.1] + [16.05] * 12
    return dict(closes=closes, opens=list(closes), highs=highs, vols=[1000.0] * len(closes))


def test_gate_step_too_long():
    evs, gates = detect_with_gates(three_step_bars(), max_step_bars=2)
    assert evs == []
    assert [g.gate_name for g in gates] == ["step_too_long"]
    g = gates[0]
    assert g.failure_event_window == (20, 22)
    assert g.measured.kind == "count" and g.measured.value == 3.0
    assert g.threshold == 2.0 and g.op == "<=" and g.threshold_param == "max_step_bars"
    evs = detect(three_step_bars())
    assert {(ev.step.start_idx, ev.step.end_idx) for ev in evs} == {(20, 22)}
    assert {ev.today.start_idx for ev in evs} == set(range(23, 35))


def test_normal_family_end_emits_no_gate():
    evs, got = detect_with_gates(base_bars(), max_days=5)
    assert evs and got == []


# ── None 语义 ──

def test_vol_ratio_none_when_old_volume_all_zero():
    bars = base_bars()
    bars["vols"] = [0.0] * 20 + bars["vols"][20:]
    evs = detect(bars)
    assert {key(ev) for ev in evs} == {key(ev) for ev in detect(base_bars())}
    assert all(ev.old.vol_mean == 0.0 for ev in evs)
    assert all(ev.step.vol_ratio is None for ev in evs)


def test_vs_right_none_when_new_sigma_zero():
    bars = base_bars()
    bars["closes"][22] = 14.0             # 22 与 21 同收:新平台 [22,22] 的 σ = 0
    by_key = {key(ev): ev for ev in detect(bars)}
    assert by_key[(20, 21, 22)].vs_right is None              # 完成当天:新平台就是 22 这一根
    assert by_key[(20, 21, 23)].new.sigma == 0.0
    assert by_key[(20, 21, 23)].vs_right is None
    assert by_key[(20, 21, 24)].vs_right is None           # [22,23] 两根都同收
    assert by_key[(20, 21, 25)].vs_right is not None       # [22,24] 中位数 0、平均数 > 0


# ── 过滤型参数 ──

@pytest.mark.parametrize("m", [2, 5, 10, 14])
def test_max_days_filter_equivalence(m):
    field, op = PlateauDetector.filter_params["max_days"]
    assert (field, op) == ("days", "<=")
    for make in (base_bars, resume_bars):
        loose = detect(make(), max_days=40)
        direct = detect(make(), max_days=m)
        filtered = [ev for ev in loose if getattr(ev, field) <= m]
        assert direct and filtered == direct


# ── 数据边界 ──

def test_too_short_data_produces_nothing():
    bars = base_bars()
    short = {k: v[:L + 1] for k, v in bars.items()}
    assert detect(short) == []


def test_step_needs_l_plus_one_bars_before_it():
    """阶跃起点最早是第 L+1 根:同样的形状,阶跃落在第 L 根就不认,落在第 L+1 根就认。"""
    def shaped(step_at):
        closes = old_closes(step_at) + [12.0] + [11.9 if j % 2 == 0 else 12.0 for j in range(10)]
        highs = [10.2] * step_at + [12.1] + [12.05] * 10
        return dict(closes=closes, opens=list(closes), highs=highs, vols=[1000.0] * len(closes))
    assert detect(shaped(L)) == []
    evs = detect(shaped(L + 1))
    assert evs and {ev.step.start_idx for ev in evs} == {L + 1}


def test_nan_volume_in_old_platform_skips_step():
    bars = base_bars()
    bars["vols"][10] = float("nan")
    assert detect(bars) == []


def test_nan_volume_on_new_platform_only_skips_that_bar_in_vol_mean():
    """新平台上一根量坏:实例一个不差,新平台平均量跳过这根,其余字段不变。"""
    bars = base_bars()
    bars["vols"][28] = float("nan")
    got, ref = detect(bars), detect(base_bars())
    assert [key(ev) for ev in got] == [key(ev) for ev in ref]
    for a, b in zip(got, ref):
        if a.new.start_idx <= 28 <= a.new.end_idx:
            assert a.new.vol_mean == pytest.approx(2000.0)
        assert_fields(a, ref_fields(bars, *key(a))["plateau"])
        assert (a.days, a.keep_ratio, a.calm_ratio) == (b.days, b.keep_ratio, b.calm_ratio)


def test_bad_price_on_new_platform_truncates_family():
    bars = base_bars()
    bars["closes"][28] = 0.0
    evs = detect(bars)
    clean = [ev for ev in detect(base_bars()) if ev.today.start_idx < 28]
    assert evs == clean
    for ev in evs:
        assert not any(isinstance(v, float) and np.isnan(v) for v in vars(ev).values())


def test_bad_bar_ends_the_rise():
    """三根阳线里第 21 根量坏:阶跃在 20 完成(并入要求量好);第 21 根开盘价坏:20 之后第一根价格坏,
    这一次阶跃不产。"""
    bad_vol = three_step_bars()
    bad_vol["vols"][21] = float("nan")
    assert {(ev.step.start_idx, ev.step.end_idx) for ev in detect(bad_vol)} == {(20, 20)}
    bad_price = three_step_bars()
    bad_price["opens"][21] = 0.0
    assert detect(bad_price) == []


def test_bad_price_on_first_day_after_step_skips_it():
    bars = three_step_bars()
    bars["opens"][23] = 0.0
    assert detect(bars) == []


def test_constructor_rejects_degenerate_windows():
    for name, bad in (("old_window", 0), ("max_step_bars", 0), ("overhead_window", 0),
                      ("calm_window", 0), ("max_pause", -1), ("stand_window", 0), ("trend_window", 0)):
        with pytest.raises(ValueError):
            PlateauDetector(**{**KW, name: bad})


# ── 读窗口口径(小 L、各根 |r| 不等,字面数断言) ──

def small_l_bars():
    """L = 3。旧平台 [1,3] 收盘 10.1 / 10.05 / 10.35,|r| 三根各不相同,中位数 = ln(10.1/10.0)。
    4、5 两根阳线 11.0、11.6,最高价逐根抬高 → 阶跃 [4, 5](4 之前的第 3 根够不着 L+1,不往前找)。
    阶跃第一根量 9000 大于末根 4000。6..10 是新平台(6 不再创新高)。"""
    closes = [10.0, 10.1, 10.05, 10.35, 11.0, 11.6, 11.5, 11.7, 11.55, 11.65, 11.6]
    vols = [1000.0] * 4 + [9000.0, 4000.0] + [2000.0] * 5
    return dict(closes=closes, opens=list(closes), highs=[x + 0.1 for x in closes], vols=vols)


def test_small_window_literals():
    ln = math.log
    bars = small_l_bars()
    sigma_s = ln(10.1 / 10.0)
    r4 = ln(11.0 / 10.35)
    evs = detect(bars, old_window=3)
    by_key = {key(ev): ev for ev in evs}
    assert set(by_key) == {(4, 5, t) for t in range(6, 11)}

    b8 = by_key[(4, 5, 8)]                                     # 新平台 [6,7]
    assert (b8.old.start_idx, b8.old.end_idx) == (1, 3)
    assert b8.old.level == pytest.approx(10.1)
    assert b8.old.sigma == pytest.approx(sigma_s)
    assert b8.old.range == pytest.approx(ln(10.35 / 10.05))
    assert b8.step.max_ret == pytest.approx(r4)                # 段内最大 r 是第一根
    assert b8.step.vs_left == pytest.approx(r4 / sigma_s)
    assert b8.step.vol_ratio == pytest.approx(9.0)             # 段内最大量 9000,不是末根 4000
    assert b8.old_flat_ratio == pytest.approx(ln(10.35 / 10.05) / ln(11.6 / 10.1))
    new_sigma8 = (ln(11.6 / 11.5) + ln(11.7 / 11.5)) / 2
    assert b8.new.sigma == pytest.approx(new_sigma8)
    assert b8.new.range == pytest.approx(ln(11.7 / 11.5))
    assert b8.vs_right == pytest.approx(r4 / new_sigma8)

    b9 = by_key[(4, 5, 9)]                                     # 新平台 [6,8],|r| 三根各不相同
    assert b9.new.sigma == pytest.approx(ln(11.7 / 11.55))
    assert b9.vs_right == pytest.approx(r4 / ln(11.7 / 11.55))
    assert_all_fields(bars, evs, lw=3)


def test_close_equal_to_old_level_keeps_family_with_zero_keep():
    bars = base_bars()
    bars["closes"][30] = 10.05            # 恰好等于旧平台价位(收盘中位数 10.05)
    evs = {ev.today.start_idx: ev for ev in detect(bars) if ev.step.start_idx == 20}
    assert evs[30].keep_ratio == pytest.approx(0.0, abs=1e-12)
    assert evs[31].keep_ratio > 0
    assert max(evs) == 41


# ── 旧平台波动为 0 时兜底、前高压力、创新低、最近一段振幅 ──

def tick_stuck_bars(bumps=(6, 12)):
    """旧平台收盘卡在 10.0,只在 bumps 那几根冒到 10.5 再回来:回看窗 [5, 19] 里 |r| 过半为 0,
    中位数 0、平均数 > 0。最高价一律 10.6。20、21 两根大阳线 12.0、14.0(最高 12.1、14.5);
    22..34 新平台 13.9 / 14.0 交替(最高 14.1)。"""
    closes = [10.5 if j in bumps else 10.0 for j in range(20)] + [12.0, 14.0]
    closes += [13.9 if j % 2 == 0 else 14.0 for j in range(22, 35)]
    opens = list(closes)
    for j in range(22, 35):
        opens[j] = 13.95
    highs = [10.6] * 20 + [12.1, 14.5] + [14.1] * 13
    vols = [1000.0] * 20 + [5000.0, 8000.0] + [2000.0] * 13
    return dict(closes=closes, opens=opens, highs=highs, vols=vols)


def test_zero_median_sigma_falls_back_to_mean():
    bars = tick_stuck_bars()
    absr = [abs(math.log(bars["closes"][j] / bars["closes"][j - 1])) for j in range(5, 20)]
    assert statistics.median(absr) == 0 < sum(absr) / len(absr)
    evs = detect(bars)
    assert {(ev.step.start_idx, ev.step.end_idx) for ev in evs} == {(20, 21)}
    assert evs[0].old.sigma == pytest.approx(sum(absr) / len(absr), rel=1e-12)
    assert_all_fields(bars, evs)


def test_all_zero_old_platform_does_not_open_or_walk_back_into_it():
    """回看窗 [5, 19] 收盘一根都没动:第 20 根不开段;第 21 根开段(回看窗含 20 那一跳),
    往前找时 20 虽然最高价抬高,但以 20 为起点的旧平台波动为 0,不往前找,起点停在 21。"""
    evs = detect(tick_stuck_bars(bumps=()))
    assert {ev.step.start_idx for ev in evs} == {21}
    assert all(ev.old.sigma > 0 for ev in evs)


def overhead_bars(spike_at, spike=30.0):
    """0..79 旧平台 10.0 / 10.05 交替、最高价 10.2,第 spike_at 根上影线冲到 spike(收盘不变);80、81 阶跃
    12.0、14.0(最高 12.1、14.5);82..110 新平台 13.9 / 14.0 交替(最高 14.1),第 95 根冲到 16.0
    (最高 16.2,新平台自己的高点)。"""
    closes = old_closes(80) + [12.0, 14.0]
    closes += [13.9 if j % 2 == 0 else 14.0 for j in range(82, 111)]
    closes[95] = 16.0
    opens = list(closes)
    for j in range(82, 111):
        opens[j] = 13.95
    highs = [10.2] * 80 + [12.1, 14.5] + [14.1] * 29
    highs[95] = 16.2
    highs[spike_at] = spike
    vols = [1000.0] * 80 + [5000.0, 8000.0] + [2000.0] * 29
    return dict(closes=closes, opens=opens, highs=highs, vols=vols)


def test_overhead_judges_step_top_against_prior_high_before_step():
    """overhead = 阶跃前 overhead_window 根内的前高 / 阶跃段最高价,判阶跃本身:同一版本每天都一样,
    当天收盘、新平台冲出的更高价(95 那根)都不参与。前高在 [s-60, s-1] = [20, 79] 里(第 20 根)才算;
    第 19 根在窗口外,阶跃最高价 14.5 越过了窗口内的前高 10.2。"""
    inside = overhead_bars(20)
    evs = [ev for ev in detect(inside) if ev.step.start_idx == 80]
    assert {ev.today.start_idx for ev in evs} == set(range(82, 111))
    assert len({ev.overhead for ev in evs}) == 1
    assert evs[0].overhead == pytest.approx(30.0 / 14.5)
    assert_all_fields(inside, evs)
    outside = overhead_bars(19)
    evs = [ev for ev in detect(outside) if ev.step.start_idx == 80]
    assert len({ev.overhead for ev in evs}) == 1
    assert evs[0].overhead == pytest.approx(10.2 / 14.5)
    assert_all_fields(outside, evs)


def test_overhead_window_clamps_at_data_start():
    """阶跃前不足 overhead_window 根时从第 0 根看起(主样例 s = 20,窗口 [0, 19])。"""
    bars = base_bars()
    bars["highs"][0] = 15.0
    evs = detect(bars)
    assert evs and all(ev.overhead == pytest.approx(15.0 / 14.5) for ev in evs)


def test_overhead_follows_version_top():
    """续上换版本后阶跃最高价变了,overhead 跟着变:前高 16.0 压着第一个版本(最高 14.5),
    续上到 18.5 的第二个版本越过了它。"""
    bars = resume_bars()
    bars["highs"][10] = 16.0
    evs = detect(bars)
    by_e = {}
    for ev in evs:
        by_e.setdefault(ev.step.end_idx, set()).add(ev.overhead)
    assert set(by_e) == {21, 25} and all(len(v) == 1 for v in by_e.values())
    assert by_e[21].pop() == pytest.approx(16.0 / 14.5)
    assert by_e[25].pop() == pytest.approx(16.0 / 18.5)
    assert_all_fields(bars, evs)


def test_pullback_measures_drop_from_highest_close_since_step():
    """pullback = ln([s, t] 最高收盘 / 当天收盘) / height:新平台在 13.9 / 14.0 间晃,从阶跃最高收盘 14.0
    跌回 13.9 读数小、收在 14.0 为 0;35 跌回 10.0 吃掉的超过阶跃高度(> 1)。"""
    bars = base_bars()
    by_t = {ev.today.start_idx: ev for ev in detect(bars)}
    height = math.log(14.0 / 10.05)
    assert by_t[22].pullback == pytest.approx(math.log(14.0 / 13.9) / height)
    assert by_t[23].pullback == 0.0
    assert by_t[35].pullback == pytest.approx(math.log(14.0 / 10.0) / height)
    assert by_t[35].pullback > 1
    assert by_t[36].pullback == pytest.approx(math.log(14.0 / 10.1) / height)   # 只读当天,站回来变小
    assert all(ev.pullback >= 0 for ev in by_t.values())
    assert_all_fields(bars, list(by_t.values()))


def test_pullback_peak_includes_new_platform_and_today():
    """新平台上冲出比阶跃更高的收盘(25 收 15.0)后,回撤从这个更高的收盘量起;当天自己就是最高收盘时为 0。"""
    bars = base_bars()
    bars["closes"][25] = 15.0
    by_t = {ev.today.start_idx: ev for ev in detect(bars) if ev.step.start_idx == 20}
    height = math.log(14.0 / 10.05)
    assert by_t[24].pullback == pytest.approx(math.log(14.0 / 13.9) / height)
    assert by_t[25].pullback == 0.0
    assert by_t[26].pullback == pytest.approx(math.log(15.0 / 13.9) / height)
    assert by_t[27].pullback == pytest.approx(math.log(15.0 / 14.0) / height)
    assert_all_fields(bars, list(by_t.values()))


def test_low_age_counts_strict_new_lows_only():
    """新平台第一天不算创新低;收盘等于之前最低不算;严格更低才算,之后逐日累加。"""
    bars = base_bars()
    bars["closes"][27] = 13.9               # 本来就是 13.9:等于新平台最低,不算
    bars["closes"][29] = 13.8               # 严格新低
    by_t = {ev.today.start_idx: ev for ev in detect(bars)}
    assert all(by_t[t].low_age is None for t in range(22, 29))
    assert by_t[29].low_age == 0
    assert [by_t[t].low_age for t in range(30, 35)] == [1, 2, 3, 4, 5]
    assert by_t[35].low_age == 0            # 跌回 10.0,又一次严格新低


def test_calm_ratio_reads_only_recent_window():
    """新平台头几天晃一下(23 冲到 15.5):累计振幅一直带着它,最近 calm_window 根移过去之后就看不到了。"""
    bars = base_bars()
    bars["closes"][23] = 15.5
    by_t = {ev.today.start_idx: ev for ev in detect(bars)}
    wobble = math.log(15.5 / 13.9)
    quiet = math.log(14.0 / 13.9)
    for t in range(24, 35):
        ev = by_t[t]
        assert ev.new.range == pytest.approx(wobble)
        want = wobble if t - CALM_W <= 23 else quiet
        assert ev.new.recent_range == pytest.approx(want)
        assert ev.calm_ratio == pytest.approx(want / ev.height)
