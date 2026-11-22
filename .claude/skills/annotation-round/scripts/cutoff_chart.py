"""画一张截到当天的 K 线图,对着图核对数字(annotation-round skill 的只读工具,和 look.py 并列)。

    uv run python .claude/skills/annotation-round/scripts/cutoff_chart.py <股票> <当天> --out <png> \\
        [--span <起> <止> <标签>]...

用处:look.py 给的是数,取错了段、取错了峰值,数字照样看着正常。照尺子认完一处,用它画一张截到当天的图
对着看;也用来给用户看会话认成的段与种类、抽查 app 买与不买的地方。图和数字对不上时报给用户,不拿眼睛改数。

口径
----
- 截到当天:图里最晚一根就是当天,之后的 K 线一根都不画(先截再算,纵轴范围、成交量副图也只从截后的行出)。
  当天不是交易日时,取它之前最近的那个交易日,并在标题和输出里写明实际用的那天;不往后取。
- 窗口固定:当天往回 WINDOW_BARS 根,只由当天决定,不随传进来的段伸缩——段取错了,画框不会跟着挪。
  这只股票在当天之前不足这么多根时,K 线靠右画到当天,左边留空,x 轴宽度不变。
- 价格是对数刻度;下面一栏是成交量(线性)。K 线空心中蓝 = 收涨(收 ≥ 开),实心橘 = 收跌。
- 段:`--span` 给的每一段画成图上方的一条黑色括线,标签和起止日期写在括线旁(标签是调用者给的,原样画上),
  主图和成交量栏里用黑色虚线标出两头。起止落在非交易日时往段里收(起点取之后最近的交易日、终点取之前最近的)。
  段的终点晚于调用者给的当天:报错,整张图都不画(那一段用到了当天之后的 K 线)。段起点早于窗口:只画窗口里那部分,括线左端带 ◀,
  输出里写明;整段都在窗口之前:不画,输出里写明。
- 走势无关:不认任何具体走势、不判派发、不跑 app,段是什么由调用者的标签说。
- 行情只经 path2_web/app_run.py 的 load_bars 读训练段副本(走 path2_web/data.py 的 read_bars,截到训练段末日);
  当天晚于训练段末日的拒绝。只写 --out 给的那张图,不写别的文件。

参数
----
- 股票、当天:代码与 YYYY-MM-DD;
- --out:图写到哪(png),必填;
- --span 起 止 标签:可写多次,按给的先后从上往下排。
"""
from __future__ import annotations

import argparse
import datetime as _dt
import sys
from dataclasses import dataclass
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.ticker import FixedLocator, NullLocator  # noqa: E402

WINDOW_BARS = 120          # 窗口:当天往回多少根(含当天)

# 配色(用户靠冷暖和深浅分颜色):收涨冷、收跌暖,都是中等深度;段与文字一律黑色,不靠色相区分
UP_COLOR = (26 / 255, 128 / 255, 186 / 255)     # 中蓝:收涨(空心)
DOWN_COLOR = (230 / 255, 120 / 255, 30 / 255)   # 橘:收跌(实心)
INK = (0.0, 0.0, 0.0)                            # 括线、边界线、文字
CHIP = (0.88, 0.88, 0.88)                        # 调用者给的标签的浅灰底
GRID = (0.75, 0.75, 0.75)                        # 主图网格线

TEXT_FONT = ["Noto Sans CJK JP", "DejaVu Sans"]   # 调用者给的标签(业务文字)
MONO_FONT = ["DejaVu Sans Mono", "monospace"]                          # 固定文字(标题、刻度、栏名)

FIG_SIZE = (14, 8)
DPI = 100


@dataclass
class Span:
    """一段在图上的落点。x0、x1 是首尾两根所在的格(0 = 窗口最左格,WINDOW_BARS-1 = 当天);没画时为 None。

    status:drawn(整段在窗口里)、clipped(起点早于窗口,只画了窗口里那部分)、before_window(整段在窗口之前,没画)。
    start、end 是往段里收到交易日之后的起止。
    """
    label: str
    start: str
    end: str
    status: str
    x0: int | None = None
    x1: int | None = None


