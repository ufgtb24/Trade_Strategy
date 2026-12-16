# 票 25 上线：要给用户过目的新词清单

## 先说结论（白话）

做了什么：把这次 effort 在页面上新加的固定文字、存储里的新字段、新起的命令和文件名，逐个对到代码（票 25 的 worktree，HEAD 36c41bc6），核了 spec D 表的候选名和实际做出来的名字是否一样；再拿两份词表和页面上原有的字查同名异义。

说明什么：
- D2、D18、D19、D22 四组名字，代码里全按候选做了，一个没改名（第一节）。
- 页面上要他过目的新词集中在五处：页头 `next` 一格、左栏 `questions` 页签（答题那一块）、说明一览、反馈面板、K 线图上的对话样本，外加定义上的 `drafted`（第二节）。
- 页面上有几处一个词两种意思，最要紧的是 `said`（面板一处、图上一处，意思不同）；四步名的词性不一，确实是按「谁在做」分的，不是手滑（第五节）。

不说明什么：
- 没开页面、没截图（只读任务；playwright 本回合也连不上），「在页面哪里」靠读模板确定。
- 数据字段与命令名只核了「代码里存在」，没逐个核用法；它们照完成记录抄录。
- 「防哪种错」：D2/D18/D19 的照 spec §7.2 原句；其余照完成记录或从悬停文字推，推出来的标「推」。

各票有没有「新词」一节：有的是 03、05、06、07、08、10、11、12、13、14、15、16、17、18、19、20（20 是「第三档题的固定说法」）；02、04、09、21、22、23、24 没有这一节（02 只说页面名由 07、05、11 照 D 表做）。

---

## 一、D 表四组：候选 vs 代码实际

| D | 候选 | 代码实际 | 一致 | 位置 |
|---|---|---|---|---|
| D2 | 页头「下一步」一格写 `step k/4` + 步名 `look` / `asking` / `answer` / `revising` + 该谁 `you` / `skill` + 没答题数 | 格名 `next`；`step 2/4` 这种写法；步名、该谁原样；题数写成 `questions n`；悬停写这一步做什么、做完怎么告诉会话、还能做什么（四种，比 spec §1.4 多一条「工具或 skill 不顺手 → 说『这里不对』」） | 一致 | `path2_web_ui/src/components/TopBar.vue:74-86`；取值 `path2_web_ui/src/annotate/progress.ts:18-19,32-35`；悬停 `progress.ts:40-69` |
| D18 | `skill_upheld` / `skill_cleared`，反馈悬停里单列一组 | 原样；反馈悬停单列两行，另在反馈面板多一行 `skill`（值 + 两个改判按钮） | 一致（多做了面板一行） | 悬停 `path2_web_ui/src/render/feedbackStrip.ts:162-165`；面板 `components/FeedbackPanel.vue:18-26`；后端 `path2_web/annotation/match.py:74` |
| D19 | 答题那一块 `questions`；「不对」`wrong`、「不问了」`drop`、「先放着」`later` | 原样。注意：`questions` 实际是左栏找图清单的第 4 个页签（和 `rally` / `random` / `charts` 并列），页签上带没答道数 | 一致 | `stores/finder.ts:16`、`components/FinderList.vue:4-7`；`components/QuestionList.vue:232`；`components/RemarkItem.vue:43-47`；后端 `path2_web/annotation/store.py:377-379`、`ledger.py:209` |
| D22 | 修的模块名 `annotation-fix`；分支 `annotation-tool-fixes` | 两个名字原样（锁另由 17 做成 `fix_run.lock`，不在过目之列） | 一致 | `.claude/skills/annotation-fix/SKILL.md:2`；触发词「修一下标注工具的毛病」「把记下的工具毛病修了」「工具的毛病修得怎么样了」 |

---

## 二、界面固定文字（要他过目的主体）

「类」一列除特别说明外都是「界面固定文字」。行号相对 `path2_web_ui/src/`。标「已有用法」的词本 effort 之前就在页面上，用法没变，不必过目。

### A. 页头 `next` 一格（票 07，D2）

