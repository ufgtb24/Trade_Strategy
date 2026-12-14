# annotation-round 新骨架：一轮四步、红线、停下的时刻、交还那几句

Status: ready-for-agent
Progress: in-progress
Claimed: 2026-12-14 parallel-tickets ticket-02 @ worktree impl/02-new-skeleton
Blocked by: none

## Purpose

把 annotation-round 的主体换成 skill 主导的一轮：用户只看图说「这里该怎样」，其余 skill 自己走；每一步做什么、什么时候停下要他、交还时说什么都写清，后面的行为票各自往里填细则。

## Source

- spec `.scratch/skill-led-annotation/spec.md`：§0；§1 全节（1.1～1.6）；§3.1、§3.2、§3.5、§3.6；§4.1 中 skill 一侧（开轮说一共几道、大约多久）；§4.3（交还那几句、完整记录照旧落盘）；§4.7；§6.1；§6.2 中 SKILL.md、红线与 resume / pool / digest / between-rounds / checklist / report 的去留。
- D1、D5、D6、D7、D12、D31、D34；SL-V11（写下新 pattern 第一轮怎么看）。
- 采用表 `.scratch/skill-led-annotation/research/spec-adoption.md` 第一节第 3、7、15 行，第二节全部。

## Inherited Direction

- 共用执行边界全部。
- **读法规则照留**（§3.6）。防 E 类：读错他的意思。
- **红线照 §0 改写**：红线 4 去掉时机限制（D32）；红线 8 加上「他回『好』后合进他批准的工具修改」的例外；红线 10 改成挪出去（§5.1）；红线 1、2、3、7、9 用意照留。各条防什么照 §0 原文。
- **说不出防哪类错的规矩不搬**；删一条之前在三份旧 spec（`.scratch/annotation-path2/spec.md`、`.scratch/feedback-atom-concept/spec.md`、`.scratch/feature-unification/spec.md`）里 grep 它的说法，查到是用户定的照留用意（§6.1）。防：悄悄丢掉他定过的规矩。
- **用户定过、形式变了的规矩**照采用表第二节的去向写，不另起。
- **不再有处理清单与改版报告**（§1.2、§4.3）；对用户说的话里不出现内部步骤号与内部词。
- **只写接口**：骨架描述新流程要调的东西（命令、产物在哪、什么时候调），那些东西由后面的票做出来；本票不写代码。各行为票的说明文件在索引里先占位，写明由哪张票填。
- annotation-round 的 description 不在这里改（§9：上线时改，归 25）。

## What to build

- 新 SKILL.md，覆盖：
  - 一轮四步与次序，含「开着的轮」的范围（§1.2）；每条消息开头一句现在第几步、该谁做什么（§1.2、D2 的白话说法）。
  - 停下来要他的三种时刻，其余不停（§1.3，连同拦 / 放例子）。
  - 页面上自己标变成可选，每一步写明还能做什么、各适合什么情况（§1.4）。
  - 只做一件事的一轮的新形式（§1.5、D31）；还没有 app 的新 pattern（§1.6、D12），连同 SL-V11 怎么看。
  - 挑图（§3.1、D1）；题的写法（§3.2、D5）；改 app（§3.5）；读法规则（§3.6）。
  - 题不设上限、开轮说一共几道与大约多久（§4.1、D6）；交还那几句，完整记录照旧落盘（§4.3、D7）；会话定的数值上限（§4.7、D34）。
  - 重写后的红线。
- references：
  - `resume.md` 改成新流程的续跑（照磁盘状态判，防 P 类）；
  - `pool.md` 并进挑图；
  - `digest.md` 改成读齐输入（他自己标的改动、两轮之间已答的题）；
  - `between-rounds.md` 改成两轮之间的走法骨架（记他说的话、答题、报毛病；各处的细则由 08、12、16、19 填）；
  - 删 `checklist.md`、`report.md`；其中防 B、C、G 类的要求标明去处（题的结束检查在 15，交还那几句在本票）。
- references 索引：每份说明由哪张票写、管哪一步。

## Scope and exclusions

- 不改代码与代理定义；处理清单与改版报告的代码由 21 删。
- 账本、逐天、写定义、挂特征、「读成 X」、挪出去、修的运行与合并的细则不写（08～19 各写各的说明）。
- 照留的五份说明（reading-feedback、line-heads、market-behavior、writing-app、cutoff-chart）不动（22）。

## Acceptance criteria

- [ ] 新 SKILL.md 覆盖 Source 列的每一条，完成记录逐条写明在哪一节。
- [ ] 留下的每条规矩写明防 §6.1 表里哪一类；写不出的不留。
- [ ] 删掉的旧规矩：每条在三份旧 spec 里 grep 的结果列进完成记录；查到用户定的，写明用意落到新文字哪里。
- [ ] 采用表第二节每一行在新文字里找得到去向。
- [ ] 给用户的示例句与模板里没有内部词（D29 的口径）。
- [ ] skill 目录里找不到把处理清单、改版报告当现行步骤的说法；`checklist.md`、`report.md` 已删。
- [ ] skill 文字字数改前改后写进完成记录（D25 的数法）。
- [ ] 未安排人审：新流程读起来合不合他的口味；原因：他不读 skill 文字，规矩照 spec 写，上线后由 SL-V2 看他用得顺不顺。

## Validation responsibility

- 无收口；SL-V11 的看法写进 skill，收口在下一个新 pattern（票外）。

## Comments

- 2026-12-14 拆票：人审规划按 `docs/agents/review-planning.md` 写（未安排人审行由拆票时按推荐写）。
