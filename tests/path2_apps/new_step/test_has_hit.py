"""new_step 端到端:合成 K 线走 analyze / has_hit(默认参数)。

正例:旧平台微小波动 → 两根放量大阳线 → 平稳新平台(每根都收阳、收在阶跃最高价之下)。
旧平台、新平台的最高价一律压平,免得被往前找起点吸进阶跃。
反例:同一走势,只把阶跃两根的成交量压回旧平台水平(阶跃不放量)。
"""
from dataclasses import replace

import pandas as pd

from path2.eval import _resolve_end_events
from path2_apps.new_step import analyze, eval_meta, has_hit
from path2_apps.new_step.params import Params
from path2_apps.new_step.plateau import PlateauEvent, Today

N = 60
STEP = (20, 21)          # 阶跃两根
NEW_FROM = 22            # 新平台首根


def _synth(step_vols=(5000.0, 8000.0)):
    """0..19 旧平台 10.0/10.05 交替(最高 10.2,量 1000);20、21 两根大阳线 13.0、19.0(最高 13.1、
    19.5)→ 阶跃 [20, 21],涨 89%;22..59 新平台 18.8/18.9 交替(最高 19.0),开盘一律 18.75(根根收阳),
    量 2000。"""
    closes = [10.0 if j % 2 == 0 else 10.05 for j in range(NEW_FROM - 2)] + [13.0, 19.0]
    closes += [18.8 if j % 2 == 0 else 18.9 for j in range(NEW_FROM, N)]
    opens = list(closes)
    for j in range(NEW_FROM, N):
        opens[j] = 18.75
    highs = [10.2] * (NEW_FROM - 2) + [13.1, 19.5] + [19.0] * (N - NEW_FROM)
    lows = [c - 0.1 for c in closes]
    vols = [1000.0] * (NEW_FROM - 2) + list(step_vols) + [2000.0] * (N - NEW_FROM)
    return pd.DataFrame({"open": opens, "high": highs, "low": lows, "close": closes, "volume": vols})


def test_has_hit_positive():
    assert has_hit(_synth()) is True


def test_each_hit_buys_on_a_single_bar_today():
    """每个 hit 的买点(eval_meta 的 end_node 解析出的 event)恰是一根:plateau 实例的当天。"""
    res = analyze(_synth())
    assert res.hits
    end_node = eval_meta()["end_node"]
    days = []
    for h in res.hits:
        plateau = h.node_index["plateau"]
        assert isinstance(plateau, PlateauEvent)
        (today,) = _resolve_end_events(h, end_node)
        assert isinstance(today, Today)
        assert today.node_id == "today"
        assert today.start_idx == today.end_idx == today.confirm_idx == plateau.end_idx
        assert (plateau.step.start_idx, plateau.step.end_idx) == STEP
        days.append(today.start_idx)
    # 阶跃完成当天(新平台首根)起每天一个 hit;新平台一直走平,过了 late_days 根就不再买
    late = Params.default().plateau.late_days
    assert sorted(days) == list(range(STEP[1] + 1, STEP[1] + late + 1))


def test_no_volume_step_returns_false():
    """阶跃不放量(两根量 = 旧平台均量)→ 平台交界放量不成立 → 无 hit。"""
    assert has_hit(_synth(step_vols=(1000.0, 1000.0))) is False


def test_no_volume_step_hits_once_volume_gates_relaxed():
    """对照:同一不放量走势,把放量下限放到 1 倍以下、新平台缩量上限放到 2 倍以上就命中——反例只卡在
    量上:阶跃不放量,新平台(量 2000)相对阶跃里量最大那天(1000)也就谈不上缩量。只放开放量一条仍不命中。"""
    p = Params.default()
    only_vol = replace(p, plateau=replace(p.plateau, step_vol_min=0.5))
    assert has_hit(_synth(step_vols=(1000.0, 1000.0)), only_vol) is False
    both = replace(p, plateau=replace(p.plateau, step_vol_min=0.5, shrink_max=3.0))
    assert has_hit(_synth(step_vols=(1000.0, 1000.0)), both) is True


def test_flat_series_returns_false():
    """全程平稳、没有阶跃 → 无 hit。"""
    closes = [10.0 if j % 2 == 0 else 10.05 for j in range(N)]
    df = pd.DataFrame({"open": closes, "high": [c + 0.1 for c in closes],
                       "low": [c - 0.1 for c in closes], "close": closes, "volume": [1000.0] * N})
    assert has_hit(df) is False


# ── 新加的四条:卡在它上面就不买,放开就买 ──

