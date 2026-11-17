# designer 指定判法：J0 / J1-date / J1-ref / J1-pos

由 `repro/designer_rules.py` 生成。M = 红（判没改好），· = 不红；不红时括号里写 J0 的第三态；— = 该判法不适用（point / range 只算 J0 与 J1-date）。

## 1. 第 3 版（现在工作区）：10 条反馈

| 反馈 | J0 | J1-date 1 2 3 5 10 20 | J1-ref 1 2 3 5 10 20 | J1-pos 1 2 3 5 10 20 |
|---|---|---|---|---|
| CAPR f-pc-104 point | unmatched | · · M M M M | — — — — — — | — — — — — — |
| CRNC f-pc-74 family | matched | M M M M M M | M M M M M M | M M M M M M |
| INDO f-pc-72 range | matched | M M M M M M | — — — — — — | — — — — — — |
| IXHL f-pc-94 point | unmatched | · · · · · · | — — — — — — | — — — — — — |
| IXHL f-pc-90 family | unmatched | · · · · · · | · · · · · · | · · · · · · |
| IZM f-pc-101 point | unmatched | · · · · · · | — — — — — — | — — — — — — |
| KULR f-pc-89 range | matched | M M M M M M | — — — — — — | — — — — — — |
| LUMN f-pc-95 family | matched | M M M M M M | M M M M M M | M M M M M M |
| QBTS f-pc-92 family | matched | · · · · · · | · · · · · · | · · · · · · |
| TNXP f-pc-93 point | matched | M M M M M M | — — — — — — | — — — — — — |

## 2. 第 3 版每条反馈的买点位置

| 反馈 | 范围里的买点 | 范围外最近的买点（dist，同形状？） | 同一次形状的全部范围外买点（日期 dist q） | J1-pos 的旧位置 [p_start, p_end] |
|---|---|---|---|---|
| CAPR f-pc-104 point | 无 | 2025-12-10（3，不适用：没存阶跃） | 无 | — |
| CRNC f-pc-74 family | 01-15 01-21 01-22 01-28 01-29 01-30 | 2025-02-04（3，是） | 02-04 3 19 02-05 4 20 02-07 6 22 02-10 7 23 02-13 10 26 02-18 12 28 02-28 20 36 03-05 23 39 03-06 24 40 | [2, 17] |
| INDO f-pc-72 range | 03-15 03-16 03-17 03-28 03-29 03-30 04-04 04-07 04-08 04-13 04-14 04-18 04-19 04-20 04-22 04-25 04-28 05-03 | 2022-03-02（4，不适用：没存阶跃） | 无 | — |
| IXHL f-pc-94 point | 无 | 无 | 无 | — |
| IXHL f-pc-90 family | 无 | 无 | 无 | [4, 23] |
| IZM f-pc-101 point | 无 | 无 | 无 | — |
| KULR f-pc-89 range | 05-02 05-09 05-14 05-15 05-20 | 2024-04-03（7，不适用：没存阶跃） | 无 | — |
| LUMN f-pc-95 family | 08-13 08-14 08-16 08-20 08-23 08-28 08-30 09-04 09-05 09-06 09-11 09-12 09-16 09-18 09-19 09-20 09-23 09-25 09-27 10-02 | 无 | 无 | [2, 39] |
| QBTS f-pc-92 family | 无 | 2025-05-08（31，是） | 05-08 31 37 05-09 32 38 | [2, 7] |
| TNXP f-pc-93 point | 12-30 | 2024-12-19（6，不适用：没存阶跃） | 无 | — |

## 5. 4 条整族反馈：只看范围 vs J0（第 2、3 版）

| 反馈 | 版 | 只看范围 | J0 |
|---|---|---|---|
| CRNC f-pc-74 | v2 | M | matched |
| IXHL f-pc-90 | v2 | M | matched |
| LUMN f-pc-95 | v2 | M | matched |
| QBTS f-pc-92 | v2 | · | matched |
| CRNC f-pc-74 | v3 | M | matched |
| IXHL f-pc-90 | v3 | · | unmatched |
| LUMN f-pc-95 | v3 | M | matched |
| QBTS f-pc-92 | v3 | · | matched |

## 1. 第 2 版（参考）：10 条反馈

| 反馈 | J0 | J1-date 1 2 3 5 10 20 | J1-ref 1 2 3 5 10 20 | J1-pos 1 2 3 5 10 20 |
|---|---|---|---|---|
| CAPR f-pc-104 point | unmatched | · · M M M M | — — — — — — | — — — — — — |
| CRNC f-pc-74 family | matched | M M M M M M | M M M M M M | M M M M M M |
| INDO f-pc-72 range | matched | M M M M M M | — — — — — — | — — — — — — |
| IXHL f-pc-94 point | unmatched | · · · · · M | — — — — — — | — — — — — — |
| IXHL f-pc-90 family | matched | M M M M M M | M M M M M M | M M M M M M |
| IZM f-pc-101 point | unmatched | · · · · · · | — — — — — — | — — — — — — |
| KULR f-pc-89 range | matched | M M M M M M | — — — — — — | — — — — — — |
| LUMN f-pc-95 family | matched | M M M M M M | M M M M M M | M M M M M M |
| QBTS f-pc-92 family | matched | · · · · · · | · · · · · · | · · · · · · |
| TNXP f-pc-93 point | matched | M M M M M M | — — — — — — | — — — — — — |

## 3. 第 1、2 版（round 文件的族，只算 J1-date 与范围内买点）

### v1（outputs/annotation_rounds/new_step/2026-11-16-1.json）

