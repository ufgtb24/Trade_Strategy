"""「还没评的日子」里答案唯一的几格由脚本算(path2_web/annotation/day_cells.py),回吐尺子的口径
(path2_web/annotation/giveback.py)。

不跑真 app:合成一个两段的 app(父 node plat,子段 step 是基准 node),几个 hit 与没成买点的候选,K 线手写,读数照
手算的数核。只有回吐尺子另核一处真行情(训练段副本,没有就跳过)。

钉住的要求:
- 在你标的那几天:还买的写还买;不买的只看和这条反馈同一次形状的候选(基准 event 和存下的起止共用 K 线),
  每个都被译出的条件挡掉时写「卡在」哪条、实测值与门槛;有一个译出的条件全过的写「没挡（卡在别的条件）」;
  另一次形状的候选不算;相邻、说法相同的几天并成一段;
- 这天:同一次形状上买这天的 hit 上,译出的条件的实测值与门槛;
- 事实:落在哪几段、离基准段终点几根、截到当天吃掉几成(价格与对数两种)、和现象时段的先后;
- 账本里的 where 对不上 app 的写读不出;
- 条件的名字用 mapping notes 里用户的说法;取反的比较写成反过来的比较(值缺失时写「要不满足」),「任一」用「或」接;
  数不用科学计数法;
- 「落在」不列买点 node 和包着它的复合事件;收盘不低于段内实体顶的写没被吃掉,不报负数;
- 回吐尺子:峰值是段内实体顶最高的一根、底是段起点前一根的收盘;段内没涨、这天还在段里不给数;同一段里
  最高价最高、收盘最高、实体顶最高可以是不同的三天,各报各的;
- 逐天材料一块里「按字面读」一律写问到那一轮再判,没有「待填」。
"""
from __future__ import annotations

from types import SimpleNamespace

import pandas as pd
import pytest

from path2.dag import where as W
from path2_web.annotation import day_cells, revision
from path2_web.annotation.giveback import giveback

D = pd.bdate_range("2024-01-01", periods=20).strftime("%Y-%m-%d").tolist()


class Ev:
    """合成事件:node_id、起止下标、子段槽、字段。"""

    def __init__(self, node_id, a, b, slots=None, **fields):
        self.node_id, self.start_idx, self.end_idx = node_id, a, b
        self._slots = dict(slots or {})
        for k, v in fields.items():
            setattr(self, k, v)

    def child_slots(self):
        return self._slots

    def child(self, key):
        return self._slots[key]


def _win(closes, opens=None, highs=None):
    opens = opens or closes
    highs = highs or [max(o, c) for o, c in zip(opens, closes)]
    return pd.DataFrame({"date": D[:len(closes)], "open": opens, "high": highs,
                         "low": [min(o, c) for o, c in zip(opens, closes)], "close": closes,
                         "volume": [1.0] * len(closes)})


SPEC = SimpleNamespace(nodes=[
    SimpleNamespace(node_id="plat", where=(("calm", W.attr("pullback", "<=", 0.3)), ("other", W.attr("x", ">", 0)))),
    SimpleNamespace(node_id="step", where=())])

# 收盘:D4 底 10,阶跃 D5～D7(实体顶最高在 D6 的 20),之后回落;D11 收 15
CLOSES = [10, 10, 10, 10, 10, 12, 20, 18, 17, 16, 16, 15, 15, 15, 15, 15, 15, 15, 15, 15]


def _run():
    step = Ev("step", 5, 7)
    other_step = Ev("step", 1, 2)
    hit_plat = Ev("plat", 10, 12, {"step": step, "new": Ev("newp", 10, 12)}, pullback=0.1, x=1)
    c_blocked = Ev("plat", 8, 8, {"step": step}, pullback=0.5, x=1)          # 同一次形状,被 calm 挡
    c_free = Ev("plat", 9, 9, {"step": step}, pullback=0.2, x=-1)            # 同一次形状,calm 过、卡在 other
    c_other_shape = Ev("plat", 9, 9, {"step": other_step}, pullback=0.9, x=1)  # 另一次形状:不算
    c_blocked2 = Ev("plat", 13, 13, {"step": step}, pullback=0.6, x=1)
    hit = SimpleNamespace(start_idx=10, node_index={"plat": hit_plat})
    res = SimpleNamespace(spec=SPEC, hits=[hit], events=[hit_plat, c_blocked, c_free, c_other_shape, c_blocked2])
    return day_cells.DayRun.of(res, _win(CLOSES), "plat", "step")


