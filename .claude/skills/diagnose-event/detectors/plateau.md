# node 语义契约 · plateau(new_step · PlateauDetector 站上新平台复合识别器)

> 本文由 **write-detector** 在创建/修改本 detector 时同步维护——诊断"为什么"的语义依据,与代码必须一致;不一致时以代码为准(代码是 SSoT)。
> 首次沉淀:2026-11-05 new_step 第二版落地。2026-11-16 第 2 轮标注改版换了阶跃认法(最高价判断结束、往前找起点、停顿后续上、不再按前缀成族)并加了派发读数。2026-11-19 第 3 轮:往前找起点碰到涨得少的小 K 线就停(back_k)、阶跃完成当天也产、overhead 改判阶跃本身、加回撤读数 pullback。2026-12-18 第 5 轮:最高价回落了、但收盘还在大涨创新高的几根也归阶跃(close_k)。2026-12-23 第 6 轮(切段没动):派发改成能好转的暂时利空、换量法,加平台超涨、大涨转下跌、近期涨跌、连跌深度几个读数,拿掉 big_wait 与 dump_window。

模块:`path2_apps/new_step/plateau.py`(app 内 detector,不在 `path2/atoms`) · 消费者:new_step 的 `plateau` node(唯一有 detector 的 node;子结构 node `old_plat` / `step` / `new_plat` / `today`;零边;`eval_meta.end_node = 'plateau.today'`)

一句话定位:new_step 专用——从 K 线直接找「旧平台 → 一串最高价或收盘不断创新高的阶跃 → 新平台」,在新平台上每天产一个截到当天的复合事件,买点是它的 today 段。阶跃到最高价、收盘都不再创新高才结束,抬了多少看收盘。detector 只切段、算字段,够不够格全交 where(`path2_apps/new_step/dag_spec.py`)。

## 事件结构

记 L = old_window,一次阶跃起点 s,它的一个**版本**为 [s, e](停顿后续上会产生更长的版本,起点不变),当天为 t。「第 b 根抬高」= high_b > high_{b-1}(两根价格都好)。

- `PlateauEvent` 复合事件(node_id `plateau`):**一个版本 × 新平台上的一天 = 一个实例**;span=[s-L, t]、confirm=t(回顾型)。同一次阶跃同一天只有一个版本在产(续上那天起换成新版本,之前的天不改)。无 outcome 字段——族怎么结束(到 max_days / 窗口末 / 换版本 / 坏数据)不记在事件上;收盘跌回旧平台价位**不收族**(那天照产,keep_ratio ≤ 0 由 where 挡)。
- 四个子段槽:`child_slots()` **无条件**返回四槽,槽值是单事件、永不为 None;`child(name)` 对四个槽名返回对应事件,其他名 `KeyError`(`W.child` 靠它)。

| 槽 | 类 → node | span / confirm | 对象共用 |
|---|---|---|---|
| `old` | `OldPlatform` → `old_plat` | [s-L, s-1] / end | 同一 s 只一个对象,各版本、所有天共用 |
| `step` | `Step` → `step` | [s, e] / end | 同一版本只一个对象,该版本所有天共用 |
| `new` | `NewPlatform` → `new_plat` | [e+1, max(t-1, e+1)] / end | 逐 (版本, t) 新造,同一版本各天互相嵌套;阶跃完成当天(t = e+1)取当天这一根,与 t = e+2 共用同一个 [e+1, e+1] 对象 |
| `today` | `Today` → `today`(点事件) | [t, t] / start(确认型) | 同一根 K 线只一个对象,跨阶跃、跨版本共用 |