def _buy_days(df, params=None):
    res = analyze(df, params) if params is not None else analyze(df)
    return sorted({h.node_index["plateau"].today.start_idx for h in res.hits})


def _relaxed(**kw):
    p = Params.default()
    return replace(p, plateau=replace(p.plateau, **kw))


def test_overhead_prior_high_blocks_until_relaxed():
    """阶跃前第 5 根上影线冲到 30(收盘不动):阶跃最高价 19.5 没越过阶跃前 60 根内的这个前高,
    这一次一天都不买;放开就买。"""
    df = _synth()
    df.loc[5, "high"] = 30.0
    assert has_hit(df) is False
    assert has_hit(df, _relaxed(overhead_max=10.0)) is True


def test_new_platform_volume_not_shrinking_blocks_until_relaxed():
    """新平台的量(7000)接近阶跃里量最大那天(8000),不算明显缩量,不买;放开缩量上限就买。"""
    df = _synth()
    df.loc[NEW_FROM:, "volume"] = 7000.0
    assert has_hit(df) is False
    assert has_hit(df, _relaxed(shrink_max=2.0)) is True


def test_new_low_today_not_settled_next_day_buys():
    """新平台第 30 根收在 18.5(严格新低,收阳):当天不买,第二天站回来照样买;放开企稳就当天也买。"""
    df = _synth()
    df.loc[30, ["open", "close", "low"]] = [18.4, 18.5, 18.3]
    days = _buy_days(df)
    assert 30 not in days and 31 in days
    assert 30 in _buy_days(df, _relaxed(settle_bars=0))


def _with_new_plat(closes_by_day):
    """主正例上换掉新平台几根的收盘:开盘比收盘低 0.05(收阳),最高价比收盘高 0.05。"""
    df = _synth()
    for j, c in closes_by_day.items():
        df.loc[j, ["open", "high", "low", "close"]] = [c - 0.05, c + 0.05, c - 0.1, c]
    return df


def test_big_step_buys_without_waiting():
    """阶跃涨得特别猛(10 → 45)也不用先站几天:阶跃完成当天就买。"""
    df = _synth()
    scale = 45.0 / 19.0
    df.loc[20, ["open", "high", "low", "close"]] = [25.0, 25.1, 24.9, 25.0]
    df.loc[21:, ["open", "high", "low", "close"]] *= scale
    assert min(_buy_days(df)) == STEP[1] + 1


def _dump_synth(rebound=None):
    """左侧五根匀着涨到 20.2(阶跃 [20, 24]),新平台 25、26 两天急跌到 14.5、13.0,把涨幅吃掉约七成;之后在
    13.0 / 13.05 交替、根根收阳。给了 rebound,从第 32 根起改在这个价位附近走平。"""
    closes = [10.0 if j % 2 == 0 else 10.05 for j in range(20)] + [11.5, 13.3, 15.3, 17.6, 20.2, 14.5, 13.0]
    closes += [(13.0 if j % 2 == 0 else 13.05) if rebound is None or j < 32
               else rebound + (0.0 if j % 2 == 0 else 0.05) for j in range(27, N)]
    highs = [10.2] * 20 + [c + 0.1 for c in closes[20:]]
    opens = closes[:25] + [c - 0.05 for c in closes[25:]]
    vols = [1000.0] * 20 + [8000.0] * 5 + [2000.0] * (N - 25)
    return pd.DataFrame({"open": opens, "high": highs, "low": [c - 0.1 for c in closes], "close": closes,
                         "volume": vols})


DUMP_LOOSE = dict(keep_min=-10.0, calm_max=100.0, pullback_max=10.0, fall_min=10.0, vs_right_min=0.0)


def test_dump_blocks_until_a_big_rebound():
    """逐渐涨到高点、之后吃掉大半的(派发)先不买;从最低收盘反弹过两成,同一次阶跃照样买。只有这一条挡着:
    放开派发门槛就买。"""
    p = _relaxed(**DUMP_LOOSE)
    assert not [d for d in _buy_days(_dump_synth(), p) if d >= 27]
    assert [d for d in _buy_days(_dump_synth(), _relaxed(**DUMP_LOOSE, dump_max=10.0)) if d >= 27]
    days = _buy_days(_dump_synth(rebound=15.7), p)
    assert not any(27 <= d <= 31 for d in days) and any(d >= 32 for d in days)


