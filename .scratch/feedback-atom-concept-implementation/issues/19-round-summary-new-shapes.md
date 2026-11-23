# 会话读齐新写法：摘要、变化、round 文件

Status: ready-for-agent
Progress: done
Claimed: 2026-11-22 parallel-tickets ticket-19 @ worktree impl/19-round-summary-new-shapes
Blocked by: 08, 13

## Purpose

会话每轮读输入时，每句话指哪段、每份切法记录现在怎样、上一轮以来改了什么都直接摆在摘要里，不必从文字里猜，不挂反馈的切法记录也不会漏。

## Source

- [spec](../../feedback-atom-concept/spec.md)：第 12 节「摘要（每轮读齐输入）多出的」（被点名的特征那一项 04 已加）；第 5 节「上一轮以来的变化」（行首、原话与原子、切法记录三样；特征定义那样在 01）、「round 文件」；第 3 节「有切法记录的股票算『标过』」（定格前抽看、定格与改版报告重跑）、「一份记录改了……进『上一轮以来的变化』」；第 8 节会话读正样本 note、盲看理由；「agent 默认」D19、D25；Testing Decisions 第 3 条（摘要、变化求差）。
- 行首研究 `round-side.md` 第 3 节（3.1、3.2）是细则出处（`docs/research/2026-11-20_line-head-node-period/round-side.md`，只供执行者查，产出不引用）。

## Inherited Direction

- 共用执行边界全部。
- **只依赖存储与核对函数**：本票读 08 的格式、调 13 的函数，测试直接构造磁盘上的标注；不等界面票。读标注只经 `read_annotations`。
- **摘要多出的各项**照第 12 节「摘要（每轮读齐输入）多出的」，其中切法记录一节要含不挂反馈、不挂样本的。防的是：这些切法记录被漏掉。
- **「上一轮以来的变化」多比的三样**照第 5 节「上一轮以来的变化」。防的是：会话不知道按旧段翻出、已入账的条件可能不再成立。
- **round 文件**照第 5 节「round 文件」，范围按股票收窄、不按 node 收窄，实现时量过文件大小写进完成记录（D25）。防的是：现象时段的落点要用到没被点到的 node。
- **「标过」**照第 3 节「有切法记录的股票算『标过』」的后两条（定格前抽看、定格与改版报告重跑）。防的是：只有切法记录的股票没有改之前的对照。

## What to build

- 摘要（`path2_web/annotation/revision.py` 一带）、变化求差（`changes.py`）、round 文件、定格前抽看（`pool_sample.py`）与定格范围按上面改。
- skill 第 2 步「读齐输入」写明这些新内容怎么读（读的规矩本身在 20）。

## Scope and exclusions

- 不改账本写法、读行首的规矩（20），不加 K1～K5 与报告新节（21）。

## Acceptance criteria

- 摘要测试（`tests/path2_web/test_annotation_revision.py` 的做法）：构造带行首、现象时段、原子、共享行、切法记录（含一份不挂反馈也不挂样本的）的标注，摘要给出逐行行首、切法记录一节、按原子分组、现象时段落点、原话日期与行首的逐头对照、正样本冲突候选。
- 变化求差测试：行首块增删、拨过的头、认可、否认、现象时段、转成时段，原话与原子的增删改，「各处一起改」改了哪几处，切法记录增删改，各报出一项。
- 定格：只有切法记录的股票被跑、写进 round 文件；round 文件里有这些股票各 node 的全部事件与 hit 绑定；文件大小写进完成记录。
- 抽看：有切法记录的股票不算没标过。
- 旧标注上跑出的摘要与改动前逐项相同（新内容只在有新写法时出现）。
- 「上线时同步改」分给本票的条目改好：旧 spec 6.14 第 0 步抽看「标过」、第 2 步摘要、6.13「会话侧」里读行与行首的部分。旧 spec 改后的新文字列进完成记录。
- 后端单测全过；改动文件里 grep `docs/research` 为空。
- `未安排人审：摘要读起来是不是会话需要的；原因：第一轮新写法的改版报告就是你审它的地方，按报告做的改动要你在两轮之间同意`

## Validation responsibility

- `AF-V1`、`AF-V7`、`AF-A1`、`AF-A2`：参与（摘要给出它们要核的事实）；家分别在 21、11、16、16。

