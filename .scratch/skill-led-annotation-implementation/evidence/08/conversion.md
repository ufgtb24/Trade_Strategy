# 旧格式账本的读法核对(验收 2)
结论:全部对得上

## 2026-11-16-1.mapping-before.yaml
- sha256 读前 `efb6ab0e6f39ed3b…` 读后 `efb6ab0e6f39ed3b…`:一样
- 没有会话段:读成空账本 {'format': 2}

## 2026-11-16-2.mapping-before.yaml
- sha256 读前 `d9585fa31722670a…` 读后 `d9585fa31722670a…`:一样
- 快照:一样
- 原因标签 7 条:一样
- 逐天判断:一样 {}

| 行 | where | 开头词 | 句数(改前 / 改后) | 去处 | 逐项 |
|---|---|---|---|---|---|
| 1 | plateau.no_overhead | unmeasured | 1 / 1 | 0:to_migrate | 条件:from、引条目、出自特征、切法记录、读哪一段都在 |
| 2 | plateau.new_shrink | from_definition | 1 / 1 | 0:to_migrate | 条件:from、引条目、出自特征、切法记录、读哪一段都在 |
| 3 | plateau.new_calm | from_definition | 1 / 1 | 0:skill_note | 条件:from、引条目、出自特征、切法记录、读哪一段都在 |
| 4 | plateau | from_definition | 1 / 1 | 0:skill_note | 条件:from、引条目、出自特征、切法记录、读哪一段都在 |
| 5 | plateau.settled | from_definition | 1 / 1 | 0:to_migrate | 条件:from、引条目、出自特征、切法记录、读哪一段都在 |
| 6 | plateau.big_wait | unmeasured | 1 / 1 | 0:to_migrate | 条件:from、引条目、出自特征、切法记录、读哪一段都在 |
| 7 | plateau.new_hold | from_definition | 1 / 1 | 0:to_migrate | 条件:from、引条目、出自特征、切法记录、读哪一段都在 |
| 8 | plateau.fall_back_end | from_definition | 1 / 1 | 0:to_migrate | 条件:from、引条目、出自特征、切法记录、读哪一段都在 |
| 9 | plateau.no_chase | from_definition | 1 / 1 | 0:to_migrate | 条件:from、引条目、出自特征、切法记录、读哪一段都在 |

- 待迁移那一组 7 句;别的说明:无

## 2026-11-19-1.mapping-before.yaml
- sha256 读前 `54108d047debb6eb…` 读后 `54108d047debb6eb…`:一样
- 快照:一样
- 原因标签 6 条:一样
- 逐天判断:一样 {'f-pc-92': {'upheld': [], 'cleared': ['2025-05-08', '2025-05-09']}}

