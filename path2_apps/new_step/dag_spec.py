# path2_apps/new_step/dag_spec.py
"""new_step dag 声明:旧平台 → 一串放量大涨、不断创新高的阶跃 → 站上新平台,新平台上逐日买。

pattern 的意思(取自标注里 new_step 的定义与样本):像跃迁函数——一根或几根大幅上涨、放量的强势 K 线,
比左右两侧的波动都高,把股价从旧平台抬到一个更高的新平台;右侧企稳后站上新平台,新平台相对阶跃
明显缩量。阶跃是一串 K 线:最高价还在创新高就没结束,最高价回落了、但收盘还在大涨创新高的也算,两样都没有的
那天完成(用户第 4 轮试走时定:「最高点」按收盘看);停顿后又够猛地创新高算续上;
抬高了多少按收盘算(用户第 1 轮交报告后谈定)。买入理由:没追涨、波动小、守住新平台、收阳线、企稳。
除「旧平台平 / 大涨幅 / 比两侧强 / 平台交界放量 / 阶跃最高点没被前高压制」五条形态条件(读已定型的段,决定这一次算不算)外,
其余都是暂时利空(setback):不满足的日子不买、之后满足了同一次阶跃照样买。派发也是(用户明说:「应该让派发也作为一个
setback」),阶跃之后过多久都不算这一次失败(用户明说),max_days 只是往后看多远的技术上限。

拓扑:
  节点: plateau(唯一有 detector 的 node:PlateauDetector,只吃 K 线;复合事件,一天一个实例)
        └ 子结构 node(由 plateau 物化,不求解,children 声明槽 → node):
            old   → old_plat   旧平台段 [s-L, s-1]
            step  → step       阶跃段 [s, e](一次阶跃只有一个起点;停顿后续上时换成更长的版本;
                               起点往前找时涨得少的小 K 线归旧平台)
            new   → new_plat   新平台段 [e+1, t-1](阶跃完成当天 t = e+1 也买,那天取当天这一根 [e+1, e+1])
            today → today      当天 [t, t](点事件,买点)
  边:   无(零边 pattern:全部有 detector 的 node 都求解,只有 plateau 有 detector,故每个通过
        where 的 plateau 实例就是一个 hit)
  买点: plateau.today(eval_meta 的 end_node)

约束归宿(用户的词 → where 名 / 读的字段;阈值全在 params 的 plateau section):
  旧平台 / 阶跃 / 新平台 / 当天怎么切     -> PlateauDetector(old_window, strong_k, back_k, close_k, max_step_bars,
                                            max_pause, max_days;字段窗口 overhead_window / calm_window /
                                            stand_window / trend_window)
  旧平台平                               -> where old_flat   : plateau.old_flat_ratio <= old_flat_max
  大涨幅                                 -> where step_big   : step.rise >= step_rise_min
  阶跃比两侧(左右)的波动都强             -> where step_strong: step.vs_left >= vs_left_min
                                                              且 plateau.vs_right >= vs_right_min
  平台交界放量                           -> where step_vol   : step.vol_ratio >= step_vol_min
  新平台守住(当天收盘没吐回阶跃的大半;   -> where new_hold   : plateau.keep_ratio >= keep_min
    跌回旧平台价位也在此判,站回来照样买)
  波动小(只看新平台最近一段)             -> where new_calm   : plateau.calm_ratio <= calm_max
  没追涨(当天收盘在阶跃以来最高价之下)   -> where no_chase   : plateau.vs_high < vs_high_max
  收阳线                                 -> where bull_close : today.body > body_min
  阶跃最高点没被前高压制(越过阶跃前约    -> where no_overhead: plateau.overhead <= overhead_max
    三个月内的前高;读定型的阶跃,定义原话)
  新平台相对阶跃明显缩量(对阶跃里量     -> where new_shrink : plateau.vol_shrink <= shrink_max
    最大那天)
  企稳(新平台最近几天没再创新低)         -> where settled    : not (plateau.low_age < settle_bars)
                                                              (low_age 为 None = 没创过新低,判满足)
  机构已经派发获利(左侧逐渐涨到高点、之后 -> where no_dump    : plateau.dump_ratio < dump_max
    涨幅被吃掉大半;靠一两根冲上去的不算;                      或 step.climb_top2 >= spike_min
    大反弹之后照样买)                                          或 plateau.dump_rebound >= rebound_min
  平台超涨(比刚站上新平台时涨得太多;跌回 -> where no_overheat: plateau.over_rise < over_rise_max
    那时的价位重新走平照样买)
  大涨转下跌(新平台里先大涨一波、再跌下来;-> where no_surge_fall: plateau.surge < surge_max
    涨回那波的高点照样买)                                      或 plateau.surge_drop < surge_drop_max
  阶跃后时间较长并且近期没有明显上涨趋势 -> where late_rising: plateau.days <= late_days
    (重新涨起来照样买)                                         或 plateau.recent_rise >= trend_min
  支撑不稳(还在跌,或跌后第一天涨得弱;    -> where firm_support: plateau.fall_depth < fall_min
    涨得有力的第一天照样买)                                    或 today.change >= firm_up_min
  回撤不大(当天收盘从阶跃以来最高收盘    -> where small_pullback: plateau.pullback <= pullback_max
    回落不超过阶跃高度的几成;涨回来照样买)                    或 past_over_rise >= over_rise_max 且
    平台超涨之后跌回刚站上时的价位的,从跌回那天重新量              plateau.fresh_pullback <= pullback_max

where 全挂在 plateau(决定能否命中);子结构 node step / today 另挂诊断层 where(只影响带子档位显示,
不进求解),与父 where 共用同一谓词对象:step 挂 step_big / vs_left(step_strong 的左侧那半)/ step_vol,
today 挂 bull_close。
"""
from __future__ import annotations

