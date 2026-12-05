# 补认记下样本日、按形状或样本日认

Status: ready-for-agent
Progress: in-progress
Claimed: 2026-12-05 parallel-tickets ticket-28 @ worktree impl/28-add-by-sample-date
Blocked by: none

## Purpose

同一只股票上几个 app 什么都没认出的正样本，各说各的补认，互不显示、互不改动，会话也读得出每一份是哪个样本说的；把 node 从行首拿掉重挂后，原来那份补认照样认得回、点得掉。

## Source

- spec `.scratch/feedback-atom-concept/spec.md` 第 3 节「同一次形状同一 node 只存一份」「存什么」、「agent 默认」D18（2026-12-05 照 Q04 落实改写）。
- [Q04](../questions/Q04-refless-add-shared-across-samples.md)：用户 2026-12-05 选 A「按形状或样本日认」；问题文件「在决定什么」「可选路线 A」「证据」写了现象、复现和普查。
- 票 26（`issues/26-add-only-on-sample-none.md`，已合回 a4741b1）：补认现在只在正样本行首的 `none` 块上新补。

## Inherited Direction

- 共用执行边界全部（`ticket-breakdown.md`「各票共用的执行边界」）。
- **认法照 spec 新条文，前后端是同一条**：两边都有基准 event 起止且共用 K 线（同一次形状，Q02 定的，照旧），或块所在的这一处就是补认记下的样本日，满足一条就算；「两边都没有基准 event 起止也算」那一条拿掉。前端 `annotate/headCuts.ts` 与后端 `path2_web/annotation/heads.py` 必须同一结果。防的是：页面上显示的补认和会话摘要读到的不是同一份。
- **记样本日，不记样本编号**：编号带机器名，样本删了重建会换号；日期在两台机器上都一样（Q04「推荐理由」）。
- **存储只加一个可选键**：键名 `sample_date`，只跟补认一起出现，日期不晚于训练段末日；存储认「是不是同一份」的规矩（只比用户那段）不变；旧形状的记录照旧收（spec 第 0 节红线：旧形状的存储规则不收紧）。真标注里切法记录 0 份（Q04 普查），不需要迁移。
- **悬停说明中英两版**照 `.claude/rules/ui-tip-bilingual.md`（如有改到）。

## What to build

- 前端：
  - 正样本 note 行首上新补一份补认时，记下这张正样本的样本日（`stores/lineDraft.ts`、`stores/sampleNote.ts` 一带）。
  - 补认对回块的认法改成上面那两条（`annotate/headCuts.ts` 的 `sameRef`、`sameAdd`、`blockHasCut` 一带）；块要知道自己所在的这一处是哪一天（正样本的这一处就是样本日那一天）。
- 后端：
  - 存储（`path2_web/annotation/store.py`）：切法记录的形状校验收 `sample_date`（只在补认上、日期合法、不晚于训练段末日）；前端 `annotate/model.ts` 的记录类型同步。
  - `heads.py` 的 `block_hits_cut`（及 `block_cuts`）改认法；调用处带上这一行所在的地方（`revision.py` 会话摘要「逐行的行首」「切法记录」一带、`changes.py`）。
- 两边模块说明里「两边都没有 ref 也算」的句子照新认法改。
- 文字：旧 spec `.scratch/annotation-path2/spec.md` 6.13「否认、补认」那一条（现在写着「两边都没有 `ref` 也算」）、说明书 `.scratch/annotation-path2/manual.md` 里的同一句，照新认法改；新文字列进完成记录。

## Scope and exclusions

- 不改拨过、认可、否认那一份的认法（Q01 定的），不改补认在哪里出现（票 26 定的）。
- 不做「一份补认挂几个样本日」（Q04 路线 A「代价与后果」：以后 app 完全没认出的地方常有成对的正样本时再考虑）。
- 不动 `docs/research/` 与已关闭的票里的历史文字。

## Acceptance criteria

单测与 e2e 都在临时后端加临时标注目录上：

- 同一只股票、同一个 app，两张正样本，app 在两天都没有 hit 也没有候选：第一张挂 `step`、`add`、拖一段、存；第二张挂 `step`，块上 `add` 不亮、不带第一张的日期；第二张自己补一份不相交的日子能存；两份各自显示在自己的样本上（Q04「证据」里票 26 执行者的复现改成这一例的期望）。
- 拿掉重挂：一张正样本补认后存下，把 `step` 从行首拿掉再挂上，块按当前版重取（让当前版在这里认出形状、块带上基准 event 起止），这份补认仍在这个样本上显示、点得掉。
- 同一次形状（两边都有基准 event 起止且共用 K 线）的两张正样本照旧共用一份补认（Q02 的行为不变）。
- 后端：`block_hits_cut` 对上面三种情形与前端结果一致（单测各一例）；存储收带 `sample_date` 的补认、拒不在补认上的 `sample_date` 与格式不对的日期，不带 `sample_date` 的旧形状补认照旧收。
- `git grep -n -E '两边都没有 ?(ref|基准 event 起止)?也算' -- path2_web path2_web_ui/src .scratch/annotation-path2` 为空。
- 前端构建（`npm run build`，含类型检查）通过；前端、后端单测全过；e2e 比基线没有新增失败；全量 `run_suite.py run` 只剩登记过的已知失败。
- 改动文件里 grep `docs/research` 为空。

## Validation responsibility

- 无。

## Comments

- 2026-12-05 调度会话：Q04 用户选 A 后由调度会话起草。人审：无，全部可机检（写自建议）。`Blocked by: none`；上游票 26 的 `未安排人审：`（`add` 悬停新文字顺不顺）与本票的认法无关，本票不建在它上面。不是任何票的前置。