| 词 | 在页面哪里 | 防哪种错 | 票 |
|---|---|---|---|
| `next` | 顶栏一组的键；整组悬停写这一步做什么、做完怎么告诉会话、还能做什么（`components/TopBar.vue:74-76`）。格名词表已有（`path2_web/GLOSSARY.md:101-103` 讲 `review` 时提到这一格） | 两轮之间只开着页面时不知道下一步 | 07 |
| `step k/4`（显示如 `step 2/4`） | `TopBar.vue:79` | 不知道一共几步、现在第几步 | 07 / D2 |
| `look` | 步名，`TopBar.vue:80`；取值 `annotate/progress.ts:32` | 不知道现在该谁做什么、两轮之间迷路（§7.2） | 07 / D2 |
| `asking` | 同上，`progress.ts:33` | 同上 | 07 / D2 |
| `answer` | 同上，`progress.ts:34` | 同上 | 07 / D2 |
| `revising` | 同上，`progress.ts:35` | 同上 | 07 / D2 |
| `you` / `skill` | 该谁，`TopBar.vue:81` | 以为在等会话、其实在等他（或反过来）（推） | 07 / D2 |
| `questions n` | `TopBar.vue:82`，悬停「这个 pattern 在 questions 页还没答的题」（`progress.ts:72`） | 以为题没了 | 07 / D2 |
| 别的 pattern 的名字 | 业务内容（浅灰底自然字体），不是新词；当前 pattern 没轮在走、别的 pattern 有时出现（`TopBar.vue:77-78`） | 当前 pattern 没轮时看不到别处正在走的轮 | 07 |
| `load_failed` | 取不到步时（`TopBar.vue:84-86`）。已有用法：同一顶栏跑 app、取 pk、抽 random 失败也这么写（`TopBar.vue:175,204,212`） | 取不到时显示一个错的步（推） | 07 |

### B. 左栏 `questions` 页签：答题那一块（票 05、06、11、12、19、20）

通用部分：

| 词 | 在页面哪里 | 防哪种错 | 票 |
|---|---|---|---|
| `questions` | 左栏找图清单第 4 个页签，页签上带没答道数；悬停 `components/FinderList.vue:161` | 找不到没答的题、以为题没了（§7.2） | 05 / D19 |
| `answered` | 刚答那道题的一行键，后面带 `undo` / `ok`（`components/QuestionList.vue:3-14`） | 答完题就从列表消失，不知道存上没有、点错了撤不回（推） | 05 |
| `empty` | 没有等他答的题时（`QuestionList.vue:18-19`） | 以为页面坏了（推） | 05 |
| 题型标签（见下表各题型） | 每道题行首的键，悬停说这类题问什么（`QuestionList.vue:29`，悬停 `:248-276`） | 分不清这道题要他定什么（推） | 05 / 06 / 11 / 12 |
| `topic` | 选择题、起草题卡片的键，后面是这道题关于哪件事；没展开时行首也显示 topic 原文（`QuestionList.vue:30,36,56`） | 题多时认不出是哪件事（推） | 06 |
| `rec` | 推荐的那个答法后的小标（`QuestionList.vue:44-45,91-92,137-138`） | 不知道会话推荐哪个（推） | 05 |
| `drop` | 每道题都有的按钮（`QuestionList.vue:48-50,94-96,121-123,140-142`，常量 `:232`，悬停「不问了」`:318`） | 不想答的题只能一直压着，或被会话替他关掉（§7.2） | 05 / D19 |
| `later` | 同上（悬停「先放着（连同附的话进待办）」`:319`） | 同上 | 05 / D19 |
| `refs` | 附的那句里按名字认到的特征（`QuestionList.vue:158-161`） | 不知道附的话引用到了哪个特征（推） | 05 |
| `need choice` / `need scope` / `need note` | `save` 旁的缺项提示（`QuestionList.vue:166-167`，悬停 `:344-350`） | 不知道为什么存不了（推） | 05 / 06 |
| `not_bought` / `no_family` | 同上；这一版 app 不在这天买、或取不出一族时（`QuestionList.vue:167`） | 同上 | 05 |
| `compare_unavailable` | 落不到这张图的 compare 时（`QuestionList.vue:169-171`） | 同上 | 05 |
| `more n` | 折起的、没那么要紧的题（`QuestionList.vue:176-177`） | 以为只有首屏那几道（推） | 05 |
| `unreadable n` | 读不出的题文件、说明文件条数（`QuestionList.vue:178-179,188-189`） | 另一台机器新代码写的题被静默丢掉（推） | 05 / 10 |
| `yes` `no` `point` `family` `note` `save` `undo` `ok` `loading` | 已有用法（05 完成记录自己说的），不必过目 | — | — |

题型名（行首键，悬停 `QuestionList.vue:248-276`）：