from typing import Optional

from path2.dag.nodes import NodeSpec
from path2.dag.spec import PatternSpec
from path2.stdlib.app import make_app
from path2.dag import where as W

from .plateau import PlateauDetector, OldPlatform, Step, NewPlatform, Today
from .params import Params, load_params, DEFAULT_YAML_PATH    # noqa: F401 re-export 供 web worker(registry 注册 .dag_spec 而非包 init)


def build_pattern(params: Params) -> PatternSpec:
    """参数化声明工厂:给定 params 造 PatternSpec。detector 实例 + where 阈值在此闭合。"""
    p = params.plateau
    # 作用在子段本身的内层谓词:父 where 经 W.child 委托,子结构 node 的诊断层 where 直接挂同一对象
    rise_ok = W.attr("rise", ">=", p.step_rise_min)
    vs_left_ok = W.attr("vs_left", ">=", p.vs_left_min)
    vol_ok = W.attr("vol_ratio", ">=", p.step_vol_min)
    body_ok = W.attr("body", ">", p.body_min)

    nodes = (
        NodeSpec("plateau",
                 PlateauDetector(**params.plateau_kwargs()),
                 where=(
                     ("old_flat",    W.attr("old_flat_ratio", "<=", p.old_flat_max)),
                     ("step_big",    W.child("step", rise_ok)),
                     ("step_strong", W.all(W.child("step", vs_left_ok),
                                           W.attr("vs_right", ">=", p.vs_right_min))),
                     ("step_vol",    W.child("step", vol_ok)),
                     ("new_hold",    W.attr("keep_ratio", ">=", p.keep_min)),
                     ("new_calm",    W.attr("calm_ratio", "<=", p.calm_max)),
                     ("no_chase",    W.attr("vs_high", "<", p.vs_high_max)),
                     ("bull_close",  W.child("today", body_ok)),
                     ("no_overhead", W.attr("overhead", "<=", p.overhead_max)),
                     ("new_shrink",  W.attr("vol_shrink", "<=", p.shrink_max)),
                     ("settled",     W.not_(W.attr("low_age", "<", p.settle_bars))),
                     ("no_dump",     W.any(W.attr("dump_ratio", "<", p.dump_max),
                                           W.child("step", W.attr("climb_top2", ">=", p.spike_min)),
                                           W.attr("dump_rebound", ">=", p.rebound_min))),
                     ("no_overheat", W.attr("over_rise", "<", p.over_rise_max)),
                     ("no_surge_fall", W.any(W.attr("surge", "<", p.surge_max),
                                             W.attr("surge_drop", "<", p.surge_drop_max))),
                     ("late_rising", W.any(W.attr("days", "<=", p.late_days),
                                           W.attr("recent_rise", ">=", p.trend_min))),
                     ("firm_support", W.any(W.attr("fall_depth", "<", p.fall_min),
                                            W.child("today", W.attr("change", ">=", p.firm_up_min)))),
                     ("small_pullback", W.any(W.attr("pullback", "<=", p.pullback_max),
                                              W.all(W.attr("past_over_rise", ">=", p.over_rise_max),
                                                    W.attr("fresh_pullback", "<=", p.pullback_max)))),
                 ),
                 children={"old": "old_plat", "step": "step", "new": "new_plat", "today": "today"}),
        NodeSpec("old_plat", event_cls=OldPlatform),
        NodeSpec("step", event_cls=Step,
                 where=(("step_big", rise_ok), ("vs_left", vs_left_ok), ("step_vol", vol_ok))),
        NodeSpec("new_plat", event_cls=NewPlatform),
        NodeSpec("today", event_cls=Today,
                 where=(("bull_close", body_ok),)),
    )
    return PatternSpec(pattern_id="new_step", nodes=nodes, edges=())


analyze, has_hit, PATTERN_DAG = make_app(default_params=Params.default, build_pattern=build_pattern)


def eval_meta(params: Optional[Params] = None) -> dict:
    """评估元数据(path2_web 协议):买点 = plateau 容器 today 槽的当天;
    首部缓冲 = 实例当天 t 最远回看的根数。t ≤ e + max_days、e ≤ s + max_step_bars - 1,
    故 s ≥ t - max_days - max_step_bars + 1;最远回看取两者较大:
    - plateau 跨度起点 s - L(L = old_window),开段时还要读 r_{s-L} 即 close_{s-L-1}:
      从 s-L-1 到 t 含两端最多 max_days + max_step_bars + old_window + 1 根;
    - overhead 的前高从 s - overhead_window 起看:到 t 含两端最多
      max_days + max_step_bars + overhead_window 根。"""
    p = (params or Params.default()).plateau
    return {
        "end_node": "plateau.today",
        "head_buffer_trading_days": p.max_days + p.max_step_bars + max(p.old_window + 1,
                                                                       p.overhead_window),
    }
