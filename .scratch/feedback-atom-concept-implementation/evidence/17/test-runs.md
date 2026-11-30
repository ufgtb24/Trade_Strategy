# 票 17 测试记录

代码版本：开工基线 ace93f77（调度分支 annotation-path2 上本票认领那一提交）；改后测到 4bb14758（审查处理之后的最后一处代码改动），全量另在合进调度分支后的 c57af7ad 上跑过。worktree 自己的 `.venv`（`uv sync`）、前端 `npm ci`。e2e 跑前按调度要求把本 worktree 的 `configs/path2_web.yaml` 端口临时改成后端 8097、前端 5197（`git update-index --skip-worktree`，不提交），基线与改后在同样设置下跑；5197 上的 vite 由本 worktree 的 playwright 起（开跑前 8097 / 5197 都空着，开跑后核过监听 5197 的进程工作目录是本 worktree 的 `path2_web_ui`）；全量前改回 8001 / 5171 并取消 skip-worktree。e2e 一律临时后端加临时标注目录，没碰 `annotations/`，没用 playwright 碰用户开着的标注工具。跑 e2e 期间没改源码。

## 结果

| 命令 | 开工前基线（ace93f77） | 改后 |
|---|---|---|
| e2e 10 个现有 spec（`--workers=1`）：feedback、feedback-verdicts、feedback-hints、feedback-lines、feedback-atoms、feedback-panel-keep、feedback-cuts、feedback-deny-add、shift-copy-dates、annotate-samples | 39 例：38 过、1 失败——`feedback.spec.ts:640`（拖竖带边时光标应为 `ew-resize`，实为 `crosshair`；票 15、16 记过的偶发） | ad96c903 上同 10 个 spec 加新的 `feedback-groups.spec.ts` 共 42 例：41 过、1 失败，失败的仍是同一处光标（行号因文件头注释多两行变成 `:641`，断言行 906，同一句）。没有新增失败 |
| 新 e2e `feedback-groups.spec.ts`（3 例） | — | 5b4ad4c5 上第一次整跑即 3 例全过；ad96c903 上随上面那批再过一次；审查处理后（4bb14758）与 `feedback.spec.ts` 一起重跑：13 例 12 过，失败的只有上面那处光标 |
| `npx vue-tsc --noEmit` | — | 0 错误（fa6fadad、4bb14758） |
| 相关测试 `python3 ~/.claude/skills/test-suite/scripts/select_tests.py --run` | — | 挑中 `cmd:vitest`（整套前端单测，2404 例里的前端部分），`unseen: path2_web/GLOSSARY.md`（没有测试读它，grep 核过）。ad96c903、4bb14758 上各跑一次：`final: ok=1` |
| 全量 `python3 ~/.claude/skills/test-suite/scripts/run_suite.py run`（端口已改回） | — | 4bb14758：`final: known=3 ok=206`，2404 例全跑完（complete=true）。拿锁合回时调度分支多了一个只改 `tests/path2/test_first_passage.py` 的提交 96e186e4，合进来（c57af7ad）后重跑：`final: known=3 ok=206`，2404 例全跑完。两次失败的都只有清单里登记过的已知失败（throwback_v4 四例、test_self_contained、test_serialize_tbseg） |
| 改动文件新加的行里 grep `docs/research` | — | 只出现在本目录两份审查报告转述「grep 为空」的句子里；代码、测试、词表、说明书新加的行里没有。旧 spec 里原有的 12 处不是本票加的 |

## 因行为有意改变而改的现有断言

- `e2e/feedback.spec.ts`「长 note 与 node……」那一例：那条反馈有两行原话、都没有原子、都不共享，现在按行成两组（组名 `<编号>/1`、`<编号>/2`），这一处在两组里各有一行。原来断言组头写点出的 node（`[nodeName, nodeName2]`、点掉后 `none`），改成：两组、组头写 `line` 与各自那一行的字、组头不写行首挂的 node；点掉 node 后照旧两组。卡片定位从「编号对上的那一行」改成「第 1 组里编号对上的那一行」（一处有两行时 playwright 严格模式会报错）。
- `tests/annotate.feedback.spec.ts`：原来测 `sortIssueGroups` 的那一例改测 `sortFeedbackGroups`，例子都是旧形状，组名与次序和原来一样，另核组上带 note 与点出的 node。`sortIssueGroups` 删了（侧栏不再用它）。

## 新 e2e `feedback-groups.spec.ts`

预置经后端保存接口写（和页面同一个校验），都在 CRNC 上、一行一行写的：951（第 1 个买点日）两行各一个原子「持续放量」（挂 step）、「回吐过半」；952（第 2 个买点日）「平台上【持续放量】」挂 plateau；953（第一个买点日往前 30 根的一天，不是买点日）「【回吐过半】」；954、955（第 3、4 个买点日）共享 `i-e2e-70` 的一行「阶跃太短」，没有原子（954 挂 step）。

1. 组头：三组 `atom:持续放量`（951、952）、`atom:回吐过半`（951、953）、`i-e2e-70`（954、955）；原子组写 `atom` 与原子的字、按行成的组写 `line` 与那一行的字、都不写行首挂的 node；每组三个计数和组里各处的状态逐个对得上；951 朱红、在两组里都排第一、都算进 `matched`（`atom:持续放量` 是 `places 2 matched 2 unjudged 0`）。截图 `feedback-groups-sidebar.png`（审查处理后那一遍）。
2. 点行跳 compare：从 AAPL 的 annotate 打开侧栏 feedback 页，点 `atom:回吐过半` 组里 953 那一行：切进 compare、打开 CRNC、选中 953、当前日竖线停在它的起点、那一行加框、不开面板。
3. 组内「各处一起改」：在 `i-e2e-70` 组里点 954 的 `edit`，面板打开的是 954；行末打「了」（没有提示弹出），Enter 出 `shared by 2 places`，点 `all`；刷新后 954、955 那一行都是「阶跃太短了」，954 的行首照旧挂 step，955 除了字一样不变，两条的 note 照 lines 重算；侧栏还是一组、组头的字跟着变。

## 单测与组件测试（vitest）

- `tests/annotate.feedback-groups.spec.ts`（新，9 例）：一处两个原子进两组（按出现先后）；同一个原子用两次只算一处、有原子的行不再按行成组；没有原子的行：共享的按共享标识、不共享的按「编号/第几行」、只挂行首没写字的也算；旧反馈按旧 issue（组名 issue 值或编号，带 note 与 node），`lines` 为空按旧形状；和会话侧 `tests/path2_web/test_annotation_heads.py` 同一个例子分出同样的组；同一原子挂在不同 node、不同日期范围上仍是一组、字不同的分两组；一处红着两组都算进 matched、还没评分开数、状态没取到不算；组的次序（有朱红的组在前，一处在两组里两组都靠它排前）、不改入参；`sharedPlaces`（旧形状数 issue、一行一行写的数共享得最多的那一行、原子相同不算共享）。
- `tests/components.feedback-page.spec.ts` 新加一例：按原子分组后组名与处数、原子组一行写 `atom` 与原子的字、按行成的组写 `line` 与那一行的字、没写字的一行写灰字 `none`、旧形状照旧写 node 不写种类标记；悬停文字；还红着的一处两组都算；一处在两组里时两行都加框。
