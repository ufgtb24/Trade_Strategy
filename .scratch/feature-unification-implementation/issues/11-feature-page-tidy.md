# 特征页收拾：删空着的特征、按用在哪分段

Status: ready-for-agent
Progress: in-progress
Blocked by: 10
Claimed: 2026-12-06 parallel-tickets ticket-11 @ worktree impl/11-feature-page-tidy

## Purpose

每标一个新说法就多一条特征记录之后，特征页不能越积越乱：标错的能删掉，认真画过框的和只在原话里说过的分得开。

## Source

- spec `.scratch/feature-unification/spec.md`：第 5 节「空着的特征可以删」；第 8 节「特征页」；D2、D15、D17；第 13 节动作表「标错了一个说法」「`all to text` 之后删掉空着的特征，再标同样的字」「删一个有框或有定义的特征」三行；Testing Decisions 测试接缝第 2 项「删特征」。

## Inherited Direction

- 共用执行边界全部（`../ticket-breakdown.md`「各票共用的执行边界」）。
- **只有空着的能删**：没有框、没当过属性、没有定义、没有主动引用、没对到 node。防的是：标错一次就永久留一条记录；也防删掉还在用的东西。
- **「delete」只指这个动作**，不指 `all to text`。
- **空着的特征不自动删、不弹提示**（D15）。
- 删除的拦法不能写成「存储里删掉的特征不许还有引用」一刀切：被并掉的特征在盲看标记里还留着写它名字的主动引用是合法的（票 16）。拦在哪一层由执行者定，写进完成记录。
- D2 是 `owned`：特征页会多出只有名字的特征，这件事票 09 合回前已告诉用户；分段排法本身可按用起来的情况调。

## What to build

- 特征页上空着的特征带 `delete`；点了删掉这条记录，可撤（D17：和 `all to text`、改名共用「最近一次」）。
- 不空的特征没有 `delete`，或点不了并在悬停里写明还用在哪。
- 特征页按用在哪分段：有框或属性的、只在原话里引用的、空着的；空着的排最后（D2）。
- 文字（随本票改）：`.scratch/annotation-path2/spec.md` 里说特征页的各节加上删空着的特征。

## Scope and exclusions

- 自动匹配开关的显示已在票 10；改名在票 15；带主动引用的合并与拆回在票 16。
- 不做自动清理、不做批量删。

## Acceptance criteria

都在临时后端加临时标注目录上验：

- 空着的特征能删，删后特征页、提示里都没有它；撤销后原样回来。
- 有框、当过属性、有定义、有主动引用、对到 node 的特征各一例，都删不了。
- 对一个特征 `all to text`、删掉它、再标同样的字并保存：建的是一条新特征，自动匹配开着。
- 分段排法对：三类各有一例时各在各的段，空着的在最后。
- 新上的固定文字与悬停中英两版列进完成记录。
- 前端构建（`npm run build`，含类型检查）通过；相关单测、e2e 比基线没有新增失败；合回前全量只剩登记过的已知失败；改动文件里 grep `docs/research` 为空。
- 未安排人审：分段排法顺不顺眼；原因：存下的东西由测试核对，界面不对只改界面；截图与新文字列进完成记录。

## Validation responsibility

- 无。

## Comments

- 人审行写自建议，用户 2026-12-06 批准拆分时认可。
- 待决 2026-12-06（parallel-tickets，question-Q01）：见 [Q01](../questions/Q01-merge-record-storage.md)
- 2026-12-06 question-Q01：照 Q01 批准的修订措辞改写（去掉重名两条的并排与合并入口：标题、Purpose、Source、继承方向、What to build、文字清单、验收）。
- 放行 2026-12-06（parallel-tickets）：Q01