| 行 | where | 开头词 | 句数(改前 / 改后) | 去处 | 逐项 |
|---|---|---|---|---|---|
| 1 | plateau.no_overhead | pending | 4 / 4 | 0:to_migrate;1:to_migrate;2:to_migrate;3:skill_note | 待办 t-1 |
| 2 | plateau.new_shrink | by_session | 5 / 5 | 0:to_migrate;1:skill_note;2:to_migrate;3:to_migrate;4:skill_note | 条件:from、引条目、出自特征、切法记录、读哪一段都在 |
| 3 | plateau.new_calm | by_session | 3 / 3 | 0:skill_note;1:to_migrate;2:skill_note | 条件:from、引条目、出自特征、切法记录、读哪一段都在 |
| 4 | plateau | by_session | 2 / 2 | 0:skill_note;1:skill_note | 条件:from、引条目、出自特征、切法记录、读哪一段都在 |
| 5 | plateau.settled | by_session | 2 / 2 | 0:to_migrate;1:skill_note | 条件:from、引条目、出自特征、切法记录、读哪一段都在 |
| 6 | plateau.big_wait | unmeasured | 2 / 2 | 0:to_migrate;1:to_migrate | 条件:from、引条目、出自特征、切法记录、读哪一段都在 |
| 7 | plateau.new_hold | from_choice | 2 / 2 | 0:to_migrate;1:to_migrate | 条件:from、引条目、出自特征、切法记录、读哪一段都在 |
| 8 | plateau.fall_back_end | from_choice | 2 / 2 | 0:to_migrate;1:to_migrate | 条件:from、引条目、出自特征、切法记录、读哪一段都在 |
| 9 | plateau.no_chase | from_choice | 3 / 3 | 0:to_migrate;1:to_migrate;2:to_migrate | 条件:from、引条目、出自特征、切法记录、读哪一段都在 |
| 10 | plateau.cut | from_choice | 3 / 3 | 0:to_migrate;1:to_migrate;2:to_migrate | 条件:from、引条目、出自特征、切法记录、读哪一段都在 |
| 11 | plateau.no_dump | from_choice | 4 / 4 | 0:to_migrate;1:to_migrate;2:to_migrate;3:to_migrate | 条件:from、引条目、出自特征、切法记录、读哪一段都在 |
| 12 | plateau.step_short | not_worth | 1 / 1 | 0:to_migrate | — |
| 13 | plateau.today | noted | 5 / 5 | 0:to_migrate;1:to_migrate;2:to_migrate;3:places、to_migrate;4:to_migrate | — |
| 14 | plateau.step_big | by_session | 2 / 2 | 0:skill_note;1:skill_note | 条件:from、引条目、出自特征、切法记录、读哪一段都在 |
| 15 | plateau.step_strong | by_session | 2 / 2 | 0:skill_note;1:skill_note | 条件:from、引条目、出自特征、切法记录、读哪一段都在 |
| 16 | plateau.step_vol | by_session | 2 / 2 | 0:skill_note;1:skill_note | 条件:from、引条目、出自特征、切法记录、读哪一段都在 |
| 17 | plateau.old_flat | by_session | 2 / 2 | 0:skill_note;1:skill_note | 条件:from、引条目、出自特征、切法记录、读哪一段都在 |

- 待迁移那一组 30 句;别的说明:无

## 2026-12-11-1.mapping-before.yaml
- sha256 读前 `6ae5f35900003ac5…` 读后 `6ae5f35900003ac5…`:一样
- 快照:一样
- 原因标签 7 条:一样
- 逐天判断:一样 {'f-pc-92': {'upheld': [], 'cleared': ['2025-05-08', '2025-05-09']}}

