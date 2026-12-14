# 其余选择题：读法、盖不盖、粒度、挂哪、上限、修工具转的题

Status: ready-for-agent
Progress: done
Claimed: 2026-12-14 parallel-tickets ticket-06 @ worktree impl/06-choice-question-types
Blocked by: 05

## Purpose

skill 遇到要他定的事，都能出成一点就答的题（推荐项在前、可附一句话），不再在会话里问「你什么意思」，也不悄悄替他定。

## Source

- spec `.scratch/skill-led-annotation/spec.md`：§1.3 第一条；§4.1「进答题那一块的题」与「推荐项放第一」；§2.3 粒度题；§2.4「盖掉 X / 两句都留」与挂哪的题；§4.7 上限那层意思的题；§5.6 修工具转成的题；§5.1 第二次挪出去的题；§4.1「会话里当场问过他没答的」；用户故事 23、43、50、53、56、58、66。
- D3、D14（其余题型的作答记录）。

## Inherited Direction

- 共用执行边界全部。
- **照 05 钉下的接口加题型**，不改已有字段（D14、D15）。
- **问「该怎样」不问「你什么意思」，推荐项在前**（§1.3）；每道能答「不问了」「先放着」（§4.1）。防：会话替他做判断。
- 新旧句题先一句说是关于哪件事（§3.2）。
- 会话里当场问过他、他没答的，也进答题那一块（§4.1）。防：问过一次他没理就再没人提。

## What to build

- 一种通用的选择题：一句「关于哪件事」、题干、两三个选项（推荐的标出、排第一）、可附一句话（能引用特征）；可贴着某只股票某天，也可不带图。题型字段区分来源，供 15 的检查与 SL-V4 分类。
- 会话侧命令按题型摆题、读回作答；把会话里当场问过他没答的一道补进答题那一块。
- 页面显示与作答；作答记录照 D14。
- skill 文字：05 那份「题与回答」里补上这些题型。

## Scope and exclusions

- 起草题（12）、逐天读不出的题（11）、「读成 X」（10）不在这里。
- 什么时候该出这些题由各自的票定：粒度、挂哪、盖不盖在 13；上限、挡正样本、连着两轮在 15；第二次挪出去在 16；修工具转的题在 19、20。

## Acceptance criteria

- [x] e2e：每种题型各摆一道，推荐在前、附话可带特征引用；作答、「不问了」「先放着」读回正确。
- [x] 不带图的题照样能答。
- [x] 05 的「该不该买」题照旧（回归）。
- [x] 后端单测、vitest、挑出的页面测试通过。
- [x] 未安排人审：这些题好不好答；原因：后面的票只经接口出题，改摆法不用重做它们；上线后第一轮由 SL-V2 看。

## Validation responsibility

- 无收口；为 SL-V2、SL-V4 交付量得了的东西。

## 完成记录

合回提交 `c5449e94`（本票分支尖 `b4779374`）。全量与页面测试挑选在 `f306fe5c`（调度分支 `9ce76924` 合进来之后）上跑。证据在 `evidence/06/`：`tests.md`（测试结果）、`compat.md` 与 `compat.py`（兼容核对与它的脚本）、`review-standards.md` / `review-spec.md`（两轴代码审查与处理）、`questions-choice-card.png`（答题那一格截图，临时后端）。

**做了什么**

- 题的存法（D15 接口，只做加法）：`path2_web/annotation/questions.py` 加选择题，格式写在模块说明「选择题」。`type` 取 11 种来源之一（`reading` 读法、`supersession` 盖掉还是两句都留、`granularity` 粒度、`placement` 挂哪个特征、`cap` 上限那层意思、`collision` 和正样本相撞、`orphan` 还在买却什么都没做的反馈、`escalation` 连着两轮还在买、`deferral` 第二次挪出去、`fix` 修工具转的、`chat` 会话里问过没答的）。各来源字段相同：`topic`（一句关于哪件事）、`text`（题干，必有）、`options`（两三个白话选项，键按先后为 a、b、c）、`recommendation`（推荐的选项键，必有），可选 `symbol` + `date`（贴着那张图，两个都带或都不带）。选择题没有 `about`、`other`、`unannotated`。`schema` 仍是 1，「该不该买」的题字段与写出的文件逐键不变。
- 回答的存法（D14 接口，只做加法）：`store.py` 的回答记录加取值 `value: choice` 与可选字段 `option`（`OPTION_KEYS` a / b / c，只跟 choice、choice 必带）。store 只查形状，不对题文件。
- 读回：`questions.answers(read_result, questions=None)`，给了题就在选择题的作答上带选项原文 `option_text`；`Answer` 加 `option`、`option_text`；`to_dict` 只在选择题作答上多这两个键。另有 `option_text(q, key)`。
- 会话侧命令 `scripts/questions.py place` 加 `--type`、`--topic`、`--option`（可给多次）。原来的「该不该买」调法和输出不变。`open` 与 `answers` 显示题型中文名、不带图的写「不带图」、选项与推荐；`answers` 显示「选了 b『…』」。
- 页面（答题那一块）：
  - 选择题一行：（带图的才有股票与日期）pattern、题型、截一截的 topic；题开着时 topic 只在答题格里显示整句。
  - 点开：带图的落到那张图的 compare、当前日竖线停在那天；不带图的只摆开答题格，图不动。
  - 答题格：`topic`、题干、选项。选项是会话写的白话（正常字体、浅灰底），一行一个，推荐的排第一、标 `rec`。再加 `drop` / `later`、附话（写特征名就引用，`refs` 列出）和 `save`。没点选项时标 `need choice`。
  - 选项不看当前 app 买不买，落不了图也答得了。
  - 刚答那一行显示选项原文，`undo` 照旧。
