# 票 09 测试记录

代码版本：fa8528e（已合进调度分支 annotation-path2 到 779ae60）。之后只改了旧 spec 一句措辞和本目录下的证据文字，又合进调度分支到 f8901f3（票 04，只动后端会话侧模块与文档），合后重跑见文末。worktree 自己的 `.venv`（`uv sync`）、前端 `npm ci`。e2e 跑前按调度要求把本 worktree 的 `configs/path2_web.yaml` 端口临时改成后端 8089、前端 5189（`git update-index --skip-worktree`，不提交），基线与改后在同样设置下跑；合回前已改回原值并取消 skip-worktree。

## 结果

| 命令 | 开工前基线 | 合进调度分支后 |
|---|---|---|
| `npx vitest run`（path2_web_ui） | 140 个文件、1889 例全过 | 142 个文件、1941 例全过（新加 `annotate.draft-lines`、`annotate.head-block-examples` 两个文件；`stores.feedback`、`components/FeedbackPanel`、`annotate.feedback` 等改写、补例） |
| `npx vue-tsc --noEmit` | 0 错误 | 0 错误 |
| `uv run pytest -q tests`（全部后端） | — | 2198 通过、2 跳过、7 失败。7 个失败全在本票没碰的文件上：`test_serialize_tbseg`（读本机没有的 `datasets/pkls/ACUT.pkl`，票 01/02/08 记过）、`tests/path2/atoms/test_throwback_v4.py` 4 例、`tests/path2/test_first_passage.py` 1 例（numpy 只读数组）、`tests/path2/test_self_contained.py`（`path2/GLOSSARY.md` 里有 BreakoutStrategy 字样）。另有一次跑时 `tests/test_implementation_board.py`、`tests/test_wayfinder_board.py` 5 例因 snap 版 chromium 起不来失败，再跑全过 |
| `uv run pytest tests/path2_web/test_head_block_examples.py` | — | 2 通过（后端 `app_buys(nodes=True)` 取到的每个 hit 的四样与例子文件里的 `hit_shapes` 一致） |
| e2e 13 个现有 spec（`--workers=4`） | 39 例：37 过、2 失败——`columns.spec.ts:428`、`feedback.spec.ts:486`（后者单独重跑两次都过，算偶发） | 13 个现有 spec + 新的 `feedback-lines.spec.ts` 共 42 例：41 过、1 失败——`columns.spec.ts:428`（基线就失败，与本票无关）。没有新增失败 |
| 改动文件里 grep `docs/research` | — | 代码、测试、说明书、词表里为空。命中的只有旧 spec `.scratch/annotation-path2/spec.md` 原有的 12 行（本票没有新加）和本目录证据文件里转述这条检查的原话 |

e2e 跑过的 13 个现有 spec：annotate-direct-links、annotate-feature-definition、annotate-compare、annotate-grouping、annotate-boxes、columns、annotate-ref-peaks、feedback-panel-keep、feedback-verdicts、feedback、shift-copy-dates、annotate-samples、scan-tier。

## 新 e2e `feedback-lines.spec.ts`（临时后端 + 临时标注目录，只写临时目录）

1. 起一行、挂 `step`、再挂 `new_plat`、写字、Shift+Enter 另起一行、挂 `old_plat`、写字、Enter 存。存下的 `lines` 里每一块与「后端 `app_buys(nodes=True)` 对同一批 hit 取出的四样（`e2e/headShapesOf.py`）喂给取法纯函数 `headBlock`」的结果逐键相同；刷新页面、重开这条，各行与行首原样。截图 `feedback-lines-panel.png`。
2. 只写一句、不挂 node：按键与以前一样，存成一段 note（不带 `nodes`、`lines`）。
3. D11 三例：只改字仍是旧形状、原来点出的 node 照旧；挂了行首拆成行、`note` 一字不差、原来点出的 node 在 `old nodes` 一行单独摆着、没挂上的列在 `dropped`；共享旧 issue 的一处挂上行首后离开 issue（`issue` `leaving`、`others 1`），存下的 `note` 一字不差，另一处原样。

## 现有 e2e 的改动

`feedback.spec.ts`、`feedback-panel-keep.spec.ts` 跟上新面板：面板的键从 `note` 变成 `lines`；缺字的问题项从 `note` 变成 `text`；长的一行按 Shift+Enter 后是第二行文本区而不是同一个文本区里换行；挂了行首存下的记录多 `lines`；旧形状打开时点出的 node 在 `old nodes` 一行、不再是亮着的 node 按钮。`annotateHelpers.ts` 的路由兜底多容一种页面关闭时的报错（`Fetch response has been disposed`）。

## 再合进调度分支（f8901f3）后重跑

票 04 合回后调度分支前进，再合一次（无冲突）后重跑：`uv run pytest -q tests/path2_web tests/scripts` 1300 过、2 跳过、1 败（同上 tbseg）；`npx vitest run` 142 文件 1941 例全过；`vue-tsc` 0 错误；e2e（同样 8089 / 5189 临时端口）`feedback`、`feedback-panel-keep`、`feedback-verdicts`、`feedback-lines`、`annotate-feature-definition` 五个 spec 共 18 例全过。端口随后改回原值、取消 skip-worktree。
