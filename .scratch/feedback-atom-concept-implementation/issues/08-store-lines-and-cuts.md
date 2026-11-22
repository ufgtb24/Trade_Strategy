# 标注存储接住新写法：`lines`、行级共享、切法记录

Status: ready-for-agent
Progress: in-progress
Blocked by: none
Claimed: 2026-11-22 parallel-tickets ticket-08 @ worktree impl/08-store-lines-and-cuts

## Purpose

新写法（一行一行的原话、行首、原子、共享的一行、切法记录）存得进、读得出、坏的拦得住，旧标注一点不变——界面和会话两边都在这一份格式上开工。

## Source

- [spec](../../feedback-atom-concept/spec.md)：第 5 节（「上一轮以来的变化」与「round 文件」两条除外，它们在 19）；第 3 节「同一次形状同一 node 只存一份」「存什么」「删反馈不删切法记录」；第 8 节盲看记录的 `lines` 创建后不能改；第 0 节「旧形状的存储规则不收紧」「后端只做投影」；「agent 默认」D8、D9、D10、D18、D19（否认也存成一份切法记录）；Testing Decisions 第 1 条。
- 前作：加反馈那次的连带改动（`.scratch/annotation-path2-implementation/issues/02-annotation-store.md` 及之后反馈相关的票），照它们的做法。

## Inherited Direction

- 共用执行边界全部。
- **只加可选键和一种新记录，全部登记进存储的可选字段表**（现在多一个键就整批拒收）。
- **旧形状不收紧**：一段 note + 点出的 node + 整段共享的 issue、带 `answer` 的反馈照旧存、照旧读。防的是：读批次文件和保存用同一个校验，收紧后含旧形状的批次文件整个读不出。
- **原话存成字串与原子交替的列表，不存字符偏移**。防的是：JS 按 UTF-16、Python 按字符数，遇到生僻字、emoji 位置对不上。
- **`note`、`nodes` 由 `lines` 派生**：前端写，后端按同一规则重算比对，对不上整批拒收。
- **共享的校验挪到行一级**：同一共享标识的各行原话（连同原子）必须相同，否则 `issue_diverged`；行首不属于共享内容；顶层 `issue` 只给旧形状。
- **校验只查形状**（日期格式、起 ≤ 止 ≤ 训练段末日、node 名非空、原话元素只有两种），不认事件类型。
- **切法记录的身份**（D18）：同一只股票、同一个 app、同一个 node 上，用户那段（动过的头取用户的，没动的头取见到的段）共用至少一根 K 线就是同一份；只比日期、不随 app 版本变；第二份相交的拒收。否认带起止拒；补认不绑事件组、可带日期；日期一律绝对日期、不晚于训练段末日。删反馈不删切法记录。防的是：同一句切法存成互相矛盾的两份，要会话去问。
- **加一种记录的连带改动照加反馈那次**：按 kind 分桶、编号字母、重放结果挂在各自股票下（这只股票没有时不出这个键）、前端乐观重放同步改。kind 名、编号字母、原因码照 D9 默认；字段名照 D8、D10 默认。这些是别的票都要读的约定，本票合回后再改要走问题文件。
- 盲看记录（反馈那种记录、来源不是 `picked` 的）的 `lines` 创建后和 `answer`、`note` 一样不能改、不能删。

## What to build

- `path2_web/annotation/store.py`：反馈、正样本、盲看记录的 `lines`；行级共享；新的切法记录 kind 及其校验与重放。
- 前端：类型与乐观重放跟上（`path2_web_ui/src/stores/annotation.ts` 一带），存回的格式往返一致。

## Scope and exclusions

- 不做面板、行首交互（09 起）；不改判法（13）；不改摘要、变化求差、round 文件（19）。

## Acceptance criteria

- Testing Decisions 第 1 条所列每一项各有一例测试（`tests/path2_web/test_annotation_store.py`、`test_annotation_api.py`），坏的拦住、正常的放过两面都测；其中旧标注文件 golden 重放逐键不变。
- 前端乐观重放：新 kind 与 `lines` 的单测，和后端重放同一批的结果逐键相同。
- 「上线时同步改」：旧 spec 6.13「记录」加 `lines` 与切法记录，新文字列进完成记录。
- 后端、前端单测全过；改动文件里 grep `docs/research` 为空。
- 无人审：全部可机检。

## Validation responsibility

- `AF-V8`：本票是家（身份规矩在存储里守），不收口，状态保持未验证。
  - 前置：照 AF-V8「验之前」，其余全部。
  - 验得了靠：本票「用户那段相交的第二份被拒」那组测试；10、14 里「两处块显示的是同一份」的 e2e。
  - 怎么判：照 AF-V8「怎么判」。谁验：第一份盖住两组以上、或在两条反馈里都挂到的切法记录出现时，由那一轮会话验。

## Comments

- 人审行写自拆分时的建议，用户 2026-11-22 批准拆分时一并认可。