- 字段(逐项口径以 `plateau.py` 各事件类 docstring 为准;r_i = ln(close_i / close_{i-1})):
  - 「波动」统一口径(`_sigma`):|r| 的中位数,**中位数为 0 时改取平均数**(价格卡在固定档位、过半根收盘一分不动);开段 σ_i、`OldPlatform.sigma`、`NewPlatform.sigma` 都用它
  - `OldPlatform`:`level` 收盘中位数(height / keep_ratio 的基准)、`range` = ln(最高收盘/最低收盘)、`sigma`(恒 > 0:开段、往前找都要求旧平台波动 > 0)、`vol_mean` 平均成交量
  - `Step`:`bars`(含停顿后续上时中间停的那几根)、`rise` = **段内最高收盘**/close_{s-1} − 1、`max_ret` 段内最大 r、`vs_left` = max_ret / old.sigma、`vol_ratio` = 段内最大成交量 / old.vol_mean(**old.vol_mean ≤ 0 时 None**)、`vol_mean` 段内平均成交量(只作诊断)、`vol_max` 段内最大成交量、`climb_top2` = 旧平台起的最低收盘涨到阶跃最高收盘这一路上,最大两根 r 的占比(越大越像一两根冲上去;没涨时 None)
  - `NewPlatform`:`bars` = end_idx−e(t = e+1、e+2 时都是 1)、`low` 最低收盘、`range`(从新平台第一天累计,只作诊断;只有 1 根时为 0)、`recent_range` = 最后 min(calm_window, bars) 根的 ln(最高收盘/最低收盘)、`sigma` over 本段(**含 r_{e+1}**;只有 1 根时就是 |r_{e+1}|)、`vol_mean` 量好的根的平均量(**一根都没有时 None**)
  - `Today`:`body` = close_t/open_t − 1、`change` = close_t/close_{t-1} − 1
  - `PlateauEvent`:`days` = t − e(**最小 1** = 阶跃完成当天)、`height` = ln(**段内最高收盘** / old.level)(恒 > 0)、`old_flat_ratio` = old.range / height、`vs_right` = step.max_ret / new.sigma(**new.sigma = 0 时 None**)、`calm_ratio` = new.recent_range / height、`keep_ratio` = ln(close_t / old.level) / height(**只读当天**)、`vs_high` = close_t / max high over [s, t-1]、`overhead` = 阶跃前的前高 / **阶跃段最高价**(前高 = max high over [max(0, s − overhead_window), s-1] 中价格好的根,阶跃段最高价 = max high over [s, e];**判阶跃本身**,同一版本每天都一样,当天、新平台价格不参与)、`pullback` = ln([s, t] 最高收盘 / close_t) / height(当天从阶跃以来最高收盘跌掉阶跃高度的几成,≥ 0,只读当天)、`vol_shrink` = new.vol_mean / **step.vol_max**(**新平台没好量或阶跃最大量 ≤ 0 时 None**)、`low_age` = t − 最近一次严格创新低那根(j ∈ [e+2, t];**从没创过新低为 None**,阶跃完成当天恒为 None)、`dump_ratio`(派发)= (阶跃里最高的实体顶 − 那根起到 t 的最低收盘) / (那个实体顶 − close_{s-1})(**按价格;只增不减**,可 > 1)、`dump_rebound` = 跌到那个最低收盘之后的最高收盘 / 它 − 1(再创新低就从新低重算)、`over_rise` / `surge` / `surge_drop`(新平台里最近一波,`_wave`):stand = 新平台头 stand_window 根的最低收盘,从最近一次收盘 ≤ stand 起到 t 的最高收盘比 stand 高多少 / 比波底高多少 / 从波顶最多跌了几成(涨回波顶归 0),**跌回 stand 才从头算**、`past_over_rise` = 最近一次跌回 stand 之前最高收盘比 stand 高多少、`fresh_pullback` = 同 pullback 但高点只取阶跃段与跌回之后、`recent_rise` = ln(close_t / close_{max(e+1, t − trend_window)}) / height、`fall_depth` = 到当天(当天收跌)或前一天还在连跌的那一段的对数跌幅 / height
- None 的语义:`W.attr` 遇 None 判不满足——`vol_ratio` 为 None 即「平台交界放量」不成立,`vs_right` 为 None 即「阶跃比右侧强」不成立,`vol_shrink` 为 None 即「新平台缩量」不成立。`low_age` 的 None 是「没创过新低」,where `settled` 写成 `W.not_(…)` 让它判满足。`climb_top2` 为 None 时不当成一两根冲上去的。不用 inf(JSON 序列化不了)。
- instance_id 形态(引擎按 (node, start, end) 编号):`plateau_{s-L}_{t}#k`(同一次阶跃同一天只有一个版本,`#k` 一般为 0;几次阶跃的旧平台起点恰好相同才会 > 0);`step_{s}#0`(单根)/ `step_{s}_{e}#0`;`old_plat_{s-L}_{s-1}#0`;`today_{t}#0`;`new_plat_{e+1}#0`(t = e+1、e+2 共用)/ `new_plat_{e+1}_{t-1}#0`。认版本看 step 子事件的 end。

## API 签名