FB = {"id": "f-pc-1", "symbol": "AAA", "start": D[8], "end": D[10], "target": "range",
      "reference": {"node": "step", "spans": [[D[5], D[7]]]}}


def test_range_cell_only_same_shape_candidates_and_which_condition_blocked():
    cell = day_cells.range_cell(_run(), FB, ["plat.calm"])
    assert cell == (f"{D[8]} 卡在 `plat.calm`：pullback 0.5（要 <= 0.3）；"
                    f"{D[9]} 译出的条件没挡（卡在别的条件）；{D[10]} 还买")


def test_range_cell_merges_neighbouring_days_and_ranges_values():
    fb = {**FB, "start": D[13], "end": D[13]}
    run = _run()
    assert day_cells.range_cell(run, fb, ["plat.calm"]) == f"{D[13]} 卡在 `plat.calm`：pullback 0.6（要 <= 0.3）"
    fb2 = {**FB, "start": D[14], "end": D[16]}
    assert day_cells.range_cell(run, fb2, ["plat.calm"]) == f"{D[14]}～{D[16]}（3 天） 同一次形状上没有能买到这天的候选"


def test_range_cell_without_stored_shape_does_not_filter_and_says_so():
    fb = {k: v for k, v in FB.items() if k != "reference"}
    cell = day_cells.range_cell(_run(), fb, ["plat.calm"])
    assert cell.startswith(f"{D[8]} 卡在 `plat.calm`：pullback 0.5（要 <= 0.3）；{D[9]} 译出的条件没挡")
    assert cell.endswith("（这条没存写反馈时那次形状的起止，候选没按同一次形状筛）")


def test_day_cell_and_unknown_where():
    run = _run()
    hit = day_cells.shape_hit(run, FB, D[11])
    assert hit == 0
    assert day_cells.day_cell(run, hit, ["plat.calm"]) == "过了（`plat.calm`：pullback 0.1（要 <= 0.3））"
    assert day_cells.day_cell(run, hit, ["plat.calm", "plat.gone"]) == \
        "过了（`plat.calm`：pullback 0.1（要 <= 0.3））；`plat.gone` 对不上 app 里的条件，读不出"
    assert day_cells.range_cell(run, FB, ["plat.gone"]).startswith("读不出")
    assert day_cells.shape_hit(run, FB, D[3]) is None


def test_facts_node_span_reference_distance_giveback_and_stretch():
    run = _run()
    text = day_cells.facts(run, 0, D[11], [{"start": D[9], "end": D[9]}, {"start": D[12], "to_day": True}])
    parts = text.split("；")
    assert parts[0] == f"落在 newp {D[10]}～{D[12]}"           # 买点 node plat 每天都盖着买点,不列
    assert parts[1] == f"离基准 step 那一段（{D[5]}～{D[7]}）的终点 +4 根"
    # 底 = D4 收盘 10,峰值 = 段内实体顶最高 20(D6);D11 收 15 → 按价格 (20-15)/(20-10) = 0.50,按对数 ln(20/15)/ln2 = 0.42
    assert parts[2] == f"截到当天，这段的涨幅被吃掉 0.50（按价格，按对数是 0.42，段内实体顶最高 {D[6]} 20）"
    assert parts[3] == f"在你标的现象时段（{D[9]}）之后（离终点 2 根）"
    assert parts[4] == f"在你标的现象时段（{D[12]} 起到当天）之前（离起点 1 根）"
    assert day_cells.facts(None, None, D[11], [{"start": D[9], "end": D[10]}], D) == \
        f"在你标的现象时段（{D[9]}～{D[10]}）之后（离终点 1 根）"


