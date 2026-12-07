# pattern 定义里主动引用特征

Status: ready-for-agent
Progress: in-progress
Claimed: 2026-12-07 parallel-tickets ticket-17 @ worktree impl/17-pattern-definition-mentions
Blocked by: 02, 06, 15, 16

## Purpose

用户在 pattern 定义里说的走势，和他画框、写反馈时标的是同一套特征；系统在定义里认错的一处同样能退掉。

## Source

- spec `.scratch/feature-unification/spec.md`：第 2 节五种文字那张表里 pattern 定义一行、「pattern 定义不挂行首」；第 3 节「新存的三样」第 3 样与「必须满足」前两条；第 4 节 `all to text` 管到 pattern 定义；第 6 节改名把 pattern 定义里主动引用的字一起换、没标的不动；User Stories 17、18；第 13 节「pattern 定义：右侧在企稳后站上新平台」「pattern 定义：大涨幅，放量」两行；「上线时同步改 · 词表」里引用词条的「pattern 定义」半句、特征名词条里的「pattern 定义」。
- 现状：pattern 定义是 pattern 页上的一段纯文字；会话在两轮之间可以代写它（票 06 已让代写保留引用）。

## Inherited Direction

- 共用执行边界全部（`../ticket-breakdown.md`「各票共用的执行边界」）。
- **现有 pattern 定义的那段纯文字一字不变、照旧留着**；带引用的那一份和它对不上时整批拒收（形状见票 02）。防的是：旧版和会话的出局核对读到的定义变了。
- **pattern 定义不挂行首**，也没有现象时段。防的是：它写在 app 之前，node 归 app，挂了就把 app 的结构倒灌进本该检验 app 的文字。
- **pattern 定义里的引用读成「这个 pattern 用到它」，不进任何次数**（会话侧已在票 04、08）。
- **改名**：pattern 定义里主动引用的字跟着换、算进改名前报的处数，没标的字不动。防的是：feedback 和 pattern 定义两条规矩，用户读自己的 pattern 定义时看到一个已经不存在的名字。
- **没在 pattern 定义里标过字时，写出的批次旧版读得出**。
- 会话对标注只读的例外不变：代写 pattern 定义仍只在两轮之间、用户同意后。

## What to build

- pattern 页的 definition 换成能标字的编辑器：选中字标成主动引用（`to feature`）、`to text`、自动匹配画线、退出的线型，和原话编辑器同一套；没有行首、没有现象时段。
- 存：纯文字那一份照旧，另存带引用的各行（票 02 的形状）；标一个还没有的说法，保存时照票 10 补建。
- 票 15 的改名、票 10 的 `all to text`、票 16 的合并都管到 pattern 定义里的主动引用，确认里各多一项处数。
- 合并里 pattern 定义那一项（票 16 起）：被并的那个在 pattern 定义里有主动引用时，合并预览另写 `pattern_definition×n`、`merge` 点不了（`components/MergePreview.vue` 的 `PATTERN_OFF_TIP`；store 的 `applyMerge` 同样拦着；数来自 `annotate/featureMerge.ts` 的 `mergeSides(...).pattern`）。合并管到 pattern 定义后接回来：去掉这一处置灰和它的悬停，这一项改成会换的处数；`mergeOps` 的换字、`mergeRecords` 读后端 `merges[].texts` 里 `kind: 'pattern'` 的那几条（眼下前端跳过）连同拆回一起接上。`to current`（`annotate/featureRename.ts` 的 `currentNameOps`，只换反馈与样本）同样要管到 pattern 定义里写着旧名的主动引用。
- 文字（随本票改）：`path2_web/GLOSSARY.md` 引用词条补上「pattern 定义」那半句；`path2/GLOSSARY.md` 特征名词条补上「pattern 定义」；`.scratch/annotation-path2/spec.md` 里说 pattern 定义怎么写、怎么存的各节；`.scratch/annotation-path2/manual.md` 新加一段「pattern 定义里怎么引用特征」。

## Scope and exclusions

- 会话代写、出局核对、比两版已在票 06，不重做；发现对不上就记下并开问题。
- 特征定义里不放主动引用（票 18 只做自动匹配的显示与退出）。
- 不改 pattern 页别的部分。

## Acceptance criteria

都在临时后端加临时标注目录上验：

- 在 pattern 定义里选中「站上新平台」标成主动引用并保存：纯文字那一份逐字不变；重读后这一处是主动引用。
- 没标过字、只改了定义的字时，保存出的批次里没有新键。
- 「大涨幅，放量」里自动匹配上的「放量」点 `to text`：这一处不算；改它旁边的字后仍退着；会话摘要（票 04）里这个 pattern 不再因这一处用到「放量」。
- 把一个在 pattern 定义里被主动引用的特征改名：确认里 pattern 定义那一项处数对，定义里那几个字换了、纯文字跟着变且两份对得上；没标的同样的字不动。
- 对一个特征 `all to text`：pattern 定义里的主动引用也退回普通的字，确认行里有这一项。
- 合并两个特征：被并那个在 pattern 定义里的主动引用换成留下那个的名字，预览里有这一项；拆回后逐字恢复。
- 用票 06 的代写脚本在临时目录里改定义的一句：别处的主动引用原样在，存储不拒收。
- pattern 定义没有行首、没有现象时段的入口。
- 词条与文档照定稿改了；新上的固定文字与悬停中英两版列进完成记录。
- 前端构建（`npm run build`，含类型检查）通过；相关单测、e2e 比基线没有新增失败；合回前全量只剩登记过的已知失败；改动文件里 grep `docs/research` 为空。
- 未安排人审：在 pattern 定义里标字顺不顺手；原因：纯文字那一份不变，界面不对只改界面；截图与新文字列进完成记录。

## Validation responsibility

- `FU-V6`：家是票 02（「现有 pattern 定义的纯文字一字不变」那一项在存储一级已验）；本票在页面上再过一遍。

## Comments

- 人审行写自建议，用户 2026-12-06 批准拆分时认可。
- 2026-12-07（parallel-tickets，ticket-16）：What to build 加一条「合并里 pattern 定义那一项（票 16 起）……接回来」，与票 16 接回票 10 的 merge 置灰那一条对应。
