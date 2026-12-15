# 票 16 补（开头说明里他没见过的并进内部问题）：独立审查

审查范围：`annotation-path2`（3b4d270a）到 `adf7d0f6` 的改动，只有 `path2_web/annotation/tool_fixes.py` 与 `tests/path2_web/test_annotation_tool_fixes.py`。两轴由 code-review 派出的两个子代理各审一份。

## 编码规范一轴（原文摘要）

1. 违反：`_order` 说明写的先后是「…、数出来的、代理找的」，代码按 `tool_bugs.SOURCES`（said、moved_out、spotted、counted）排；括号里漏了「绕过去照常做的」那种。
2. 违反：`_unseen` 说明写「不单列，合进内部问题」，漏了档位条件：档为 notice 的照样单列在「会动你已有东西的」那段。
3. 判断：「来源 moved_out、没挪、不带 deferral」在 `tool_fixes._unseen` 与 `move_out.places_worked_around` 各写一份，三分法放进 `tool_bugs` 当小函数更合适。
4. 判断：测试说明里的「(票 16)」近似出处标注。
5. 判断：测试循环里用 `.index` 反查序号，改 `enumerate` 更直白。

## 需求一轴（原文摘要）

- 缺：没挪、带 deferral 的那种修不了时应单列、开头「又出了毛病、改成问你的那一处」，没测。
- 多做：无。
- 可疑：`_order` 说明与代码的先后不一致（同上 1）。
- 范围外提醒：票 16 完成记录里还写着三种分开说（含「当时绕过去照常做了的」），与这次口径冲突。

## 执行者的处理

- 1、2：改了说明（先后照 `tool_bugs.SOURCES`；`_unseen` 写全修好 / 修不了 / 不是毛病与 notice 档）。
- 3：不改。`tool_bugs.py` 是 03 的模块，这次调度会话限定只碰 `tool_fixes.py` 与它的测试；三分法已写在 `tool_bugs` 模块说明里。
- 4、5：改了。
- 缺的那条测试：补了（带 deferral 的修不了单列、开头对）。
- 票 16 完成记录：调度会话定了不改已关的票文件，改在票 20 的 Comments 里写一句这次改了什么。

## 测试（25dbffcb，调度分支 3b4d270a 已在其中）

- `tests/path2_web/test_annotation_tool_fixes.py`：26 条通过（含新写的 `test_moved_out_records_are_said_by_what_he_saw`）。
- 全量（`run_suite.py run`）：`collected=2920 ran=2920 complete=true`，`final: known=5 ok=213`；known 都是清单里早登记的旧失败。
- 页面测试挑选（`select_tests.py --manifest .test-suite-e2e --run`，挑中全部 61 个单元）：`complete=true`，`final: known=1 ok=60`；known 是清单里已登记的 `e2e-miss-detection-walkthrough`（缺共用数据）。
