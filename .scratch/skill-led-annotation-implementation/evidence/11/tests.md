# 票 11 的测试结果

全部在 `d7c3b642` 上跑（审查修完；调度分支 `annotation-path2` 自认领 `8e03f087` 以来没前进，合进来是空操作），工作区干净（只差本文件与 README）。

- 本票单测 `tests/path2_web/test_annotation_skill_days.py`（19 个）连同改到的 ledger、attach、move_out、backlog、questions、api 测试：通过。
- 前端：`npx vue-tsc -b` 无错；vitest 全部通过（全量里那一项）。
- 全量（`python3 ~/.claude/skills/test-suite/scripts/run_suite.py run`，79.9 秒）：216 个单元通过，已知失败 5 个单元（8 例），都是清单里登记过的（throwback_v4 四例、throwback_v2 / bb_v1 / serialize_tbseg 三例缺 `datasets/pkls`、self_contained 一例），与本票无关；没有新登记的已知失败，没有没跑的。
- 页面测试挑选（`select_tests.py --manifest .test-suite-e2e --run`，546 秒）：改到 `path2_web/`，挑中全部 63 个单元（含本票新加的 `e2e-feedback-skill-days`）；62 个通过，已知失败 1 个（`e2e-miss-detection-walkthrough`，清单里登记过：夹具读 `datasets/pkls/DGNX.pkl`，共用数据里没有）。
- 之后只给 `e2e/feedback-skill-days.spec.ts` 加了第二例（逐天题卡片在页面上渲染与作答），只改测试文件，单跑这个 spec：2 例通过。