| 词 | 问什么（悬停原意） | 票 |
|---|---|---|
| `buy` | 这天该不该买（app 在这天买了）。**05 完成记录没列这个词** | 05 |
| `reading` | 你的原话有两种读法、结果不同，或没说到眼前这种情形 | 06 |
| `supersession` | 你的新话是盖掉以前那句，还是两句都留 | 06 |
| `granularity` | 这句只是说某个特征在这里算，还是对整天下判断 | 06 |
| `placement` | 你的一句话挂在哪个特征下（或挂 pattern、或新起一个特征） | 06 |
| `cap` | 会话定的数值上限，过了这个数是不是就不再买 | 06 |
| `collision` | 新条件或上限挡掉了你的一个正样本 | 06 |
| `orphan` | 还在买的反馈，这一轮什么都没做 | 06 / 15 |
| `escalation` | 改了两轮还在买的反馈：还差在哪 | 06 |
| `deferral` | 这一处已经两次挪到下一轮，不再挪第三次，请你定 | 06 / 16 |
| `fix` | 一处工具修改会改变工具替你做的事，或改错了平时看不出：做不做 | 06 / 19 / 20 |
| `chat` | 会话里问过你、你没答的 | 06 |
| `draft` | 会话照你的原话起草了定义的改动，你点 `approve` 才写进去 | 12 |
| `day` | app 在你一条反馈的同一次形状上买了这天，会话判不出：这天还带不带你说的毛病（不给推荐） | 11 |

各题型卡片里的键与按钮：

| 词 | 在页面哪里 | 防哪种错 | 票 |
|---|---|---|---|
| `about` | 该不该买题：这道题问的是哪个毛病（`QuestionList.vue:129-132`） | 不知道题在问哪条反馈的毛病（推） | 05 |
| `other` | 该不该买题的答法按钮：不该买，但不是题里那个毛病，要在 note 里写（`QuestionList.vue:135-138`，悬停 `:309`） | 被迫在 yes / no 里选一个不对的（推） | 05 |
| `scope` | 答 no / other 后选 `point` / `family` 那一行的键（`QuestionList.vue:145-152`） | 答「不是」时范围含糊（推，§7.1「同一处点选这一天 / 这一族」） | 05 |
| `pattern` / `feature` / `new_feature` | 起草题里一处改的是哪种定义；`new_feature` 是还没有、点 approve 就新建的特征（`QuestionList.vue:63`，取法 `:293`） | 不知道改的是 pattern 定义、某个特征的定义，还是会新建一个特征（推） | 12 |
| `old` | 起草题：被换掉、删掉的旧句（`QuestionList.vue:68-71`） | 和 `new` 一起：看不出会话要把哪句换成哪句、以为整段重写（推） | 12 |
| `new` | 起草题：要写进去的新句；会话加的字加底线（`QuestionList.vue:72-77`） | 会话加的字混成他的原话（推） | 12 |
| `source` | 起草题：这句出自他的哪句原话（`QuestionList.vue:78-86`） | 起草的话找不到出处（推） | 12 |
| `approve` | 起草题答法，推荐、排第一（`QuestionList.vue:89-92`，悬停 `:311`） | 会话没经他点头就写进定义（推，D32） | 12 |
| `reject` | 起草题答法：不写，在 note 里说哪里不对，会话重新起草（悬停 `:316`）。审查时从 `agree` / `disagree` 改名，避开切法记录的 `agree` | 不同意时只能说「不」、他的意见丢掉（推：悬停说照 note 重新起草） | 12 |
| `feedback` | 逐天题：这道题问的那条反馈、他标的那几天（`QuestionList.vue:102-105`） | 不知道拿哪条反馈比着判这天（推） | 11 |
| `nodes` | 逐天题：那一行挂的 node（`QuestionList.vue:108`）。已有用法（反馈面板同名） | 和 `stretch` 一起：不知道该在哪一段找那个毛病（推：悬停「只在这一段里找」） | 11 |
| `stretch` | 逐天题：那一行的现象时段（`QuestionList.vue:109-110`）。词表已有 `path2_web/GLOSSARY.md:119` | 把举的例子当成范围（推：悬停「只是举的例子，不限定哪些日子」） | 11 |
| `upheld` / `cleared` | 逐天题的答法按钮（`QuestionList.vue:117-119`）。词本身已有（`path2_web/GLOSSARY.md:93`），新的是作按钮 | 只是答法标签，沿用已有词，不另防错 | 11 |
| 「做：照这样改工具」「先不做：这类毛病先留着，不改工具」 | `fix` 题的两个选项原文（会话写的白话，显示成选项按钮 `QuestionList.vue:41-45`；定义在 `path2_web/annotation/tool_fixes.py:115`）；这道题的 topic 固定写「<日期> 开轮时问你的工具修改」（`tool_fixes.py:508`） | 不知道选了会怎样（推：06 的写法要求选项写清后果） | 19 |
| 「<题干>——做（推荐）还是先不做？」/「<题干>——先不做（推荐）还是做？<为什么>」 | 开头说明里那一行；摆进答题那一块时题干写成「<题干>（<为什么>）」，推荐项排第一（`tool_fixes.py:407`） | 不知道会话为什么推荐先不做（推） | 20 |

