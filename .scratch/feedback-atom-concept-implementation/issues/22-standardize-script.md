# 旧反馈标准化的一次性脚本

Status: ready-for-agent
Progress: done
Blocked by: 11, 21
Claimed: 2026-11-30 parallel-tickets ticket-22 @ worktree impl/22-standardize-script

## Purpose

把已有的旧反馈一次换成新写法的那个写入口子先造好、测透：只加结构、原话逐字不变，表做好后你又改过的记录绝写不回去。

## Source

- [spec](../../feedback-atom-concept/spec.md)：第 16 节全部（「写入脚本」「写什么、不写什么」「行首怎么挂」「账本与会话侧」）；第 0 节「会话对 `annotations/` 只读」的第三个例外；第 4 节末条；「agent 默认」D35～D41；Testing Decisions 第 7 条与第 3 条「旧反馈标准化那一批」；「验证契约」`MG-1`；「上线时同步改」里 annotation-round 与项目 `CLAUDE.md` 的临时例外。
- 决定票：[票 09 旧反馈换成新写法：谁来写](../../feedback-atom-concept/issues/09-old-feedback-standardize.md)。

## Inherited Direction

- 共用执行边界全部。
- **写什么、不写什么照第 16 节那张表，表外一律拒。** 防的是：原话里的日期没说是切法还是现象位置，会话写成哪一样都等于替你声明。
- **块里四样和面板加 node 时取到的必须一样**：用 09、11 那份取法与例子文件，做不到共用时同一组测试例两边都过。防的是：两套取法悄悄分家，换过去的块和你以后在面板上加的块绑的不是同一组事件。
- **写前逐条核、任何一条不过整批不写；写后用 `read_annotations` 重放再核**，核哪些照第 16 节「写入脚本」。防的是：表做好后你又在页面上改了某条，脚本照旧表写回去冲掉你的新改动；会话借标准化改了别的东西。
- **默认只预览，带 `--write` 才写成一批**，经存储现成的保存路径、和页面同一个校验；不另做撤回。
- **会话侧算法照 D40，是长期代码，不随脚本删**。防的是：下一轮把这一批结构改动当成你改了意见，重新翻译或重问答过的题。
- 脚本名、表的两份格式与存放位置照 D39 默认（表不放 `annotations/`）。
- **一次性口子**：本票加上 `SKILL.md` 红线 4 的临时例外、`references/between-rounds.md` 一次性的一步、项目 `CLAUDE.md` 与 `store.py` 模块说明里的第三个例外；23 用完连同脚本和它的测试一起删。防的是：一次性的口子一直开着，以后被拿来改你的标注。所以本票排在最后做、紧挨着 23（见拆分总览「共享文件，不同时跑」）。

## What to build

- annotation-round 脚本目录里的一次性标准化脚本（和写特征定义的脚本分开），读 D39 的 JSON 表。
- 它的测试（随脚本一起删）。
- D40 的会话侧算法（长期保留）与它的测试。
- 上面那几处临时例外的文字。

## Scope and exclusions

- 不出给你的表、不出题、不真写（23）。只在临时标注目录上写；不在真标注上跑这个脚本，连预览也留到 23。

## Acceptance criteria

- Testing Decisions 第 7 条所列放与拒每一项各一例（临时标注目录），含「块里四样逐键相同」。
- Testing Decisions 第 3 条「旧反馈标准化那一批」三项各一例。
- 后端单测全过；改动文件里 grep `docs/research` 为空。
- 无人审：全部可机检；23 里你过表才写。

## Validation responsibility

- `MG-1`：参与（写前写后的核对实现了它的前四样）；家在 23。

## 完成记录