| 行 | where | 开头词 | 句数(改前 / 改后) | 去处 | 逐项 |
|---|---|---|---|---|---|
| 1 | plateau.no_overhead | from_choice | 6 / 6 | 0:to_migrate;1:to_migrate;2:to_migrate;3:skill_note;4:to_migrate;5:to_migrate | 条件:from、引条目、出自特征、切法记录、读哪一段都在 |
| 2 | plateau.new_shrink | by_session | 5 / 5 | 0:to_migrate;1:skill_note;2:to_migrate;3:to_migrate;4:skill_note | 条件:from、引条目、出自特征、切法记录、读哪一段都在 |
| 3 | plateau.new_calm | by_session | 3 / 3 | 0:skill_note;1:to_migrate;2:skill_note | 条件:from、引条目、出自特征、切法记录、读哪一段都在 |
| 4 | plateau | by_session | 2 / 2 | 0:skill_note;1:skill_note | 条件:from、引条目、出自特征、切法记录、读哪一段都在 |
| 5 | plateau.settled | by_session | 2 / 2 | 0:to_migrate;1:skill_note | 条件:from、引条目、出自特征、切法记录、读哪一段都在 |
| 6 | plateau.big_wait | unmeasured | 2 / 2 | 0:to_migrate;1:to_migrate | 条件:from、引条目、出自特征、切法记录、读哪一段都在 |
| 7 | plateau.new_hold | from_choice | 2 / 2 | 0:to_migrate;1:to_migrate | 条件:from、引条目、出自特征、切法记录、读哪一段都在 |
| 8 | plateau.fall_back_end | from_choice | 2 / 2 | 0:to_migrate;1:to_migrate | 条件:from、引条目、出自特征、切法记录、读哪一段都在 |
| 9 | plateau.no_chase | from_choice | 3 / 3 | 0:to_migrate;1:to_migrate;2:to_migrate | 条件:from、引条目、出自特征、切法记录、读哪一段都在 |
| 10 | plateau.cut | from_choice | 5 / 5 | 0:to_migrate;1:to_migrate;2:to_migrate;3:to_migrate;4:skill_note | 条件:from、引条目、出自特征、切法记录、读哪一段都在 |
| 11 | plateau.no_dump | from_choice | 4 / 4 | 0:to_migrate;1:to_migrate;2:to_migrate;3:to_migrate | 条件:from、引条目、出自特征、切法记录、读哪一段都在 |
| 12 | plateau.step_short | not_worth | 2 / 2 | 0:to_migrate;1:places | 升级题 escalation i-pc-2 |
| 13 | plateau.today | noted | 5 / 5 | 0:to_migrate;1:to_migrate;2:to_migrate;3:places、to_migrate;4:to_migrate | — |
| 14 | plateau.step_big | by_session | 2 / 2 | 0:skill_note;1:skill_note | 条件:from、引条目、出自特征、切法记录、读哪一段都在 |
| 15 | plateau.step_strong | by_session | 2 / 2 | 0:skill_note;1:skill_note | 条件:from、引条目、出自特征、切法记录、读哪一段都在 |
| 16 | plateau.step_vol | by_session | 2 / 2 | 0:skill_note;1:skill_note | 条件:from、引条目、出自特征、切法记录、读哪一段都在 |
| 17 | plateau.old_flat | by_session | 2 / 2 | 0:skill_note;1:skill_note | 条件:from、引条目、出自特征、切法记录、读哪一段都在 |
| 18 | plateau.small_pullback | from_choice | 3 / 3 | 0:to_migrate;1:places;2:places | 条件:from、引条目、出自特征、切法记录、读哪一段都在;升级题 escalation i-pc-1;升级题 escalation i-pc-3 |
| 19 | new_plat | from_choice | 1 / 1 | 0:to_migrate | 条件:from、引条目、出自特征、切法记录、读哪一段都在 |
| 20 | none | noted | 7 / 7 | 0:to_migrate;1:to_migrate;2:to_migrate;3:to_migrate;4:to_migrate;5:skill_note;6:to_migrate | — |
| 21 | none | noted | 1 / 1 | 0:dropped | 标准化那一批不搬 |

- 待迁移那一组 41 句;别的说明:无

## ledger-real.yaml
- sha256 读前 `048f66517836344b…` 读后 `048f66517836344b…`:一样
- 快照:一样
- 原因标签 12 条:一样
- 逐天判断:一样 {'f-pc-92': {'upheld': [], 'cleared': ['2025-05-08', '2025-05-09']}}

