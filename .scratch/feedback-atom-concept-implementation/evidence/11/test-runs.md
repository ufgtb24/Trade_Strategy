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

## Q02 定 A 之后（合进调度分支 89fd7e1 之后的改动，测在 aad6618 / ab45853，全量与 e2e 补跑在 99f1452）

- 全量 `run_suite.py run`：收 2359 条、全跑，`ok=206` 个文件，`known=3` 个文件（6 条已登记的已知失败：`test_throwback_v4.py` 4 条、`test_self_contained.py` 1 条、`test_serialize_tbseg.py` 1 条），没有新失败。
- 前端：全量 vitest 145 个文件 2019 条全过；`vue-tsc -b` 0 错误。
- 后端：`test_annotation_heads.py`、`test_annotation_revision.py`、`test_head_block_examples.py`、`test_annotation_changes.py` 116 条全过；新加的两条（`hit_user_spans` 不算补认、摘要两份都列）去掉改动时都会挂。
- e2e：`feedback-deny-add` / `feedback-lines` / `feedback-cuts` 三个文件 14 例，改完四样后跑一次、复审改完后再跑一次，都全过。
- 99f1452（只改 `escLayers.ts` 的说明）上又跑一遍全量 `run_suite.py run`：同上，`ok=206`、`known=3`，没有新失败。
- e2e 全量只在 3ee6219 上跑过；其后改的是块字段取法与摘要。e2e 里另外挂 node、读块的文件（`feedback-panel-keep`、`annotate-ref-peaks`、`feedback`）在 99f1452 上补跑：第一次 15 例里 `feedback.spec.ts:640` 挂了一次（第 905 行，竖带边上的光标读到 `crosshair`、期望 `ew-resize`），单跑这一例过，三个文件再跑一遍 15 例全过；这一例在基线与 3ee6219 的全量里都过，按偶发记，不是本票引起的（`feedback` 工具亮着、没认出鼠标在竖带边上时本来就给 `crosshair`；本票只在等你拖一段时多给它，这个文件不点 `add`，进不了等待）。
- 端口改回 8001 / 5171、去掉 skip-worktree 之后 `git status` 干净；8091 / 5191 上没留下进程。