## 完成记录

- **合回**：`impl/19-round-summary-new-shapes` 用 `--no-ff` 合进 `annotation-path2`，合并提交 `93d16dc`。测过的代码版本是 `0ed4cbf`，之后只有一个提交改了测试记录。开工后调度分支没有前进，不用先合。
- **做了什么**
  - **定格与改版报告跑哪些股票**（`path2_web/annotation/revision.py` 的 `start_round`、`revision_report`、`_run_all`）：
    - 只有切法记录、没有样本也不买的股票也跑。
    - 有行首（一行挂了 node 或现象时段）或有切法记录的股票，另取各 node 的全部事件和每个 hit 绑了哪些事件，存进 round 文件（`app_buys(nodes=True)`）。范围按股票收窄，不按 node 收窄。
    - 别的股票照旧，round 文件里不带这几个键。`_run_all` 多一个可选参数 `nodes_for`，`round_checks.py` 里原来那处调用不受影响。
  - **抽看算「标过」**（`scripts/pool_sample.py` 的 `_annotated_symbols`）：有这个 pattern 的切法记录的股票算标过，不抽。
  - **新模块 `path2_web/annotation/heads.py`**：纯函数，只算日期、K 线根数和 node 名，不认事件类型。下面几件都由它算：
    - 要多存各 node 事件的股票；
    - 行首挂的 node 对着哪份切法记录：同一只股票、同一个 app 下 node 相同，且记录的用户那段或它见到的段的外包络，和行首这个 node 见到的段的外包络相交。和票 10 前端的 `sameCut` 是同一条规矩，已告诉 ticket-10；
    - 原子组（`group_places`）、原话里的日期（`text_dates`、`odd_dates`、`against`）、两段之间的关系（`relation`、`shape_groups`、`shape_pairs`）、现象时段的落点（`landing`、`hit_user_spans`）、正样本冲突候选（`pos_conflicts`）。
  - **变化求差**（`path2_web/annotation/changes.py`，`pattern_changes` 与 GET /annotations/changes 共用）：
    - 逐行比反馈（不论来源）和样本，前提是新旧任一边带 lines。
    - 行首的几项：挂的 node 增删、换绑一组（`seen`）、`ref`、`seen_from`；现象时段增删改；转成现象时段（`to_stretch`）。
    - 原话的几项：改字（`text`）、原子增删、行的增删与挪位。
    - 共享的一行各处一起改了哪几处（kind `issue`、change `all`、`places`）。
    - 切法记录的增删改：拨过的头、认可、否认、补认。start、end 带 `agree`；删掉的那份若是转成了现象时段，带 `to_stretch` 指回那一行。
    - 旧写法的反馈改成新写法时，旧 note 按换行当作没有行首的行来比。
    - 没有 lines、没有切法记录的标注，结果逐项和原来相同（测试 `test_old_states_without_lines_or_cuts_unchanged`）。
  - **摘要**（`round_digest`）多出四节，只在有带 lines 的记录或切法记录时才出。事实都用 round 文件里改之前那一版的事件算，这只股票没存各 node 事件时写「核不了」。
    - 「按原子分组」：组头写几处、还在买几处、还没评几处；各处写第几行、第几个原子、原话、行首、状态；正样本里也写了这个原子的那几行另列。
    - 「逐行的行首」：反馈、盲看标记、样本逐行列出：
      - 原话、原子和原子之外的字；
      - 挂的 node：见到的段、从哪来、对应的基准 event 起止、app 版本，和它对着的那份切法记录；
      - 现象时段、共享标识、出处；
      - 原话日期和行首各段的逐头对照，认不出的日期写法原样列出；
      - 现象时段在每个买点日的落点：截到当天，落在各 node 几根、在各段之外几根，有切法记录的按用户的段再算一遍。
    - 「切法记录」：按股票 × node 排，含不挂反馈、不挂样本的。每份写：
      - 说了什么；
      - 写下时见到的段；
      - 来源与挂着它的行：记录本身不存来源，只能按挂着它的行推；
      - 改之前那一版的事实，来自 `cut_check.check_cut`；
      - 账本里这个 node 的 `<node>.cut` 行。
      - 末尾是「每次形状的切法汇总」：两两之间重叠、相接还是空着几根，起点、终点各差几根。
    - 「正样本冲突候选」。
    - 「上一轮以来的变化」写出上面几种新项：第几行、改前改后、认可没有。
  - **skill**：
    - `SKILL.md` 的抽看、第 1 步定格写上新的范围。
    - 第 2 步「读齐输入」写这四节各是什么、看图时怎么用 `look.py`，做完的标志加了两条：每份切法记录都看过 app 改之前怎么切；每段现象时段都说得出落点。
    - 读的规矩本身没写，留给票 20。
    - `references/between-rounds.md` 第 2 节也改了：每轮会跑到的股票含有切法记录的。
  - **文档**：`path2_web/annotation/__init__.py` 包说明加了 `heads`，`changes` 那句跟上；`revision.py`、`changes.py` 的模块说明写明新行为。
