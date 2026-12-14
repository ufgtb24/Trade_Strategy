# 过去几轮停在哪

Type: research (AFK)
Class: fact —— 有查得到的答案：提交记录、轮次产物、会话记录里写着每次为什么停下来
Status: resolved
Claimed: 2026-12-14 建图会话派出的研究子代理

## Question

### Purpose

新流程要消掉的是让标注停下来、让用户去追问机制的那些地方；这张票给出过去每一次停下的清单和分类，供票「一轮里 skill 做什么、用户做什么」和票「两轮之间怎么修工具」定要消掉什么。

### 要查的

1. 每一次「标注停下来改工具」：日期、起因（用户做了什么、工具哪里不行）、改了什么、花了多久（从停下到恢复标注，粗估即可）。按三类归：
   - 用户带来了工具还不认识的新表达方式（如一行一行写反馈、在原话里引用特征、拨切法、写特征定义、改名合并）；
   - 流程卡住、检查拦错、交给用户的话看不懂；
   - 跨好几轮才显形的（积压的题、账本变长、报告变长）。
   每次另标：当时是真挡路（不改就走不下去），还是本可以先记下、照常走完这一轮。
2. 用户追问机制的地方：用户在会话里问「为什么 / 这是什么 / 怎么用」、纠正会话替他做了判断（如「你不该替我回答」）、同一件事说了两遍的，逐条列出日期、原话摘要、问的是哪个机制。
3. 每轮占用用户的量：每轮问了几道题、交给他读的清单与报告各多少字、顺延了几道题。

### 从哪查

- `git log --format='%h %ad %s' --date=short -- .claude/skills/annotation-round path2_web/annotation path2_web_ui/src/annotate`，必要时 `git show`。
- 轮次产物：`outputs/annotation_rounds/new_step/` 下的 `*.plan.md`、`*.report.md`、`*.after.md`、`next-round-step-definition.md`。
- 记忆：`/home/yu/.claude/projects/-home-yu-PycharmProjects-Trade-Strategy/memory/` 里 annotation-round、new_step、标注相关的几条（如 `project_new_step_round1_lessons.md`、`project_annotation_round_*.md`）。
- 会话记录：`/home/yu/.claude/projects/-home-yu-PycharmProjects-Trade-Strategy/*.jsonl`（文件大，先按日期与关键词 grep 用户发的消息，不整读）。
- `.scratch/` 下 annotation-path2、annotation-round-scripts、feedback-atom-concept、feature-unification 等 effort 的票与 map 的来历段（只当线索读，不当现行规则）。

### 做法与约束

- 只读，不改任何文件，只写下面两处；不碰 `annotations/`。
- 结论写进 `.scratch/skill-led-annotation/research/02-where-past-rounds-stalled.md`，脚本和原始输出放 `.scratch/skill-led-annotation/scripts/`，文件名以 `02-` 开头。
- 只报事实，不提方案；数字写明怎么数的。

## Answer

倾向：只报事实，不提方案。

- 第 1 轮（11-16）到第 5 轮撤回（12-14）共找到 21 次停下改工具：用户带来工具还不认识的新说法 7 次、流程卡住 / 检查判错 / 话看不懂 7 次、跨几轮才显形 2 次，另有 5 次三类都不贴（会话自己译错或替用户下了判断 3 次、页面不顺手 1 次、用户发起的整体审查 1 次）；第 3、4 轮之间那 21.6 天开了 4 次轮都没开成，新说法类 7 次里有 5 次落在这段。
- 按「当时有没有原话或报错说走不下去」这把尺子，没找到一次真挡路：17 次有当时发生的事实说明可以先记下、照常走（那一轮照常走完、他接着存了标注、或会话当场给了别的做法），其中 3 次是用户明说要先改再继续；4 次只有提交和他的话，判不了。
- 追问机制共 233 条（问 192、再问 22、纠正 19），问得最多的是一轮怎么走与现在该干啥（59，其中「现在该干啥」16 条）、编辑器和侧栏怎么用（31）、原子 / 特征 / 市场行为的关系（26）；反复问的是反馈行首的 deny / add（四天里 5 次）、怎么打开标注工具（5 次）、「读法」（3 次）。
- 每轮交给用户的报告约 5.7 千、6.6 千、1.86 万、5.2 万字；第 3、4 轮清单里各只问 5、4 题，顺延 6、12 题（报告「下一轮要问你的」口径是 10、14 条）。
- 和地图对不上的一处：盘上没有第 5 轮的 `2026-12-14-1.json`（第一次定格后被用户撤回删除，第二次定格被中断），地图 Notes 说它已定格留着。

研究全文：[research/02-where-past-rounds-stalled.md](../research/02-where-past-rounds-stalled.md)
