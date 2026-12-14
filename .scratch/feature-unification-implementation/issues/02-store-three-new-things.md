# 标注存储接住新存的三样

Status: ready-for-agent
Progress: done
Blocked by: none
Claimed: 2026-12-06 parallel-tickets ticket-02 @ worktree impl/02-store-three-new-things

## Purpose

让「这一处退出了」「这个特征的自动匹配关着」「pattern 定义里标了哪几个字」有地方存，并且先验明两台机器不会一台写出另一台悄悄读错的东西，退出和 pattern 定义里的主动引用才动工。

## Source

- spec `.scratch/feature-unification/spec.md`：第 3 节全节；第 0 节红线里「旧形状的存储规则不收紧」「盲看标记创建后不能改」「两台机器」三条；第 16 节第 1 条；D11；Testing Decisions 测试接缝第 2 项里存储的各条；`FU-V6`。

## Inherited Direction

- 共用执行边界全部（`../ticket-breakdown.md`「各票共用的执行边界」）。
- **原话里的主动引用照旧存成 `{atom: 字}`，不换形状**；整段 `note` 仍由各行的字算出、对不上整批拒收。防的是：换形状会让旧标注或没升级的机器整批读不出；盲看标记改不了，换形状就得长期两种形状并存。
- **自动匹配不存任何东西**，每次按名字现认。
- **不管怎么存，spec 第 3 节「必须满足」的六条都要成立**：现有 pattern 定义的纯文字一字不变并照旧留着，带引用的那份和它对不上整批拒收；特征定义条目、盲看标记上的退出存在那段文字之外；退掉的一处在改了旁边的字之后仍退着；没用新功能时写出的批次旧版读得出；旧版读到新东西时整个目录读不出并报错，不丢数据、不悄悄读错；新键全部登记进可选字段表。
- **具体存成什么照 D11 起步**。它是 `detail`，但退出、开关、pattern 定义引用的形状是票 01、04、09、10、17 要用的接口：本票定下后写进存储模块的说明，之后要改走问题文件。
- 旧形状的规则不收紧：重名的两条特征记录照旧读得出。

## What to build

- 存储收、校验、重放新存的三样：
  1. 一处的退出：feedback 原话、sample 原话、pattern 定义的行里的，随字移动；特征定义条目、盲看标记、旧写法 note 上的，存在那段文字之外。
  2. 特征记录上的自动匹配开关，缺省为开。
  3. pattern 定义里的主动引用：另存带引用的各行，纯文字那一份照旧留着并由它算出。
- 给读的人现成的取法：某段文字上退出的各处（字的位置区间，即票 01 规则要的输入）、某个特征的自动匹配开没开、pattern 定义带引用的各行。
- 保存接口照常过校验；新的拒收理由中英两版（`.claude/rules/ui-tip-bilingual.md` 后端一节）。
- `FU-V6` 的验证：取本票开工前那个提交的存储代码，去读新版写出的批次。
- 文字（随本票改）：`.scratch/annotation-path2/spec.md` 6.13「记录」加新存的三样；`.scratch/feedback-atom-concept/spec.md` 第 5 节「原话的元素」。

## Scope and exclusions

- 只做存储、读出与保存接口；页面上的按钮与前端的读写在票 09（退出）、10（开关）、17（pattern 定义）。
- 名字历史在票 03；「上一轮以来的变化」在票 05。
- 不为新东西迁移任何现有标注。

## Acceptance criteria

都在临时标注目录上验：

- 现有标注文件的 golden 重放逐键不变；`{atom: 字}` 照旧读得出。
- 退出（行里的、文字之外的各一例）、自动匹配开关、pattern 定义里的引用合法写进去、重放原样。
- pattern 定义带引用的那一份和纯文字对不上，整批被拒。
- 没写过这三样时，新版写出的批次里没有任何新键，旧版代码读得出、读出的状态相同。
- 写过之后：新版读得出；旧版代码读整个标注目录是报错，不是读出一份少了东西的状态。
- 一处行里的退出，在下一批改了它旁边的字之后仍然退着。
- 退出存在特征定义条目、盲看标记上时，那段文字逐字不变；盲看标记照旧改不了（改它的批次照旧被拒）。
- 重名的两条特征记录读得出。
- `FU-V6` 不过：照 spec 那一条的「不过」办，开问题文件告诉用户，本票不置 done；票 09、17 因此不开工。
- 相关单测比基线没有新增失败；合回前全量只剩登记过的已知失败；改动文件里 grep `docs/research` 为空。
- 无人审：全部可机检。

