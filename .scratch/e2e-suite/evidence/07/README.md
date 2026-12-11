# 票 07 证据

- `trials.sh`：挑选试验。每个试验文件在暂存区末尾加一行注释，`select_tests.py --manifest .test-suite-e2e --base HEAD`
  挑一次（只算这一处暂存改动），再还原。六个文件：引擎 `path2/dag/_solve.py`、app 非 mapping 文件
  `path2_apps/new_step/params.yaml`、接口层 `path2_web/api.py`、`path2_apps/new_step/mapping.yaml`、
  `configs/path2_web.yaml`、前端组件 `path2_web_ui/src/components/ScanResultDialog.vue`。
- `before.txt`：改动前，在调度分支 3019bd4d（票 07 认领提交，清单同票 04 合回后）上跑。
- `after.txt`：改动后，在 a8520ad9 上跑。
- `collect.txt`：`run_suite.py --manifest .test-suite-e2e collect`（test-suite「接入项目」第 5 步）。
