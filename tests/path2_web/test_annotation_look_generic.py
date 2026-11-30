"""annotation-round 的 look.py --generic:一段日期的三样通用读数(根数、起点到最高的涨幅、平均量对前一段的倍数)。

只用合成的 K 线,不读行情。钉住的要求:
- 三样读数照说明的口径算(按收盘、第一根的涨跌算在里面;前一段取紧挨着起点之前同样根数,不够有几根取几根);
  起点前没有 K 线、前一段平均量为 0、这段里没有交易日时不出数并写明原因;
- 开关打开时不跑 app(app 那一格写了现成 app 的名字也不跑),输出只有表头和这三行,里面没有任何具体走势的名字
  (app 名、node 名、走势的中文说法)。
"""
import importlib.util
from pathlib import Path

import pandas as pd
import pytest

_LOOK = Path(__file__).resolve().parents[2] / ".claude/skills/annotation-round/scripts/look.py"
_spec = importlib.util.spec_from_file_location("annotation_round_look_generic", _LOOK)
look = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(look)

DAYS = pd.bdate_range("2025-01-01", periods=10).strftime("%Y-%m-%d").tolist()


def _bars(close=None, volume=None):
    close = close or [10, 10, 10, 10, 11, 13, 15, 14, 14, 14]
    volume = volume or [100, 100, 100, 100, 300, 500, 400, 200, 100, 100]
    return pd.DataFrame({"date": DAYS, "open": [c - 0.5 for c in close], "high": [c + 1 for c in close],
                         "low": [c - 1 for c in close], "close": close, "volume": volume})


def test_three_readouts_on_the_given_span():
    """[第 5 根, 第 8 根]:4 根;起点前一根收盘 10 → 段内最高收盘 15(第 7 根)是 +50%;段内平均量 350 ÷ 前 4 根 100 = 3.5。"""
    out = look.generic_lines(_bars(), DAYS, DAYS[4], DAYS[7])
    assert out == [f"- 根数:4({DAYS[4]}～{DAYS[7]},含两头)",
                   f"- 起点到最高的涨幅:+50.0%(起点前一根 {DAYS[3]} 收盘 10 → 段内最高收盘 {DAYS[6]} 15)",
                   "- 平均量对前一段的倍数:3.50(段内平均量 ÷ 紧挨着起点之前 4 根的平均量)"]


def test_short_history_and_missing_data_are_said_not_guessed():
    """前一段不够同样根数时取有的几根并写明;起点是第一根时以它的开盘为底、量的倍数不出;前一段平均量为 0 不出;
    这段里没有交易日只说没有。"""
    out = look.generic_lines(_bars(), DAYS, DAYS[2], DAYS[6])            # 5 根,前面只有 2 根
    assert out[2] == "- 平均量对前一段的倍数:2.80(段内平均量 ÷ 紧挨着起点之前 2 根的平均量,前面只有 2 根)"
    out = look.generic_lines(_bars(), DAYS, DAYS[0], DAYS[1])
    assert out[1] == f"- 起点到最高的涨幅:+5.3%(起点前没有 K 线,以起点 {DAYS[0]} 开盘 9.5 为底 → 段内最高收盘 {DAYS[0]} 10)"
    assert out[2] == "- 平均量对前一段的倍数:不出(起点前没有 K 线)"
    out = look.generic_lines(_bars(volume=[0, 0, 0, 0, 300, 500, 400, 200, 100, 100]), DAYS, DAYS[4], DAYS[5])
    assert out[2] == "- 平均量对前一段的倍数:不出(前一段平均量为 0)"
    assert look.generic_lines(_bars(), DAYS, "2026-01-01", "2026-01-09") == ["这段日期里没有交易日(或超出了这只股票的行情)。"]


def _names_of_patterns() -> set:
    """具体走势的名字:现役 app 的名字与 node 名,和常见的走势中文说法。"""
    import path2_apps.new_step.dag_spec as new_step
    spec = new_step.build_pattern(new_step.load_params())
    return {"new_step", "bottom_burst", "bo_only", *(n.node_id for n in spec.to_topology().nodes),
            "阶跃", "平台", "派发", "突破", "回踩"}


def _pkl_like():
    """行情读出来的样子:DatetimeIndex(name=date),没有 date 列(同 path2_web/data.py 的 read_bars)。"""
    df = _bars().drop(columns="date")
    df.index = pd.DatetimeIndex(pd.to_datetime(DAYS), name="date")
    return df


def test_switch_does_not_run_the_app_and_names_no_pattern(monkeypatch, capsys):
    """开关打开时,app 那一格写了 new_step 也不跑 app;输出只有表头和三行读数,没有任何具体走势的名字。"""
    import path2_web.app_run as app_run
    import path2_web.config as config

    def boom(*a, **k):
        raise AssertionError("--generic 不该跑 app")
    monkeypatch.setattr(look, "look", boom)
    monkeypatch.setattr(look, "bars_only", boom)
    monkeypatch.setattr(app_run, "load_bars", lambda cfg, symbol: _pkl_like())
    monkeypatch.setattr(config, "load_config", lambda: {})
    assert look.main(["new_step", "AAA", DAYS[4], DAYS[7], "--generic"]) == 0
    out = capsys.readouterr().out
    lines = [x for x in out.splitlines() if x]
    assert lines[0].startswith("# AAA") and [x.split(":")[0] for x in lines[1:]] == \
        ["- 根数", "- 起点到最高的涨幅", "- 平均量对前一段的倍数"]
    assert [n for n in _names_of_patterns() if n in out] == []


@pytest.mark.parametrize("app", ["-", "new_step"])
def test_switch_accepts_no_app(monkeypatch, capsys, app):
    """app 那一格写 - 或写现成 app 的名字,开关打开时都照样出读数。"""
    import path2_web.app_run as app_run
    import path2_web.config as config
    monkeypatch.setattr(app_run, "load_bars", lambda cfg, symbol: _pkl_like())
    monkeypatch.setattr(config, "load_config", lambda: {})
    assert look.main([app, "AAA", DAYS[4], DAYS[7], "--generic"]) == 0
    assert "- 根数:4" in capsys.readouterr().out
