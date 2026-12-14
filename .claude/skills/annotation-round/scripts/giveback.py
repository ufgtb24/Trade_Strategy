"""回吐尺子:截到某一天,app 切出的某一段的涨幅被后来的下跌吃掉了几成(annotation-round skill 的只读工具)。

    uv run python .claude/skills/annotation-round/scripts/giveback.py <app> <股票> <当天> --node <node>
        [--his <起> <止>]

为什么是脚本:手工量「吃掉多少」时,段要是 app 这一天实际切出来的那段。手填段的老错是拿写反馈时页面存下的段、
或记忆里的段当成这一版的切法,数字照样看着正常(摘要里「写反馈时存下的基准 …」那几天不是这一版的段)。所以段只从
app 当天的买点与候选里取,不收手填:
- 先找这天买它的 hit,再找没成买点、买点那段事件盖到这天的候选(look.py「没成买点的候选」同一批),取它们绑着的
  `--node` 那个 node 的事件起止(hit、候选本身,或它们下一级子段里这个 node 的);几个不同的段全列,标明出自哪个,
  不替你挑;
- 用户在原话里自己写了这一段的日期时,加 `--his <起> <止>` 另算一遍、并排列出,标「按你写的日期」——它是用户的
  切法,不是 app 的,不拿它顶替 app 的段(app 的段总是照算,--his 只追加一列)。他的段和 app 这天切出的那几段一根
  K 线都不共用时,输出里提醒一句:多半是日期抄错了,或说的不是同一次。

口径见 path2_web/annotation/giveback.py 的模块说明(底 = 段起点前一根的收盘;峰值 = 段内实体顶最高的那一根;
按价格、按对数两种成数都给;另报段内最高价最高、收盘最高各在哪天,免得几个「最高点」混用)。它是会话默认的量法:
用户的定义、账本里他的裁决写了别的量法时照他的,这把尺子只当参照;和 app 里管这件事的条件读数不一样时照
references/market-behavior.md 第 2 节。量完照 references/cutoff-chart.md 画图核对。

只读:跑的是现在工作区里的 app 和默认参数(同 look.py),行情只读训练段副本,不写任何文件。
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[4]
if str(_ROOT) not in sys.path:      # 从仓库根以外的目录调起时也找得到 path2_web
    sys.path.insert(0, str(_ROOT))

REREAD = "规则：上下文压缩过或记不清时，重读 .claude/skills/annotation-round/SKILL.md 与当前这一步标着「先读」的 reference"


def segments(res, win, end_node: str, node: str, day: str) -> list[tuple[str, str, str]]:
    """这天 app 切出的 node 那几段:[(起, 止, 出自哪)],先 hit 后候选、去重。出自:「app 买这天的 hit」或
    「没成买点的候选」。"""
    from path2_web.app_run import app_buys, candidate_buys, candidate_events, _by_node

    buys = app_buys(res, win, end_node)
    cands = candidate_events(res, end_node)
    cbuys = candidate_buys(res, win, end_node)
    days = [str(d)[:10] for d in win["date"]]
    out, seen = [], set()

    def take(events_by_node, where: str) -> None:
        for e in events_by_node.get(node, ()):
            span = (days[e.start_idx], days[e.end_idx])
            if span not in seen:
                seen.add(span)
                out.append((*span, where))
    for h, hb in zip(res.hits, buys.hits):
        if day in hb.buy_days:
            take(_by_node((), keyed=h.node_index), "app 买这天的 hit")
    for e, hb in zip(cands, cbuys.hits):
        if day in hb.buy_days:
            take(_by_node([e]), "没成买点的候选")
    return out


def _lines(g, label: str) -> list[str]:
    from path2_web.annotation.giveback import ratio_text
    from path2_web.annotation.where_eval import fmt

    head = f"- {label}：段 {g.start}～{g.end}"
    base = (f"底 {g.base_day} 开盘 {fmt(g.base)}（段从第一根 K 线开始）" if g.base_is_open
            else f"底 {g.base_day} 收盘 {fmt(g.base)}")
    tops = (f"实体顶最高 {g.peak_day} {fmt(g.peak)}；最高价最高 {g.high_day} {fmt(g.high)}；"
            f"收盘最高 {g.close_day} {fmt(g.close_top)}")
    out = [head, f"  - {base}；{tops}", f"  - 截到 {g.day}（收盘 {fmt(g.close)}）"]
    if g.why is not None:
        return out + [f"  - 不给数：{g.why}"]
    def eaten(price, log) -> str:          # 收盘不低于段内实体顶:写没吃掉,不报负数(会被抄进给用户看的正文)
        if price is not None and price <= 0:
            return "没吃掉（收盘不低于段内实体顶）"
        return f"按价格 {ratio_text(price)}，按对数 {ratio_text(log)}"

    return out + [f"  - 这天吃掉：{eaten(g.price, g.log)}",
                  f"  - 段终点之后到这天为止最多：{eaten(g.max_price, g.max_log)}（{g.max_day}）"]


def run(app: str, symbol: str, day: str, node: str, his=None, *, apps_pkg: str = "path2_apps", cfg=None) -> str:
    """跑一次现在的 app,返回 Markdown 说明。app 不在注册表里 → SystemExit。"""
    import pandas as pd

    from path2_web.annotation.giveback import giveback
    from path2_web.annotation.revision import FIRST_DAY, LABEL_HORIZON
    from path2_web.app_run import run_app
    from path2_web.app_version import app_ver
    from path2_web.config import load_config
    from path2_web.data import TRAIN_END
    from path2_web.discovery import PatternRegistry

    cfg = load_config() if cfg is None else cfg
    reg = PatternRegistry(apps_pkg)
    mod = reg.get(app)
    if mod is None:
        raise SystemExit(f"注册表里没有 app {app!r};已注册: {reg.ids()};没注册上的: {reg.errors()}")
    load = getattr(mod, "load_params", None)
    res, win, meta = run_app(mod, cfg, symbol, FIRST_DAY, TRAIN_END, load() if callable(load) else None, LABEL_HORIZON)
    days = pd.to_datetime(win["date"]).dt.strftime("%Y-%m-%d").tolist()
    names = [n.node_id for n in getattr(res, "spec", None).nodes] if getattr(res, "spec", None) is not None else []
    out = [f"# 回吐 · {app} · {symbol} · 截到 {day} · node `{node}`", "",
           f"- 跑的是现在工作区里的 app(版本指纹 {app_ver(mod)})和它现在的默认参数", ""]
    if names and node not in names:
        return "\n".join(out + [f"app 里没有 node `{node}`;有的是:{'、'.join(names)}"]) + "\n"
    segs = segments(res, win, meta["end_node"], node, day)
    if not segs:
        out.append(f"这天 app 没有买点、也没有候选带着 `{node}` 那一段(这天不是交易日、或连候选都没切出来:用 look.py 看)。")
    for a, b, where in segs:
        g = giveback(win, days, a, b, day)
        out += _lines(g, f"app 切的（{where}）") if g is not None else [f"- app 切的（{where}）：段 {a}～{b} 量不了"]
    if his:
        g = giveback(win, days, his[0], his[1], day)
        out += _lines(g, "按你写的日期") if g is not None else [f"- 按你写的日期：{his[0]}～{his[1]} 里没有交易日"]
        if segs and not any(a <= his[1] and his[0] <= b for a, b, _ in segs):
            out.append(f"- 注意：你写的 {his[0]}～{his[1]} 和这天 app 切出的 `{node}` 那几段一根 K 线都不共用——"
                       "先核对这几个日期是不是抄错了、说的是不是同一次")
    return "\n".join(out) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="回吐尺子:app 当天切出的一段被吃掉了几成(只读)")
    ap.add_argument("app", help="注册表里的 app 名")
    ap.add_argument("symbol", help="股票代码")
    ap.add_argument("day", help="当天(YYYY-MM-DD):站在这天往回看")
    ap.add_argument("--node", required=True, help="量哪个 node 那一段的涨幅(如基准 node)")
    ap.add_argument("--his", nargs=2, metavar=("起", "止"), help="用户在原话里写的这一段的日期:另算一遍并排列出")
    ap.add_argument("--apps-pkg", default="path2_apps", help="app 所在的包(试跑用)")
    a = ap.parse_args(argv)
    try:
        print(run(a.app, a.symbol, a.day, a.node, a.his, apps_pkg=a.apps_pkg), end="")
        return 0
    finally:
        print(REREAD)


if __name__ == "__main__":
    raise SystemExit(main())
