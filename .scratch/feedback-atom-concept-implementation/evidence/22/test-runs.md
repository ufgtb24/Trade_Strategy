# 票 22 测试记录

全部在临时标注目录上跑；没有在 `annotations/`（真标注）上跑标准化脚本，预览也没跑（留给 23）。没起后端、没跑 e2e。

## 开发中、审阅修完的相关测试

- `python3 ~/.claude/skills/test-suite/scripts/select_tests.py --run`（worktree 根目录），审查之前（`3ef1242e`）：38 个文件全过，ran=1203。
- 选择器列为 unseen 的：skill 的 `SKILL.md`、`references/*.md`（没有测试读它们，`grep` 核过）；`scripts/ledger.py`、`scripts/standardize_feedback.py` 由 `tests/path2_web/test_annotation_ledger.py`、`tests/path2_web/test_standardize_feedback.py` 按路径加载，两个文件都在挑出的 38 个里、都过了。
- 审查修完（`d738e0ab`）：同一命令 38 个文件全过，ran=1205；另单跑 `uv run pytest -q tests/path2_web/test_annotation_round_checks.py tests/path2_web/test_annotation_revision.py tests/path2_web/test_annotation_ledger.py tests/path2_web/test_standardize_feedback.py tests/path2_web/test_annotation_store.py`：689 过。
- 审查补的「不写组名的旧式升级句」那一例，在改之前的 `round_checks.py` / `standardized.py` / `revision.py` 上跑过：不过；改完过。

## 第一次全量（审查修完，之后又改了代码，作废）

- 代码版本：`d738e0ab6105bbd433e805575a6755063291aa94`（调度分支 `annotation-path2` 仍在 `c94097b2`，合进来没有新东西）。工作区干净。
- 命令：worktree 根目录 `python3 ~/.claude/skills/test-suite/scripts/run_suite.py run`。
- 结果：collected=2480、ran=2480、complete=true；`final: known=3 ok=208`。没过的只有清单里已登记的已知失败（`tests/path2/atoms/test_throwback_v4.py` 四项、`tests/path2/test_self_contained.py::test_no_breakoutstrategy_imports_in_path2`、`tests/path2_web/test_serialize_tbseg.py::test_serialize_tbseg_walked_from_container`）。本票没新登记已知失败，没有没跑的测试。

## 之后补的几处（GET /annotations/changes、摘要 issue 一节、冲突口径）

- 相关测试 `select_tests.py --run`：38 个文件全过，ran=1207。

## 真路核对：脚本找 app、跑 app、取版本（只读行情与 mapping，不读写标注）

一次性核对脚本放在会话 scratchpad（不入库）：用脚本的 `app_views(load_config(), "new_step")` 对 GOVX、JZ 各取一次每个 hit 的四样，
和 e2e 用的 `path2_web_ui/e2e/headShapesOf.py`（后端 `app_buys(nodes=True)` 这一路）对同一只股票的输出逐键比。

- GOVX：hit 10 个，候选 1514 个，版本 `5b25f7264e95fc23`，基准 node `step`，node 名 plateau、old_plat、step、new_plat、today；四样逐键相同。
- JZ：当前版 hit 0 个（不买），候选 1108 个；四样逐键相同（都为空）。

## 全量（合回前）

- 代码版本：`bc19b3cb1fe733927f6732c3a452f2a3029d0c35`（调度分支 `annotation-path2` 仍在 `c94097b2`，合进来没有新东西）。工作区干净。
- 命令：worktree 根目录 `python3 ~/.claude/skills/test-suite/scripts/run_suite.py run`。
- 结果：collected=2482、ran=2482、complete=true；`final: known=3 ok=208`。没过的只有清单里已登记的已知失败（`tests/path2/atoms/test_throwback_v4.py` 四项、`tests/path2/test_self_contained.py::test_no_breakoutstrategy_imports_in_path2`、`tests/path2_web/test_serialize_tbseg.py::test_serialize_tbseg_walked_from_container`）。本票没新登记已知失败，没有没跑的测试。
