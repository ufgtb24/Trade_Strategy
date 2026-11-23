# 会话读原话的四条要求

Status: ready-for-agent
Progress: done
Claimed: 2026-11-22 parallel-tickets ticket-05 @ worktree impl/05-session-reading-four-rules
Blocked by: none

## Purpose

你写下的每一句话在会话那里都有去处、按你给的日期和定义去读、照字面当真，读错时不再「结果看着是对的」——从下一轮起，旧反馈上就成立。

## Source

- [spec](../../feedback-atom-concept/spec.md)：第 12 节「四条要求」；第 12 节「K1 里『每一句、每个原子』按什么单位核」的旧反馈那一条；「agent 默认」D24 里 `line:<记录编号>/<行号>`；第 13 节「会话读原话」表；Problem Statement 第 7 条。
- 决定票：[票 07 new_step 下一轮照现行流程读最新 4 条反馈](../../feedback-atom-concept/issues/07-current-flow-trial-round.md)。

## Inherited Direction

- 共用执行边界全部。
- **不等新写法**：四条要求在旧反馈上就成立（旧反馈「按句（编号行）核」），本票只做旧形状上能做的那部分；新形状的单位（一行、原子、原子之外的字）由 21 加。
- **要求 1**：每一句（含推断、理由那半句）在账本里有去处——译成了哪条条件、读的哪段；进了哪道题；或者不改、为什么不改。「被别的条件挡掉了」不算另一句的去处。防的是：一句话不见了，页面却显示改好了，之后没有地方提醒它还开着。
- **要求 2**：定义过的词按定义读；用到没定过后果的情形就出「该怎样」的题，不拿会话自己加过的话补上。
- **要求 3**：话里给了日期就按它读、按它量，app 的头不一致时每一头当事实摆出来，给你的数字写明按哪种切法量，比对你明说的切法不用容差。
- **要求 4**：照字面当真，不请你解释、复述或回忆；几种读法时取最贴字面的、把读法写在账本里那句话旁边；你原话里已经写了差别时先去图上量，量过分不开再出题。防的是：把你的话不当话、让你的标注白做；读法不落纸，下一轮只能重新猜。

## What to build

- skill：四条要求写进对应的步骤（读齐输入、出处理清单、出题、改版报告、记账）。
- 轮次检查：旧反馈的 note 有几行时，每一行要被清单里某一条的覆盖标记覆盖（`line:<记录编号>/<行号>`）；只有一行的照旧由覆盖这条反馈的标记覆盖。
- 账本能在一句话旁边记下会话取的读法（写法由执行者在现成 `ledger.py` 里定，列进完成记录）。
- `.scratch/annotation-round-scripts/spec.md`「轮次检查模块」加一句指向本 spec 第 12 节。

## Scope and exclusions

- 不加新形状的检查（K1 的原子与行、K2～K5 在 21）；不改行首读法（20）。不重写已有的旧反馈。

## Acceptance criteria

- 轮次检查测试（`tests/path2_web/test_annotation_round_checks.py` 的做法）：三行 note 的旧反馈只覆盖了两行时不过、指出缺哪一行；三行都覆盖时通过；单行 note 由反馈级标记覆盖时通过。
- 第 13 节「会话读原话」表八行：能由脚本判的各一例，其余在 skill 里有对应文字，完成记录列出各在哪一步。
- 账本记读法的测试一过一不过。
- 「上线时同步改」分给本票的条目改好。后端单测全过；改动文件里 grep `docs/research` 为空。
- `未安排人审：四条要求写进 skill 后，会话的读法是不是你要的；原因：下一轮改版报告就是你审它的地方，按报告做的改动要你在两轮之间同意`

## Validation responsibility

- `AF-V1`：参与（按句核的那一半）；家在 21，收口在第一轮新写法的 annotation-round。

## 完成记录