- 合回：合并提交 `b686bb7d`（`--no-ff` 合入 `annotation-path2`，票分支尖 `eb45c4a2`；全量测过的代码是 `bc19b3cb`，之后只多了 `.scratch/` 下的测试记录）。证据在 `evidence/22/`：`test-runs.md`（相关测试、真路核对、全量）、`review-standards.md`、`review-spec.md`（两份审查原文与处理）。
- 做成的样子：
  - **一次性脚本** `.claude/skills/annotation-round/scripts/standardize_feedback.py`：`uv run python … <表.json> [--write]`。表的 JSON 格式（D39 的那一份）写在脚本开头：每条记录带编号、表做好时的版本 `base`、换成的各行（`body` 字串与原子交替、`nodes` 行首挂的 node 名、单列给你看过的行带 `why`）、你说不挂的原 node `keep_off`、你答「统一成某个说法」改的字 `rewrite`；表外的键一律拒（拨头、切法记录、现象时段都不写）。默认只预览（逐条改前改后、块里取到的段、核对结果）；带 `--write` 才经 `append_batch` 写成一批，写完 `read_annotations` 重放再核，最后打印账本该记的那句命令。
  - **块里四样**照搬页面的取法（`lineHeads.ts` 的 placeShapes / blockGroups / headBlock，含三级退路）：例子文件 `head_block_examples.json` 的 40 例经后端 `app_buys(nodes=True)`、`candidate_buys` 换出四样后逐例过，另照抄了页面单测的三例。输入照面板的两个宿主：反馈的这一处是它的 target 与起止、存下的基准 event 起止只在基准 node 是现在声明的那个时用、退路取它的 `app_ver` 与 reference；正样本是样本日那一天、两样都没有；块的 `ver` 取当前版，记录自己的 `app_ver` 不动。找 app、跑 app、取版本这条真路在 GOVX、JZ 上和 e2e 的 `headShapesOf.py` 逐键比过，相同。没改取法和例子文件。
  - **写前逐条核**（任何一条不过整批不写）：表的形状；只动表里的、这个 pattern 的用户自己挑的反馈或写了 note 的正样本（盲看标记拒）；还是旧形状；版本对得上、现版本上没有冲突或没同步的；各行连起来和原来的 note 逐字相同（改字处要在那一行原话里恰好出现一次）；原子是所在行原话里的一段；原来点的 node 都挂了或在 `keep_off`；行首 node 是当前版 app 里有的；和缺省挂法不同或改了字的行带 `why`（MG-1 第四样：单列过）；共享同一个旧 issue 的各处都在、拆出的行逐字相同，行上共享标识照 D38、顶层 issue 去掉；带 answer off_pattern 的行首全空又没 dag 时拒（不替你去掉 answer）。**写后**：这一批恰好是表里那些记录、写之前的值就是表做好时的、重放值等于要写的、没有新冲突、表外的对象逐键不变，再把各条核一遍。
  - **会话侧（D40，长期留着）**：`path2_web/annotation/standardized.py` 是唯一的归一化点——两次定格之间写进的标准化那一批（账本那一句 + `store.batch_changes` 读出的写之前、之后的值），先把上一次定格的标注里那几条换成写之后的值（上一次的值等于写之前的才换，否则整条照常报）。接上它的：摘要「上一轮以来的变化」（这一批归成一项排最前，之后你又改的照常报）与 `GET /annotations/changes`、摘要 issue 一节的「内容改过」、改版报告的「改写过的反馈」、升级的豁免。升级：两份报告的处按这一轮的新分组认组（原来就是）；旧 issue 上答过的升级题照旧 issue 到新组的对应接过去，标准化不算「改过」。账本：`ledger.py <P> standardize --batch <批次> --table <表> --answers "<回答>"` 新起一行 `noted`（where `none`，from 是这一批换了的记录），句子「旧反馈换成新写法：批次 …；表 …；用户答题：「…」」；摘要 issue 一节不把这一行列成哪一处的条件。
- agent 默认改了的（都是 `detail`）：
  - D39：原值「表做好后被改过的由存储现成的冲突检查拦下」；新值：脚本自己拿表里的版本和现在的比，冲突里后改的那次就是现在这个版本、或还没同步到的也拒（更早的冲突之后又改过的不拦）。理由：存储保存时不拦过期的版本，只在重放时记冲突，照原值会把过期的表照样写进去；冲突记过就一直在，见到就拒会把一条记录永远挡住。
  - D40：原值「账本里记下旧 issue 到新组的对应」；新值：账本记批次，对应由这一批写之前、之后的值现算（`standardized.issue_map`）。理由：组名里有你的原话，写进一行 state 要另定转义；现算的和批次永远一致。账本行的格式见上。
  - D40 升级的口径（实现时定）：豁免只管原来那个旧 issue 的那几处，别的旧 issue 并进同一个新组的处算新标的（不写组名的旧式升级句同样按 from 里的反馈原来属于哪几个旧 issue 算）。两个旧 issue 都答过「接受」、又并进同一组时，只按最晚那一句算，另一个旧 issue 的处会被算成新标的、可能重问；真账本里现在的升级题回答只有「换个译法」「去图上标」，碰不到。