### B2. 开轮时的开头说明（票 19；会话里给他看的固定措辞，不上页面，25 Comments 要求一并过目）

照 `path2_web/annotation/tool_fixes.py:119-121,345-371`：

- 开头一句：「两轮之间工具修好了这些，你回『好』我就合进来再开轮；哪条不要，说『第几条不要』：」
- 每条的引导：「你上次指出的」「上一轮挪到下一轮的那一处」「开轮时数出来的」「又出了毛病、改成问你的那一处」
- 分段标题：「会动你已有东西的：」「另修了 N 处内部问题。」「要你定的（这里不答也行，会摆到答题那一块）：」「没修好：」（另有「另有 N 处内部问题这次没修好。」）「查下来不是工具的毛病：」
- 修的时候他的标注变了：「修的时候你的标注里改了或没了这几批：……。那一次修的改动不合；要不要照运行前的样子恢复由你定。」
- 收尾：「上次记的（另外）N 条还在修，修好了下次开轮再说。」
- 第三档题那一行见上表（票 20）。19 自己的未安排人审：这段读起来顺不顺、第三档固定「做 / 先不做」合不合他的意，上线后第一轮他就会看到。

防哪种错：修了什么他不知道就被合进来；会动他东西的改动混在一堆里（推，spec §5）。

### C. 说明（`remarks`，票 10、16）

说明出现在三处：还摆着的题下面（`QuestionList.vue:173`）、答题那一块底部的说明一览（`QuestionList.vue:181-187`）、侧栏 `feedback` 页每条反馈下面（`components/FeedbackPage.vue:134`）。

| 词 | 在页面哪里 | 防哪种错 | 票 |
|---|---|---|---|
| `remarks` | 说明一览的标题，带条数（`QuestionList.vue:183-184`，悬停 `:335`） | 「读成 X」散在各处，找不到（推） | 10 |
| `question` / `feedback` / `sample` / `chart` | 说明一览里每条的行首键：贴在哪（`components/RemarkItem.vue:10`，悬停 `:87-92`）。**10 完成记录没列这四个** | 只是标签：说明离开原处进了一览后，不知道它说的是哪一处（推） | 10 |
| `text` | 那道题问的是什么（`RemarkItem.vue:14-17`） | 和 `answer` 一起：在一览里读不出这条说明接的是哪道题、他怎么答的（推） | 10 |
| `answer` | 他对那道题的作答；没答写 `null`（`RemarkItem.vue:18-23`） | 同上 | 10 |
| `read_as` | 会话把他的话多推一步读成了什么（`RemarkItem.vue:25-29`，悬停 `:72`） | 会话读歪了他的话、他看不到（推） | 10 |
| `change` | 因为这样读改了什么（`RemarkItem.vue:30-33`） | 只看到读法、不知道因此改了什么，判断不了要不要点 `wrong`（推） | 10 |
| `remark` | 其余说明（`RemarkItem.vue:39-42`） | 只是标签（和 `read_as` 分开），不另防错 | 10 |
| `wrong` | 说明上的按钮：点了下一轮撤回这处改动，再点撤回标记（`RemarkItem.vue:43-47`，悬停 `:81-84`） | 读错了他认不出也撤不回（§7.2） | 10 / D19 |
| `deferred` | 工具在这一处出了毛病、这一轮先不做（`RemarkItem.vue:35-36`，悬停 `:77`） | 以为会话漏了这一处（推；§7.1「挪出去的那一处旁注『这轮先不做』」） | 16 |
| `next_round` | 和 `deferred` 并排：下一轮补上（`RemarkItem.vue:37`，悬停 `:80`） | 同上 | 16 |

### D. 侧栏 `feedback` 页（票 05）

| 词 | 在页面哪里 | 防哪种错 | 票 |
|---|---|---|---|
| `asked` | 由答题带出的反馈行上的标签（他在 `questions` 页答了 no 的那道），悬停写明它和别的 feedback 一样能改（`components/FeedbackPage.vue:119-120`，悬停 `:325`） | 把 skill 挑来问的日子和他自己挑的混在一起（D14） | 05 |