- **合回**：`impl/05-session-reading-four-rules` 用 `--no-ff` 合进 `annotation-path2`，合并提交 `9b15a9e`。测过的代码版本是 `2da4484`，之后只有一个提交改了测试记录。开工后调度分支前进到 `d84aaf4`（票 09 合回），已先合进本票分支 `733a6b9` 再测。
- **做了什么**
  - **处理清单按句核旧反馈**（`path2_web/annotation/round_checks.py` 的 `check_plan`，`plan_marks`）：
    - 旧反馈（不带 `lines`）的 note 有几行时，每一行都要被清单某一条用 `line:<记录编号>/<行号>` 覆盖。几行可以落在不同的条、不同的段。
    - 反馈编号本身照旧要被覆盖，按句核是加上去的；只有一行的 note 照旧只由反馈编号覆盖。
    - 同一个 issue 共用一段 note 的几处，每一行一个去处就够，写哪一处的编号都算。
    - 清单里写的 `line:` 对不上这一轮的反馈、样本，或对不上它 note 里有字的行，也报。
    - 报错写明是哪条反馈、哪只股票哪几天、第几行、那一行的字。走完（`finish`）照样逐行核。
  - **行号的数法**（`plan_marks.note_lines`，清单、账本、摘要共用一份）：
    - note 按换行拆，从 1 起。只有空白的行占一个号，但不算一句话、不要求去处。
    - 不认用户自己写的「1.」「2.」（YYAI f-pc-113 就没写编号）。
    - 这样数出来的行号，和旧反馈标准化后 `lines` 的下标一致（D11、D41「只在已有换行处拆」）。
  - **账本记会话取的读法**（`ledger.py` 的 `reading_sentence`、`record_reading`、`readings`，命令行 `scripts/ledger.py reading`），写法由本票定：
    - 格式：`读法（会话读出）：<记录编号>/<行号> #<那一行的指纹> 读作：<读法>`。记录可以是反馈，也可以是样本。
    - 指纹是那一行字的 sha1 前 6 位。spec 第 12 节「账本」说用户的陈述留在标注里、不抄进账本，所以句中只记行号和指纹，不抄原话。
    - 接在 `from` 含这条记录的那一行后面，开头词不动。没有这样的行就 `--new` 新起一行，开头词缺省 `noted`。只当理由、不译成条件的半句（「机构吸筹不足」）也这样记。
    - 写之前核两件事：这条记录在标注里，第几行有字。对不上、接的行 `from` 不含它，都拒写，原文件不动。同一行重记同一条不写。
    - 这一轮里记账给 `--round <R>`：按定格时的标注取那一行，指纹对的是会话读到的那一版字。两轮之间记的不给。
    - 这句只能由 `reading` 写：标志「读法（会话读出）」加进了固定句表，自由文字里写它就拒。它不进 `decisions`，和引特征条目同在一行时两样都认得出。
  - **摘要**（`revision.round_digest`）：
    - issue 一节里，旧反馈的多行 note 逐行标出「第 k 行 >」。单行的照旧整段引用。
    - 账本里记的读法，所指的那一行记下之后改了字（指纹对不上）的，在那个 issue 或那张样本下标「读法过时」：不再照它读，照现在的字重读。
  - **skill**（`.claude/skills/annotation-round/`）：
    - 新加 `references/reading-feedback.md`，写四条要求。每条都写了：规矩，防的是什么，第 2、3、4、7、8 步各怎么做，第 13 节的拦放例子。
    - `SKILL.md`：开头加四条要求的指针。第 2 步：定义过的词、日期、读法。第 2 步完成标志：每一句都说得出去处。第 3 步：每一句有去处、逐行写 `line:`、定义过的词用到没定过后果的情形进第二段。第 4 步：题问「这里该怎样」。第 7 步：数字写明切法、链接两头同一种切法。第 8 步：用 `reading --round` 记读法。
    - `references/checklist.md`：归段规矩加「原话的每一句都有去处」，给用户看的格式写明交代的是第几行、数字写切法，出题加「这里该怎样」那条。分不开题：原话里已经写了差别的，先去图上量。`@covers` 加 `line:`。
    - `references/ledger.md` 加「读法」一小节，`references/writing-app.md` 第 3 节第 3 条接上指针。
