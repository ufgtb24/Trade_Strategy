"""annotation-round 的 cutoff_chart.py:截到当天的 K 线图。

要守住的:图里最晚一根是当天、当天之后的 K 线一根都没画(纵轴、成交量也没被它们撑开);价格是对数刻度;
窗口长度固定,只由当天决定、不随段伸缩;标的段落在给定的起止上;当天或段的起止落在非交易日时只往回、往段里收,
不往当天之后取。合成 K 线里当天之后放的是十倍价、百倍量,漏画一根就会撑开坐标轴。
"""
import importlib.util
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle

_TOOL = Path(__file__).resolve().parents[2] / ".claude/skills/annotation-round/scripts/cutoff_chart.py"
_spec = importlib.util.spec_from_file_location("annotation_round_cutoff_chart", _TOOL)
tool = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = tool          # dataclass 解析注解时要在 sys.modules 里找得到模块
_spec.loader.exec_module(tool)

N = tool.WINDOW_BARS
TODAY = "2023-06-15"          # 周四,交易日


@pytest.fixture(autouse=True)
def _close_figures():
    """每条测试画完的图都关掉(draw 把图留在 pyplot 里)。"""
    yield
    plt.close("all")


def _bars(n_before: int = 300, n_after: int = 30) -> pd.DataFrame:
    """当天及以前 n_before 根(价 10～20、量 1000 上下),当天之后 n_after 根(价 200、量 1e6)。"""
    before = pd.bdate_range(end=TODAY, periods=n_before)
    after = pd.bdate_range(start=pd.Timestamp(TODAY) + pd.offsets.BDay(1), periods=n_after)
    rng = np.random.default_rng(0)
    close = 15 + 4 * np.sin(np.arange(n_before) / 9) + rng.normal(0, 0.3, n_before)
    open_ = close + rng.normal(0, 0.4, n_before)
    pre = pd.DataFrame({"open": open_, "close": close,
                        "high": np.maximum(open_, close) + 0.5, "low": np.minimum(open_, close) - 0.5,
                        "volume": 1000 + rng.integers(0, 500, n_before)}, index=before)
    post = pd.DataFrame({"open": 200.0, "close": 210.0, "high": 220.0, "low": 190.0, "volume": 1e6}, index=after)
    return pd.concat([pre, post])


def _axes(chart):
    """(段那一栏, 主图, 成交量栏)。"""
    return chart.fig.axes


def _bodies(ax, gid="body"):
    """一栏里某一类柱子(K 线实体 body、成交量 volume)。"""
    return [p for p in ax.patches if isinstance(p, Rectangle) and p.get_gid() == gid]


def test_last_bar_is_today_and_nothing_after():
    df = _bars()
    chart = tool.draw(df, "SYN", TODAY)
    _, ax, axv = _axes(chart)
    assert chart.today == TODAY and chart.dates[-1] == TODAY
    assert len(chart.dates) == N and chart.first_slot == 0
    assert chart.dates == [d.strftime("%Y-%m-%d") for d in df.index[df.index <= TODAY][-N:]]
    bodies = _bodies(ax)
    assert len(bodies) == N
    assert max(b.get_x() + b.get_width() / 2 for b in bodies) == pytest.approx(N - 1)   # 当天在最右一格
    # 当天之后的十倍价、百倍量没画,也没撑开坐标轴
    wick = next(c for c in ax.collections if c.get_gid() == "wick")
    assert max(max(y for _, y in seg) for seg in wick.get_segments()) < 30
    assert max(b.get_y() + b.get_height() for b in bodies) < 30
    assert ax.get_ylim()[1] < 30
    assert max(b.get_height() for b in _bodies(axv, "volume")) < 2000
    assert axv.get_ylim()[1] < 2000
    assert ax.get_xlim() == (-0.5, N - 0.5)
    assert axv.get_xticklabels()[-1].get_text() == TODAY


def test_log_scale():
    _, ax, _ = _axes(tool.draw(_bars(), "SYN", TODAY))
    assert ax.get_yscale() == "log"
    assert all(t > 0 for t in ax.get_yticks())