## Validation responsibility

- `FU-V6`：本票是家，在存储一级当场验；票 09 在页面上再验「改了旁边的字仍退着」。

## 完成记录

2026-12-06，ticket-02。合回提交 f25b974（票分支尖 d5eb7b9）。全量在 4192aa8 上跑，之后只改了 `.scratch/` 下的证据文字。

**做了什么**

- 存储（`path2_web/annotation/store.py`）接住三样。形状写在模块说明「退出、自动匹配开关、pattern 定义里的引用」一节，之后要改走问题文件：
  - 行里的退出：原话元素 `{exit: 字}`，原来是原子的另带 `prior: "atom"`。反馈（picked）、样本的 `lines` 和 pattern 的 `definition_lines` 里可以有；盲看标记的行里不收。
  - 文字之外的退出：特征上的 `definition_exits`，反馈、样本上的 `note_exits`（只给盲看标记和不带 lines 的旧写法）。每项 `{line, line_nth, text, nth}`，按行认、不存偏移；对不上的读时跳过。盲看标记创建后只有 `note_exits` 能增删。
  - 特征上的 `auto_match`：只存 false。
  - pattern 的 `definition_lines`：`[{body}]`；`definition` 必须等于它连出的字，一处标记都没有就不带。
  - 每样只有一种写法，和「没用」等价的写法拒收；新键排在各自可选键的最后。
  - 读法：`auto_match(feature)`、`definition_lines(pattern)`、`text_marks(kind, value)` → `{text, body, atoms, exits}`（位置是 Python 字符下标；body 是只带原子的写法，连同 exits 就是票 01 规则 `mentions()` 的输入）、`body_marks(body)`、`exit_spans(text, exits)`。
  - 共享内容：共享的一行里，退出算内容；旧形状 issue 的 `note_exits` 也算内容（`issue_diverged`）。
- 票面「只做存储、读出与保存接口」之外改了四处，不改就会坏，审查也认可：
  - `heads.py` 的 line_atoms、line_text、outside_text 和 `changes.py` 的 `_line_key` 认得 `{exit}`，否则一遇退出就 KeyError；
  - `feature_write.check_ops` 和 `write_feature_definition.py` 改定义时原样带着 `auto_match`、`definition_exits`，否则会话一改定义，用户关掉的自动匹配就被悄悄打开。票 18 写的「不改会话代写特征定义的脚本」对票 18 仍成立，它不必再动这个脚本。

**D11（detail）落地时的改动**（原值即 D11 原文）

1. 盲看标记作答时点的退出，也存在 `note_exits` 里，存储不收盲看标记行里的退出。D11 只说已存下的存在文字之外；这样一种文字只有一种存法。
2. 旧写法 note 存成 lines 的那一次，清单里的退出换成行里的退出。
3. 文字之外的退出按「这一行的全文 + 一字不差的第几行 + 行里第几次出现」认，不按整段字里的位置。会话重写特征定义时会在中间插条目，按整段位置认的退出会悄悄挪到别处。

**验证**

- `FU-V6` 通过。证据是 `evidence/02/fu_v6_check.py` 和 `fu_v6_result.txt`，最后一次在 d5eb7b9 的代码上跑。旧版取 989dd02 的整个 path2_web 包，另起一个进程去读：
  - 没用新东西时，旧版读得出，state 和新版逐键相同；
  - 8 样新东西各放一个目录，旧版读每个目录都整个报 AnnotationFileError；
  - 用了之后，退出随字移动，pattern 定义的纯文字不变，盲看标记的原话不变。
