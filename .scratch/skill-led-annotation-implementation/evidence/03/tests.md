# 票 03 测试记录

全部在 worktree `impl/03-tool-bug-record` 里跑。最终测的是 d643d10f（把已合回票 01 的调度分支 `annotation-path2` 合进来之后的提交）。

## 本票的测试（接缝 5 与验收各项）

`uv run pytest tests/path2_web/test_annotation_verbatim.py tests/path2_web/test_annotation_tool_bugs.py`：49 passed（提交 d643d10f）。

| 验收项 | 测试 |
|---|---|
| 三种来源各记一条、字段齐全；他说的不查原话也能记 | `test_three_sources_each_recorded_with_all_fields`、`test_said_is_taken_literally_without_a_transcript` |
| 凭据关：引对话记录里没有的原话被拒、改一个字被拒、逐字的通过（§5.2 拦 / 放例） | `test_gate_passes_verbatim_quote`、`test_gate_one_entry_carries_every_quote`、`test_gate_rejects_quote_not_found_verbatim`、`test_gate_rejects_vague_entry_without_cost` |
| 逐字查找用留存对话记录节选做夹具，测找得到 / 找不到 / 转述走样 | `test_annotation_verbatim.py` 全部（夹具 `tests/path2_web/fixtures/transcript_excerpt.jsonl` 31.7 KB、`transcript_excerpt_other.jsonl` 8.8 KB） |
| 状态只能按取值改；写坏的文件读时报出、不让整份读不出 | `test_status_only_takes_listed_values_and_keeps_history`、`test_broken_files_are_reported_without_hiding_the_rest`；没修完的认法：`test_open_entries_put_his_words_first`、`test_twice_unfixable_is_no_longer_open` |
| 两台同时各写一条不会写坏 | `test_same_moment_never_overwrites`、`test_two_machines_writing_at_once`（两个进程各写 25 条） |
| 临时 git 仓库：带编号的提交在分支上认成生效，反向提交撤掉后认成不生效 | `test_effective_follows_commits_on_the_branch`（挑一条、撤回、撤回再撤回、合进整支）、`test_revert_message_quoting_the_id_does_not_count` |
| 临时 git 仓库加链接 worktree：从 worktree 调用写进主目录那一份，worktree 的 outputs/ 下没有新文件 | `test_cli_writes_the_main_checkout_from_a_linked_worktree` |
| 各轮扫描不把毛病记录目录当成改过名的 pattern | `test_round_scans_do_not_take_the_bug_record_for_a_renamed_pattern`（把 round_checks.py、round_state.py 的跳过各自去掉，这条都会失败，已实测） |

## 全量与页面测试（最终，提交 d643d10f）

- 全量（`run_suite.py run`）：退出码 0，`collected=2625 ran=2625 complete=true`，`final: known=5 ok=203`；5 条 known 都是清单里早已登记的（throwback_v4 四条、throwback_v2 缺 AA.pkl 一条），与本票无关。
- 按改动挑出的页面测试（`select_tests.py --manifest .test-suite-e2e --run`，改到 `path2_web/` 挑中全部 56 个单元）：`final: known=1 ok=55`；known 是清单里已登记的 `e2e-miss-detection-walkthrough`（缺共用数据）。

## 更早的一遍页面测试

- 提交 6d429134（还没合调度分支）：`final: conflict?=1 known=1 ok=54`。
  - `known`：`e2e-miss-detection-walkthrough`（清单里已登记，缺共用数据）。
  - `conflict?`：`e2e-annotate-rally-random` 7 路并行时「random 图窗不超过 250 根」读到 322，单独重跑通过；照 test-suite「清单跟着结果调整」在 `.test-suite-e2e` 给它加了 `serial`（提交 0bd91567），之后重跑了全量（上一条）。本票没改页面与接口路由。