- 页面内部：「点了一个选项」这种答法在页面代码里叫 `option`，存进标注时写成 `value: choice`。
- skill 文字：`references/questions.md` 加「选择题」一节，包括各 `--type` 从哪来；表里没单列的「该怎样」题按 `reading` 摆；写法上 topic 带日期、只问「该怎样」、选项写清选了会怎样、推荐必带、能贴图就贴、要名字的选项写明附话；会话里问过他没答的照 `chat` 摆。读回表加「选了一个选项」一行；题的结束方式里「他答了」含选了选项。SKILL.md 只改了说明索引里 questions.md 那一行的状态，并删掉「还没做出来的」里 06 那一行。

**验收**

1. e2e `path2_web_ui/e2e/questions-choice.spec.ts`（临时后端、临时轮次目录、临时标注目录）：
   - 命令摆 11 种来源各一道，页签数 11、前 5 道摆开、`more` 展开，行上题型依次对得上。
   - 每道点开：推荐的选项排第一、标 `rec`，另有 `drop` / `later`，没有 yes / no / other；不点选项存不了。
   - 带图的那道落到 compare、竖线停在那天，点不是推荐的选项、附一句带「派发」的话（`refs` 列出）存下；不带图的那道图不动、没有落图的毛病，点推荐的存下；第三、四道分别 `drop`（附话）、`later`。
   - 命令读回四条：选项键与原文、附话、时刻到秒、机器名 `e2e`。
   - 第五道选了再 `undo`，题摆回来、读回仍是四条。
2. 不带图的题照样能答：同上第二道，另有 vitest（选项不看图就存得了）。
3. 05 的「该不该买」题照旧：`e2e/questions.spec.ts` 断言没改，通过；后端 05 的单测断言没改，通过（命令的「该不该买」输出逐字不变）。
4. 后端单测（每种来源摆得出、15 种不合格被拒、读回带选项原文、命令；回答记录 choice 的三种拒法与键序）、vitest、全量、页面测试挑选都通过，见 `tests.md`：全量 206 个单元通过、已知失败 5 个（清单里登记过）；页面测试挑中全部 58 个单元，通过 57 个，已知失败 1 个（清单里登记过）。
5. 兼容（共用边界 10，`compat.md`）：
   - 现有标注副本（346 个批次）用新旧代码读，结果逐字节相同（sha256 同票 05）。
   - 旧代码读到 `value: choice` 的回答记录，报 `AnnotationFileError …多出 ['option']`，整个目录读不出、点名批次文件。
   - 旧代码读到选择题文件，列为读不出（题型不认识），不当成「该不该买」的题摆。
   - 重放：会读题与回答的代码只有本票改的那几处，04 的重放比的东西读不到它们，没有重跑。
6. 计数（共用边界 5）：本票验收不拿 spec 里的计数当判据。

**给 08（点名）**

- 选择题的作答是回答记录：`value: choice`，选项键在 `option`。时刻与机器名照 05 取自写它的那条操作：`Answer.at` 到秒，`Answer.machine`。
- 选项原文只在调 `answers(read_result, questions)` 时有。
- 题上没有「它问的是哪一处 / 哪条反馈」的字段。`escalation` 这类在 08 看来是「一处的值」的作答，现在从题认不出是哪一处，要的票往题上加可选字段。
- 已用 SendMessage 告诉 ticket-08。

**改了的共享机制（给后续票）**