- 真标注只读核了一次：新旧两版 read_annotations 读出的 state、冲突、违规、合并、revs、next_seq 逐键相同（21 只股票、7 个特征）。现有 pattern 定义、特征定义、note 里都没有 `\r`。
- 新增和改动的测试：
  - `tests/path2_web/test_annotation_store_mentions.py`（新）：往返、拒收 28 例、盲看、随字移动、按行认、读法、共享；
  - `test_annotation_api.py` 加接口一级的一例，`test_feature_write.py` 加两例，`test_annotation_heads.py` 加一例；
  - golden 重放（`test_annotation_store.py`）照旧通过。
- 全量（test-suite，4192aa8）只剩登记过的已知失败。没有未跑的测试，没有新登记的已知失败。
- 改动文件里新增的行 grep `docs/research` 为空；两份 spec 原有文字里的命中不动。
- 代码审查两份报告：`evidence/02/review-standards.md`、`evidence/02/review-spec.md`。
  - 已修：英文原因里的「退出」改成 exits；`was` 改名 `prior`；`text_marks` 按 kind 的分支改成一张表；`definition_lines` 复用 `_lines_problems`；规范化键和 `_starts` 不再重算；一字不差的几行只退这一处（`line_nth`）；写明旧写法 note 转成 lines 时怎么办；`text_marks` 另给只带原子的 body；补了接口一级的测试。
  - 没改的坏味道：三种元素的区分仍在 store 的 `_element_text`、`body_marks`、`_body_problems` 三处，分别管取字、取位置、校验，并成一处反而难读；heads、changes 已改走 store。`_BLIND_FREE_KEYS` 留成元组，和 `_VALUE_KEYS` 等是同一种写法，去掉了「将来」那句。
- 新的拒收理由都是形状问题，走 `bad_op` 的现有写法：中文原话两版都带，英文版前面加 `op i:`。没有新原因码。

**给后续票（代码里看不出来的）**

- 票 01、04：01 的 `_split` 直接取 `part["atom"]`，而存储里的原始 body 从此可能含 `{exit}`。两种办法：调用方先过 `text_marks` / `body_marks`，取 body 和 exits 再交给 `mentions()`；或者 `_split` 自己认 `{exit}`。已两次发消息给 ticket-01，01 后合由它对齐；04 起读原话都以此为前提。
- 票 09、10、17、18：页面的 `featureValue`、`feedbackValue`、`sampleValue`、`copyBody` 和写 pattern 的那处，都按已知键重新拼对象，会把 `note_exits`、`auto_match`、`definition_exits`、`definition_lines`、`{exit}` 悄悄丢掉。写新键的票要一起改。乐观重放 `applyOps` 整个拷值，不会丢。
- 票 09：盲看标记作答时点的退出，创建那一刻就存进 `note_exits`。旧写法 note 存成 lines 的那一次，把清单换成行里的退出；还存成旧写法时，改了字要重新对一遍清单。
- 票 18：旧写法的特征定义第一次改成四段写法时，条目的字变了，挂在上面的退出就对不上，读时跳过，退掉的字会被重新认上。改成四段写法之后有「条目不改字」的锁，不会再出这种事。
- 票 05：`_line_key` 现在把原子和退出都写成排好键的元组，原子变成退出会报成「这一行改了」。变化怎么报归票 05。

**新起的名字**（存储内部的键，不进词表）：`exit`、`prior`、`note_exits`、`definition_exits`、`definition_lines`，以及文字之外退出项的 `line`、`line_nth`、`text`、`nth`。`auto_match` 沿用 D9、D10 的界面词。

**文字改动（新文字）**

