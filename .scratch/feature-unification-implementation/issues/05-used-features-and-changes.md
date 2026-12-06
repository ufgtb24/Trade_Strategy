# 这个 pattern 用到哪些特征：必读范围、还没对到 node 的特征、上一轮以来的变化

Status: ready-for-agent
Progress: in-progress
Claimed: 2026-12-06 parallel-tickets ticket-05 @ worktree impl/05-used-features-and-changes
Blocked by: 04

## Purpose

让会话每轮只必读这个 pattern 用得上的特征，不会因为一句抱怨就去给它造 node，并且看得见上一轮以来用户退了哪些、改了哪个名字。

## Source

- spec `.scratch/feature-unification/spec.md`：第 10 节全节；第 3 节末「上一轮以来的变化」；第 11 节 R13、R14、R16（四项核对的来源）、R17；D24、D25、D29；Testing Decisions 测试接缝第 3 项「还没对到 node 的特征」「用到的算法」「变化求差」「四项核对」四条。

## Inherited Direction

- 共用执行边界全部（`../ticket-breakdown.md`「各票共用的执行边界」）。
- **「用到」是按此刻用在哪现算的，不存在特征上**。防的是：存下的作用域会过期、比关系粗；标成专用后第二个 pattern 看不到它，用户另起一个同义的名字。
- **两张清单不重复记**（用户原话「不重复记，用到样本那边就自动进」）：只在 feedback 里用到的特征由「每一句都有去处」管，不进「还没对到 node 的特征」。防的是：抱怨里提到的东西被当成 app 必须认出来的一段，会话给每句抱怨造一个 node。
- **依据不能是「是不是偏差说法」**：特征不再有这种身份，只看此刻用在哪。
- 认引用只用票 01 的规则；主动引用和自动匹配都算用到，退出的不算。
- D24 里 sample 来源对齐的方向标着「待验证 · 用户」：照原值做，在完成记录里列出，第一个 negative sample 出现时问。

## What to build

- 「特征 F 在 pattern P 里用到」的算法：P 的 mapping、P 的 pattern 定义、P 的 sample 的框与属性、P 的 sample 原话、P 的 feedback 五个来源。
- 摘要每轮带出用到的那些特征（连同定义），其余的会话用到才读（R14）。
- 「还没对到 node 的特征」的来源改成：sample 的框和属性里有的、positive sample 的原话里说到的、pattern 定义里用到的、mapping 写了的（R13）。
- 四项核对第 ①② 项的来源加上别的特征的定义、不认自己（R16、D24）。
- 回头看的触发改成「一个特征的定义里写到另一个有定义的特征，到第 2 处」（R17、D25）。
- 「上一轮以来的变化」多比：退出的增删、特征上自动匹配开关的变化、pattern 定义里引用的增删、特征的补建与删除；一次改名带出的各处原话改动归成一项，补建的只有名字的特征归成一项（D29）。
- 文字（随本票改）：`.claude/skills/annotation-round/` 里 `SKILL.md` 第 2、3 步、`references/checklist.md`、`references/market-behavior.md` 第 5、6 节的对应句；`.scratch/annotation-path2/spec.md` 6.14 第 3 步；`.scratch/feedback-atom-concept/spec.md` 第 5 节「上一轮以来的变化」、agent 默认 D33 那一句。

## Scope and exclusions

- 不改摘要按特征分组那一节（票 04）；不改处理清单与检查（票 06）。
- 改名、退出、补建这些动作本身在页面票里；本票只管读出变化，用构造的批次测。

## Acceptance criteria

- 五个来源各一例算成用到；只有退出的一处时不算用到。
- 只在 feedback 里用到的特征不进「还没对到 node 的特征」；给它加一个属性，或写进 pattern 定义，或写进 positive sample 的原话之后，它进。
- 在现有标注的拷贝上（补好特征记录后），那一节比今天多出的特征和 spec 第 10 节说的对得上（spec 说「稳定」「放量」会进，先重数）。
- 变化求差：构造一批改名（特征记录的名字加几处主动引用的字），报成一项「哪个特征从什么改成什么、换了几处」，不逐条报成原话改过；补建几条只有名字的特征报成一项；退出的增删、开关变化、pattern 定义里引用的增删各报得出。
- 四项核对第 ①② 项读到别的特征的定义、不认自己。
- 相关单测比基线没有新增失败；合回前全量只剩登记过的已知失败；改动文件里 grep `docs/research` 为空。
- 未安排人审：必读范围和那一节清单是不是你要的；原因：第一轮改版报告就是你看它的地方，按报告做的改动要你在两轮之间同意，之前没有要返工的步骤。

## Validation responsibility

- `FU-V10`：家是票 13，本票交付每轮定格时数得出「特征在原话里被复用了几处」的摘要。

## Comments

- 人审行写自建议，用户 2026-12-06 批准拆分时认可。
