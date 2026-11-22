# 标注存储接住新写法：`lines`、行级共享、切法记录

Status: ready-for-agent
Progress: done
Blocked by: none
Claimed: 2026-11-22 parallel-tickets ticket-08 @ worktree impl/08-store-lines-and-cuts

## Purpose

新写法（一行一行的原话、行首、原子、共享的一行、切法记录）存得进、读得出、坏的拦得住，旧标注一点不变——界面和会话两边都在这一份格式上开工。

## Source

- [spec](../../feedback-atom-concept/spec.md)：第 5 节（「上一轮以来的变化」与「round 文件」两条除外，它们在 19）；第 3 节「同一次形状同一 node 只存一份」「存什么」「删反馈不删切法记录」；第 8 节盲看记录的 `lines` 创建后不能改；第 0 节「旧形状的存储规则不收紧」「后端只做投影」；「agent 默认」D8、D9、D10、D18、D19（否认也存成一份切法记录）；Testing Decisions 第 1 条。
- 前作：加反馈那次的连带改动（`.scratch/annotation-path2-implementation/issues/02-annotation-store.md` 及之后反馈相关的票），照它们的做法。

## Inherited Direction

- 共用执行边界全部。
- **只加可选键和一种新记录，全部登记进存储的可选字段表**（现在多一个键就整批拒收）。
- **旧形状不收紧**：一段 note + 点出的 node + 整段共享的 issue、带 `answer` 的反馈照旧存、照旧读。防的是：读批次文件和保存用同一个校验，收紧后含旧形状的批次文件整个读不出。
- **原话存成字串与原子交替的列表，不存字符偏移**。防的是：JS 按 UTF-16、Python 按字符数，遇到生僻字、emoji 位置对不上。
- **`note`、`nodes` 由 `lines` 派生**：前端写，后端按同一规则重算比对，对不上整批拒收。
- **共享的校验挪到行一级**：同一共享标识的各行原话（连同原子）必须相同，否则 `issue_diverged`；行首不属于共享内容；顶层 `issue` 只给旧形状。
- **校验只查形状**（日期格式、起 ≤ 止 ≤ 训练段末日、node 名非空、原话元素只有两种），不认事件类型。
- **切法记录的身份**（D18）：同一只股票、同一个 app、同一个 node 上，用户那段（动过的头取用户的，没动的头取见到的段）共用至少一根 K 线就是同一份；只比日期、不随 app 版本变；第二份相交的拒收。否认带起止拒；补认不绑事件组、可带日期；日期一律绝对日期、不晚于训练段末日。删反馈不删切法记录。防的是：同一句切法存成互相矛盾的两份，要会话去问。
- **加一种记录的连带改动照加反馈那次**：按 kind 分桶、编号字母、重放结果挂在各自股票下（这只股票没有时不出这个键）、前端乐观重放同步改。kind 名、编号字母、原因码照 D9 默认；字段名照 D8、D10 默认。这些是别的票都要读的约定，本票合回后再改要走问题文件。
- 盲看记录（反馈那种记录、来源不是 `picked` 的）的 `lines` 创建后和 `answer`、`note` 一样不能改、不能删。

## What to build

- `path2_web/annotation/store.py`：反馈、正样本、盲看记录的 `lines`；行级共享；新的切法记录 kind 及其校验与重放。
- 前端：类型与乐观重放跟上（`path2_web_ui/src/stores/annotation.ts` 一带），存回的格式往返一致。

## Scope and exclusions

- 不做面板、行首交互（09 起）；不改判法（13）；不改摘要、变化求差、round 文件（19）。

## Acceptance criteria

- Testing Decisions 第 1 条所列每一项各有一例测试（`tests/path2_web/test_annotation_store.py`、`test_annotation_api.py`），坏的拦住、正常的放过两面都测；其中旧标注文件 golden 重放逐键不变。
- 前端乐观重放：新 kind 与 `lines` 的单测，和后端重放同一批的结果逐键相同。
- 「上线时同步改」：旧 spec 6.13「记录」加 `lines` 与切法记录，新文字列进完成记录。
- 后端、前端单测全过；改动文件里 grep `docs/research` 为空。
- 无人审：全部可机检。

## Validation responsibility

- `AF-V8`：本票是家（身份规矩在存储里守），不收口，状态保持未验证。
  - 前置：照 AF-V8「验之前」，其余全部。
  - 验得了靠：本票「用户那段相交的第二份被拒」那组测试；10、14 里「两处块显示的是同一份」的 e2e。
  - 怎么判：照 AF-V8「怎么判」。谁验：第一份盖住两组以上、或在两条反馈里都挂到的切法记录出现时，由那一轮会话验。

## 完成记录