- **验收对照**（命令与结果见 `evidence/05/test-runs.md`；真数据只读核对见同一份）
  - 轮次检查（`tests/path2_web/test_annotation_round_checks.py`）：
    - 三行 note 只覆盖了两行，不过，指出缺第 1 行：`test_plan_three_line_note_missing_one_line`。
    - 三行都覆盖，可以分在几条、几段，通过：`test_plan_three_line_note_all_lines_placed`。
    - 单行 note 由反馈编号覆盖，通过：同一个测试里的 f-pc-2。
    - 另有：反馈编号本身照旧要被覆盖（`test_plan_line_is_on_top_of_the_feedback_itself`）；`line:` 指向不存在的反馈、样本或行（`test_plan_line_token_must_point_at_a_real_line`，三例）；共享 issue 共用的 note（`test_plan_shared_note_lines_need_one_place`）；新写法这里不核（`test_plan_new_shape_lines_are_not_checked_here`）；走完逐行核（`test_finish_needs_every_line_of_an_old_note`）；摘要标行号和「读法过时」（`test_digest_numbers_old_note_lines_and_flags_stale_readings`、`test_digest_flags_stale_readings_on_samples`）。
  - 账本记读法，一过一不过（`tests/path2_web/test_annotation_ledger.py`）：
    - 过：`test_reading_written_and_read_back`。接在已有行后面、认得回来，和引特征条目同在一行两样都认得出；不译成条件的半句落在新起的 noted 行上；重记不写；样本的 note 也能记。
    - 不过：`test_reading_refused`，六例，原文件逐字不变：那一行不存在、反馈不在这个 pattern 里、接的行 `from` 不含它、`--from` 不含它、行号不是正整数、自由文字里手拼。
    - 命令行：`test_ledger_cli_reading_reads_feedback_from_annotations`、`test_ledger_cli_reading_with_round_uses_the_frozen_note`。
    - 行号与指纹：`tests/path2_web/test_annotation_plan_marks.py::test_line_token_and_note_lines`。
  - 第 13 节「会话读原话」表八行：

    | 那一行 | 拦 / 放 | 落在哪 |
    |---|---|---|
    | JZ 第 1 句只写「这一版会被第 2 条挡掉」 | 拦 | 脚本只判一半：这一句完全没有去处时拦（`test_plan_three_line_note_missing_one_line`）。清单里挂了 `line:`、正文却只写「会被第 2 条挡掉」的那一半，脚本查不出，归 `reading-feedback.md` 第 1 节（「一句的去处是它自己说的东西被谁接住」）、SKILL 第 3 步 |
    | 「旧平台斜率量过分不开…不改」记进账本；「机构吸筹不足」记成「理由，不译成条件」 | 放 | 脚本：各行都有去处就过（`test_plan_three_line_note_all_lines_placed`，第 1 行放在第三段写着这两句），账本记得进（`test_reading_written_and_read_back` 里的 noted 行）；文字在 `reading-feedback.md` 第 1 节、SKILL 第 8 步 |
    | 删掉「坐实派发」，按会话加的话处理 | 拦 | `reading-feedback.md` 第 2 节；SKILL 第 2、3 步，checklist 归段规矩 |
    | 出题「GOVX 这种慢慢吐回去……该出局还是暂时利空？」 | 放 | `reading-feedback.md` 第 2 节；SKILL 第 4 步，checklist「出题」 |
    | 「JZ 6 根」不写切法；链接拼成「01-04～01-13」 | 拦 | `reading-feedback.md` 第 3 节；SKILL 第 2、7 步，checklist「给用户看的格式」 |
    | 「JZ 按你写的 01-05→01-13 是 7 根；app 切成 01-04→01-11 是 6 根」 | 放 | 同上 |
    | 「你写 01-05 时是在说阶跃起点吗」 | 拦 | `reading-feedback.md` 第 4 节；SKILL 第 4 步，checklist「出题」 |
    | 「JZ 阶跃起点该算 01-04 还是 01-05」 | 放 | 同上 |

  - 「上线时同步改」分给本票的几条都改了：第 12 节四条要求写进 skill；`.scratch/annotation-round-scripts/spec.md`「轮次检查模块」加一句。另外两处是照先例顺手补的：
    - 「会话账本写入模块」也加了一句。分配表把这一句给了 04，但本票新加了一种账本句子。
    - 旧 spec 6.14 第 2 步补了半句。这一段分配表归 19，这里照 04 的先例，先补本票加的摘要两项。
  - 改后的新文字请过目：
    - 旧 spec 6.13「检查」新加一条：「会话读原话：多行 note 的旧反馈每一行在处理清单里都要有去处（三行只覆盖两行不过、指出缺的那一行；三行都覆盖、单行由反馈本身覆盖都过）；账本记会话取的读法，记在存在的那一行上写得进、读得出，那一行不存在、或在自由文字里手拼的拒写；」
    - 旧 spec 6.14 第 2 步「全部 issue」括号里加：「旧反馈的多行 note 逐行标出行号，处理清单要给每一行一个去处；账本里会话记的读法所指的那一行改过字时标「读法过时」」。
    - round-scripts spec「轮次检查模块」的检查内容加：「用户原话的每一句都有去处：旧反馈的 note 有几行时每一行都被某一条覆盖，只有一行的由反馈编号覆盖；单位与理由见 `.scratch/feedback-atom-concept/spec.md` 第 12 节「四条要求」第 1 条与「K1 里『每一句、每个原子』按什么单位核」」。
    - round-scripts spec「会话账本写入模块」加：「**条件行记会话取的读法**（用户原话的一句有几种读法时，会话取的那种记在那一句旁边，后面的轮次照着读）：出自 `.scratch/feedback-atom-concept/spec.md` 第 12 节「四条要求」第 4 条；写法见 `ledger.md`「读法」。」
    - 6.13「说明书」没补：本票不改页面，你没有要学的新用法。
  - 后端单测：2123 过、2 跳过、6 失败。6 个失败和票 04 记的是同一批，与本票无关。改动文件里，`docs/research` 只出现在两份审查报告的检查项名字里。