- **验收对照**（命令与结果见 `evidence/19/test-runs.md`）
  - 摘要测试：`tests/path2_web/test_annotation_revision.py::test_round_digest_lists_line_heads_cuts_atom_groups_and_candidates`。
    - 构造了行首、现象时段、原子、共享行、三份切法记录，其中 c-pc-5 在 CCC 上，不挂反馈也不挂样本。
    - 逐项核了：逐行行首、切法记录一节、按原子分组、现象时段落点（含按你的切法）、原话日期与行首的逐头对照、正样本冲突候选。
    - 另有 `test_round_digest_reports_line_head_and_cut_changes`，核变化在摘要里怎么写；`test_round_digest_cut_check_degrades_without_node_events`，核没存各 node 事件时写「核不了」。
  - 变化求差测试（`tests/path2_web/test_annotation_changes.py`）：
    - 行首增删、拨过的头、认可、否认、现象时段、转成现象时段、原话与原子的增删改、「各处一起改」改了哪几处、切法记录增删改，各报出一项。
    - 七个测试：`test_line_heads_each_change_reported`、`test_dialed_agreed_denied_and_added_cuts_each_reported`、`test_agree_is_unknown_when_seen_spans_differ_at_that_end`、`test_to_stretch_reported_once_and_cut_removal_points_back`、`test_line_text_and_atoms_each_reported`、`test_shared_line_changed_everywhere_reports_which_places`、`test_feedback_converted_from_old_shape_and_new_with_lines`。
  - 定格：`test_start_round_runs_cut_only_stocks_and_stores_node_events_where_heads_are`。只有切法记录的股票在定格和改版报告时都被跑、写进 round 文件；有行首或切法记录的股票，round 文件里有各 node 的全部事件与 hit 绑定；别的股票不带。
  - 抽看：`tests/path2_web/test_annotation_ledger.py::test_pool_sample_counts_cut_only_stocks_as_annotated`。
  - 旧标注上的摘要逐项相同：
    - 测试 `test_round_digest_without_new_shapes_has_no_new_sections`，没有新写法时不出新的几节，账本里有 `step.cut` 行也不出。
    - 真数据只读核对：new_step 三轮 round 文件的摘要，分叉点和本票代码上跑出来逐字节相同，sha256 见 test-runs.md。真标注里眼下没有 lines，也没有切法记录。
  - 文件大小（D25），真标注里还没有行首，量的是上限：
    - 当前 new_step 有标注的 19 只全按另存各 node 事件来跑，买点部分从 383,172 字节变成 3,765,042 字节。
    - 每只多 6.4～21.9 万字节，中位数 16.9 万，大头是每天都有的没成买点的候选。
    - 今天的 round 文件是 426,567 字节。
    - 定法：照存，不另收窄、不压缩。`outputs/` 不入库，只有真有行首或切法记录的股票才这样存。
  - 后端单测：`uv run pytest -q tests/path2_web/` 1330 过、2 跳过、1 失败。
    - 失败的是 `test_serialize_tbseg.py::test_serialize_tbseg_walked_from_container`，它直接打开 `datasets/pkls/ACUT.pkl`，共用行情目录里没有这个文件。主目录基线上一样失败，与本票无关。
  - `docs/research`：本票新增的行里引用为 0 处。改动的文件里搜得到的，是旧 spec 原有的几行和审查报告里的引述。
  - 「上线时同步改」分给本票的条目都改好了，旧 spec 改后的新文字照录如下：
    - 6.14 第 0 步：「会话用现在的 app 跑一遍训练段全池，从没有这个 pattern 的样本、反馈或切法记录（有切法记录的股票也算标过：用户已经看着 app 在这只股票上的结果写过东西）、以前也没抽过的股票的买点日里随机抽 10 个（每只股票最多一个；个数与抽法是会话默认，待验证）……」
    - 6.14 第 2 步，在「全部样本（与 app 相反的排前）」之后加：「；标注里有一行一行写的记录或切法记录时另有几节（旧写法的标注上没有，规则见 `.scratch/feedback-atom-concept/spec.md` 第 12 节「摘要（每轮读齐输入）多出的」）：逐行的行首（各行挂的 node、它对着的切法记录、现象时段、原子与原子之外的字）、原话里的日期与这一行行首的段逐头对照、现象时段在改之前那一版逐个买点日的落点、按原子分组的一节、切法记录一节（按股票 × node 排，含不挂反馈、不挂样本的；每份列出动过的头、写下时见到的段、挂着它的行、改之前那一版的状态、账本里这个 node 的切法行）、每次形状的切法汇总与两两之间的边界关系、正样本冲突候选（用户的正样本日落进他给的段），都只是日期与 K 线根数算出的事实，读法由会话判；「上一轮以来的变化」另比逐行的行首、原话与原子、共享的一行各处一起改了哪几处、切法记录的增删改」。
    - 6.13「会话侧 · 读」：「读：经 `read_annotations`，不自己解析文件；一行一行写的记录与切法记录由每轮的摘要读齐（规则见 `.scratch/feedback-atom-concept/spec.md` 第 12 节「摘要（每轮读齐输入）多出的」）：逐行的行首（各行挂的 node 与它对着的切法记录、现象时段、原子与原子之外的字）、切法记录一节（含不挂反馈、不挂样本的）、按原子分组、原话日期与行首的逐头对照、现象时段逐买点日的落点、正样本冲突候选，都只是日期与 K 线根数算出的事实，读法由会话判；」
    - 6.13「会话侧 · 改版报告」：「……先用当前 app 把「上一轮 ∪ 现在」标注里有样本、反馈或切法记录的全部股票跑一遍（只有切法记录、没有样本也不买的也跑，否则这些记录没有改之前的对照），把每只的（hit 起点日期, 买点日）、每个 hit 的基准 event 起止和全部基准 event 的起止存进 round 文件，有行首或切法记录的股票另存各 node 的全部事件（不论在不在 hit 里、到哪一档）和每个 hit 绑了哪些事件（范围按股票收窄、不按 node 收窄：现象时段的落点要用到没被点到的 node）……」
    - 6.13「检查」新加：「会话读齐新写法：摘要给出逐行的行首、切法记录一节（含不挂反馈也不挂样本的）、按原子分组、现象时段落点、原话日期与行首的逐头对照、正样本冲突候选，没有一行一行写的记录和切法记录的标注上摘要里没有这几节（真标注上的摘要逐字不变）；变化求差对行首挂的 node 增删与换组、现象时段增删改与转成现象时段、原话改字与原子增删、共享的一行各处一起改了哪几处、切法记录的增删改（拨过、认可、否认、补认）各报出一项，转成现象时段只认这一行挂的 node 对着的那份；只有切法记录的股票定格和改版报告时照样跑，有行首或切法记录的股票 round 文件里有各 node 的全部事件与 hit 绑定，别的股票不带；抽看把有切法记录的股票算标过；」
    - 6.13 的改动单独在提交 `e73c910` 里。派发约定原写只改 6.14 第 0、2 步，但票的验收和共用边界第 6 条要求改 6.13。问过调度未回，照票做了，已告诉调度：要撤只回退这一个提交。
    - 没改、交调度定：6.14 第 1 步还写着「这个 pattern 有样本或反馈的股票全跑一遍」，现在少了只有切法记录的股票。这一条没分给任何票。