- **合回**：`impl/08-store-lines-and-cuts` 用 `--no-ff` 合进 `annotation-path2`，合并提交 8f8715b。测过的代码版本 22cddb5；调度分支自 f270da4 起没前进，合并后的树与测过的一样。
- **做了什么**
  - 存储（`path2_web/annotation/store.py`）：
    - 反馈、正样本、盲看标记收可选键 `lines`。`note`（反馈还有 `nodes`）由 `lines` 派生，后端按同一规则重算比对，对不上整批拒收。
    - 共享的校验挪到行一级，原因码沿用 `issue_diverged`。
    - 新增一种记录：切法记录，kind 为 `annotated_cut`，编号字母 `c`，和别的对象共用一个编号序列。做了形状校验和身份校验（`annotated_cut_duplicate`）。重放后挂在 `charts[i].annotated_cuts` 下。
    - 旧形状的规则一条没动。
  - 前端（`path2_web_ui/src/annotate/model.ts`，`stores/annotation.ts` 只动了 `storedValue` 和一句说明）：
    - 类型跟上；乐观重放按 kind 分桶，一张图里的键序与后端一致。
    - `feedbackValue`、`sampleValue` 带上 `lines`。
    - 新增 `cutValue`、`findCut`、`cutSpan`、`linesNote`、`linesNodes`、`lineText`、`copyAnnLine`。
- **验收对照**（Testing Decisions 第 1 条逐项；测试在 `tests/path2_web/test_annotation_store.py`，另注明的除外）：
  - 带 `lines` 的反馈、正样本合法写进去、重放原样：`test_lines_round_trip_for_feedback_sample_and_blind`；经路由走一遍：`test_annotation_api.py::test_lines_and_annotated_cuts_through_the_routes`。
  - `note` / `nodes` 与 `lines` 对不上被拒，原话元素格式不对被拒，现象时段、见到的段越过训练段末日被拒：`test_rejects_malformed_lines`，39 例，每例只违反一条。
  - 共享行：原话不同被拒、行首不同放行；旧形状的整段 issue 校验照旧：`test_shared_line_must_keep_one_body_while_heads_differ`。
  - 切法记录：
    - 合法的写进去：`test_annotated_cut_round_trip_and_bucketing`；
    - 用户那段相交的第二份被拒：`test_second_cut_whose_user_span_intersects_is_rejected`，两台机器同步后才相交的另有 `test_intersecting_cuts_from_two_machines_are_listed_not_changed`；
    - 否认带起止被拒：`test_rejects_malformed_annotated_cut`，25 例；
    - 删反馈后切法记录还在：`test_deleting_feedback_keeps_its_annotated_cut`。
  - 盲看记录的 `lines` 创建后改不了、删不掉：`test_blind_mark_lines_cannot_be_changed_or_deleted`。
  - 旧标注文件 golden 重放逐键不变、没有切法记录的股票不出那个键：`test_golden_v1_still_replays_key_for_key_and_has_no_cut_key`（连键的先后都比）。带 `answer` 的旧反馈照样存得进、读得出：沿用原有的 `test_files_with_every_old_feedback_shape_still_replay_and_can_be_edited`、`test_feedback_with_answer_can_be_rewritten_without_it`，都照过。
  - 前端乐观重放：新的共用例子标注 `tests/path2_web/fixtures/annotation_lines_v1`，经 `append_batch` 生成，两批。后端 `test_lines_fixture_replays_to_fixed_state` 与前端 `path2_web_ui/tests/annotate.lines-store.spec.ts` 都拿它和 `expected.json` 逐键（连键的先后）比，并核了存回格式的往返、`linesNote` / `linesNodes` 与存下的一致。
  - 测试结果（详见 `evidence/08/test-runs.md`）：
    - `pytest tests/path2_web tests/scripts`：1167 通过、2 跳过、1 失败。失败的是前几张票记过的 `test_serialize_tbseg_walked_from_container`，它读本机没有的 `datasets/pkls/ACUT.pkl`，与本票无关。
    - vitest：138 个文件、1856 例全过。
    - vue-tsc：0 个错误。
    - 改动文件新加的行 grep `docs/research`：空。
  - 真标注只读核对：
    - 改前改后各重放一遍 `annotations/`（321 批），state、violations 等逐键相同，revs 只多一个空桶：`evidence/08/real_replay_check.out`。
    - 18 条 picked 反馈和 2 个写了 note 的样本，按已有换行拆成 `lines` 后都合格，连回去的 `note` 逐字相同：`evidence/08/real_note_split_check.out`。