@dataclass
class Chart:
    """draw 的结果:fig 是画好的图;dates 是画了的各根的日期(从早到晚,最后一根是当天),
    第 i 根在第 first_slot + i 格;spans 与传入的段一一对应。"""
    fig: plt.Figure
    today: str
    dates: list[str]
    first_slot: int
    spans: list[Span]


def _day(s: str, what: str) -> pd.Timestamp:
    """把 YYYY-MM-DD 解析成日期;格式不对 → ValueError(说明是哪一格)。"""
    try:
        return pd.Timestamp(_dt.date.fromisoformat(s))
    except (TypeError, ValueError):
        raise ValueError(f"{what}不是 YYYY-MM-DD 格式的日期:{s!r}") from None


def cut_to_day(df: pd.DataFrame, today: str) -> tuple[pd.DataFrame, str]:
    """截到当天:只留日期 ≤ 当天的行,再取最后 WINDOW_BARS 根。返回(窗口, 实际用的当天)。

    当天不是交易日 → 取它之前最近的交易日;当天之前没有行情 → ValueError。
    """
    t = _day(today, "当天")
    upto = df[df.index <= t]
    if upto.empty:
        raise ValueError(f"当天 {today} 及以前没有行情")
    win = upto.iloc[-WINDOW_BARS:]
    return win, win.index[-1].strftime("%Y-%m-%d")


def _place(idx: pd.DatetimeIndex, upto: pd.DatetimeIndex, first_slot: int, label: str, start: str, end: str,
           today: str) -> Span:
    """算一段的落点。idx 是窗口里的日期,upto 是截到当天的全部日期(判段在不在窗口之前用);
    today 是调用者给的当天(不是往回挪到交易日之后的那天),段的终点只要不晚于它就行。"""
    s, e = _day(start, f"段「{label}」的起点"), _day(end, f"段「{label}」的终点")
    if s > e:
        raise ValueError(f"段「{label}」的起点 {start} 晚于终点 {end}")
    if e > pd.Timestamp(today):
        raise ValueError(f"段「{label}」的终点 {end} 晚于当天 {today}:图只画到当天,这一段用到了当天之后的 K 线")
    i = upto.searchsorted(s, side="left")             # 起点往后收到交易日
    j = upto.searchsorted(e, side="right") - 1        # 终点往前收到交易日
    if i > j:
        raise ValueError(f"段「{label}」{start}～{end} 里没有交易日")
    s_day, e_day = upto[i].strftime("%Y-%m-%d"), upto[j].strftime("%Y-%m-%d")
    if upto[j] < idx[0]:
        return Span(label, s_day, e_day, "before_window")
    x1 = first_slot + idx.get_loc(upto[j])
    if upto[i] < idx[0]:
        return Span(label, s_day, e_day, "clipped", first_slot, x1)
    return Span(label, s_day, e_day, "drawn", first_slot + idx.get_loc(upto[i]), x1)


def _log_ticks(lo: float, hi: float) -> list[float]:
    """对数纵轴上的刻度(价格好读,不出 10^n 记号):取 [lo, hi] 里的整齐数 1、1.5、2、3、4、5、6、8 × 10^k,
    多于 9 个就隔一个取一个;范围太窄、整齐数不到 3 个时,改按等比取 5 个、各留三位有效数字。"""
    k0, k1 = int(np.floor(np.log10(lo))), int(np.ceil(np.log10(hi)))
    ticks = [m * 10.0 ** k for k in range(k0, k1 + 1) for m in (1, 1.5, 2, 3, 4, 5, 6, 8)]
    ticks = [t for t in ticks if lo <= t <= hi]
    while len(ticks) > 9:
        ticks = ticks[::2]
    if len(ticks) < 3:
        ticks = [t for t in sorted({float(f"{v:.3g}") for v in np.geomspace(lo, hi, 5)}) if lo <= t <= hi]
    return ticks


