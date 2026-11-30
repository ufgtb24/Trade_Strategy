# 否认、补认、买点 node 与见到的段的退路

Status: ready-for-agent
Progress: in-progress
Claimed: 2026-11-26 parallel-tickets ticket-11 @ worktree impl/11-deny-add-seen-fallback
Blocked by: 10

## Purpose

「这里根本不该有」「这里该有一个、还该有另一次」都能在行首说出来而不必写进原话；当前版已经不买的地方，你仍找得到要拨的那一段。

## Source

- [spec](../../feedback-atom-concept/spec.md)：第 2 节「认可、否认、补认」里的否认与补认、「几种 node」里的 `none` 与在图上拖一段设日期、「买点 node 只能挂、不能拨」、「这一处当前版已不买时」；第 3 节「存什么」里否认标记与补认；第 5 节块字段「见到的段是哪一样来的」；「agent 默认」D5；Testing Decisions 第 6 条 `deny`、`add`。
- 决定票：[票 03](../../feedback-atom-concept/issues/03-atom-feedback-scope.md)、[票 08](../../feedback-atom-concept/issues/08-cut-statement-scope.md)。

## Inherited Direction

- 共用执行边界全部。
- **否认只有「这里根本不该有」一种意思**；想说「不该单独算一次、该并进前一次」时拨前一次那块的头盖过它，悬停写明。防的是：一个手势两种意思要会话猜。
- **补认可以带日期，也用来说「还该有另一次」**；这一处没有这个 node 的事件时块上写 `none`，在图上拖一段设日期。防的是：app 漏掉的那一次说不出来。三种都存进切法记录（08）。
- **买点 node 只能挂、不能拨**，悬停指向正样本：「该在这几天买」放正样本。防的是：同一句「该在这几天买」存成两份。买点 node 取 `eval_meta`。
- **当前版已不买时，行首见到的段依次退到**：① 这一处没成买点的候选（买点 node 的事件日期落在这一处范围里、它所属复合事件里这个 node 的事件；带边的 app 取不到时跳过）；② 写反馈那一版存下的段，块上标 `old`（旧反馈只有基准 node 有，取存下的基准 event 起止）；③ 空白，自己设日期。块记下见到的段从哪一样来（`hit` / `candidate` / `old`）。防的是：你找不到要拨的那一段。
- 退路是 09 那份块字段取法的一部分：扩进同一个纯函数和同一份例子文件，22 共用。

## What to build

- `deny`、`add`、`none` 与拖一段设日期；买点 node 只挂不拨、悬停指向正样本。
- 见到的段的三级退路与来源记录。

## Scope and exclusions

- 不做现象时段（12）与横杠（14）；会话怎么读否认、补认在 20。

## Acceptance criteria

- e2e（临时后端加临时标注目录）：`deny` 存成带否认标记、不带起止的切法记录；`add` 带日期与不带日期各一例；`none` 块上拖一段设日期；买点 node 拨不动、悬停文字指向正样本。
- 退路：构造当前版不买、有候选 → 取候选；候选取不到 → `old`；都没有 → 空白可设，各一例；存下的来源与显示一致。例子文件扩上这几例，前端单测逐例通过。
- 「上线时同步改」分给本票的条目改好：旧 spec 6.13「node 按钮」里否认、补认、退路的部分；说明书「反馈」一节 `deny` / `add` 的用法。旧 spec 改后的新文字列进完成记录。
- 新上的固定文字（D5）列进完成记录给你过目。
- 前端、后端单测全过，e2e 比基线没有新增失败；改动文件里 grep `docs/research` 为空。
- `未安排人审：否认、补认、退路用起来清不清楚；原因：存下的记录由测试核对，界面不对只改界面、存下的东西不用重做`

## Validation responsibility

- `AF-V7`：本票是家（退路顺序），不收口，状态保持未验证。
  - 前置：照 AF-V7「验之前」，其余全部。
  - 验得了靠：本票退路那组测试（三级退路与来源记录）；19 的摘要写明见到的段来自哪一样。
  - 怎么判：照 AF-V7「怎么判」。谁验：第一次重开当前版已不买的反馈并拨行首时，由那一轮会话验。
- `AF-V10`：本票是家（买点 node 只挂），不收口，状态保持未验证。
  - 前置：照 AF-V10「验之前」，new_step 上全部。
  - 验得了靠：本票「买点 node 拨不动、悬停指向正样本」那条 e2e；20 写进 skill 的读法。
  - 怎么判：照 AF-V10「怎么判」。谁验：第一个买点是多日窗口的 app（如 bb_v1、bottom_burst）进入 annotation-round 时。
- `AF-V12`：参与（否认的界面约定）；家在 20。

## Comments

- 人审行写自拆分时的建议，用户 2026-11-22 批准拆分时一并认可。
- 暂停 2026-11-26（parallel-tickets，暂停实施）：强制停止，worktree 可能有未提交的改动；恢复：按「接手与恢复」核对后继续。停时的现场：worktree `impl/11-deny-add-seen-fallback` 没有本票提交、没有未提交改动，执行者正在端口 5191 上跑改代码前的 e2e 基线（playwright 与 vite 进程停时还在，会随这次测试跑完自己结束）；恢复时先确认这些进程已结束，再重跑基线。
- 恢复 2026-11-30（parallel-tickets）：ticket-11 继续
- 暂停 2026-11-30（parallel-tickets，等用户）：Q02（补认怎么对回行首的块）open、挡合回。代码、单测、e2e、旧 spec 与说明书、独立审查都已提交，分支头 afc9281，没有未提交改动；worktree 的 `configs/path2_web.yaml` 端口仍是 8091 / 5191（skip-worktree，没改回），没有留下进程。恢复：Q02 定了以后，照 worktree 里 `.scratch/feedback-atom-concept-implementation/evidence/11/pending.md` 做——先按答案改（定 A 多做四样，定 B 撤掉按形状认），再合调度分支、全量、改回端口、写完成记录、合回。
- 放行 2026-11-30（parallel-tickets）：Q02
- 恢复 2026-11-30（parallel-tickets）：ticket-11 继续（Q02 定 A）