- **旧 spec 6.13「记录」新加的两条**（照抄）：
    - **一行一行的原话**（新写法，`.scratch/feedback-atom-concept/spec.md` 第 5 节）：反馈、正样本、盲看标记可另带 `lines`，每行 `{body, nodes?, stretch?, issue?, from?}`。`body` 是原话：字串与原子 `{atom}` 交替，字串非空、不含换行（换行就是另起一行），相邻两个字串并成一个，不存字符偏移；可以是空的（一行只挂行首不写字）。`nodes` 是行首挂的 node，每项 `{node, seen, ver, ref?, show?, seen_from?}`：见到的段（这个 node 在这一处的事件组各段起止，没有事件时为空）、取它时的 app 版本、这一组对应这一处存下的哪段基准 event 起止、`show` 只存 `false`（收起日期）、见到的段从哪来（`hit` / `candidate` / `old`，空白自己设日期时不带）。`stretch` 是现象时段 `{start, end}` 或 `{start, to_day: true}`，正样本的行不带。`issue` 是行上的共享标识，只有 `picked` 的反馈能带（正样本、盲看里挑整行是复制）。`from` 记这一行从哪一处挑来（记录编号）。带 `lines` 时：`note` 等于各行原话去掉标记后依次连起来、行与行之间一个换行（不 trim），反馈的 `nodes` 是各行行首挂的 node 按第一次出现的先后去重；两者由前端写，后端按同一规则重算比对，对不上整批拒收；「`note` 非空」按至少一行有字算；不带顶层 `issue`，共享的校验挪到行一级：本批动到的反馈的行上带 `issue` 时，带同一个值的各行原话连同原子必须相同，否则整批拒收（原因码沿用 `issue_diverged`），行首不属于共享内容。只查形状：日期格式、起 ≤ 止 ≤ 训练段末日、node 名非空、原话元素只有两种。旧形状（一段 `note` + `nodes` + 顶层 `issue`，以及带 `answer` 的）照旧存、照旧读，规则不收紧。盲看标记的 `lines` 和 `answer`、`note` 一样创建后不能改、不能删。
    - **切法记录**（`path2_web/GLOSSARY.md` 切法记录词条）：新增 kind `annotated_cut`，编号带机器名，字母 `c`（同框、样本、反馈的编号规则，前后端同步加）；重放结果里挂在各自股票的 `annotated_cuts` 下，**这只股票没有时不出这个键**。必有 `id`、`symbol`、`pattern`、`app_id`、`app_ver`（取见到的段时的版本）、`node`、`seen`（见到的段，同行首挂的 node 的 `seen`）；可有 `start`、`end`（动过的那一头；认可的那一头也存在这里，是不是认可看它等不等于见到的段那一头）、`deny`（否认：只存 `true`，不带起止，`seen` 非空）、`add`（补认：只存 `true`，`seen` 为空，起止都带或都不带）、`ref`（这次形状的基准 event 起止）、`note`（一句话）；拨过或认可过的至少带 `start`、`end` 之一。日期一律绝对日期、不晚于训练段末日。身份：同一只股票、同一个 app、同一个 node 上，用户那段（动过的头取用户的，没动的头取见到的段的外包络；否认取见到的段）共用至少一根 K 线的就是同一份，只比日期、不随 app 版本变；本批动到的记录和另一份相交整批拒收（原因码 `annotated_cut_duplicate`），不带日期的补认不和谁相交；同步后才相交的，读的时候列进 `violations`。删反馈不删切法记录。
- **本票定下、别的票都要读的约定**（合回后改要走问题文件）：
  - 照默认用的：
    - D8 字段名：`lines`；行内 `nodes`（`node`、`seen`、`ver`、`ref`、`show`、`seen_from`）、`stretch`（`start`、`end` 或 `to_day`）、`body`（字串与 `{atom}`）、`issue`、`from`。
    - D9：kind `annotated_cut`、编号字母 `c`、原因码 `annotated_cut_duplicate`。
    - D10：共享标识挂在行上，沿用 `issue` 与 `issue_diverged`。
    - D18 身份、D19「否认也存成一份」。
    - 这几条都没改。
  - 本票自己定的取值形状：
    - 行：`body` 必有，可以为空数组；`nodes` 有就非空。
    - 行首挂的 node：`node`、`seen`、`ver` 必有；`seen` 是段的数组，可以为空；`ref` 是一段 `[start, end]`；`show` 只存 `false`，显示时不带；`seen_from` 取 `hit` / `candidate` / `old`，空白时不带。
    - 现象时段：`{start, end}` 或 `{start, to_day: true}`。
    - `from` 是挑来那一处的记录编号。
  - 哪些记录能带什么：
    - 正样本的行不带 `stretch`。
    - 正样本和盲看的行不带 `issue`（D14：复制、不共享）。
    - 带 `lines` 的记录不带顶层 `issue`。
    - 行上的 `issue` 和顶层 `issue` 各比各的。
  - 派生规则：
    - `note` 是各行原话逐字连起来、行间一个换行，不 trim；只挂行首的空行也连上换行。
    - 反馈的 `nodes` 按第一次出现的先后去重，比对看先后。
    - 「note 非空」按至少一行有字算。
  - 切法记录的字段：
    - 必有 `id`、`symbol`、`pattern`、`app_id`、`app_ver`、`node`、`seen`；可有 `start`、`end`、`deny`、`add`、`ref`、`note`。
    - 用 `app_ver`，行首用 `ver`。
    - `ref` 是一段，不是列表。
  - 三种写法：
    - 拨过或认可过的：`seen` 非空，`start` / `end` 至少一个。
    - 否认：`seen` 非空，不带起止。
    - 补认：`seen` 为空，起止都带或都不带。
  - 用户那段（`cut_span` / `cutSpan`）：
    - 没动的那一头取见到的段的外包络。
    - 否认取见到的段。
    - 不带日期的补认没有段，不参与相交。
    - 身份不含 `pattern`，也不含 `app_ver`。
  - 图上的键与排序：
    - 键名 `annotated_cuts`，一张图里的键序固定为 symbol、boxes、samples、feedback、annotated_cuts。
    - 切法记录按 node、用户那段的起止、编号排。
  - 读结果：`violations` 多一种原因码 `annotated_cut_duplicate`（两台机器同步后才相交的）；`revs` 多一个 `annotated_cut` 桶。
