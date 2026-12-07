# 逐处退出：`to text` 对自动匹配上的字也生效，退掉的看得出、能恢复

Status: ready-for-agent
Progress: in-progress
Claimed: 2026-12-06 parallel-tickets ticket-09 @ worktree impl/09-exit-one-place
Blocked by: 01, 02, 08

## Purpose

系统认错的一处、自己标错的一处都能退掉，而且退掉之后不会马上被认回去；页面上一眼分得出哪些是亲手标的、哪些是系统认上的、哪些退掉了。

## Source

- spec `.scratch/feature-unification/spec.md`：第 4 节 `to text` 一条；第 2 节「页面上三种状态看得出区别」；第 3 节（退出怎么存，票 02 已定形状）；D8；第 14 节整张表（本票合回前告知用）；第 16 节第 1、3、4、5 条；User Stories 14、21、22；第 13 节动作表「对一处自动匹配上的『放量』点 `to text`，再改它旁边的字」；`FU-V6`。

## Inherited Direction

- 共用执行边界全部（`../ticket-breakdown.md`「各票共用的执行边界」）。
- **沿用 `to text`，不另造按钮**；没标过、只是自动匹配上的字也用同一个 `to text`。
- **退掉的这一处从此不算，别处同样的字照认**；退掉的看得出、能恢复。防的是：去掉主动引用后留下的字和特征名一样，马上又被自动匹配认回去，等于没退。所以对主动引用点 `to text` 也留下一处退出。
- **退出随字移动**：改了它旁边的字之后仍然退着。
- **盲看标记创建后不能改**：盲看标记上的退出存在那段文字之外（记录上的 `note_exits`，票 02 的形状），原话（`note`、`lines`）和其余各键一个字不变；作答时点的退出也一样，创建那一刻就存进 `note_exits`（存储不收盲看标记行里的退出）。
- 不做：选一段更长的字来退（用户让撤掉的）。
- 三种状态的样子照 D8 起步：主动引用沿用今天原子的浅灰底，自动匹配沿用今天的画线，退出的另一种线型、点它能恢复成退出前的状态；文字一律黑色。
- **合回前先告知**（第 14 节是 `owned`）：见验收最后一条。

## What to build

- 原话编辑器（feedback 面板、sample 的 note、盲看作答共用）：光标挨着或落在一处主动引用或自动匹配上的字时 `to text` 可点；点了这一处变成退出，字和光标不动，记一步撤销。
- 退出的字用另一种线型标出；点它恢复成退出前的状态（原来是主动引用的恢复成主动引用，原来是自动匹配的恢复成照认）。
- 已存下的盲看标记显示处：自动匹配上的字、主动引用同样能逐处退出与恢复，记录的字不变。
- 这一行和别处共享时，退出算内容变了，存的时候照现有规矩问 `all` / `only this`。
- 页面读写存储带上退出（照票 02 定下的形状），没点过 `to text` 时写出的批次里没有新键。
- 文字（随本票改）：`.scratch/annotation-path2/manual.md` ⑤ 作答面板里怎么退、怎么恢复，并新加一段「升级次序」（两台都更新到同一版之后再点 `to text`）；`.scratch/annotation-path2/spec.md` 1.11 里退出的说明；`.scratch/feedback-atom-concept/spec.md` 第 1 节「`to text`」。

## Scope and exclusions

- `all to text` 与特征上的自动匹配开关在票 10；pattern 定义在票 17；特征定义和框的 note 的显示在票 18；侧栏分组在票 12。
- 本票合回时原子还没有特征记录：`to text` 对它们留下退出即可，补建在票 10。
- 不改 `to atom` 的名字（票 10）。

## Acceptance criteria

都在临时后端加临时标注目录上验：

- 对一处自动匹配上的「放量」点 `to text`：这一处换成退出的线型、规则不再把它算成引用；别处的「放量」照认。改它旁边的字、保存、重读：这一处仍然退着。点它恢复，重读后又照认。
- 对一处主动引用点 `to text`（预置一个同名特征）：字留着、不是主动引用了，也没有被自动匹配认回去；Ctrl+Z 恢复成主动引用。
- 共享的一行上退出后保存，出 `all` / `only this`。feedback 面板与 sample 的 note 各一例。
- 已存下的盲看标记上退出一处：盲看标记的原话（`note`、`lines`）和其余各键逐字不变、只多了 `note_exits`，后端没有拒收；重读后这一处是退出。
- 没点过 `to text` 时保存出的批次里没有新键。
- 共用例句表两边照样逐处相同。
- 三种状态的截图进 `evidence/09/`（色盲配色规则见共用执行边界第 8 条）；新上的固定文字与悬停中英两版列进完成记录。
- 前端构建（`npm run build`，含类型检查）通过；相关单测、e2e 比基线没有新增失败；合回前全量只剩登记过的已知失败；改动文件里 grep `docs/research` 为空。
- 合回之前停下，用问题文件把 spec 第 14 节整张表告诉用户，至少写明：本票起会往标注里写旧版读不了的东西，另一台机器要先更新到同一版；票 10 合回后的第一次保存会新增几条只有名字的特征记录（重数）；票 12 合回后侧栏换分组依据、各组收起状态不带过来；两台都升级后再改名。用户回话后才合回。这是告知与安排机器，不是审结果。
- 未安排人审：用起来顺不顺手、三种状态在你眼里分不分得开；原因：存下的东西由测试核对，界面不对只改界面、存下的不用重做；截图与新文字列进完成记录。

## Validation responsibility

- `FU-V6`：家是票 02；本票在页面上验「改了旁边的字仍退着」这一项。

## Comments

- 人审行写自建议；合回前的告知出自 spec 第 14 节（`owned`）。用户 2026-12-06 批准拆分时认可。
- 2026-12-06（parallel-tickets，ticket-02）：票 02 定下存储形状后，就地改写 Inherited Direction「盲看标记创建后不能改」一条与验收「已存下的盲看标记上退出一处」一条：退出存在记录上的 `note_exits`、原话不动（原文「存在记录之外，记录本身一个字不变」与 spec 第 3 节「那段文字之外」及定下的形状不符）。
- 待决 2026-12-06（parallel-tickets，question-Q01）：见 [Q01](../questions/Q01-merge-record-storage.md)
- 2026-12-06 question-Q01：照 Q01 批准的修订措辞改写（合回前告知里删去「第一次保存只在一台上做」一句）。
- 放行 2026-12-06（parallel-tickets）：Q01
- 暂停 2026-12-06（parallel-tickets，等用户）：做完、审过，停在验收最后一条的合回前告知，已写成 [Q02](../questions/Q02-merge-notice-upgrade-order.md)；代码、测试、文档、证据都已提交在 impl/09-exit-one-place（497d354），worktree 里另有一个不入库的临时 playwright 配置 path2_web_ui/playwright.tmp09.config.ts（系统 Chrome，合回前删）；恢复：用户答 Q02 选 A 后，照 Q02「修订措辞」改 spec 那一句（若调度会话未代改），把 annotation-path2 合进分支，补跑其余面板 e2e（feedback、feedback-panel-keep、feedback-stretch、feedback-cuts、feedback-deny-add、feedback-verdicts、annotate-samples、shift-pair-feedback）与全量，写完成记录（含 D8 偏离、盲看标记只在对照窗里能退、旧形状新标又退的原子恢复不回原子、盲看标记退掉的原子在对照窗处数里照算、新界面文字与悬停中英两版、对照窗两份文档改写原属票 14），合回；选 B 则继续等
- 恢复 2026-12-06（parallel-tickets）：ticket-09 继续