- `questions.TYPES` 多了 11 种选择题来源，`CHOICE_TYPES`。题型名是页面上看得到的固定文字，会话侧命令有中文名表，页面有悬停说明表。加来源要同时改这三处和 `references/questions.md` 的表；命令的中文名与 `TYPES` 对不对得上，由单测守着。
- `store.REPLY_VALUES` 加 `choice`，新 `OPTION_KEYS`、回答记录可选键 `option`。
- `questions.answers` 多一个可选参数，`Answer` 多两个字段。
- 前端：`Question` 变成 `BuyQuestion | ChoiceQuestion`；`QuestionChoice` 多 `option`；`AnswerDraft` 多 `option`；`LastAnswer` 多 `option`；`AnnReply` 多 `option`；`ReplyValue` 多 `choice`；`model.ts` 新 `OPTION_KEYS`。
- 核对了用到题型的未开始票 10、11、12、13、15、16、19、20、21，条文仍成立，没改：
  - 13、15、16、19、20 写的「用 06 的题型」已有对应来源。
  - 10 要的「他点的那个选项的原文」由 `answers(…, questions)` 的 `option_text` 给。
  - 11、12 照 05 的接口另加自己的题型。

**agent 默认（共用边界 8）**

- D3：照 05（首屏 5 道、按 rank）。
- D14、D15：只做加法，见上。
- D19：`drop`、`later` 照用；选择题没有新的回答界面词，选项是会话写的白话。

**界面新词（25 上线前给用户过目，共用边界 7）**

- 题型名 `reading`、`supersession`、`granularity`、`placement`、`cap`、`collision`、`orphan`、`escalation`、`deferral`、`fix`、`chat`。
- 答题格里的 `topic`、`need choice`（05 已有）。
- 数据字段：题的 `topic`、`options`（`recommendation` 在选择题上取选项键）；回答记录的取值 `choice` 与键 `option`。

**超出票面的、与审查的处理**

- 来源里的 `orphan`（还在买、什么都没做的反馈）不在本票 Source 里。但票 15 的 What to build 写「自动成题：还在买却没有去处的……（用 06 的题型）」，所以给了它一个来源名；什么时候出由 15 定。
- skill 文字里「表里没单列的『该怎样』题按 `reading` 摆」那一段，是合回前对照现行 SKILL.md 与 references 里每处「出题」补的，免得选择题的来源名单漏掉现行的题。
- 他自己两处标注打架的题，推荐后标的那处。依据是 spec §2.2「同一处两边都有值时取时刻晚的」；SKILL.md「不替他挑一边」照旧，推荐不等于替他定。
- 没改的坏味道，理由见 `review-standards.md`：
  - 11 种来源分在几处，每处是不同的东西：取值、中文名、悬停说明、skill 的表。
  - 「该不该买」的 drop / later 与 yes / no 同一行，是 05 的摆法。
  - e2e 小函数各 spec 自带，是本仓库惯例。
  - 两类题分支是形状本身。
  - `answers` 的可选参数保住 05 的签名。

**实施中自己定的**（实现上的选择）

- 选项存成字符串数组、键按位置 a / b / c，回答只存键，不在回答里抄原文。题文件摆下后不改，读回时由题给原文。
- 推荐在选择题上必有。依据是 spec §4.1：除没标过的买点、逐天读不出的日子之外，「其余推荐项放第一」。
- 选项两三个（`MIN_OPTIONS` 2，至多 `OPTION_KEYS` 的 3 个），照票面「两三个选项」。
- 「该不该买」的题在命令输出里不加题型名，05 的输出逐字不变。

**局限**

- store 不核 `option` 是不是那道题有的选项、那道题是不是选择题：题在轮次目录、两个目录同步先后不保证。对不上时读回的 `option_text` 为空，命令显示「题里没有这个选项」。
- 选择题不能规定某个选项必须附话。要名字的情形靠 skill 文字：选项写明附话，没附就在会话里问，再不答照 `chat` 摆。
- 题上没有「问的是哪一处」的字段，见「给 08」。

**写到共享位置的**：主目录本票票文件（锁内提交）。真标注、主目录轮次目录、`datasets/` 没写。兼容核对的副本与旧代码在 scratchpad。

未安排人审：这些题好不好答；原因：后面的票只经接口出题，改摆法不用重做它们；上线后第一轮由 SL-V2 看。

未安排人审：11 个题型名与 `topic`、`choice`、`option` 这些名字（他要学的词）；原因：照共用边界 7 在 25 上线前一并给他过目，改名只动名字表与悬停说明。

## Comments

- 2026-12-14 拆票：人审规划按 `docs/agents/review-planning.md` 写（未安排人审行由拆票时按推荐写）。
