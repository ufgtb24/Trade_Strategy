# 票 07 证据

- `trials.sh`：挑选试验。每个试验文件在暂存区末尾加一行注释，`select_tests.py --manifest .test-suite-e2e --base HEAD`
  挑一次（只算这一处暂存改动），再还原。六个文件：引擎 `path2/dag/_solve.py`、app 非 mapping 文件
  `path2_apps/new_step/params.yaml`、接口层 `path2_web/api.py`、`path2_apps/new_step/mapping.yaml`、
  `configs/path2_web.yaml`、前端组件 `path2_web_ui/src/components/ScanResultDialog.vue`。
- `before.txt`：改动前，在调度分支 3019bd4d9ea8d64539288df4d3a1c52306ca26f4（票 07 认领提交，清单同票 04 合回后）上跑。
- `after.txt`：改动后，在 a8520ad94311aabf4c7f5e7e638769155fa11a2e 上跑（之后照审查改的提交没动 BACKEND 与生成部分）。
- `collect.txt`：`run_suite.py --manifest .test-suite-e2e collect`（test-suite「接入项目」第 5 步）。
- 挑选与 collect 用的脚本是 `~/.claude/skills/test-suite/scripts/` 下的 `select_tests.py`、`run_suite.py`，所在仓库 `~/.claude` 的提交 dce5558872b9c730289fb280ff80ea00148a682e。
- `review-standards.md`、`review-spec.md`：code-review skill 两个审查子代理的报告（固定点 3019bd4d…，审到 bf7e820a）。
- `fullsuite-summary.txt`：合进调度分支后的全量汇总行与页面测试按改动挑的输出（最后一次在 f45899fbc4c112da72c0c5c95641b8562c082332 上，附第一次的）。