```python
PlateauDetector(old_window: int, strong_k: float, back_k: float, close_k: float,
                max_step_bars: int, max_pause: int, max_days: int, overhead_window: int,
                calm_window: int, stand_window: int, trend_window: int)
    .detect(df) -> Iterator[PlateauEvent]   # 只吃 K 线(open/high/close/volume),单流,不消费任何流
# 类级:event_cls = PlateauEvent;on_gate = None(诊断时在实例上挂 collector);
#       has_debug_hooks = False(无 debug_break 埋点);
#       filter_params = {"max_days": ("days", "<=")}
# old_window / max_step_bars / overhead_window / calm_window / stand_window / trend_window 任一 < 1、max_pause < 0 → 构造期 ValueError
# 没有独立的枚举函数:判据全在 detect(切段、续上)与 _emit_step(逐版本逐天产)里,骨架 B 直接跑 detect
```

## 参数口径

数值一律见 `path2_apps/new_step/params.yaml` 的 `plateau:` section;诊断以 scan 的 `params_snapshot` 为准(reference.md 红线 3)。

**构造参数**(十一个,经 `Params.plateau_kwargs()` 传给 detector):
- `old_window` = L:旧平台根数,也是开段时 σ_i 的回看窗。起点往前找之后旧平台随 s 前移,old.sigma 不再等于开段时的 σ_i。
- `strong_k`:开段与续上的倍数,是切段的机制值,不是「阶跃够不够强」的阈值(那归 where `step_strong`)。并入阶跃不看它(看最高价、收盘创没创新高)。
- `back_k`:往前找起点时,一根的 r 须 **>** back_k·σ(σ = 开段那根的 σ_i)才纳入;涨得少(含恰好等于)的根及更早的归旧平台。结构型:取得越大起点只会越靠后(同一条路截得更短),下游字段全跟着变;取 -inf 即往前找只看最高价抬高。只管开段那根**之前**。
- `close_k`:往后并入时,最高价没创新高、收盘创了阶跃新高的根,r 须 **>** close_k·σ(σ = 开段那根的 σ_i)才算还在大涨、并入;小 K 线(含恰好等于)不并。结构型:只挪阶跃末根与新平台起点,下游字段全跟着变;取 +inf 即只看最高价。最高价创新高的根不看涨多涨少。
- `max_step_bars`:一次阶跃(含续上)总跨度上限,防失控的机制值;第一个版本就超 → `step_too_long`,续上后超 → 这次阶跃从续上那天起不再产。
- `max_pause`:停顿最多几根仍可续上;停顿窗 [e+1, e+1+max_pause] 里的根只当续上候选,不另开阶跃。
- `max_days`:t ≤ e + max_days,只在产出处把关,过滤型;不影响切段、续上与 gate。它是往后看多远的技术上限(首部缓冲跟着它长),不表示过了就算失败;时间长了买不买由 where `late_rising` 管。
- `overhead_window` / `calm_window` / `stand_window` / `trend_window`:字段窗口,只改字段值、不改事件集。`overhead_window` 从阶跃起点 s 往前数(不再随当天挪)。

**where 阈值**(只进 where;传给 detector 会 TypeError)。全挂在 `plateau`,决定能否命中;零边,每个通过全部 where 的 plateau 实例就是一个 hit:

| where | 读的字段 | 比较 | 阈值参数 | 用户的词 |
|---|---|---|---|---|
| `old_flat` | plateau.old_flat_ratio | `<=` | old_flat_max | 旧平台平 |
| `step_big` | step.rise | `>=` | step_rise_min | 大涨幅 |
| `step_strong` | step.vs_left **且** plateau.vs_right | `>=` / `>=` | vs_left_min / vs_right_min | 阶跃比两侧强 |
| `step_vol` | step.vol_ratio | `>=` | step_vol_min | 平台交界放量 |
| `new_hold` | plateau.keep_ratio | `>=` | keep_min | 新平台守住(含跌回旧平台价位) |
| `new_calm` | plateau.calm_ratio | `<=` | calm_max | 波动小(最近一段) |
| `no_chase` | plateau.vs_high | `<`(严格) | vs_high_max | 没追涨 |
| `bull_close` | today.body | `>`(严格) | body_min | 收阳 |
| `no_overhead` | plateau.overhead | `<=` | overhead_max | 本次阶跃的最高点没被阶跃前的前高压制 |
| `new_shrink` | plateau.vol_shrink | `<=` | shrink_max | 新平台缩量(对阶跃里量最大那天) |
| `settled` | **not**(plateau.low_age `<` settle_bars) | — | settle_bars | 企稳 |
| `no_dump` | plateau.dump_ratio `<` dump_max **或** step.climb_top2 `>=` spike_min **或** plateau.dump_rebound `>=` rebound_min | — | 同左 | 机构已经派发获利 |
| `no_overheat` | plateau.over_rise | `<`(严格) | over_rise_max | 平台超涨 |
| `no_surge_fall` | plateau.surge `<` surge_max **或** plateau.surge_drop `<` surge_drop_max | — | 同左 | 大涨转下跌 |
| `late_rising` | plateau.days `<=` late_days **或** plateau.recent_rise `>=` trend_min | — | 同左 | 阶跃后时间较长并且近期没有明显上涨趋势 |
| `firm_support` | plateau.fall_depth `<` fall_min **或** today.change `>=` firm_up_min | — | 同左 | 支撑不稳 |
| `small_pullback` | plateau.pullback `<=` pullback_max **或** (plateau.past_over_rise `>=` over_rise_max **且** plateau.fresh_pullback `<=` pullback_max) | — | 同左 | 回吐比例不大（当天收盘没从阶跃以来最高点大幅回撤） |