- `.scratch/annotation-path2/spec.md` 6.13「记录」：
  - 盲看标记一条，「只能补盲看专有字段（6.5）」后面加「和增删文字之外的退出 `note_exits`（见下条「退出、自动匹配开关、pattern 定义里的引用」）」；
  - 「一行一行的原话」一条，body 改成「字串与原子 `{atom}`、退出 `{exit}`（见下条……）交替」，共享校验改成「各行原话连同原子、退出必须相同」，末尾改成「原话元素只有三种」；
  - 切法记录之后新增一条，全文如下：
  > - **退出、自动匹配开关、pattern 定义里的引用**（12-06 加，`.scratch/feature-unification/spec.md` 第 3 节；逐项规矩见 `path2_web/annotation/store.py` 模块说明同名一节）：三样都是加法，没用到时一个新键、新元素都不出现，旧代码照样读得出、读出的一样；用到之后旧代码读到不认识的键或元素，整个标注目录读不出并报错（不跳过、不悄悄少读）。所以两台机器都更新到这一版之后，再第一次点 `to text`、关一个特征的自动匹配、在 pattern 定义里标字。每样只有一种写法，和「没用」等价的写法（开关写成开、空的退出清单、一处标记都没有的带引用行）整批拒收。
  >   - 行里的退出：反馈、正样本的 `lines` 和 pattern 定义带引用的各行里，原话多一种元素 `{exit: 字}`，原来是原子的另带 `prior: "atom"`（恢复时变回原子，不带的恢复成照认）。它是原话里的一个元素，改了旁边的字仍退着；字照样连进 `note`；共享的一行里退出也算共享内容。盲看标记的行里不能有它。
  >   - 文字之外的退出：特征定义（条目写下不改字）、盲看标记（创建后不能改）、旧写法的 `note`（没有 `lines`）上的退出另存一张清单，文字一个字不动——特征上的 `definition_exits`，反馈、样本上的 `note_exits`。每项 `{line, line_nth, text, nth}`：那一行的全部字、它在一字不差的那几行里排第几（通常是 0）、退出的字、它在这一行里第几次出现（都从 0 起）。按行认、不存字符偏移：别的行增删改字不影响它；退的只是这一处，一字不差的另一行照认；那一行不在了就不生效、不报错。只有盲看标记和不带 `lines` 的反馈、样本带 `note_exits`；盲看标记创建后只有它能增删；旧写法的 `note` 存成 `lines` 的那一次（挂了行首、标了原子），清单里的各处换成行里的退出；旧形状 issue 的各处 `note_exits` 也要相同。框的 `note` 不存退出。
  >   - 特征上的自动匹配开关：特征记录可带 `auto_match`，只存 `false`（这个特征的自动匹配关着），开着就不带。
  >   - pattern 定义里的引用：`definition` 照旧是纯文字、一字不变；带引用的各行另存在 pattern 的 `definition_lines`，每行 `{body}`（body 同上，有原子与退出，不挂行首）。`definition` 必须等于各行的字依次连起来、行与行之间一个换行，对不上整批拒收；一处原子、退出都没有就不带这个键。
  >   - 写这些记录的地方要原样带上自己不改的新键，按已知键重新拼对象会把它们悄悄丢掉；会话代写特征定义时，开关和定义里的退出原样带着。
- `.scratch/feedback-atom-concept/spec.md` 第 5 节：
  - 原话一条改成：「原话：字串与标记交替的列表，元素只有三种——非空字串、原子（只带原子的字）、退出（`{exit: 字}`，只带退出的字；原来是原子的另带 `prior: "atom"`，恢复时变回原子；盲看标记的行里没有它，它的退出存在文字之外，见 `.scratch/feature-unification/spec.md` 第 3 节）；相邻字串并成一个；字串里不含换行，换行就是另起一行。退出的字照样连进 `note`，改了旁边的字仍退着。不存字符偏移。」后面的「——防」照旧；
  - 共享的校验改成「各行原话（连同原子、退出）必须相同」；
  - 校验改成「原话的元素只有上面三种」。

**改了的共享机制，核过的未开始票**

- 改了的共享机制：存储形状（见上）；`_blind_changes` 放行 `note_exits`；issue 内容含退出；heads、changes、feature_write。
- 核了票 04、05、09、10、17、18。只有 09 的两句和定下的形状不符：「存在记录之外，记录本身一个字不变」，而 spec 第 3 节原文是「那段文字之外」。已就地改写。其余条文仍成立。

## Comments

- 人审行写自建议，用户 2026-12-06 批准拆分时认可。
