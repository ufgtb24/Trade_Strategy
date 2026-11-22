# 票 13 规范轴审查（4cc0822...HEAD）

**硬违规**
1. `cut_check.py` 模块说明、`api.py` 的 cuts 说明称 `≠app` 悬停、侧栏、改版报告取自 check_cut；三处都没实现（只有 api 调它）。违 CLAUDE.md「不写未实现的设计」。
2. `match.shape_spans`、前端 `shapeSpans` 即「形状起止」，是 path2_web/GLOSSARY.md「基准 event 起止」_Avoid_ 掉的词。违编码规范「术语」。

**判断题**
3. 红线：只比日期与 node 名，无走势语义；但代码地图「反馈状态只做…」没列并上切法记录与每版核对，需同步；`kind` 按先后归类，算不算二次判定待定。
4. 命名规则：`cut_check.KINDS`/`kind` 与 `store.KINDS` 撞名（一名一格）；`covers`、`within`、`varies`、`beyond` 不是名词或状态词。
5. Data Clumps / Shotgun Surgery：verdict、pos_days、cuts 一起穿过四个文件十余个签名。
6. Duplicated Code：`_overlaps` 两份；`_hull` 重复 `cut_span` 的外包络。
7. Speculative Generality：AppBuys 各 node 字段的 JSON 往返只有测试用；前端 `CutCheck` 类型无人读。