- old_flat / step_big / step_strong 的左半 / step_vol 读已定型的段(决定这一次算不算);其余都能好转,不满足的天不买、之后满足了照样买(`no_dump` 的 dump_ratio 只增不减,靠 dump_rebound 放开)。
- 子结构 node 的诊断层 where(与父 where 共用同一谓词对象;只影响 node 诊断与带子档位显示,不进求解):`step` 挂 `step_big` / `vs_left` / `step_vol`,`today` 挂 `bull_close`。

## 判据顺序(排查"为什么"的骨架)

0. **坏数据标记**(先于一切):价格坏 = 该根 open / high / close 任一非有限或 ≤ 0;量坏 = volume 非有限或 < 0。数据少于 L+2 根直接不产。
1. **开段**:i 从 L+1 起逐根扫:① 回看窗干净——[i-L-1, i] 价格全好、[i-L, i] 量全好;② σ_i = median(|r|) over [i-L, i-1](中位数为 0 取平均);**σ_i > 0 且 r_i ≥ strong_k·σ_i** 即开段,记 σ = σ_i。
2. **起点往前找**:i 自己抬高时,沿「抬高」往前,碰到下面任一就停:前一根没抬高、量坏、**r ≤ back_k·σ(涨得少)**、它的旧平台窗不干净或波动为 0、到了 L 根以内。i 自己没抬高 → s = i。
3. **往后到不再创新高**:下一根 b(价格、量好)满足任一条就并入——① high_b 高过 [s, b-1] 的最高价(和整段阶跃比,不是和前一根比);② close_b 高过 [s, b-1] 的最高收盘且 r_b > close_k·σ。第一根两条都不满足的即 e+1,第一个版本 [s, e] 完成。跨度 > max_step_bars → emit `step_too_long`,这次阶跃不产,扫描从 e + max_pause + 2 继续。
4. **停顿后续上**:j ∈ [e+2, e+1+max_pause](停顿里有坏根就不再找),第一根 r_j ≥ strong_k·σ 且 high_j 高过 [s, e] 最高价(只认最高价,不认收盘)→ 续上,从 j 起按 3 往后到不再创新高得 [s, e2]。跨度超上限 → 这次阶跃只产到 j-1、不再有新版本;否则加一个版本,重复 4。
5. **逐版本**(每个版本是一个 attempt):① height = ln(段内最高收盘 / old.level);**≤ 0 → emit `step_not_above_old`,这个版本不产**;② e+1 越界或价格坏 → 不产;③ 当天 t 从 **e+1**(阶跃完成当天,新平台取当天这一根)到 min(e+max_days, n-1, 下一版本的 j-1 或续上太长时的 j-1) 逐天:t 价格坏 → 止;否则产一个实例。
6. **扫描**从最后一个版本(或续上太长那串)的末根 + max_pause + 2 继续;全部实例按 (end_idx, start_idx) 排序再 yield。

