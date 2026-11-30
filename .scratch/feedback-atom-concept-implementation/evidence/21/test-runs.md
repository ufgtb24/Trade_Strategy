# 票 21 测试与核对记录

## 全量（合回前）

- 代码版本：`4c70ced51c3a22bcc2186890e2ad3537312884bf`（已把调度分支 `cb8c0d4` 合进来；合进来的只有 `.scratch/` 下的票、问题与 spec）。工作区干净。
- 命令：worktree 根目录 `python3 ~/.claude/skills/test-suite/scripts/run_suite.py run`。
- 结果：collected=2393、ran=2393、complete=true；`final: known=3 ok=206`。没过的只有清单里已登记的已知失败（`tests/path2/atoms/test_throwback_v4.py` 四项、`tests/path2/test_self_contained.py::test_no_breakoutstrategy_imports_in_path2`、`tests/path2_web/test_serialize_tbseg.py::test_serialize_tbseg_walked_from_container`），本票没新登记已知失败，没有没跑的测试。

## 开发中、审阅修完的相关测试

- `python3 ~/.claude/skills/test-suite/scripts/select_tests.py --run`：38 个文件全过（ran=1171）。
- 审阅修完：`uv run pytest -q tests/path2_web/test_annotation_round_checks.py tests/path2_web/test_annotation_revision.py tests/path2_web/test_annotation_plan_marks.py tests/path2_web/test_annotation_ledger.py` 468 过。

## 真数据只读核对（不进例子文件）

做法：把 `outputs/annotation_rounds/new_step/` 整个复制到会话 scratchpad，分叉点 `41b1a85` 的代码（`git archive` 出来）和本票代码各跑一遍，标注只经 `read_annotations` 读，没写 `annotations/`。

- 摘要：三轮 round 文件（2026-11-16-1、2026-11-16-2、2026-11-19-1）的 `round_digest` 输出两边逐行比，只差一行：2026-11-19-1 的「升级」一节「没有两份里都没走到改好了的 issue。」改成「……的组。」（按组升级的用词）。真标注里还没有 lines、也没有切法记录，新几节都不出。
- 处理清单漏项：对已经走完的 2026-11-19-1 跑 `check_plan`。两边都报 15 行旧反馈多行 note 没写 `line:`（这份清单早于票 05），本票多报 2 项：两张写了 note 的正样本（CAPR s-pc-105、RGTI s-pc-47）的 note 没有去处。这是本票按 spec 第 8 节末条加的要求；下一轮 new_step 的清单要多覆盖这 2 项。

## 合回前复查修完后的全量

复查又找出两处会误拦（K3：「出自」指向的行没挂 node 时被拦死；K4、K5：定格时还没有 app 的那一轮，第一版报告不出那几节、走完却要求），连同 K2 没存各 node 事件时补一句说明、两条生成路径补测试，都改在 `round_checks.py` 和测试里。新加的两个误拦测试先在改之前的代码上跑过，都不过；改完都过。

- 全量 `python3 ~/.claude/skills/test-suite/scripts/run_suite.py run`（代码同提交 `4c70ced` 之上加这次修改）：collected=2399 ran=2399 complete，文件级 ok=206、known=3，只有清单里已登记的已知失败（同上）。
- 调度分支又合进票 11（`0c4bc94`，带进 `heads.py`、`revision.py` 的代码改动：补认按这次形状认）后，在合并提交 `b1a9ef2` 上再跑全量：collected=2404 ran=2404 complete，文件级 ok=206、known=3，只有已登记的已知失败。改版报告「切法记录现在怎样」里一份记录「来自哪几行的行首」走的是 `heads.block_hits_cut`，票 11 已把补认改成按形状认，这里随之跟上，不用另改。