def test_window_is_fixed():
    df = _bars()
    base = tool.draw(df, "SYN", TODAY)
    earlier = tool.draw(df, "SYN", "2023-03-01")
    with_spans = tool.draw(df, "SYN", TODAY, [("2022-06-01", "2023-06-14", "很长的一段"), (TODAY, TODAY, "当天")])
    for ch in (base, earlier, with_spans):
        assert len(ch.dates) == N
        assert _axes(ch)[1].get_xlim() == (-0.5, N - 0.5)
    assert with_spans.dates == base.dates            # 段不改窗口
    # 当天之前不足 N 根:靠右画到当天,x 轴宽度不变
    short = tool.draw(_bars(n_before=40), "SYN", TODAY)
    assert len(short.dates) == 40 and short.first_slot == N - 40 and short.dates[-1] == TODAY
    assert _axes(short)[1].get_xlim() == (-0.5, N - 0.5)
    assert min(b.get_x() + b.get_width() / 2 for b in _bodies(_axes(short)[1])) == pytest.approx(N - 40)


def _lane_line(chart, k):
    """第 k 段在上方那一栏的括线。"""
    lane = _axes(chart)[0]
    return next(ln for ln in lane.lines if isinstance(ln, Line2D) and ln.get_gid() == f"span:{k}")


def test_span_lands_on_given_dates():
    df = _bars()
    chart = tool.draw(df, "SYN", TODAY, [("2023-05-01", "2023-05-12", "阶跃"), (TODAY, TODAY, "当天")])
    for k, (a, b) in enumerate([("2023-05-01", "2023-05-12"), (TODAY, TODAY)]):
        sp = chart.spans[k]
        assert sp.status == "drawn" and (sp.start, sp.end) == (a, b)
        assert chart.dates[sp.x0 - chart.first_slot] == a and chart.dates[sp.x1 - chart.first_slot] == b
        xs = _lane_line(chart, k).get_xdata()
        assert (min(xs), max(xs)) == (sp.x0 - 0.5, sp.x1 + 0.5)
        for axx in _axes(chart)[1:]:
            bounds = sorted(ln.get_xdata()[0] for ln in axx.lines if ln.get_gid() == f"bound:{k}")
            assert bounds == [sp.x0 - 0.5, sp.x1 + 0.5]
    assert chart.spans[1].x1 == N - 1


def test_non_trading_days_snap_backward_or_inward():
    df = _bars()
    chart = tool.draw(df, "SYN", "2023-06-10", [("2023-05-06", "2023-05-14", "周末起止")])   # 周六;周六～周日
    assert chart.today == "2023-06-09" and chart.dates[-1] == "2023-06-09"   # 当天往回取周五,不取之后的周一
    sp = chart.spans[0]
    assert (sp.start, sp.end) == ("2023-05-08", "2023-05-12")        # 起点往后、终点往前收
    # 段止于给定的当天(周六)也照画:它往前收到周五,不算越过当天
    same = tool.draw(df, "SYN", "2023-06-10", [("2023-06-05", "2023-06-10", "止于周六")])
    assert (same.spans[0].end, same.spans[0].x1) == ("2023-06-09", N - 1)


def test_span_outside_window_or_after_today():
    df = _bars()
    first = df.index[df.index <= TODAY][-N]
    before = first - pd.offsets.BDay(20)
    chart = tool.draw(df, "SYN", TODAY, [(before.strftime("%Y-%m-%d"), "2023-05-12", "起点在窗口外"),
                                       ("2021-01-04", before.strftime("%Y-%m-%d"), "整段在窗口外")])
    clipped, gone = chart.spans
    assert clipped.status == "clipped" and clipped.x0 == 0
    assert chart.dates[clipped.x1] == "2023-05-12"
    assert gone.status == "before_window" and gone.x0 is None
    assert not [ln for ln in _axes(chart)[0].lines if ln.get_gid() == "span:1"]
    with pytest.raises(ValueError, match="晚于当天"):
        tool.draw(df, "SYN", TODAY, [("2023-06-01", "2023-06-16", "用到当天之后")])
    with pytest.raises(ValueError, match="没有交易日"):
        tool.draw(df, "SYN", TODAY, [("2023-05-13", "2023-05-14", "只有周末")])


def test_rejects_after_train_end():
    from path2_web.data import TRAIN_END

    later = (pd.Timestamp(TRAIN_END) + pd.Timedelta(days=5)).strftime("%Y-%m-%d")
    with pytest.raises(ValueError, match="训练段末日"):
        tool.draw(_bars(), "SYN", later)
