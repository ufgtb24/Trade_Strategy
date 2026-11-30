# 票 11 测试记录

端口：本 worktree 的 `configs/path2_web.yaml` 临时改成后端 8091、前端 5191（`skip-worktree`，不提交）；e2e 起的是临时后端 + 临时标注目录，不碰 8001。

## e2e 全量

| 跑在 | 通过 | 失败 | 没跑 |
|---|---|---|---|
| 基线 9cc825e（合进调度分支后、本票改动前） | 46 | 2 | 4 |
| 3ee6219（审查后改完） | 51 | 3 | 4 |

- 基线就有的两处失败，改后照旧：`columns.spec.ts:428`（要 8091 上有常驻后端，`ECONNREFUSED ::1:8091`）、`shift-pair-feedback.spec.ts:119`。
- 新多出的一处是 `feedback-lines.spec.ts:198`：它读块上的全部文字、要求 node 名后面只有起止，本票在块上加了 `deny` / `add` 按钮，读到 `11-21→11-25denyadd`。改法：这个 spec 的 `panelLines` 读块上的字时跳过按钮（`.ln-ctl`：`×n`、`deny`、`add`、补认的日期）与 `old` 记号，判的仍是 node 名与起止。改后单跑这个文件 3 例全过。
- 新加的 `feedback-deny-add.spec.ts` 6 例在全量里全过（51 = 基线的 45 + 新的 6）。

## 单测

- `select_tests.py --run`（3ee6219 上，相关的 pytest + vitest 共 815 条）：全过（ok=35 组）。
- 审查改动前全量 vitest 跑过一次全过；审查改动的两例回归单测（两组候选时 `×n` 换组仍来自候选；以前那一版取的块在当前版只剩候选时拨的那一下换成相交的候选组）去掉修复时会挂、加上修复后过。

合回前还要：合进调度分支后跑 `run_suite.py run` 全量，补在下面。
