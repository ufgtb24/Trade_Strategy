# QBTS 3 月那次阶跃（03-11～03-17）：现在的 app 下逐日哪条条件挡、能不能回来

由 `repro/qbts_claim.py` 生成（look.py 跑现在工作区的 app，`repro/parse_look.py` 的口径）。

## 逐日没过的条件

| 当天 | 没过的条件 |
|---|---|
| 2025-03-19 | bull_close（today.body=-0.03108）；no_overhead（overhead=1.076）；new_shrink（vol_shrink=0.5933）；settled（low_age=0） |
| 2025-03-20 | bull_close（today.body=-0.1563）；no_overhead（overhead=1.313）；new_shrink（vol_shrink=0.4694）；settled（low_age=0） |
| 2025-03-21 | no_overhead（overhead=1.365）；new_shrink（vol_shrink=0.5395）；settled（low_age=0） |
| 2025-03-24 | bull_close（today.body=-0.02022）；no_overhead（overhead=1.308）；new_shrink（vol_shrink=0.4978） |
| 2025-03-25 | no_overhead（overhead=1.3）；new_shrink（vol_shrink=0.4713） |
| 2025-03-26 | bull_close（today.body=-0.06023）；no_overhead（overhead=1.38）；new_shrink（vol_shrink=0.4404）；settled（low_age=0） |
| 2025-03-27 | bull_close（today.body=-0.00861）；no_overhead（overhead=1.416）；new_shrink（vol_shrink=0.412）；settled（low_age=0） |
| 2025-03-28 | bull_close（today.body=-0.04714）；no_overhead（overhead=1.396）；settled（low_age=0） |
| 2025-03-31 | no_overhead（overhead=1.392） |
| 2025-04-01 | bull_close（today.body=-0.06254）；no_overhead（overhead=1.426）；settled（low_age=0） |
| 2025-04-02 | no_overhead（overhead=1.441）；settled（low_age=0） |
| 2025-04-03 | no_overhead（overhead=1.478）；settled（low_age=0） |
| 2025-04-04 | new_hold（keep_ratio=0.1795）；bull_close（today.body=-0.07849）；no_overhead（overhead=1.669）；settled（low_age=0） |
| 2025-04-07 | new_hold（keep_ratio=0.2377）；no_overhead（overhead=1.245） |
| 2025-04-08 | new_hold（keep_ratio=0.1519）；bull_close（today.body=-0.1289）；no_overhead（overhead=1.321）；settled（low_age=0） |
| 2025-04-09 | no_overhead（overhead=1.141） |
| 2025-04-10 | no_overhead（overhead=1.141） |
| 2025-04-11 | bull_close（today.body=-0.004121）；no_overhead（overhead=1.134） |
| 2025-04-14 | bull_close（today.body=-0.07266）；no_overhead（overhead=1.171） |
| 2025-04-15 | bull_close（today.body=-0.01425）；no_overhead（overhead=1.188） |
| 2025-04-16 | new_hold（keep_ratio=0.2022）；bull_close（today.body=-0.03881）；no_overhead（overhead=1.276） |
| 2025-04-17 | new_hold（keep_ratio=0.1977）；bull_close（today.body=-0.01382）；no_overhead（overhead=1.28） |
| 2025-04-21 | new_hold（keep_ratio=0.1565）；bull_close（today.body=-0.0016）；no_overhead（overhead=1.317） |
| 2025-04-22 | new_hold（keep_ratio=0.1588）；bull_close（today.body=-0.01884）；no_overhead（overhead=1.315） |
| 2025-04-23 | no_overhead（overhead=1.153） |
| 2025-04-24 | no_overhead（overhead=1.118） |
| 2025-04-25 | no_overhead（overhead=1.091） |
| 2025-04-28 | bull_close（today.body=-0.05026）；no_overhead（overhead=1.115） |
| 2025-04-29 | bull_close（today.body=-0.05213）；no_overhead（overhead=1.174） |
| 2025-04-30 | no_overhead（overhead=1.189） |
| 2025-05-01 | bull_close（today.body=-0.00428）；no_overhead（overhead=1.177） |
| 2025-05-02 | no_overhead（overhead=1.039） |
| 2025-05-05 | bull_close（today.body=-0.05577）；no_overhead（overhead=1.129） |
| 2025-05-06 | no_overhead（overhead=1.137） |
| 2025-05-07 | new_hold（keep_ratio=0.2999）；bull_close（today.body=-0.0323）；no_overhead（overhead=1.193） |
| 2025-05-08 | **全过（买）** |
| 2025-05-09 | **全过（买）** |

03-18 不在表里：它是新平台第一天，`days` 最小是 2，结构上不可能是买点，不是被哪条条件挡掉的。

## 每条挡过的条件：写法上能不能回来、实际回没回来

| 条件 | 挡过的天数 | 第一次挡 | 之后第一次又过 | 写法（plateau.py 字段说明） |
|---|---|---|---|---|
| new_hold | 8 | 2025-04-04 | 2025-04-09 | 只读当天收盘（keep_ratio），能回来 |
| bull_close | 21 | 2025-03-19 | 2025-03-21 | 只看当天阴阳，能回来 |
| no_overhead | 35 | 2025-03-19 | 2025-05-08 | 前高窗口随当天往后挪、收盘越过前高也过，能回来 |
| new_shrink | 7 | 2025-03-19 | 2025-03-28 | 新平台平均量对阶跃最大量，新平台变长后均量可升可降，能回来 |
| settled | 11 | 2025-03-19 | 2025-03-24 | 只在当天创新平台以来收盘新低时不过，能回来 |

## 三条出局

- 阶跃后最多看 40 天：05-08 的 days = 37，05-09 = 38，没到。
- 阶跃最长 30 根：这次阶跃 03-11～03-17 共 5 根，没到。
- 高位派发作废（dump_ratio 只增不减，门槛 0.7）：03-19～05-09 各天最大 0.4408，没到。

## 05-08、05-09 当天各条件

- 2025-05-08：全过。old_flat old_flat_ratio=0.6763；step_big step.rise=1.415；step_strong step.vs_left=4.835, vs_right=13.07；step_vol step.vol_ratio=4.58；new_hold keep_ratio=0.8982；new_calm calm_ratio=0.1997；no_chase vs_high=0.872；bull_close today.body=0.2018；no_overhead overhead=0.7887；new_shrink vol_shrink=0.1752；settled low_age=21；big_wait step.rise=1.415, days=37；no_dump dump_ratio=0.4408
- 2025-05-09：全过。old_flat old_flat_ratio=0.6763；step_big step.rise=1.415；step_strong step.vs_left=4.835, vs_right=12.65；step_vol step.vol_ratio=4.58；new_hold keep_ratio=0.9883；new_calm calm_ratio=0.5983；no_chase vs_high=0.928；bull_close today.body=0.1259；no_overhead overhead=0.741；new_shrink vol_shrink=0.1942；settled low_age=22；big_wait step.rise=1.415, days=38；no_dump dump_ratio=0.4408