推论(排查时常用):
- 阶跃完成那天(e+1,第一根没再创新高的那天)就产:那天新平台 = 当天这一根,缩量、波动小、比右侧强都只拿这一根量;low_age 恒 None。
- 续上只往后覆盖:停顿那几天按上一个版本产(含上一版本的完成当天 e+1),续上那天起这次阶跃在长、不产,新版本从 e2+1 起产;数据只给到某天时的产出与给全数据时那天之前的产出逐字段相等。
- 停顿窗里够猛却没创新高的根:不算续上,也不另开阶跃。
- t 自己是大阳线、甚至开了下一次阶跃(停顿窗之外),对本版本照样只是新平台上的一天;下一次阶跃另起自己的族。

## gate 名表(排查入口,on_gate collector 按名识别)

| gate_name | 触发 | measured.kind | 性质 |
|---|---|---|---|
| `step_not_above_old` | 版本最高收盘没高过旧平台价位(height ≤ 0) | `log_ratio`(value = height,label `height`);threshold 0.0、op `>`、threshold_param None | 版本级:只跳过这个版本 |
| `step_too_long` | 第一个版本跨度就超过 max_step_bars | `count`(value = 跨度,label `bars`);threshold = max_step_bars、op `<=`、threshold_param `max_step_bars` | 整次阶跃不产 |

window 口径:`failure_event_window=(s, e)`、`start_idx=s`、`gate_idx=anchor_bar=e`、`evaluation_lookback=(s-L, s-1)`、`stream=None`、`symbol` 取 `current_symbol`。

**不 emit gate 的(正常结束或结构性不产)**:到 max_days、到窗口末、换到下一版本、续上后太长、坏数据截断、没开段的根。

无 debug_break 埋点:「为什么没开段 / 阶跃为什么在这天结束 / 为什么没续上」只能靠骨架 B 的逐根 dump。

## 典型失效模式

- **往前找只管开段那根之前**:涨不过 back_k·σ 的小 K 线归旧平台;但开段那根自己够猛时,它之后往后并入的小 K 线照样在阶跃里(KULR 2024-11:11-20 自己 r/σ_i = 4.76 开段,11-21、11-22 两根 +7% 小阳线往后并入,起点仍是 11-20)。涨过 back_k·σ、不到开段倍数的根照样往前吸。阶跃根数、平均量随之变化;缩量拿阶跃最大量比。旧平台随起点前移。
- **一次大涨被切成几次**:中间停顿超过 max_pause,或续上那根不够猛 / 没创新高 → 另起阶跃,后一次的旧平台含前一次(level 被抬高、old_flat_ratio 大),常被 old_flat / step_big 挡(LUMN 2024-07～08 型)。
- **慢涨被整段算成阶跃**:最高价天天创新高、或收盘天天创新高且每天都涨过旧平台日常波动的慢涨会整段并入,跨度、rise 变大;超过 max_step_bars 才截断。
- **派发之后好些天不买**(no_dump):三半都不满足才挡——吃掉大半、左侧是逐渐涨上去的(climb_top2 小)、从最低收盘最多只反弹了一点。先看最低收盘是哪天、之后最高收到哪;不看跌得快慢。
- **旧平台成交量全 0**(或平均量 ≤ 0):vol_ratio 为 None,step_vol 判不成立——不是「放量不够」。
- **旧平台收盘几乎不动**:σ 改取平均数,照常开段(KULR 2024-03 型);回看窗收盘一根都没动过(平均数也为 0)不开段,往前找也停在它之前。
- **阶跃完成当天没买**:那天有候选,常见卡在收阳(KULR 2024-03-27 平开平收 body = 0、KULR 2024-11-27 收阴),或新平台那一根的跳动太大使比右侧强不成立;不再是结构性的。
- **跌回旧平台价位后又站回来**:那几天 keep_ratio ≤ 0 被 new_hold 挡;站回来照样能过(别的条件另算)。
- **阶跃最高点没越过阶跃前的前高**(no_overhead):整个版本每天都卡;续上换成更高的版本才可能放开。前高窗口从阶跃起点往前数,当天跌回前高之下不再挡(这是有意的:判的是阶跃本身)。
- **当天创新低**(settled):只挡当天。
- **新平台里涨过一大波之后一直不买**(no_overheat):收盘没跌回头 stand_window 根的最低收盘之前,over_rise 不变小;回落一半不算。先看 stand 是哪天的收盘、最近一次 ≤ stand 是哪天。
- **同一天被几次阶跃同时认出 → 同一个 today 有几个 hit**:有意不去重;按日去重统计不受影响。
- **node 诊断里子段行数远多于子段个数**:node 诊断对 old_plat / step / today 从父流逐实例取槽、不按对象去重;scan 的 events 按对象去重,两边行数对不上是正常的。
- **窗口两端**:数据开头不足 L+1 根不产;eval 首部缓冲 = max_days + max_step_bars + max(old_window + 1, overhead_window)(overhead 的前高从 s − overhead_window 看起)。
- **eval 行的 buy_date 不是买点日**:取容器起点(= 旧平台起点 s-L),买点日看 `sample_dates`。
- **环境探测脚本对 new_step 给出错声明**:`path2_diag_env.py` 写死 bottom_burst 的 Params;params 一律按骨架 B 从 scan 的 `params_snapshot` 用 new_step 的 Params 重建。