def test_unjudged_block_fills_cells_and_leaves_literal_for_the_asking_round():
    run = _run()
    conds = [{"where": "plat.calm", "from": ["f-pc-1"], "state": "from_choice 2026-12-01 用户选了加上这条"}]
    lines, _ = revision._unjudged_block(lambda s, d: f"L{d}", FB, run.buys, None, conds, "step", None, None, run)
    text = "\n".join(lines)
    assert "待填" not in text
    assert f"  - 译出的条件：`plat.calm`；在你标的那几天：{D[8]} 卡在 `plat.calm`：pullback 0.5（要 <= 0.3）" in text
    assert (f"  - [{D[11]}](L{D[11]})：离你标的范围 +1 根；译出的条件这天：过了（`plat.calm`：pullback 0.1（要 <= 0.3））；"
            f"按字面读：{revision.LITERAL_LATER}") in text
    assert f"    - 事实：落在 newp {D[10]}～{D[12]}；离基准 step 那一段" in text
    # 条件的名字用 mapping notes 里用户的说法(第一个括号前那半句)
    lines, _ = revision._unjudged_block(lambda s, d: f"L{d}", FB, run.buys, None, conds, "step", None, None, run,
                                        notes={"plat.calm": "波动小(只看新平台最近一段)"})
    text = "\n".join(lines)
    assert f"  - 译出的条件：「波动小」；在你标的那几天：{D[8]} 卡在 「波动小」：pullback 0.5（要 <= 0.3）" in text
    assert "译出的条件这天：过了（「波动小」：pullback 0.1（要 <= 0.3））" in text and "plat.calm" not in text


def test_condition_pieces_in_user_words_negation_and_either():
    """不出现「取反:」:取反的比较直接写反过来的比较,值缺失时写「要不满足」;「任一」的几片用「或」接;取反包着的
    「任一」变成每片都要反过来(用「，」接)。"""
    ev = Ev("p", 0, 0, {"step": Ev("s", 0, 0, rise=5.513)}, days=2, low_age=1, fa=1, fb=2)
    big_wait = W.any(W.child("step", W.attr("rise", "<", 3.0)), W.attr("days", ">=", 40))
    from path2_web.annotation import where_eval as E
    assert E.plain_text(E.plain_leaves(big_wait.meta, ev)) == "step.rise 5.513（要 < 3） ✗，或 days 2（要 >= 40） ✗"
    settled = W.not_(W.attr("low_age", "<", 3))
    assert E.plain_text(E.plain_leaves(settled.meta, ev)) == "low_age 1（要 >= 3） ✗"
    assert E.plain_text(E.plain_leaves(settled.meta, Ev("p", 0, 0, low_age=None))) == "low_age None（要不满足 < 3）"   # 值缺失:取反算过
    neither = W.not_(W.any(W.attr("fa", ">", 0), W.attr("fb", ">", 5)))
    assert E.plain_text(E.plain_leaves(neither.meta, ev)) == "fa 1（要 <= 0） ✗，fb 2（要 <= 5）"
    not_both = W.not_(W.all(W.attr("fa", ">", 0), W.attr("fb", ">", 1)))          # 至少一片不成立
    assert E.plain_text(E.plain_leaves(not_both.meta, ev)) == "fa 1（要 <= 0） ✗，或 fb 2（要 <= 1） ✗"
    not_child = W.not_(W.child("step", W.attr("rise", ">", 3.0)))                  # 反比较落到子事件的字段上
    assert E.plain_text(E.plain_leaves(not_child.meta, ev)) == "step.rise 5.513（要 <= 3） ✗"
    assert E.fmt(123456.7) == "123457" and E.fmt(0.0001234) == "0.0001234" and E.fmt(48.900001) == "48.9"


def test_facts_skip_buy_node_and_its_composite_and_say_not_eaten_in_words():
    """end_node 写成「复合 node.子槽」时,复合 node 和子槽对到的子 node 都不进「落在」;收盘不低于段内实体顶时
    写没被吃掉,不报负数。"""
    spec = SimpleNamespace(nodes=[SimpleNamespace(node_id="plat", children={"today": "tday", "step": "step"})])
    assert day_cells._buy_nodes(spec, "plat.today") == {"plat.today", "plat", "tday"}
    run = _run()
    run.win = _win(CLOSES[:11] + [25] + CLOSES[12:])                         # D11 收 25,高过段内实体顶 20
    text = day_cells.facts(run, 0, D[11])
    assert text.endswith(f"截到当天，收盘 25 不低于这段的段内实体顶最高 {D[6]} 20，涨幅没被吃掉")


