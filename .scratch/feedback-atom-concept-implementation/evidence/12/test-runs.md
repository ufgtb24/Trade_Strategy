# 票 12 测试记录

代码版本：开工基线 e1c6a3fa（调度分支 annotation-path2 上本票认领那一提交）；审查处理在 08b4f77b；合回前核出 `to stretch` 之后拿掉 node 会漏删切法记录，1b9c677f 修掉（这是最后一处源码改动），全量在它上面重跑。worktree 自己的 `.venv`（`uv sync`）、前端 `npm ci`。e2e 跑前按调度要求把本 worktree 的 `configs/path2_web.yaml` 端口临时改成后端 8092、前端 5192（`git update-index --skip-worktree`，不提交），基线与改后在同样设置下跑；开跑前 8092 / 5192 都空着，开跑后核过监听 5192 的 vite 进程工作目录是本 worktree 的 `path2_web_ui`；全量前改回 8001 / 5171 并取消 skip-worktree。e2e 一律临时后端加临时标注目录，没碰 `annotations/`，没用 playwright 碰用户开着的标注工具。

## 结果

| 命令 | 开工前基线（e1c6a3fa） | 改后 |
|---|---|---|
| e2e 13 个现有 spec（`--workers=1`）：feedback、feedback-verdicts、feedback-hints、feedback-lines、feedback-atoms、feedback-panel-keep、feedback-cuts、feedback-deny-add、shift-copy-dates、annotate-samples、feedback-groups、sample-note、columns | 54 例：52 过、2 失败——`columns.spec.ts:428`（scan 档扫描列表要真后端 8092，`ECONNREFUSED ::1:8092`，环境性）、`feedback.spec.ts:641`（前几张票记过的偶发） | 加上新的 `feedback-stretch.spec.ts` 共 58 例。1f6b85dc 上：56 过、2 失败——`columns.spec.ts:428`（同上）、`feedback.spec.ts:1302`（nodes 一行多了 `+stretch` 按钮，断言「只有 node 按钮」；行为有意改变，改了断言，见下）。审查处理后 08b4f77b 上：57 过，只有 `columns.spec.ts:428` 同一处环境性失败。没有新增失败 |
| 新 e2e `feedback-stretch.spec.ts`（4 例） | — | 写定以后每一遍全过（1f6b85dc 前单独跑 4 遍、08b4f77b 随上面那批再跑一遍） |
| 前端单测 `VITE_API_BASE=http://127.0.0.1:9 npx vitest run` | — | 08b4f77b：157 个文件 2165 例全过 |
| `npx vue-tsc --noEmit` | — | 0 错误（每一步提交前都跑过，最后在 08b4f77b） |
| 相关测试 `python3 ~/.claude/skills/test-suite/scripts/select_tests.py --run` | — | 1f6b85dc、0082d8bc 上各跑一次：挑中 `cmd:vitest`（整套前端单测），`unseen` 为 0，`final: ok=1` |
| 1b9c677f 上（改了共用的 `stores/lineDraft.ts`）重跑 e2e：feedback-stretch、feedback-cuts、feedback-deny-add、sample-note | — | 20 例全过 |
| 1b9c677f 上前端单测 | — | 157 个文件 2167 例全过；`select_tests.py --run` 挑中 `cmd:vitest`，`final: ok=1` |
| 全量 `python3 ~/.claude/skills/test-suite/scripts/run_suite.py run`（端口已改回；调度分支自 e1c6a3fa 起没前进，合进来是 already up to date） | — | 0082d8bc 与 1b9c677f 上各跑一次：都是 `final: known=3 ok=207`，2405 例全跑完（complete=true）。失败的只有清单里登记过的已知失败（throwback_v4 四例、test_self_contained、test_serialize_tbseg） |
| 改动文件新加的行里 grep `docs/research` | — | 代码、测试、说明书、旧 spec 新加的行里 0 处；只有本目录两份审查报告的原文里作为话题出现。旧 spec 里原有的 12 处不是本票加的 |

## 因行为有意改变而改的现有断言