def test_one_or_two_bar_spike_is_not_a_dump():
    """靠两根冲上去的(主正例的阶跃),跌掉再多也不当派发。"""
    fall = {31: 15.0, 32: 13.0} | {j: 13.0 if j % 2 == 0 else 13.05 for j in range(33, N)}
    p = _relaxed(**DUMP_LOOSE)
    assert any(d >= 33 for d in _buy_days(_with_new_plat(fall), p))
    assert not [d for d in _buy_days(_with_new_plat(fall), _relaxed(**DUMP_LOOSE, spike_min=100.0)) if d >= 32]


def test_overheated_platform_waits_until_price_is_back():
    """新平台(刚站上时 18.8)涨到 31(高出六成多)之后不买,回落到 25 也不买;跌回 18.8 重新走平照样买
    (回吐也从跌回那天重新量,不再拿 31 那个高点挡着)。"""
    path = {26: 22.0, 27: 26.0, 28: 31.0, 29: 25.0, 30: 25.1, 31: 25.2, 32: 21.0, 33: 18.8, 34: 18.8,
            35: 18.85, 36: 18.9}
    loose = dict(calm_max=100.0, vs_high_max=100.0, fall_min=10.0, vs_right_min=0.0, surge_max=100.0)
    days = _buy_days(_with_new_plat(path), _relaxed(**loose))
    assert not any(28 <= d <= 32 for d in days) and {27, 35, 36} <= set(days)
    assert {28, 30, 31} <= set(_buy_days(_with_new_plat(path), _relaxed(**loose, over_rise_max=100.0,
                                                                            pullback_max=10.0)))


def test_surge_then_fall_waits_until_the_top_is_regained():
    """新平台里先跌到 14 再涨到 23(一波涨六成多)、接着跌到 20:没涨回 23 以前不买,涨回去照样买。"""
    path = {27: 16.0, 28: 14.0, 29: 17.0, 30: 20.0, 31: 23.0, 32: 20.0, 33: 20.5, 34: 21.0, 35: 23.0}
    loose = dict(keep_min=-10.0, calm_max=100.0, vs_high_max=100.0, pullback_max=10.0, fall_min=10.0,
                 vs_right_min=0.0)
    days = _buy_days(_with_new_plat(path), _relaxed(**loose))
    assert 31 in days and 35 in days and not any(32 <= d <= 34 for d in days)
    assert {33, 34} <= set(_buy_days(_with_new_plat(path), _relaxed(**loose, surge_max=100.0)))


def test_long_after_step_needs_a_recent_rise():
    """过了 late_days 根还走平的不买;最近十天重新涨起来的照样买;放开天数线就都买。"""
    rise = {j: 18.9 + 0.3 * (j - 44) for j in range(45, 52)}
    loose = dict(vs_high_max=100.0)
    days = _buy_days(_with_new_plat(rise), _relaxed(**loose))
    assert 41 in days and not any(42 <= d <= 45 for d in days) and {50, 51} <= set(days)
    assert {43, 44} <= set(_buy_days(_with_new_plat(rise), _relaxed(**loose, late_days=1000)))


def test_weak_first_up_day_after_a_fall_waits():
    """连跌两天之后第一天只涨 1% 的(收阳)不买,涨 8% 的买;放开涨幅线,涨 1% 的也买。"""
    fall = {30: 18.0, 31: 17.0}
    loose = dict(calm_max=100.0, pullback_max=10.0)
    weak, firm = _with_new_plat(fall | {32: 17.17}), _with_new_plat(fall | {32: 18.36})
    assert 32 not in _buy_days(weak, _relaxed(**loose)) and 32 in _buy_days(firm, _relaxed(**loose))
    assert 32 in _buy_days(weak, _relaxed(**loose, firm_up_min=0.0))


def test_big_pullback_blocks_until_price_recovers():
    """新平台第 30～34 根跌到 15.0 / 15.05(从阶跃最高收盘 19 回落约阶跃高度的 0.37,超过三成):这几天不买;
    第 35 根起涨回 18.8 / 18.9,回撤变小,同一次阶跃照样买;放开回撤上限(连同也管急跌后头几天的支撑不稳),第 31～34 根也买。"""
    df = _synth()
    for j in range(30, 35):
        c = 15.0 if j % 2 == 0 else 15.05
        df.loc[j, ["open", "high", "low", "close"]] = [c - 0.05, 15.2, c - 0.1, c]
    days = _buy_days(df)
    assert not any(31 <= d <= 34 for d in days)
    assert any(d >= 36 for d in days)
    assert all(d in _buy_days(df, _relaxed(pullback_max=10.0, fall_min=10.0)) for d in range(31, 35))