- 没做、留给别处：
  - 旧 spec 6.13「检查」那一句没补：调度会话说明 6.13 一带归 14，本票不碰。建议的句子（交 14 或调度会话补）：「旧反馈标准化那一批：变化求差与 `GET /annotations/changes` 归成一项、摘要 issue 一节与改版报告「改写过的反馈」不当成改过、升级的豁免照旧 issue 接到新组（`test_annotation_revision.py`、`test_annotation_api.py`、`test_annotation_round_checks.py`）；账本 `standardize` 一句（`test_annotation_ledger.py`）；`store.batch_changes`（`test_annotation_store.py`）。」
  - skill 的 `description` 没加词：这一步只用一次、23 用完就删；23 是你在环里照票做，不靠触发词。
  - 21 留下的 `Escalation.issue` / `--issue` 改名没做：牵动命令行与账本格式，紧挨着 23 不值得动。
  - 不出表、不出题、没在真标注上跑脚本（预览也没跑），都留给 23。
- **给 23 的删除清单**（同一次交付里删，只删这些）：
  1. `.claude/skills/annotation-round/scripts/standardize_feedback.py`；
  2. `tests/path2_web/test_standardize_feedback.py`；
  3. `SKILL.md` 红线 4 里「另有一个临时的例外，只用一次：……连同脚本、它的测试和这一句一起删掉。」这一句（同一条里「看某一批写之前、之后的值走 store 的 `batch_changes`」留着）；
  4. `references/between-rounds.md` 第 7 节整节；
  5. 项目 `CLAUDE.md` `annotations/` 一条里「；另有一个临时的第三个例外：……写完连同脚本一起删」这半句（同一条里 `batch_changes` 那半句留着）；
  6. `path2_web/annotation/store.py` 模块说明「怎么用」里「另有一个临时的第三个例外：……一起删掉。」这两行（紧接着的 `batch_changes` 那一行留着）。
  长期留着、不删：`standardized.py`、`store.batch_changes`、账本的 `standardize` 句与子命令、`references/ledger.md` 与 `references/checklist.md` 新加的段、`revision.py` / `round_checks.py` / `api.py` 的接线和它们的测试。
- 改了的共享机制：`store.batch_changes`（新）；账本固定句开头多了「旧反馈换成新写法：」（自由文字里出现即拒写）；`revision._conds_from` 跳过记标准化那一批的行；`round_checks._answers` 的第三项改成旧组名的元组；`GET /annotations/changes` 可能多一项 kind `standardize`；项目 `CLAUDE.md` 与 `SKILL.md` 的读法写上 `batch_changes`。核对了未开始的 23：验收「`git grep` 查不到脚本名」已做不到（spec D39、本票票面与 evidence 都带脚本名），改成「`.scratch/` 之外查不到」；别的条文没变假。在做的 14 不受影响（没动取法、例子文件和前端）。
- 新起的名字（照命名规则，给你过目）：模块 `standardized`、`OldIssue`、`prior_state`；账本句「旧反馈换成新写法」与子命令 `standardize`；表里的键 `keep_off`、`rewrite`、`why`。都不是界面上的字。
- 验收：Testing Decisions 第 7 条放与拒每一项各一例（含「块里四样逐键相同」）、第 3 条「旧反馈标准化那一批」三项各一例，都在临时标注目录上；后端单测全过（全量 `known=3 ok=208`，只有清单里已登记的已知失败，没有新登记、没有没跑的）；改动文件里 grep `docs/research` 为空。
- 验证契约：`MG-1` 参与（写前写后核对实现了前四样，第四样靠 `why`）；家在 23，状态保持未验证。
- 无人审：全部可机检；23 里你过表才写。

## Comments

- 人审行写自拆分时的建议，用户 2026-11-22 批准拆分时一并认可。
