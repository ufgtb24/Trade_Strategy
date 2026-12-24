"""new_step 的参数(nested by node)。

三件套分工:
- `params.yaml`:web 入口(scan/api/eval_runner)的 SSoT,改完下一次 /scan 即生效(热加载)。
- `Params` + 子 dataclass(PlateauParams/EdgesParams):schema 层(字段名/类型),默认值是
  "yaml 缺失字段时兜底 + CLI 脚本 / tests fixture 默认"。
- `Params.from_yaml`/`load_params`:web 入口统一加载入口,逐 section 校验未知 key。

设计:整个 pattern 只有一个有 detector 的 node `plateau`,它的 section 同时装
PlateauDetector 的十一个构造参数与 plateau where 的阈值(step / today 两个子结构 node
的诊断层 where 与父 where 共用同一批阈值,不另设 section)。零边,edges 子 dataclass 留空作格式
契约/未来扩展占位。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from path2_apps._params_base import ParamsBase

DEFAULT_YAML_PATH = Path(__file__).parent / "params.yaml"


@dataclass(frozen=True)
class PlateauParams:
    """PlateauDetector 构造参数(前十一个) + plateau where 阈值(其余)。

    阈值待验证:初值从用户正样本量出、留余量;由反馈推出的按用户原话的字面意思取。
    """
    # ---- PlateauDetector 构造参数 ----
    old_window: int = 15          # 旧平台根数,也是开段时回看波动的窗(待验证:初值从用户 10 个正样本量出、留余量)
    strong_k: float = 3.0         # 开段 / 停顿后续上的倍数(待验证:初值从用户 10 个正样本量出、留余量)
    back_k: float = 1.0           # 往前找阶跃起点:一根的涨幅须超过旧平台日常波动的这个倍数才算进阶跃,涨得更少的小 K 线及更早的归旧平台(第 3 轮用户定「小 K 线归旧平台」;1 倍 = 不超过旧平台日常波动,待验证)
    close_k: float = 1.0          # 阶跃往后:最高价没创新高、但收盘创新高的根,涨幅须超过旧平台日常波动的这个倍数才算「还在大涨」、仍归阶跃(用户 12-14 定「最高点」按收盘看;和往前找的小 K 线同一把尺子,取 2 时 JZ 2023-01 收不到他说的 01-13,待验证)
    max_step_bars: int = 60       # 一次阶跃(含续上)总跨度的技术上限,不表示「拉得太久就算失败」(用户定:过了只是暂时不买);标注过的股票上都碰不到它
    max_pause: int = 1            # 停顿最多几根仍可续上(用户的例子 KULR 2024-03、2024-11、IXHL 2025-07 都只停 1 根;取 3 会把 KULR 2024-03 往前接到 03-14、往后续到 04-03,待验证)
    max_days: int = 60            # 阶跃之后往后看多远的技术上限(约三个月,待验证),不表示「过了就算失败」(用户定:过了只是暂时不买,好转照样能买);再大首部缓冲跟着长,引擎查重复事件那一步的耗时按平方涨
    overhead_window: int = 60     # 前高压力:从阶跃起点往前看多少根找阶跃前的前高(约三个月,待验证)
    calm_window: int = 10         # 波动小:只看新平台最后多少根(待验证)
    stand_window: int = 5         # 平台超涨、大涨转下跌:「刚站上新平台时的价位」取新平台头几根的最低收盘(待验证)
    trend_window: int = 10        # 近期有没有明显上涨:看最近多少根(约两周,待验证)
    # ---- where 阈值 ----
    old_flat_max: float = 1.0     # 旧平台平:旧平台振幅 / 阶跃高度 上限(第 2 轮按新切法重定:正样本最紧 QBTS 2024-11 0.90,保持原余量比例,待验证)
    step_rise_min: float = 0.8    # 大涨幅:阶跃累计涨幅下限(第 2 轮按新切法重定:正样本最紧 QBTS 2024-11 0.97,保持原余量比例,待验证)
    vs_left_min: float = 4.8      # 阶跃比左侧强:阶跃最大单根涨幅 / 旧平台波动 下限(第 2 轮按新切法重定:正样本最紧 GEVO 2024-09 5.47,保持原余量比例,待验证)
    vs_right_min: float = 2.5     # 阶跃比右侧强:阶跃最大单根涨幅 / 新平台波动 下限(待验证:初值从用户 10 个正样本量出、留余量)
    step_vol_min: float = 4.5     # 平台交界放量:阶跃最大成交量 / 旧平台平均量 下限(第 2 轮按新切法重定:正样本最紧 QBTS 2024-11 8.4,保持原余量比例,待验证)
    keep_min: float = 0.3         # 新平台守住:当天收盘守住阶跃高度的几成 下限(待验证:初值从用户 10 个正样本量出、留余量)
    calm_max: float = 0.6         # 波动小:新平台最近一段振幅 / 阶跃高度 上限(待验证:初值从用户 10 个正样本量出、留余量)
    vs_high_max: float = 1.0      # 没追涨:当天收盘 / 阶跃以来最高价 上限(严格小于)(待验证:初值从用户 10 个正样本量出、留余量)
    body_min: float = 0.0         # 收阳:当天收盘 / 开盘 - 1 下限(严格大于)(待验证:初值从用户 10 个正样本量出、留余量)
    overhead_max: float = 1.0     # 前高压力:阶跃前约三个月的前高 / 阶跃最高价 上限(字面:阶跃最高点越过前高,待验证)
    shrink_max: float = 0.41      # 新平台缩量:新平台均量 / 阶跃最大量 上限(第 2 轮改口径:正样本最大 RGTI 2024-11 0.345,留两成余量,待验证)
    settle_bars: int = 1          # 企稳:新平台最近一次创新低至少过去几根(当天创新低为 0;正样本 KULR 2024-04-01 只容得下 1,待验证)
    dump_max: float = 0.55        # 派发:阶跃涨幅按价格被吃掉的比例达到它算吃掉大半(字面「大半」;正样本 DXYZ 2024-11 0.51 要留得下,待验证)
    spike_min: float = 0.75       # 派发:涨得最多的两根占了左侧上涨的这个比例,就算靠一两根冲上去的、不当派发(用户:少量(<=2)K线冲击高点更像充值建仓,待验证)
    rebound_min: float = 0.2      # 派发:跌到的最低收盘之后反弹过这个幅度就算好转、照样买(用户:INDO 2022-02-04 的大反弹,待验证)
    over_rise_max: float = 0.6    # 平台超涨:比刚站上新平台时的价位高出这个比例就不买(用户拨的界线:CBUS 2023-01-31 高 0.51 能买、02-01 高 0.64 不能,待验证)
    surge_max: float = 0.6        # 大涨转下跌:新平台里一波涨了这个比例算大涨(和平台超涨同一把尺子,待验证)
    surge_drop_max: float = 0.1   # 大涨转下跌:从这一波的高点跌下来这个比例算转跌(待验证)
    late_days: int = 20           # 阶跃后时间较长:过了多少个交易日算长(约一个月;用户点名的 YYAI 2025-08-28 是第 23 根、FNGR 2022-11-09 是第 25 根,待验证)
    trend_min: float = 0.1        # 近期没有明显上涨趋势:最近 trend_window 根净涨不到阶跃高度的这个比例(待验证)
    fall_min: float = 0.1         # 支撑不稳:还在跌的那一段跌了阶跃高度的这个比例才算下跌走势(待验证)
    firm_up_min: float = 0.02     # 支撑不稳:当天涨幅不到它算涨得弱、还没站稳(TECX 2023-02-16 涨 1.3%;CYPH 2025-10-14 涨 3.0% 另有题在问,先不动它,待验证)
    pullback_max: float = 0.3     # 回撤不大:当天收盘从阶跃以来最高收盘回落的幅度 / 阶跃高度 上限(第 3 轮:正样本最高 INDO 2022-02-04 0.25,留两成余量,待验证)


@dataclass(frozen=True)
class EdgesParams:
    """edge-内禀参数容器。new_step 零边,当前为空;保留作格式契约 + 未来扩展占位。"""
    pass


@dataclass(frozen=True)
class Params(ParamsBase):
    """nested by node:plateau/edges 两 section 各自一个子 dataclass。
    读写协议(default / from_yaml / to_dict / from_dict)继承自 ParamsBase;
    本类只留 section 定义 + detector 的 *_kwargs 映射(业务)。"""
    plateau: PlateauParams = field(default_factory=PlateauParams)
    edges: EdgesParams = field(default_factory=EdgesParams)

    def plateau_kwargs(self) -> dict:
        """PlateauDetector 构造参数(七个切段参数 + 四个字段窗口)。阈值走 where,不传给 detector。"""
        return {
            'old_window': self.plateau.old_window,
            'strong_k': self.plateau.strong_k,
            'back_k': self.plateau.back_k,
            'close_k': self.plateau.close_k,
            'max_step_bars': self.plateau.max_step_bars,
            'max_pause': self.plateau.max_pause,
            'max_days': self.plateau.max_days,
            'overhead_window': self.plateau.overhead_window,
            'calm_window': self.plateau.calm_window,
            'stand_window': self.plateau.stand_window,
            'trend_window': self.plateau.trend_window,
        }


def load_params() -> Params:
    """web 入口统一加载点:读 DEFAULT_YAML_PATH 的 yaml 作 Params(SSoT,热加载)。
    每次调用都重新读 yaml 文件,故 web /scan 每次请求都见最新 yaml(无需重启)。"""
    return Params.from_yaml(DEFAULT_YAML_PATH)