- **没做的、留给后面的**
  - 脚本只要求旧反馈的行有去处。正样本 note、盲看理由按句核，归 21。`line:` 已经认 `s-` 编号，写了也核对得上。D24 的写法 `line:<记录编号>/<行号>` 没有收窄。
  - **空档**：09 合回后，你用新编辑器写的多行反馈带 `lines`，属于新写法。21 做出来之前，它们没有逐行检查，只照旧要求反馈编号有去处。
  - 一行里的半句（如 GOVX 第 3 行的「坐实派发」）有没有去处，「会被第 N 条挡掉」算不算去处，脚本都查不出。这两样靠 skill 文字，由会话在清单那一条的正文里交代。
  - 下一轮 new_step 的清单要多写 15 个 `line:`：6 条多行反馈，共 15 行。最近一轮 2026-11-19-1 已经走完，没有半截的清单要补。
- **动到的共享机制**（给 19、20、21）：
  - 摘要 issue 一节 note 的显示，以及「读法过时」，样本一节也有「读法过时」；
  - `plan_marks` 的行号函数：`note_lines`、`old_note_lines`、`line_problem`、`line_mark`、`line_token`、`line_address`；
  - 账本固定句表多了「读法（会话读出）」；
  - 处理清单多了 `line:` 编号。

  未开始的票没有条文因此变假，没改别的票。
- **审查**（`evidence/05/review-standards.md`、`review-spec.md`）。修了的：
  - 删掉没实现的「按行首核」说法；
  - skill 文字限定成「旧反馈」；
  - 取行、报错、要逐行给去处的判断、`line:` 的生成，都收进 `plan_marks` 一处；
  - 改了两处变量名；
  - skill 里重复的段落改成指针，第 4 步的禁止式写法改成正面说法；
  - 要求 2 接进第 2、3 步；
  - `line:` 和读法都认样本编号，同 D24；
  - 读法加 `--round`，指纹按定格时的标注取；
  - 测试说明写清第 13 节第 1 行脚本只判一半。

  合回前又自查了一轮：
  - 去掉禁止式写法时，要求 4 的「不请他解释、复述或回忆」被一起删了，已放回 `reading-feedback.md` 第 4 节，和正面说法配对；
  - 样本上的读法原来没有过时提示，补上了；
  - 走完逐行核补了一例测试。

  没改的坏味道：
  - `_RE_READING` 里的编号写法是内联的。它是固定句识别的正则，和 `_RE_CITE` 同一种写法，抽出来反而要拆开别的正则。
  - 跨模块调 `_pattern_objects`、`revision._short`，和现有命令行外壳的写法一致。
- **起名**（照 `GLOSSARY-MAP.md`「命名规则」）：
  - 子命令 `reading`，名词；
  - 固定句「读法（会话读出）」，和已有的「引特征条目（会话读出）」同一种写法；
  - 摘要标记「读法过时」；
  - 文件 `references/reading-feedback.md`。

  「读法」在 `path2/GLOSSARY.md` 里只出现在「释义」词条的 `_Avoid_`，那里注明它平时指会话怎么读一条反馈，本票用的就是这个意思。它现在成了账本里的固定句：要不要进词表，你定。
- **没改的**：`SKILL.md` 的 `description` 没改。本票加的都是一轮里的内部步骤，你会说的话没有变。
- `AF-V1`：本票只参与按句核的那一半，状态仍是未验证。家在 21，收口在第一轮新写法的 annotation-round。
- `未安排人审：四条要求写进 skill 后，会话的读法是不是你要的；原因：下一轮改版报告就是你审它的地方，按报告做的改动要你在两轮之间同意`

## Comments

- 人审行写自拆分时的建议，用户 2026-11-22 批准拆分时一并认可。