- **新起的名字**（数据字段，照 GLOSSARY-MAP 命名规则，给你过目）：
  - 变化项的 change：`line_added`、`line_removed`、`text`、`atom_added`、`atom_removed`、`node_added`、`node_removed`、`seen`、`ref`、`seen_from`、`stretch_added`、`stretch_removed`、`stretch`、`to_stretch`、`issue`、`from`，以及共享行那一项的 kind `issue`、change `all`。
  - 附带的键：`line`、`was`、`node`、`cut`、`places`、`form`（`cut` / `deny` / `add`）、`agree`、`to_stretch`。
  - heads 返回里的 `visible`、`count`、`source`。
  - 摘要节名：「按原子分组」「逐行的行首」「切法记录」「每次形状的切法汇总」「正样本冲突候选」。
- **会话默认（detail，待验证 · 检查）**：
  - `changes.LINE_SIMILAR = 0.5`：一段连着改的几行里，原话相似度到这个数才算同一行改了字。
  - 没有原子、也不共享的一行，组名是 `<反馈编号>/<行号>`。D24 只定了原子组、共享行和旧反馈的组名，这是补的。票 17 的侧栏、票 21 的升级按组计都要用同一个 `heads.group_places`，否则侧栏和会话对这种行的分法会不一样。
  - 原话日期只认 `YYYY-MM-DD` 和两位数的 `MM-DD`。MM-DD 的年份取离这一处的范围最近、又不晚于训练段末日的那一年；一段的终点早于起点时取下一年。别的写法（「7月25日」「07/25」等）原样列出、不对照。
  - 「认可」：存下的那一头等于见到的段这一头。各段这一头不同（开口）时，摘要和变化里写「分不开是认可还是拨过」，不硬判。
  - 转成现象时段靠推断认，存储里没有记号：这一行新的现象时段正好等于这一行挂的 node 对着的那份切法记录的用户那段，而那份记录删了或改了段。前提是票 12 存的现象时段就等于撤回的那份切法的段。