（15 完成记录说「页面：按特征分组里作答的来源 `asked`」，实际住在会话侧四项核对的分组里，`path2_web/annotation/feature_checks.py:172`，经 `revision.py:88` 用，不上页面；前端 `annotate/hints.ts:107-109` 只拿它筛选、不显示。归到第三节数据。）

### E. 反馈面板与反馈悬停（票 11，D18）

| 词 | 在页面哪里 | 防哪种错 | 票 |
|---|---|---|---|
| `skill` | 反馈面板一行的键：skill 判过、他还没亲口评的日子，悬停写「它们不算改好了，点 upheld 或 cleared 就是你自己说的」（`components/FeedbackPanel.vue:18-19`，悬停 `:369`） | 把 skill 的判断当成他的（§7.2） | 11 |
| `skill_upheld` | 那一行每天的值（`FeedbackPanel.vue:23`，悬停 `:372-377`）；反馈悬停里单列一行（`render/feedbackStrip.ts:162-165`） | 同上 | 11 / D18 |
| `skill_cleared` | 同上 | 同上 | 11 / D18 |
| `upheld` / `cleared`（按钮） | 那一行每天后面两个按钮，点一下就是他改判（`FeedbackPanel.vue:24-25`，悬停 `:378`） | 想改判只能回会话说（推；§7.1「他点一下就能改判」） | 11 |
| `said`（面板） | 刚点的那一下：日期 + 值 + `undo`（`FeedbackPanel.vue:28-33`，悬停「你刚对这一天说的」`:384`） | 点错了撤不回（推） | 11 |

### F. K 线主图（票 14）

| 词 | 在页面哪里 | 防哪种错 | 票 |
|---|---|---|---|
| `said`（图上） | 对话样本（他在对话里说「这天就该买 / 整个不该买」、会话记成样本的）旁的标签，三角描虚线；悬停「你在对话里说的，annotation-round 记成了 sample」+ 时刻 + 原话；盖掉了同一天的页面样本时写明（`annotate/saidSamples.ts:16,40-43`；画在 `components/KlineChart.vue:616`）。正样本是实心三角、虚线描边看不出，实际只靠这个标签认 | 对话里记的样本他在图上认不出、以为是自己放的（推，D13） | 14 |

### G. 定义上的出处（票 12，D16）

| 词 | 在页面哪里 | 防哪种错 | 票 |
|---|---|---|---|
| `drafted` | pattern 页 definition 下面一行列会话起草的行号（`components/PatternPanel.vue:20-24`，悬停 `:156-158`）；features / selection 页特征定义里会话起草的行，行首一个 `drafted`、左边一道黑竖线（`components/DefinitionField.vue:8-10`，悬停 `annotate/lineAuthors.ts:40-45`）。点引用打开的定义浮窗不标 | 分不清哪条是他写的、哪条是会话起草他同意的（§7.1） | 12 |

---

## 三、数据字段（只在存储与接口里，不上界面；照完成记录抄录，只核了代码里存在）

一行一个字段（枚举取值并在同一行）。