## 骨架 B 变体(局部重算:阶跃为什么没认出 / 在哪天结束 / 这天为什么不是买点)

```python
import json
import numpy as np
from path2_web.data import read_bars, slice_window
from path2_apps.new_step.params import Params
from path2_apps.new_step.plateau import PlateauDetector
from path2_apps.new_step.dag_spec import build_pattern

d = json.load(open(SCAN_PATH))
sc = d['scan']
params = Params.from_dict(d['per_pattern']['new_step']['params_snapshot'], strict=False)
df = slice_window(read_bars(sc['dataset_dir'], SYM), sc['win_start'], sc['win_end'])  # 切窗对齐 scan
date = df['date']
p = params.plateau

# 1. 跑 detect + 挂 on_gate collector
gates = []
det = PlateauDetector(**params.plateau_kwargs())
det.on_gate = gates.append
evs = list(det.detect(df))
for ev in evs:
    print(date[ev.step.start_idx].date(), '..', date[ev.step.end_idx].date(),
          't=', date[ev.end_idx].date(), 'days=', ev.days)

# 2. where 逐条判(与求解同一批谓词对象)
node = next(n for n in build_pattern(params).nodes if n.node_id == 'plateau')
for ev in evs:
    if ev.end_idx != T:
        continue
    fails = [cid for cid, fn in node.where if not bool(fn(ev))]
    print('step', ev.step.start_idx, ev.step.end_idx, 'fail=', fails,
          dict(height=ev.height, old_flat_ratio=ev.old_flat_ratio, rise=ev.step.rise,
               vs_left=ev.step.vs_left, vs_right=ev.vs_right, vol_ratio=ev.step.vol_ratio,
               keep_ratio=ev.keep_ratio, calm_ratio=ev.calm_ratio, vs_high=ev.vs_high,
               body=ev.today.body, overhead=ev.overhead, pullback=ev.pullback,
               vol_shrink=ev.vol_shrink,
               low_age=ev.low_age, dump_ratio=ev.dump_ratio, dump_rebound=ev.dump_rebound,
               climb_top2=ev.step.climb_top2, over_rise=ev.over_rise, surge=ev.surge,
               surge_drop=ev.surge_drop, recent_rise=ev.recent_rise, fall_depth=ev.fall_depth,
               past_over_rise=ev.past_over_rise, fresh_pullback=ev.fresh_pullback,
               change=ev.today.change))

# 3. 逐根 dump:开没开段 / 最高价、收盘创没创新高(阶跃在哪天结束、往前找到哪) / 停顿窗里有没有续上
L, k = p.old_window, p.strong_k
c, h, v = (df[x].to_numpy(float) for x in ('close', 'high', 'volume'))
r = np.r_[np.nan, np.log(c[1:] / c[:-1])]
for i in range(LO, HI + 1):
    w = np.abs(r[i - L:i]) if i >= L + 1 else None
    sig = (float(np.median(w)) or float(np.mean(w))) if w is not None else float('nan')
    ratio = r[i] / sig if sig > 0 else float('nan')
    print(i, date[i].date(), f"r={r[i]:.4f} sigma_i={sig:.4f} r/sigma_i={ratio:.2f} "
          f"high={h[i]:.4f} 抬高={h[i] > h[i-1]} close={c[i]:.4f} vol={v[i]:.0f}")
# 开段看 r/sigma_i ≥ strong_k;起点 = 开段那根往前连续「抬高」且 r > back_k·σ(σ = 开段那根的 sigma_i)的最早一根;
# 结束 = 第一根「最高价没过阶跃最高价,且收盘没过阶跃最高收盘或 r ≤ close_k·σ」的前一根;
# 续上看停顿窗 [e+2, e+1+max_pause] 里 r ≥ strong_k·σ(σ 是开段那根的 sigma_i)且最高价高过阶跃最高价的第一根
```
