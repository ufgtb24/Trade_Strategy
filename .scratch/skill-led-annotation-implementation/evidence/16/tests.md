# 票 16 测试与验收证据

代码版本：分支 impl/16-tool-bug-move-out 的 b1cdf993（已把调度分支 annotation-path2 到 d2cba747 合进来，含票 19）。

## 验收对应的测试

| 验收 | 怎么验 | 结果 |
|---|---|---|
| 临时轮次目录上挪出去一处 → 毛病记录多一条（标挪出去了）、旁注写上、交还计数加一 | `tests/path2_web/test_annotation_move_out.py::test_moving_a_feedback_records_a_bug_pins_a_note_and_counts` | 过 |
| 下一轮开头这一处列成要做的；同一处再挪一次 → 不挪、出一道题 | `test_the_place_comes_back_next_round_and_a_second_move_becomes_a_question`（不挪、不贴、记一条没挪的毛病、给出贴图的 deferral 摆题命令；没题时交还前的检查拦，摆了题就过）、`test_a_second_time_on_a_feedback_needs_a_deferral_question_on_its_days`、`test_a_place_asked_about_last_round_is_not_moved_a_third_time`（上一轮已改成问他的那一处这一轮又出毛病：不挪第三次，上一轮那道题还摆着就过）、`test_the_command_moves_reports_and_turns_a_second_time_into_a_question`（命令行） | 过 |
| e2e（临时后端）：旁注贴在那一处旁 | `path2_web_ui/e2e/moved-out.spec.ts`：题下、反馈下、说明一览里各一格 `deferred` / `next_round`，没有 wrong；下一轮定格后不再贴着。截图 `moved-out-questions.png`、`moved-out-beside-feedback.png`（在 5259cd00 上跑出；之后前端只改了 `RemarkItem.vue`、`QuestionList.vue` 两处悬停文字在源码里的折行，显示不变） | 过 |
| 检查不过时命令里没有「放行」的路 | `test_failing_checks_offer_no_way_to_let_it_through`：check.py 两句提示只有补上重跑与挪出去、不说停下告诉用户；check.py、move_out.py、question_end.py 的参数里没有放行一类的开关 | 过 |

其余钉住的（同一文件）：同一处重做不重记、只补旁注；这一轮没开着 / 已交还 / 贴的地方不在 / 形状不对时一个文件不写；没有 backlog 键的 round 文件照常挪；更早挪过、中间照常做过的不算第二次；回来的反馈上又出毛病、绕过去照常做的不要题；回来的图、题、样本照常做了就有着落；只做一件事的一轮把回来的那一处接着列回来；挪出去的那一处交还前的检查不拦（被挡掉的正样本、不要待办），挪出去的反馈这一轮又被改了照拦；绕过去照常做的只记不挪（可以不给贴的地方）；提前结束（记整轮、存交还那几句、下一轮接着列回来、定格失败只记毛病、内部词拒）；这一轮的股票有一只跑得起来就拒提前结束、处处跑崩的放；旁注不进撤回清单、不算说明条数；主目录的毛病记录目录不多文件。

`tests/path2_web/test_annotation_tool_fixes.py`（票 19 的开头说明，合进来后改的）：带内部词、没进说明的那一条由开头说明自己记成一条毛病、再出一次不重记；没挪的两种（第二次改成问你的、绕过去照常做的）与挪出去的分开说出处。`tests/path2_web/test_annotation_tool_bugs.py`：没挪的那条可以带 deferral，挪出去的不行。

前端单元：`path2_web_ui/tests/annotate.remarks.spec.ts`「挪出去的旁注」一例（贴在哪、落到那张图、不能点不对）。

## 全量与页面测试

- 全量（`run_suite.py run`，b1cdf993）：`collected=2920 ran=2920 complete=true`，`final: known=5 ok=213`；5 个文件的 known 都是清单里早登记的（throwback_v2、bb_v1、serialize_tbseg 缺共用数据，throwback_v4 四例算法输出对不上，self_contained 词表里一句）。
- 页面测试按改动挑出（`select_tests.py --manifest .test-suite-e2e --run`，b1cdf993；改到 `path2_web/` 挑中全部 61 个单元）：`complete=true`，`final: known=1 ok=60`；known 是清单里早登记的 `e2e-miss-detection-walkthrough`（缺共用数据）。
- 开发中另单跑过 `remarks.spec.ts`（票 10 的说明页面测试，RemarkItem 改了）：过。
- 没有未跑的测试。