| 字段 / 取值 | 住在哪 | 票 |
|---|---|---|
| 目录 `_tool_bugs`、扩展名 `.bug`；编号 `<机器名>-<UTC 时刻到毫秒>` | 毛病记录（轮次目录下） | 03 |
| 来源 `said` / `moved_out` / `spotted`，15 加 `counted` | 毛病记录 | 03 / 15 |
| 状态 `recorded` / `fixed` / `declined` / `asked` / `unfixable` / `unfounded` | 毛病记录 | 03 |
| 档 `direct` / `notice` / `question` | 毛病记录 | 03 |
| 提交说明行 `Tool-Bug: <编号>` | 修的分支的提交 | 03 |
| 类「误盖」 | 毛病记录 | 13 |
| 字段 `deferral`；place「整轮」 | 毛病记录 | 16 |
| 题的 `unannotated`、`recommendation`、`about` | 题文件 | 05 |
| 作答的 `question`、`other`；反馈来源 `asked`（作答的 answer 仍存 `pos` / `neg`） | 标注（反馈记录） | 05 |
| kind `reply`（回答记录） | 标注 | 05 |
| 题的 `topic`、`options`；回答 value `choice` 与键 `option` | 题文件 / 标注 | 06 |
| `opened.yaml` 的 `at` / `machine` | 轮次目录 | 07 |
| `<R>.steps.yaml` 的 `marks` / `mark`（`asked` / `answered` / `revised`） | 轮次目录 | 07 |
| `/progress` 的 `step` / `round` / `last` | 后端接口 | 07 |
| 账本 `format`、`by_session`、`user`、`places`、`todos` | 会话账本（mapping.yaml） | 08 |
| 一处的种类 `days` / `cut` / `segment` / `counts` / `escalation` / `answer`；14 加 `sample` | 会话账本 | 08 / 14 |
| 升级题的值 `accept` / `hindsight` / `retranslate` / `mark` | 会话账本 | 08 |
| 待办 `when`（`next` / `round` / `after`）；15 加待办键 `question`、`feedback` | 会话账本 | 08 / 15 |
| 条件的 `reads`、`segment`、`lines`、`sources`、`cuts`、`threshold` | 会话账本 | 08 |
| `/mappings` 的 `verdicts`；14 加 `said_samples` | 后端接口 | 08 / 14 |
| 回答 value `wrong`；说明种类 `read_as` / `remark`，16 加 `deferred` | 标注 / 说明文件 | 10 / 16 |
| 回答的 `feedback`、`date`；题型 `day`；账本 `by_session.overruled` | 标注 / 账本 | 11 |
| 批次顶层 `drafted`（`question`）；状态 `drafted`；回答 value `approve` / `reject` | 标注 | 12 |
| 起草题 `topic`、`parts`（`target`、`name`、`feature`、`base`、`definition`、`pieces`（`at`、`old`、`new`、`sources`、`added`）、`sources`、`added`）、`transcripts` | 题文件 | 12 |
| `GET /annotations` 的 `drafted_lines`（12）、`sample_judged`（14） | 后端接口 | 12 / 14 |
| 改了什么的 kind `drafted`（`batch`、`target`、`of`、`items`） | 会话读的变更 | 12 |
| 配置键 `drafted_legacy` | `configs/path2_web.yaml` | 12 |
| 账本一处的值的键 `features` | 会话账本 | 13 |
| 结束方式 `superseded` / `unbought` / `replaced`（字段 `quote`、`said`、`record`、`locations`、`symbol`、`date`、`round`、`by`），文件后缀 `.end.json` | 题的结束记录 | 15 |
| round 文件 `backlog`（`at`、`single_task`、`open_questions`、`todos`、`due`、`overdue`、`carried`、`counts`、`problem`；数 `open_questions`、`oldest_question_rounds`、`todos`、`oldest_todo_rounds`、`handback_chars`、`notes`、`moved_out`、`stuck_feedback`） | 轮次目录 | 15 |
| `<R>.handback.md`；定格参数 `--single-task`（`cut` / `tuning`） | 轮次目录 / 命令 | 15 |
| 按特征分组里作答的来源 `asked`（与 `picked`、`blind` 并列） | 会话侧四项核对（`feature_checks.py:172`）；15 写成「页面」，实际不上页面 | 15 |
| `fix_runs/`（`<编号>.json`、`<编号>.wait`、`<编号>.before/`）、`fix_run.lock`、本机 `outputs/annotation_fix_runs/` | 毛病记录目录 / 本机 | 17 |
| 运行记录状态 `running` / `done` / `failed` / `interrupted`；字段 `taken_waits`、`carried_runs`、`main_dir`、`local_dir`、`before_dir` | 修的运行记录 | 17 |
| 标记变量 `PATH2_FIX_RUN_REAL_ANNOTATIONS` | 修的运行的环境变量 | 17 |
| 说明记录扩展名 `.brief` | 修的模块 | 19 |

## 四、命令、文件、模块名（不上界面）