| 行 | where | 开头词 | 句数(改前 / 改后) | 去处 | 逐项 |
|---|---|---|---|---|---|
| 1 | plateau.no_overhead | from_choice | 6 / 6 | 0:to_migrate;1:to_migrate;2:to_migrate;3:skill_note;4:to_migrate;5:to_migrate | 条件:from、引条目、出自特征、切法记录、读哪一段都在 |
| 2 | plateau.new_shrink | by_session | 5 / 5 | 0:to_migrate;1:skill_note;2:to_migrate;3:to_migrate;4:skill_note | 条件:from、引条目、出自特征、切法记录、读哪一段都在 |
| 3 | plateau.new_calm | by_session | 3 / 3 | 0:skill_note;1:to_migrate;2:skill_note | 条件:from、引条目、出自特征、切法记录、读哪一段都在 |
| 4 | plateau | by_session | 2 / 2 | 0:skill_note;1:skill_note | 条件:from、引条目、出自特征、切法记录、读哪一段都在 |
| 5 | plateau.settled | by_session | 2 / 2 | 0:to_migrate;1:skill_note | 条件:from、引条目、出自特征、切法记录、读哪一段都在 |
| 6 | plateau.big_wait | unmeasured | 2 / 2 | 0:to_migrate;1:to_migrate | 条件:from、引条目、出自特征、切法记录、读哪一段都在 |
| 7 | plateau.new_hold | from_choice | 2 / 2 | 0:to_migrate;1:to_migrate | 条件:from、引条目、出自特征、切法记录、读哪一段都在 |
| 8 | plateau.fall_back_end | from_choice | 2 / 2 | 0:to_migrate;1:to_migrate | 条件:from、引条目、出自特征、切法记录、读哪一段都在 |
| 9 | plateau.no_chase | from_choice | 3 / 3 | 0:to_migrate;1:to_migrate;2:to_migrate | 条件:from、引条目、出自特征、切法记录、读哪一段都在 |
| 10 | plateau.cut | pending | 9 / 9 | 0:to_migrate;1:to_migrate;2:to_migrate;3:to_migrate;4:skill_note;5:to_migrate;6:skill_note;7:to_migrate;8:to_migrate | 待办 t-1 |
| 11 | plateau.no_dump | from_choice | 6 / 6 | 0:to_migrate;1:to_migrate;2:to_migrate;3:to_migrate;4:conditions;5:conditions | 条件:from、引条目、出自特征、切法记录、读哪一段都在 |
| 12 | plateau.step_short | not_worth | 2 / 2 | 0:to_migrate;1:places | 升级题 escalation i-pc-2 |
| 13 | plateau.today | noted | 5 / 5 | 0:to_migrate;1:to_migrate;2:to_migrate;3:places、to_migrate;4:to_migrate | — |
| 14 | plateau.step_big | by_session | 2 / 2 | 0:skill_note;1:skill_note | 条件:from、引条目、出自特征、切法记录、读哪一段都在 |
| 15 | plateau.step_strong | by_session | 2 / 2 | 0:skill_note;1:skill_note | 条件:from、引条目、出自特征、切法记录、读哪一段都在 |
| 16 | plateau.step_vol | by_session | 2 / 2 | 0:skill_note;1:skill_note | 条件:from、引条目、出自特征、切法记录、读哪一段都在 |
| 17 | plateau.old_flat | by_session | 2 / 2 | 0:skill_note;1:skill_note | 条件:from、引条目、出自特征、切法记录、读哪一段都在 |
| 18 | plateau.small_pullback | from_choice | 7 / 7 | 0:to_migrate;1:places;2:places;3:to_migrate;4:readings;5:readings;6:conditions | 条件:from、引条目、出自特征、切法记录、读哪一段都在;读法 f-pc-72/1;读法 f-pc-74/1;升级题 escalation i-pc-1;升级题 escalation i-pc-3 |
| 19 | new_plat | from_choice | 4 / 4 | 0:to_migrate;1:places;2:places;3:places | 条件:from、引条目、出自特征、切法记录、读哪一段都在;升级题 escalation w-upc-120;升级题 escalation w-upc-121;升级题 escalation f-pc-112/1 |
| 20 | none | noted | 7 / 7 | 0:to_migrate;1:to_migrate;2:to_migrate;3:to_migrate;4:to_migrate;5:skill_note;6:to_migrate | — |
| 21 | none | noted | 1 / 1 | 0:dropped | 标准化那一批不搬 |
| 22 | none | noted | 1 / 1 | 0:readings | 读法 s-pc-105/1 |
| 23 | none | noted | 1 / 1 | 0:readings | 读法 f-pc-108/1 |
| 24 | none | noted | 2 / 2 | 0:to_migrate;1:skill_note | — |

- 待迁移那一组 46 句;别的说明:无
- 决策期逐句分类里住处为「定义」的 18 句,在待迁移那一组里的 18 句,一条不少
- 待迁移那一组里另有 28 句不在「定义」那几行(宁多不少):[(0, 0), (0, 1), (0, 4), (0, 5), (1, 0), (1, 2), (1, 3), (2, 1), (4, 0), (5, 1), (6, 1), (7, 1), (8, 1), (8, 2), (9, 2), (9, 3), (9, 5), (9, 7), (9, 8), (10, 1), (10, 3), (11, 0), (12, 0), (12, 1), (12, 2), (12, 4), (17, 0), (19, 6)]

- 2026-11-16-2.mapping-before.yaml 转出的新形状在临时拷贝上整段写成新格式:写得进、读回一样
- 2026-11-19-1.mapping-before.yaml 转出的新形状在临时拷贝上整段写成新格式:写得进、读回一样
- 2026-12-11-1.mapping-before.yaml 转出的新形状在临时拷贝上整段写成新格式:写得进、读回一样
- ledger-real.yaml 转出的新形状在临时拷贝上整段写成新格式:写得进、读回一样