def draw(df: pd.DataFrame, symbol: str, today: str, spans=()) -> Chart:
    """画一张截到当天的图(不读文件、不写文件;图留在 pyplot 里,用完由调用者 plt.close)。

    df:按日期升序、以日期为索引,含 open / high / low / close / volume 列(截没截到当天都行,这里先截);
    spans:(起, 止, 标签) 的序列。段的终点晚于当天、起点晚于终点、段里没有交易日、日期格式不对 → ValueError。
    """
    from path2_web.data import TRAIN_END

    if _day(today, "当天") > pd.Timestamp(TRAIN_END):
        raise ValueError(f"当天 {today} 晚于训练段末日 {TRAIN_END}:读不到")
    win, used = cut_to_day(df, today)
    upto = df.index[df.index <= win.index[-1]]
    first_slot = WINDOW_BARS - len(win)
    placed = [_place(win.index, upto, first_slot, str(lab), str(a), str(b), today) for a, b, lab in spans]

    x = np.arange(first_slot, WINDOW_BARS)
    o, h, lo, c, v = (win[k].to_numpy(dtype=float) for k in ("open", "high", "low", "close", "volume"))
    up = c >= o
    edge = [UP_COLOR if u else DOWN_COLOR for u in up]
    face = ["white" if u else DOWN_COLOR for u in up]
    body_lo, body_hi = np.minimum(o, c), np.maximum(o, c)
    body_hi = np.maximum(body_hi, body_lo * 1.002)     # 开收几乎相等时也留一条看得见的实体

    n_lanes = max(1, len(placed))
    fig, (ax_lane, ax, axv) = plt.subplots(
        3, 1, figsize=FIG_SIZE, sharex=True,
        gridspec_kw={"height_ratios": [0.18 * n_lanes + 0.1, 3, 1], "hspace": 0.04})

    ax.vlines(x, lo, h, colors=edge, lw=1, zorder=3, gid="wick")
    ax.bar(x, body_hi - body_lo, bottom=body_lo, width=0.7, color=face, edgecolor=edge, lw=1, zorder=3, gid="body")
    axv.bar(x, v, width=0.7, color=face, edgecolor=edge, lw=0.8, gid="volume")

    ax.set_yscale("log")
    y_lo, y_hi = float(lo.min()) / 1.03, float(h.max()) * 1.03
    ax.set_ylim(y_lo, y_hi)
    ax.yaxis.set_major_locator(FixedLocator(_log_ticks(y_lo, y_hi)))
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda val, _: f"{val:g}"))
    ax.yaxis.set_minor_locator(NullLocator())
    ax.grid(color=GRID, lw=0.6, alpha=0.6)
    axv.set_ylim(0, float(v.max()) * 1.1 if v.max() > 0 else 1)
    ax.set_xlim(-0.5, WINDOW_BARS - 0.5)

    # 段:上方一条括线 + 标签(业务文字:正常字体、浅灰底),主图与成交量栏里两头各一条黑色虚线
    ax_lane.set_ylim(-0.6, n_lanes - 0.4)
    ax_lane.axis("off")
    for k, sp in enumerate(placed):
        if sp.status == "before_window":
            continue
        y = n_lanes - 1 - k
        a, b = sp.x0 - 0.5, sp.x1 + 0.5
        ax_lane.plot([a, b], [y, y], color=INK, lw=2.5, solid_capstyle="butt", gid=f"span:{k}")
        ax_lane.plot([b, b], [y - 0.25, y + 0.25], color=INK, lw=1.5)
        if sp.status == "clipped":
            ax_lane.plot([a], [y], marker="<", color=INK, ms=7)
        else:
            ax_lane.plot([a, a], [y - 0.25, y + 0.25], color=INK, lw=1.5)
        left = (a + b) / 2 < WINDOW_BARS * 0.6
        ax_lane.text(a if left else b, y + 0.12, f"{sp.label}  {sp.start}～{sp.end}", ha="left" if left else "right",
                     va="bottom", fontsize=9, color=INK, fontfamily=TEXT_FONT,
                     bbox=dict(facecolor=CHIP, edgecolor="none", pad=1.5))
        for axx in (ax, axv):
            for xb in (a, b):
                axx.axvline(xb, color=INK, lw=0.8, ls="--", zorder=2, gid=f"bound:{k}")

    # x 刻度:从当天往回每隔 step 根一个,当天那一格一定有
    step = max(1, WINDOW_BARS // 12)
    ticks = [s for s in range(WINDOW_BARS - 1, first_slot - 1, -step)][::-1]
    dates = [d.strftime("%Y-%m-%d") for d in win.index]
    axv.set_xticks(ticks)
    axv.set_xticklabels([dates[s - first_slot] for s in ticks], rotation=40, ha="right", fontsize=8,
                        fontfamily=MONO_FONT, color=INK)
    axv.get_xticklabels()[-1].set_fontweight("bold")
    for axx in (ax, axv):
        for t in axx.get_yticklabels():
            t.set_fontfamily(MONO_FONT)
            t.set_fontsize(8)
    ax.set_ylabel("price (log)", fontsize=9, fontfamily=MONO_FONT, color=INK)
    axv.set_ylabel("volume", fontsize=9, fontfamily=MONO_FONT, color=INK)
    ax_lane.set_title(f"{symbol}  asof {used}  window {WINDOW_BARS} bars", fontsize=11, loc="left",
                      fontfamily=MONO_FONT, color=INK)
    fig.subplots_adjust(left=0.06, right=0.99, top=0.95, bottom=0.11)
    return Chart(fig, used, dates, first_slot, placed)


def render(symbol: str, today: str, spans, out) -> str:
    """读行情、画图、写到 out,返回给会话读的说明(实际用的当天、窗口、各段画成了什么样)。"""
    from path2_web.app_run import load_bars
    from path2_web.config import load_config

    chart = draw(load_bars(load_config(), symbol), symbol, today, spans)
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    chart.fig.savefig(out, dpi=DPI)
    plt.close(chart.fig)

    lines = [f"# {symbol} 截到 {chart.today} 的图", "", f"- 图:{out}"]
    if chart.today != today:
        lines.append(f"- 当天 {today} 不是交易日,截到它之前最近的交易日 {chart.today}")
    short = f";这只股票在当天之前只有 {len(chart.dates)} 根,左边留空" if chart.first_slot else ""
    lines.append(f"- 窗口:{chart.dates[0]}～{chart.today}(当天往回 {WINDOW_BARS} 格,当天是最晚一根,之后的不画{short})")
    if chart.spans:
        lines.append("- 段:")
        note = {"drawn": "画了", "clipped": "起点早于窗口,只画了窗口里那部分(括线左端带 ◀)",
                "before_window": "整段在窗口之前,没画"}
        for sp in chart.spans:
            lines.append(f"  - {sp.label} {sp.start}～{sp.end}:{note[sp.status]}")
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    """命令行入口:画好写到 --out 并打印说明,返回 0;日期不对、段越过当天、读不到行情时打印「没画:原因」,返回 2。"""
    ap = argparse.ArgumentParser(description="画一张截到当天的 K 线图(只读行情,只写 --out 那张图)")
    ap.add_argument("symbol", help="股票代码")
    ap.add_argument("today", help="当天(YYYY-MM-DD);图里最晚一根就是它")
    ap.add_argument("--out", required=True, help="图写到哪(png)")
    ap.add_argument("--span", nargs=3, action="append", default=[], metavar=("START", "END", "LABEL"),
                    help="标出一段:起、止(YYYY-MM-DD,含)、标签;可写多次")
    a = ap.parse_args(argv)
    root = Path(__file__).resolve().parents[4]
    if str(root) not in sys.path:      # 从仓库根以外的目录调起时也找得到 path2_web
        sys.path.insert(0, str(root))
    from path2_web.app_run import BarsUnavailable

    try:
        print(render(a.symbol, a.today, a.span, a.out), end="")
    except (ValueError, BarsUnavailable) as e:
        print(f"没画:{e}")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