| 名字 | 是什么 | 票 |
|---|---|---|
| `annotation-fix` | 修的模块（skill 名，也是修的 worktree 名）；他用「修一下标注工具的毛病」等话触发（D22，已列在第一节） | 17 / 20 |
| `annotation-tool-fixes` | 修的分支 | 19 / 17 |
| `annotation-bug-finder` | 找毛病的代理 | 18 |
| `annotation-fix-review` | 独立审查代理（`.claude/agents/`）。**20 完成记录没列** | 20 |
| `tool_bug.py` | 记毛病的命令 | 03 |
| `round_step.py` 与子命令 `opened` / `asked` / `answered` / `revised` / `cancel` / `show` | 记一轮走到第几步 | 07 |
| `check.py handback`、`question_end.py` | 交还前的检查、题的结束 | 15 |
| `move_out.py`（`--feedback` / `--question` / `--sample` / `--chart` / `--whole-round` / `--not-moved` / `--say`）、`references/tool-bugs.md` | 挪出这一轮 | 16 |
| `transcript.py`；时间线标签「改写重发」「回退重说」「已记」 | 读对话记录 | 18 |
| `tool_fixes.py` 与子命令 `brief` / `decline` / `answer` / `apply` / `revert` / `status` | 合并与撤回修的提交 | 19 |
| 完成记录没列、按 git 记录认出处的：`replay.py`（04）、`questions.py`（05）、`remarks.py` 与 `internal_words.py`（10）、`days.py`（11）、`attach.py`（13）、`fix_run.py`（17）、`factcheck.py` 与 `version_diff.py`（21）、annotation-fix 的 `scripts/fix.py`、`scripts/rules.py`（20） | 会话侧命令，都在 `.claude/skills/annotation-round/scripts/` 或 `.claude/skills/annotation-fix/scripts/` | 见左 |

---

## 五、要他定的问题

按要紧排。每条写在决定什么、有哪几条路、推荐哪条。

### 1. `said` 一词多用，页面上两处意思不同

- 在决定什么：页面上同一个 `said` 指两件事。图上对话样本旁的 `said`（14）是「你在对话里说的、会话记成了样本」；反馈面板里那行 `said`（11）是「你刚在面板上点的改判」，带 `undo`——其实不是「说」，是点。存储里还有几处 `said`，大多是「他说的话」这层意思：毛病记录来源（03，他在对话里指出的）、题被他后来的话盖掉时的结束记录字段（15，`path2_web/annotation/backlog.py:505`）、按特征挂话时账本里他说的一处（13，`attach.py:72`）、四项核对里「sample 原话里说到」（`feature_checks.py:169`）。页面上那两处里，面板那处是点、不是说。
- 路 a（推荐）：只改反馈面板那一行的名字，让 `said` 只留给「对话里说的」。候选 `you`：正好和上一行 `skill` 成一对（skill 判的 / 你判的），也和页头该谁的 `you` / `skill` 是同一对词。代价：改一个键和悬停、几处测试。
- 路 b：都不改。两处位置不同（一个在图上，一个在面板里），但同一页一个词两个意思，违背命名规则「一个名字只占一格」（`GLOSSARY-MAP.md:20`）。

### 2. 四步名的词性不一

- 在决定什么：轮到他的两步是动词原形（`look`、`answer`，读作「该你看图」「该你答题」），轮到 skill 的两步是进行时（`asking`、`revising`，读作「skill 正在出题 / 改版」）。会话里的中文步名是同一个分法（看图 / 出题中 / 答题 / 改版中，`path2_web/annotation/round_step.py:76`），所以这是按「谁在做」分的，不是手滑。和它相抵的是命名规则第 1 条（`GLOSSARY-MAP.md:19`：动词指动作，过去分词、形容词指状态，进行时不在表里）；另外 `answer` 和说明里的 `answer`（他对那道题的作答，`RemarkItem.vue:19`）同名。
- 路 a（推荐）：统一成进行时 `looking` / `asking` / `answering` / `revising`。一种词性，顺手消掉 `answer` 的撞名；「该谁」旁边的 `you` / `skill` 已经说了，祈使语气丢了也不缺信息。代价：改 `annotate/progress.ts` 的取值与相关测试；中文步名可以不动。
- 路 b：照现在。祈使和进行时本身多说了一层「该你做 / 在等 skill」；代价是词性不一、`answer` 撞名留着。

### 3. 页头 `step` 与 new_step 的基准 node `step` 同名

- 在决定什么：页头写 `step 2/4`；new_step 的基准 node 也叫 `step`（阶跃，`path2/GLOSSARY.md:155`，`path2_apps/new_step/mapping.yaml:3`），会出现在行首、反馈面板的 node 按钮、逐天题的 `nodes step` 里。他现在标的正是 new_step。
- 路 a（推荐）：不改。页头的总带「k/4」，和 node 按钮长得不一样，不太会认错。
- 路 b：页头换一个词（如 `stage k/4`），彻底分开。

### 4. `later` 和同步冲突提示里的 `later` 同名

- 在决定什么：答题那一块的 `later` 是「先放着」；两台机器改了同一处时的冲突提示里早就有一个 `later`，意思是「生效的那次修改」，和 `earlier` 成对（`components/AnnotationNotices.vue:20-21`，本 effort 之前就有）。
- 路 a（推荐）：不改。冲突提示很少出现，且总是 `later` / `earlier` 成对、后面跟机器名和时刻，样子差得远。
- 路 b：给 D19 的 `later` 换个词（如 `hold`）。