# ───────────────────────── 回吐尺子 ─────────────────────────
def test_giveback_peak_is_highest_body_top_in_segment():
    g = giveback(_win(CLOSES), D, D[5], D[7], D[11])
    assert (g.base_day, g.base, g.peak_day, g.peak) == (D[4], 10.0, D[6], 20.0)
    assert g.price == pytest.approx(0.5) and g.max_day == D[11] and g.max_price == pytest.approx(0.5)


def test_giveback_three_tops_can_be_three_days():
    #           D4  D5  D6  D7  D8
    closes = [10, 12, 19, 18, 15]
    opens = [10, 12, 15, 21, 15]       # 实体顶最高:D7 的开盘 21
    highs = [10, 12, 25, 21, 15]       # 最高价最高:D6 的 25;收盘最高:D6 的 19
    win = _win([10] * 4 + closes, [10] * 4 + opens, [10] * 4 + highs)
    g = giveback(win, D, D[5], D[7], D[8])
    assert (g.peak_day, g.high_day, g.close_day) == (D[7], D[6], D[6])
    assert g.price == pytest.approx((21 - 15) / (21 - 10))


def test_giveback_refuses_inside_segment_and_flat_segment():
    win = _win(CLOSES)
    assert giveback(win, D, D[5], D[7], D[6]).why.startswith("这天还在段里")
    assert giveback(win, D, D[0], D[3], D[8]).why.startswith("段内没涨")
    assert giveback(win, D, "2030-01-01", "2030-01-05", D[8]) is None


def test_ruler_script_takes_segments_from_the_app_not_by_hand():
    """skill 的 giveback.py:段只从 app 这天的 hit 与候选里取,几个不同的段全列、标明出自哪个。"""
    import importlib.util
    from pathlib import Path
    path = Path(__file__).resolve().parents[2] / ".claude/skills/annotation-round/scripts/giveback.py"
    spec = importlib.util.spec_from_file_location("annotation_round_giveback", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    run = _run()
    assert mod.segments(run.res, run.win, "plat", "step", D[11]) == [(D[5], D[7], "app 买这天的 hit")]
    assert mod.segments(run.res, run.win, "plat", "step", D[9]) == [(D[5], D[7], "没成买点的候选"),
                                                                  (D[1], D[2], "没成买点的候选")]
    assert mod.segments(run.res, run.win, "plat", "step", D[3]) == []
    win = _win(CLOSES[:11] + [25] + CLOSES[12:])
    text = "\n".join(mod._lines(giveback(win, D, D[5], D[7], D[11]), "app 买这天的 hit"))
    assert "这天吃掉：没吃掉（收盘不低于段内实体顶）" in text and "-0." not in text


def test_giveback_on_real_bars_ixhl():
    """真行情上的回吐尺子(训练段副本;没有这份数据就跳过)。IXHL 2025-07-25:阶跃 07-14～07-24 的涨幅按价格被吃掉
    0.41,段内实体顶最高在 07-24;拿错的段 07-18～07-21 量,07-25 收盘高过它的实体顶(没吃掉),段终点之后最多也只
    吃掉 0.06(07-22)——同一天两种段给出的读数差得很远,这是派核对员复算回吐的原因。"""
    from path2_web.app_run import NoDataDir, NoSymbol, load_bars
    from path2_web.config import load_config
    try:
        df = load_bars(load_config(), "IXHL")
    except (NoDataDir, NoSymbol) as e:          # 没有训练段副本、没有这只股票:跳过;别的异常照常失败
        pytest.skip(f"读不到 IXHL 的训练段行情:{type(e).__name__}")
    day = [d.strftime("%Y-%m-%d") for d in df.index]
    g = giveback(df, day, "2025-07-14", "2025-07-24", "2025-07-25")
    assert (round(g.price, 2), g.peak_day, g.why) == (0.41, "2025-07-24", None)
    w = giveback(df, day, "2025-07-18", "2025-07-21", "2025-07-25")
    assert w.price < 0 and (round(w.max_price, 2), w.max_day) == (0.06, "2025-07-22")
