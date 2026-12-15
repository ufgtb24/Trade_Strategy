# 票 13 的测试结果

全部在 `f9b5b7d5` 上跑（调度分支 `annotation-path2` 自认领以来没前进，合进来是空操作），工作区干净（只差本文件）。

- 新单测 `tests/path2_web/test_annotation_attach.py`（16 个）与 `tests/path2_web/test_annotation_ledger.py`（含新加的「拿掉最后一处仍写成块状」）：47 个通过。
- 全量（`python3 ~/.claude/skills/test-suite/scripts/run_suite.py run`，72.7 秒）：215 个单元通过，已知失败 5 个，都是清单里登记过的（throwback_v4 四例与 v2、bb_v1、serialize_tbseg 三例缺 `datasets/pkls`、self_contained 一例），与本票无关；没有新登记的已知失败，没有没跑的。
- 页面测试挑选（`select_tests.py --manifest .test-suite-e2e --run`）：改到 `path2_web/`，挑中全部 62 个单元；61 个通过，已知失败 1 个（`e2e-miss-detection-walkthrough`，清单里登记过：夹具读 `datasets/pkls/DGNX.pkl`，共用数据里没有）。本票没改页面，前端没有改动。