- **改到的共享机制**：
  - 后端：`KINDS`、编号正则与编号序列（多了 `c`）、状态里图的键序（以前随重放先后变，现在固定）、`issue_diverged` 的范围（多了行一级）、读结果的 `violations`。
  - 前端：`AnnKind`、`AnnRead.revs` 的类型改成可缺、`applyOps` 的分桶、`feedbackValue` / `sampleValue` 的输出（多带 `lines`）。
  - 核对过未开始的 09～23，没有哪条票面因此变假，不改票面。
- **给后续票的提示**（只是信息）：
  - 16：`undoOps` 撤销删除时只按顶层 issue 同步内容，不管共享的一行。删掉一处后别处「各处一起改」过，再撤销会因 `issue_diverged` 整批被拒。
  - 09：现有面板（`draftToFeedback`）改一条带 `lines` 的反馈时，会存成不带 `lines` 的旧形状，`lines` 丢掉。
  - 18：现有 `setSampleNote` 改带 `lines` 的样本时，`note` 与 `lines` 对不上，会被后端拒。
  - 10、14：行首块与切法记录「相交即同一份」照 `cutSpan` 比。审查时把没人用的 `sameCut` 去掉了，要用时照后端 `_cut_duplicates` 再加。
- **审查**（报告在 `evidence/08/review-standards.md`、`review-spec.md`）：需求轴没有发现。规范轴：
  - 已改：「行首块」改称「行首挂的 node」；`copyLine` 改名 `copyAnnLine`，避开 `annotate/copyRef.ts` 里的同名函数；去掉没人用的 `sameCut`；派生 note 的比对和键检查抽成共用函数；`_lines_problems` 的参数改名 `allow_stretch` / `allow_issue`；`_check_pairs` 不再返回没人读的值；两个新拒收测试共用一个辅助函数；模块说明里「规则不收紧」改成陈述现状。
  - 合回前自查又改一处：`copyAnnLine` 不写空的 `nodes`（后端不收），补了断言。
  - 没改的坏味道：
    - `revs` 改成可缺：十几个别票也在改的测试文件里写死了五个桶，`baseOf` 本来就按可缺读。
    - 两处 `nonlocal ok` 包装、`_line_issue_diverged` 与 `_issue_diverged` 骨架相近：比的内容单位不同，旧函数不动风险最小。
    - `applyOps` 里按 kind 的分支：沿用现有写法，只多一支。
- **环境**：
  - worktree 的 `uv sync` 两次卡在下载 torch：第一次约 70 分钟后报错退出；第二次按进程号 3304257 停掉。
  - 后端测试在 scratchpad 新建的临时环境里跑：本项目没装进去，导入的是 worktree 的代码；包版本不是锁文件里的。没借用主目录的 `.venv`。
  - 本票不涉及界面，没跑 e2e，没动 `configs/path2_web.yaml`。
- **验证契约**：`AF-V8` 本票是家，不收口，状态保持未验证。本票交的那组测试是 `test_second_cut_whose_user_span_intersects_is_rejected` 与 `test_intersecting_cuts_from_two_machines_are_listed_not_changed`。
- **人审**：无人审。票面写明全部可机检。
- **产物**：
  - 证据都在 `evidence/08/`：两份审查报告、`test-runs.md`、`real_replay_check.py` / `.out`、`real_note_split_check.py` / `.out`。
  - 共享位置：只读了 `annotations/`，没写。
  - scratchpad 里的临时环境、生成例子标注的脚本都是临时的，不引用。

## Comments

- 人审行写自拆分时的建议，用户 2026-11-22 批准拆分时一并认可。
