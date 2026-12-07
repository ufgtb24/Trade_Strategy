# 收尾：「原子」退干净，说明书补齐，契约状态汇总

Status: ready-for-agent
Progress: in-progress
Claimed: 2026-12-07 parallel-tickets ticket-19 @ worktree impl/19-wrap-up-atom-retired
Blocked by: 11, 12, 13, 14, 15, 16, 17, 18

## Purpose

同一种走势说法从此只有一个叫法：页面、会话的规则、现行文档里不再把「原子」当现行概念；用户有一处能查到新东西怎么用、两台机器怎么升级，也有一张表看得出哪些验证做了、哪些还等着。

## Source

- spec `.scratch/feature-unification/spec.md`：第 15 节；D10；「上线时同步改」全节（本票核的是各票是否都改到了，并改掉分到本票的几条）；「验证契约」全节；Further Notes「发布状态」。
- `../ticket-breakdown.md`「文档改写分到哪张票」「R 条与 agent 默认分到哪张票」「验证契约」三张表。

## Inherited Direction

- 共用执行边界全部（`../ticket-breakdown.md`「各票共用的执行边界」）。
- **文档只留一份现行规则**；已关的票、采用表、审阅记录、研究目录不动；说今天的行为且仍成立的字不改。
- **存储的键名 `atom` 是内部写法，不改**；代码里的内部标识符（文件名、函数名）不为改词而改。
- **退掉的词**：原子。「偏差类说法」「嵌套」「标记」「被点名的特征」进避用词（词条已在票 10 写好）；「delete」只指删空着的特征。
- D10 标着「待验证 · 用户」：新上的界面词汇总列给用户过目，不自行定案。
- 本票不改任何功能行为；发现功能和 spec 对不上，开问题或新票，不顺手改。

## What to build

- 扫一遍并改掉余下把「原子」当现行概念的地方：页面固定文字与悬停（中英两版）、`.claude/skills/annotation-round/`、`.scratch/annotation-path2/spec.md`、`.scratch/annotation-path2/manual.md`、`.scratch/feedback-atom-concept/spec.md`。
- 分到本票的文档条目：`.scratch/feedback-atom-concept/spec.md` 的 Testing Decisions、验证契约 ED-1 / AF-V1 / AF-V2 / MB-V1 / MG-1 里的说法（只换说法，判据不变）、agent 默认 D35 / D36 / D41 的注（「特征名不标成原子」这条限制已不存在）。
- 对着「文档改写分到哪张票」逐行核：每一条都已改到；漏掉的在本票补上并在完成记录里点名。
- 说明书核一遍读得通：引用的三种状态、怎么退怎么恢复、改名与合并、pattern 定义里怎么引用、升级次序各在哪一节。
- 完成记录里两张表：
  - 票 09～18 新上的界面固定文字（D10）汇总，给用户过目；
  - `FU-V1`～`FU-V10` 各自的状态、证据在哪、还没触发的由哪一轮验。

## Scope and exclusions

- 不改已关的票、`.scratch/feature-unification/` 下的决定票与采用表、`docs/research/`。
- 不改 `path2/GLOSSARY.md`、`path2_web/GLOSSARY.md` 里已由票 10、12、14、15、17、18 照定稿写好的词条（只核对）。
- 不重命名代码里的内部标识符。

## Acceptance criteria

- 在页面源码的固定文字与悬停、annotation-round 的 skill、上面三份现行文档里 grep「原子」和界面上的 `atom`：留下的每一处在完成记录里说明原因（例如：避用词说明、已做完的一次性动作的记录、存储键名）。
- 「文档改写分到哪张票」每一行都核过，结果列进完成记录；`path2/GLOSSARY.md` 仍是 55 个词头、`path2_web/GLOSSARY.md` 仍是 32 个（先重数）。
- 现行文档里指到 `path2_web/GLOSSARY.md:行号`、`path2/GLOSSARY.md:行号` 的各处指对了词条。
- 两张表在完成记录里；`FU-V` 那张每条都有状态和证据位置。
- 悬停中英两版的覆盖测试通过；前端构建通过；合回前全量只剩登记过的已知失败；改动文件里 grep `docs/research` 为空。
- 未安排人审：说明书新加的几段读起来清不清楚；原因：没有建在它上面的步骤。

## Validation responsibility

- 汇总 `FU-V1`～`FU-V10` 的状态；不替任何一条下结论，各条的家见 `../ticket-breakdown.md`「验证契约」。

## Comments

- 人审行写自建议，用户 2026-12-06 批准拆分时认可。