- `tests/annotate.draft-lines.spec.ts`「挑来的那一行不带挑来那一处的现象时段」：现象时段从行的 `base` 挪到行自己的 `stretch` 上，这一例的草稿行改由 `fromStored` 造出（原来直接写 `{ base: { stretch } }`），断言不变。
- `tests/stores.sample-note.spec.ts`「补认在等你拖一段时……」：等你拖一段的状态多了种类（补认 / 现象时段），`awaiting` 期望值从 `{ node, ref }` 改成 `{ kind: 'add', node, ref }`。
- `tests/components/FeedbackPanel.spec.ts` 三处：面板按钮多了 `+stretch`；有事件的块上的按钮多了 `dates`（`['dates', 'deny', 'add']`）；没有事件的块的文字多了 `dates`（`stepnonedatesadd`）。
- `e2e/feedback.spec.ts:1316`：nodes 一行的按钮从「只有 node 按钮」改成「node 按钮与 `+stretch`」。

## 新测试

- `e2e/feedback-stretch.spec.ts`（临时后端加临时标注目录，new_step + 手写 mapping，CRNC；日子从页面现算结果里现挑两族带阶跃的买点日）：
  1. `+stretch` 后拖两根之隔的一段（这一行还空着，挂在这一行；不平移、没有关旧开新）、光标落进那一行；Shift+Enter 另起一行再 `+stretch`、点一根（起止同一天、块上只写一个日子）；第三行拖一段再点 `to_day`（块上写 `MM-DD→`）；面板开着时主图顶上那一层画着三段；存下 `[{start,end}, {start=end}, {start, to_day: true}]`、`note` 是三行连起来；刷新后重开面板三段原样，关面板、选中这条反馈时主图顶上画着存下的三段（到当天的画到范围末日）。截图 `feedback-stretch-panel.png`、`feedback-stretch-main.png`；
  2. 点 `+stretch` 后 Esc：面板还开着、不再等、没有现象时段块、Esc 那一层清空；再按 Esc 关面板；
  3. `to stretch`：没拨过的块没有它；拨 step 终点存下切法记录；重开点 `to stretch`（悬停写撤回会对各处），这一行的现象时段 = 起点 app 那天、终点拨过的那天，块的终点回到 `app`、`to stretch` 消失、行首悬停写 D7；存后 step 的切法记录没了，反馈的这一行只多了 `stretch`。截图 `feedback-stretch-head.png`；
  4. `dates`：拨过 step 存下；重开点 `dates`，块上 `data-show=false`、日期不画、悬停写切法还在；存后整条记录除块上的 `show` 外逐键不变、切法记录逐键不变；再展开存一次，与最初逐键相同。截图 `feedback-dates-hidden.png`。
- `tests/stores.feedback-stretch.spec.ts`（18 例）：挂到当前空行 / 写了字另起一行 / 只挂了 node 的行同挂；点一根 = 一天；等着时再点不等、挂着时再点拿掉；越过训练段末日不收、终点截到末日；Esc 只退出等待、什么都不留、再按关面板；提示、等拖、面板三层时 Esc 依次退；重拖时 Esc 照旧、行数变了不再等；重拖保留到当天；`to_day` 存成起点加 to_day、关掉回到拖出的终点、已存的再关掉取范围末日；`to stretch` 搬用户那段并在存时删掉已有那份、搬完再把 node 从行首拿掉照样删掉（1b9c677f 修的那一处）、搬完在同一块上再拨照常是拨过的那份、认可过的也能搬、这一行已有现象时段时灰着不动、否认与买点 node 没有；`dates` 只多 `show: false`、不写切法记录、再展开与原来一样。
- `tests/annotate.draft-lines.spec.ts` 新加 4 例（挂到哪一行、改与拿掉、另起一行时留在前一行、和存储格式互转）；`tests/render.stretch-bars.spec.ts` 3 例（要画的几段、错行与丢掉、字放不下退成行号）；`tests/stores.sample-note.spec.ts` 加一句：正样本拨过也没有 `to stretch`，点了不挂现象时段。
