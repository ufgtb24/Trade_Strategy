# 票 25 规格审查

reviewer = spec sub-agent；diff 36c41bc6...00dbc8e2

## (a) 缺的或只做了一半

1. **`drafted` 的页面核对没有证据。** 票的 12-14 留言要求「刷新页面核这几个定义标出 `drafted`」。`tell.md:398` 说后端只在启动时读配置，要请他重启后端再刷新；但这段仍写「三批」「new_step 的定义下面出现 `drafted` 一行，列出『1』」，和他定的两批不符，照着核会核错。
2. **告知没有记录。** 验收要求「告知 D13、D16、D31、D32 与 §8.5 末条的形式变化：他听过（记下日期与他的回话）」。已知他回过话的只有新词、迁移摘要和 D16。下面几样在 diff 里都看不出他听过：
   - D13、D31、D32 和 §8.5 末条；
   - `tell.md` ④-2（标着「要他定」）；
   - 新词验收要求的「把改动处再给他看一遍」。

## (b) 没要求的

- CLAUDE.md 新加的「不要手动删它和它推的分支」在 §9 里没有出处（§9 只说「修的运行的 worktree 里标注是副本、不是软链」）。
- annotation-round README 的交还那段补了三项，不在票第 5 步的清单里。不过它和 SKILL.md 第 135～137 行一致，属于「只写现行状态」，可以留。
- description 新加的触发词「现在该干啥」太泛；前半段在讲一轮的机制，而「创作 skill」一节说「实现细节一律留 SKILL.md 正文」。问题不大。

## (c) 做了，但看着不对

1. **步名的「推荐」对不上。** `words.md:248` 写的是「路 a（推荐）：统一成进行时 `looking` / `asking` / `answering` / `revising`……顺手消掉 `answer` 的撞名」；d1838603 改成了 `look` / `ask` / `answer` / `revise`，提交说明写「照推荐」。
   - 派工说他同意的是动词版，所以代码不算错，是证据没跟上：完成记录要写明当时给他看的推荐原文。
   - `answer` 和 `RemarkItem.vue:19` 的撞名还在。
2. **迁移证据不是落盘账本的样子。**
   - `migration/ledger-show.txt` 只有 69 行，没有 skill 判的 26 天和 q-pc-6～9 的作答。提交的 `mapping.yaml` 里这些都有：skill 判的还带毛病 12 天、不带 14 天。
   - `reconcile.md` 的标题仍叫「迁移演练对账表」，代码写的是 cc877216；`migration/README.md` 写的是 d1838603。
3. **待办 t-7 没跟着改。** factcheck-F 已判 Q6 题目里的「拉得久」不是他的原话，题目也改了。但 t-7 的「做什么」仍把「拉得久」放在引号里，「什么时候做」仍按「拉得久、持续放量那道题」认题。

## 核过、没问题

- CLAUDE.md 三处和 §9、`fix_run.py` 的实际行为对得上：worktree 里的标注是副本、不软链；修的分支推到 origin、不开 PR；他回「好」后由会话合；写定义不再限两轮之间；逐天判断取时间晚的；会话判的单列。
- `drafted_legacy` 的两批和 `evidence/12/compat.md` 第 4 节一致。
- digest.md 已指到 market-behavior.md 第 5 节；write-detector 里没有旧流程的说法。
- 账本迁移前后的哈希（048f…f41c → 39153c11…8a8d）和 README 一致。
- 条件的理由和 run8 逐字相同，t-5、t-6 都在，所以 gates.md 里 SL-V10 的重核结论成立；那次重核基于 run8，宜补一句说明。
- 起草题 q-pc-1 带上了试走记录。

合回提醒：这次改了 `mapping.yaml` 和 `configs/path2_web.yaml`，按改动挑页面测试时会全部挑中（约 5 分钟）。