| 反馈 | 范围里的买点 | J1-date 1 2 3 5 10 20 |
|---|---|---|
| CAPR f-pc-104 | 12-05 | M M M M M M |
| CRNC f-pc-74 | 01-07 01-15 01-21 01-22 01-28 01-29 01-30 | M M M M M M |
| INDO f-pc-72 | 03-15 03-16 03-17 03-28 03-29 03-30 04-04 04-07 04-08 04-13 04-14 04-18 04-19 04-20 04-22 04-25 04-28 05-03 | M M M M M M |
| IXHL f-pc-94 | 07-25 | M M M M M M |
| IXHL f-pc-90 | 08-29 09-03 09-08 09-09 09-11 09-16 09-17 09-18 09-22 09-23 09-24 09-25 09-26 | M M M M M M |
| IZM f-pc-101 | 04-16 | M M M M M M |
| KULR f-pc-89 | 04-19 04-23 05-02 05-09 05-14 05-15 05-16 | M M M M M M |
| LUMN f-pc-95 | 08-09 08-13 08-14 08-16 08-20 08-23 08-28 08-30 09-04 09-05 09-06 09-11 09-12 09-16 09-18 09-19 09-20 09-23 09-25 09-27 10-02 | M M M M M M |
| QBTS f-pc-92 | 03-18 03-21 03-25 | M M M M M M |
| TNXP f-pc-93 | 12-30 | M M M M M M |

### v2（outputs/annotation_rounds/new_step/2026-11-16-2.json）

| 反馈 | 范围里的买点 | J1-date 1 2 3 5 10 20 |
|---|---|---|
| CAPR f-pc-104 | 无 | · · M M M M |
| CRNC f-pc-74 | 01-15 01-21 01-22 01-28 01-29 01-30 | M M M M M M |
| INDO f-pc-72 | 03-15 03-16 03-17 03-28 03-29 03-30 04-04 04-07 04-08 04-13 04-14 04-18 04-19 04-20 04-22 04-25 04-28 05-03 | M M M M M M |
| IXHL f-pc-94 | 无 | · · · · · M |
| IXHL f-pc-90 | 08-29 09-03 09-08 09-09 09-11 09-16 | M M M M M M |
| IZM f-pc-101 | 无 | · · · · · · |
| KULR f-pc-89 | 04-23 05-02 05-09 05-14 05-15 05-20 | M M M M M M |
| LUMN f-pc-95 | 08-09 08-13 08-14 08-16 08-20 08-23 08-28 08-30 09-04 09-05 09-06 09-11 09-12 09-16 09-18 09-19 09-20 09-23 09-25 09-27 10-02 | M M M M M M |
| QBTS f-pc-92 | 无 | · · · · · · |
| TNXP f-pc-93 | 12-30 | M M M M M M |

范围里不买了、而 dist ≤ 3 处有买点的（第 1、2 版，round 文件）：

- CAPR f-pc-104 v2：2025-12-10，dist 3，族起点 2025-11-11

第 3 版（重放）同样情形：

- CAPR f-pc-104 v3：2025-12-10，dist 3，族起点 2025-11-05

## 8. 票 16 合成例子（N = 2、5、10）

| 例子 | 表里那行 | 应判 | J0 | J1-date 2 5 10 | J1-ref 2 5 10 | J1-pos 2 5 10 |
|---|---|---|---|---|---|---|
| 平移:范围外共用 K 线的 hit 还在买 | QBTS f-pc-92 | matched | matched | · · · | · · · | · · M |
| 真改好了:共用 K 线的基准 event 还在,不买 | IXHL f-pc-90 | unmatched | unmatched | · · M | · · · | · · · |
| 范围里还在买 | CRNC f-pc-74、LUMN f-pc-95 / 现行规则不变 | matched | matched | M M M | M M M | M M M |
| 无关的阶跃起点碰巧同一天:不算同一次形状 | 起点碰巧同一天 | lost | lost | ·(lost) M M | ·(lost) ·(lost) ·(lost) | ·(lost) ·(lost) ·(lost) |
| 只有一根的阶跃挪开一根:lost | 单根阶跃挪开 | lost | lost | ·(lost) M M | ·(lost) ·(lost) ·(lost) | ·(lost) ·(lost) ·(lost) |
| mapping 的基准 node 换了:lost | reference 从 step 改成别的 | lost | lost | ·(lost) ·(lost) ·(lost) | ·(lost) ·(lost) ·(lost) | ·(lost) ·(lost) ·(lost) |
| 基准 node 换了但范围里还在买:matched | 范围里还在买(优先) | matched | matched | M M M | M M M | M M M |
| 没存 reference 的整族反馈:lost | 票 18 补存之前的那 4 条 | lost | lost | ·(lost) ·(lost) ·(lost) | ·(lost) ·(lost) ·(lost) | ·(lost) ·(lost) ·(lost) |
| 存了两段,只一段认得出而且不买:unmatched | 存了两段 | unmatched | unmatched | · · M | · · · | · · · |
| 阶跃切成两段:前段共用不买、后段不共用在买,规则放过 | 切成两段(V16-1 兜底) | unmatched | unmatched | M M M | · · · | · · · |
| 同一族起点相同、终点不同:逐个 hit 判,不按族合并 | 同起点不同终点 | matched | matched | M M M | M M M | M M M |
| 只与没进 hit 的基准 event 共用:unmatched | 不论档位、不论在不在 hit 里 | unmatched | unmatched | · M M | · · · | · · · |
| point 当天有买点 | point | matched | matched | M M M | — — — | — — — |
| point 前一天:unmatched | point | unmatched | unmatched | M M M | — — — | — — — |
| range 收进范围里买的 hit | range | matched | matched | M M M | — — — | — — — |
| range 不看基准 | range | unmatched | unmatched | · · · | — — — | — — — |