### 5. 页面悬停里出现了「待办」

- 在决定什么：spec §7.2 说「观点」「待办」「毛病记录」只在会话里说、页面上不出现，但 `later` 的悬停写「先放着（连同附的话进待办）」（`QuestionList.vue:319`），`orphan` 的悬停写「没待办」（`QuestionList.vue:262-263`）。
- 路 a（推荐）：改这两句悬停，不用「待办」这个词，改用界面上已有的说法讲清「先放着的题和附的话下一轮还在」（措辞随 25 定）。
- 路 b：照留，等于承认「待办」上了界面，按命名规则第 6 条（`GLOSSARY-MAP.md:34`）它要进词表。

### 6. 其余同名，推荐都不改、只让他知道

- `old` / `new`：起草题卡片的 `old`（旧句）、`new`（新句），和行首块上的 `old`（块来自旧版 app，`components/LinesEditor.vue:29`）、反馈面板的 `old nodes`（`FeedbackPanel.vue:77`）、特征改名二选一里的 `new` 按钮（另起一个同名新特征，`LinesEditor.vue:153`）同名。意思都还是「旧的 / 新的」，只是指的东西不同；卡片里已把「新建特征」改叫 `new_feature`，避开同一张卡里撞名。要彻底分开可把卡片改成 `before` / `after`。
- `asked`：页面上只有一处（侧栏 feedback 页的行标签，来自答题）。存储里另有三处：步记号 `asked`（07，skill 摆完题了）、命令 `round_step.py asked`、毛病记录状态 `asked`（03，改成问他了）。页面上不撞。
- 数据层同名（不上界面，过目分量轻）：账本的 `places`（一处一处的值，08）和词表里的 `places`（对照窗，页面上 `places n`，`path2_web/GLOSSARY.md:138`）同名；账本一处的种类与条件字段 `segment`（08）和 `trend segment`（走势区段，`path2/GLOSSARY.md:27`）撞词根；待办 `when` 的取值 `next`（08）和页头 `next` 一格同名；升级题的值 `mark`（08）和步记号 `mark` / `marks`（07）同名。都只在存储里，推荐不改，记下即可。
- `deferral` / `deferred` / `later`：`deferred`（说明：工具出毛病、这一轮先不做）和 `deferral`（题型：同一处第二次被挪出去、请你定，`.claude/skills/annotation-round/references/questions.md:43`）是同一件事的前后两步，同词根是对的；`later` 是他自己选的「先放着」，是另一回事、词根也不同。

### 7. 词表只发提示、经 `/grill-with-docs` 改（本票不直接改）

- `path2_web/GLOSSARY.md:69-71`「rally、random、charts」写的是三页，现在多了第 4 页 `questions`。
- `path2_web/GLOSSARY.md:80` feedback「来源记 `picked`」：现在答「不是」的作答（`asked`）也是 feedback（05 提的）。
- `path2_web/GLOSSARY.md:93-95` upheld / cleared「只认用户亲口说的：逐天题里他选的，或两轮之间他在对话里直接说的」：少了反馈面板上点的改判（11 提的）；也没提 `skill_upheld` / `skill_cleared` 这一组（D18）。
- `path2_web/GLOSSARY.md:85`、`:95`、`:99`、`:111` 还提改版报告或处理清单（21 提的）；`:111` 的「在报告里写明读成了什么」现在由 `read_as` 说明顶替。
- `path2_web/GLOSSARY.md:101` `review`：D2 定了不动，照留。
- 新词要不要进词表（spec §7.2、Further Notes）：四步名、`questions`、`read_as`、`wrong`、`drop` / `later`、`skill_upheld` / `skill_cleared`、`said`、`drafted`、`remarks`、`deferred`；连同「pattern 是最粗的特征」。

### 8. 顺带发现（不是命名问题；只读了代码、未开页面核）

对照窗（点 `places` 打开的那个）里，由答题带出的反馈（`asked`）也标成 `feedback`，悬停写「feedback：你自己挑的」（`components/AtomPeek.vue:202`；归类在 `annotate/atomPeek.ts:87`，只分盲看标记和 feedback）。对 `asked` 那几条，这句说错了来路，正好是 D14 要防的「skill 挑来问的日子和他自己挑的混在一起」。是小修，由 25 决定顺手改还是另开票。
