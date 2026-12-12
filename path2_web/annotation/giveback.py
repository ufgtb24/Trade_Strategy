"""回吐尺子:一段涨上去的行情,截到某一天被后来的下跌吃掉了这段涨幅的几成(只用 K 线,不认走势)。

谁在用:annotation-round 的手工尺子脚本(skill 的 scripts/giveback.py:段从 app 当天的候选里取,不手填)和改版报告、
摘要「还没评的日子」逐天附的事实(path2_web/annotation/day_cells.py:段取这天买它的 hit 的基准 event)。

口径(会话默认,待验证;用户的定义写了别的量法时,照定义,这里的数只当参照):
- 段:[起, 止] 两头都含的交易日;
- 底:段起点前一根的收盘(段从第一根 K 线开始时,取起点那根的开盘);
- 峰值:段内实体顶(每根 max(开, 收))最高的那一根——钉在段里,不取段后更高的价;
- 吃掉的成数:按价格是 (峰值 − 收盘) ÷ (峰值 − 底),按对数是 ln(峰值 / 收盘) ÷ ln(峰值 / 底);两种都给,因为
  涨幅很大时两者差得远(涨了 12 倍的段,价格回落一半按对数只算吃掉约三成);
- 「这天」是截到当天那一根的值;「到这天为止最多」是段终点之后到当天各根里最大的那个及它是哪天。
另报段内最高价最高、收盘最高各在哪天:同一段里这几个「最高点」常常不是同一天,口径不写清就会混用。
段内没涨(峰值不高于底)、当天还在段里、日期超出行情时,对应的数不给,写明原因。
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class Giveback:
    """一段在某一天的回吐读数(日期都是 YYYY-MM-DD)。why 不为 None 时下面带 Optional 的几样都没给,why 写原因。"""
    start: str                  # 段的起止(按交易日取到的实际两头)
    end: str
    base_day: str               # 底取的是哪一根(起点前一根的收盘,或起点那根的开盘)
    base: float
    base_is_open: bool
    peak_day: str               # 段内实体顶最高的那一根
    peak: float
    high_day: str               # 段内最高价最高的那一根
    high: float
    close_day: str              # 段内收盘最高的那一根
    close_top: float
    day: str                    # 截到的那一天(实际用的交易日)
    close: float                # 那天的收盘
    why: Optional[str] = None
    price: Optional[float] = None       # 这天,按价格
    log: Optional[float] = None         # 这天,按对数
    max_price: Optional[float] = None   # 段终点之后到这天为止最多(按价格)
    max_log: Optional[float] = None
    max_day: Optional[str] = None       # 最多的那天


def giveback(win, day: list, start: str, end: str, upto: str) -> Optional[Giveback]:
    """段 [start, end] 截到 upto 那一天的回吐读数。win 是截到训练段末日的行情(open、high、low、close),day 是各行的
    日期串(升序)。段里一根交易日都没有、或 upto 早于第一根时返回 None;upto 不是交易日时取它之前最近的交易日。"""
    idx = [i for i, d in enumerate(day) if start <= d <= end]
    before = [i for i, d in enumerate(day) if d <= upto]
    if not idx or not before:
        return None
    lo, hi, t = idx[0], idx[-1], before[-1]
    o, h, c = (win[k].to_numpy() for k in ("open", "high", "close"))
    tops = [max(o[i], c[i]) for i in range(lo, hi + 1)]
    pk = lo + max(range(len(tops)), key=lambda k: (tops[k], -k))
    hk = lo + max(range(hi - lo + 1), key=lambda k: (h[lo + k], -k))
    ck = lo + max(range(hi - lo + 1), key=lambda k: (c[lo + k], -k))
    base_is_open = lo == 0
    base, base_day = (float(o[lo]), day[lo]) if base_is_open else (float(c[lo - 1]), day[lo - 1])
    peak = float(tops[pk - lo])
    out = dict(start=day[lo], end=day[hi], base_day=base_day, base=base, base_is_open=base_is_open,
               peak_day=day[pk], peak=peak, high_day=day[hk], high=float(h[hk]), close_day=day[ck],
               close_top=float(c[ck]), day=day[t], close=float(c[t]))
    if peak <= base:
        return Giveback(**out, why="段内没涨:实体顶最高不高于底")
    if t <= hi:
        return Giveback(**out, why="这天还在段里:段还没走完,不算回吐")

    def price(x: float) -> float:
        return (peak - x) / (peak - base)

    def log(x: float) -> Optional[float]:
        return math.log(peak / x) / math.log(peak / base) if x > 0 and base > 0 else None

    after = range(hi + 1, t + 1)
    mk = max(after, key=lambda u: (price(float(c[u])), -u))
    return Giveback(**out, price=price(float(c[t])), log=log(float(c[t])),
                    max_price=price(float(c[mk])), max_log=log(float(c[mk])), max_day=day[mk])


def ratio_text(x: Optional[float]) -> str:
    """成数的显示:两位小数;给不出写「—」。"""
    return "—" if x is None else f"{x:.2f}"
