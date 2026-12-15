# 票 19 测试与验收对应

代码版本：`1e6e1251`（本票分支，已把调度分支 `af1f0c4b` 合进来；审查后的修改与合撤先后的修复都在内）。工作区干净（`git status --porcelain` 为空）。

## 验收项 → 测试（`tests/path2_web/test_annotation_tool_fixes.py`，全部在临时 git 仓库、临时轮次目录、临时标注目录上跑）

1. 临时 git 仓库：
   - 三条修、他说一条不要 → 合进两条：`test_three_fixes_one_declined_merges_the_other_two`（修的分支中途合过一次工作分支；合进来各一个提交、带编号与 cherry-pick 出处；生效恰是那两条）；只合给他看过的：`test_only_what_he_was_shown_is_merged`；一个提交带两个编号不合：`test_commit_carrying_two_bug_ids_is_not_merged`。
   - 要碰的文件有没提交的改动 → 不合、报出文件：`test_dirty_files_block_the_merge_and_are_named`（改了已跟踪的、要新建的路径上有未跟踪的）；`test_staged_change_blocks_the_merge`；`test_detached_head_and_switched_branch_refuse`；一轮的产物（别的文件上的改动、未跟踪文件）合与撤之后逐字节还在：`test_unrelated_round_products_survive_merge_and_revert`；冲突的那条只退回它自己、记成修不了交回修的模块：`test_conflicting_fix_backs_out_alone_others_still_merge`；几条改同一份文字相邻行时合照修的先后、撤照合进来的倒序：`test_fixes_touching_neighbouring_lines_merge_and_revert_in_commit_order`。
   - 撤一条 → 只那一条的改动消失：`test_revert_one_removes_only_that_change`（撤的是合进来的那个提交）；同一条两个提交一起撤：`test_revert_takes_every_live_commit_of_that_bug`。
   - 开着的轮时拒合、拒撤：`test_open_round_refuses_merge_and_revert`（交还记录 / 旧报告之后照做；毛病记录目录不算 pattern）；命令行同样：`test_cli_brief_decline_apply_revert`。
2. 开头说明：`test_brief_gives_every_record_a_place_without_internal_words`（每条都有着落、内部词查不到、毛病编号与批次名不在正文、第三档成题、批次清单变了的那一批单列）；第三档没答的摆进答题那一块、他在页面上的作答记下：`test_unanswered_question_goes_to_the_answer_block_and_page_answer_settles`；说过一次不再说、被挡的提交一直不合：`test_told_once_items_are_not_repeated_after_he_replied`；内部词那条挪出去、其余照发：`test_summary_with_internal_words_is_moved_out_and_the_rest_still_goes`、`test_cli_brief_reports_internal_words_to_the_session_only`；修的运行在跑时它刚修好的不合：`test_fixes_from_a_running_fix_run_wait`；缺一句话的兜底：`test_notice_without_summary_and_said_fallback`；只剩还在修：`test_only_still_fixing_says_one_line_and_keeps_no_record`；说明记录的冲突副本与写坏的：`test_conflict_copies_and_broken_brief_records_are_reported`；续跑一行：`test_status_line_for_resume`；修的分支只在远端：`test_fix_branch_only_on_the_remote_is_fetched_and_merged`、`test_fetch_without_a_remote_or_branch_does_nothing`。
3. 内部词检查认毛病编号与说明编号：`tests/path2_web/test_annotation_internal_words.py`（新增一例）。
4. `tool_bugs.effective_ids` 改由 `live_fix_commits` 求出后，`tests/path2_web/test_annotation_tool_bugs.py` 27 条照旧通过。

## 全量（`run_suite.py run`，`1e6e1251`）

`collected=2888 ran=2888 complete=true`，`final: known=5 ok=212`。5 个 known 单元（8 条）都是清单里早登记的旧失败（缺 `datasets/pkls/`、throwback_v4 期望、path2 自足检查），与本票无关。

## 页面测试挑选（`select_tests.py --manifest .test-suite-e2e --run`，`1e6e1251`）

改到 `path2_web/`，挑中全部 60 个单元：`final: known=1 ok=59`。known 是清单里已登记的 `e2e-miss-detection-walkthrough`（缺共用数据）。本票没改页面与接口路由。

（审查前在 `c7ec0b25` 上也各跑过一遍，结果相同：全量 known=5 ok=212，页面 known=1 ok=59。）

没有未跑的测试。