- **改了的共用机制，和用到它们的票**（核过未开始的 20～23，没有条文因此变错，没改票）：
  - `pattern_changes`：多了 feedback、issue、annotated_cut 三种 kind 和样本逐行的几项，GET /annotations/changes 跟着变。票 22 的 D40「变化里把标准化那一批归成一项」要在 `changes.lines_changes` 上做。
  - round 文件：有行首或切法记录的股票带各 node 的事件。票 21 的「切法记录现在怎样」可以直接拿 round 文件里的 AppBuys 调 `check_cut`；改版报告重跑时这些股票也带。
  - `heads`：票 21 的 K2（重叠、空档、正样本冲突候选）可用 `shape_pairs`、`pos_conflicts`，升级按组计可用 `group_places`。
  - 票 11「19 的摘要写明见到的段来自哪一样」、票 16「19 摘要按原子分组一节给出各原子用过几处」：都已做到。
- **审查**：两份报告在 `evidence/19/review-standards.md`、`evidence/19/review-spec.md`（审的是 `ac5043b`）。修掉的：
  - 引用不在本分支的前端文件；
  - 说明里写历史和实测数；
  - 单说「时段」；
  - 字段一名两格（`seen`、`ref`、`bars`）；
  - 「块」的说法；
  - 几个函数缺说明；
  - 三处重复的取法：三选一、到当天、见到的段那一头；
  - 没事件可比的原因写了两遍；
  - pool_sample 没复用；
  - 会话段条件取法两种并存；
  - 切法记录一节缺「来源」；
  - 第 2 步提前写了票 20 的读法规矩；
  - 认不出的日期写法悄悄漏掉；
  - 转成现象时段不比股票、不看挂没挂在这一行。
  - 坏味道都按建议改了（`_check_text` 与 `_line_landing` 共用的前置判断合成了 `_no_events`），没有留着不改的。
- 未安排人审：摘要读起来是不是会话需要的；原因：第一轮新写法的改版报告就是你审它的地方，按报告做的改动要你在两轮之间同意。
- **验证契约**：`AF-V1`、`AF-V7`、`AF-A1`、`AF-A2` 本票只是参与：摘要给出它们要核的事实。家分别在 21、11、16、16，都还是未验证。
- **写到共享位置的**：
  - 主目录只改了本票票文件。
  - 真标注只经 `read_annotations` 读过，没写。
  - 量大小时跑过 app，结果只在 scratchpad。
  - 没有大文件进 git。

## Comments

- 人审行写自拆分时的建议，用户 2026-11-22 批准拆分时一并认可。
