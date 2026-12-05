# 补认记下样本日、按形状或样本日认

Status: ready-for-agent
Progress: done
Claimed: 2026-12-05 parallel-tickets ticket-28 @ worktree impl/28-add-by-sample-date
Blocked by: none

## Purpose

同一只股票上几个 app 什么都没认出的正样本，各说各的补认，互不显示、互不改动，会话也读得出每一份是哪个样本说的；把 node 从行首拿掉重挂后，原来那份补认照样认得回、点得掉。

## Source

- spec `.scratch/feedback-atom-concept/spec.md` 第 3 节「同一次形状同一 node 只存一份」「存什么」、「agent 默认」D18（2026-12-05 照 Q04 落实改写）。
- [Q04](../questions/Q04-refless-add-shared-across-samples.md)：用户 2026-12-05 选 A「按形状或样本日认」；问题文件「在决定什么」「可选路线 A」「证据」写了现象、复现和普查。
- 票 26（`issues/26-add-only-on-sample-none.md`，已合回 a4741b1）：补认现在只在正样本行首的 `none` 块上新补。

## Inherited Direction

- 共用执行边界全部（`ticket-breakdown.md`「各票共用的执行边界」）。
- **认法照 spec 新条文，前后端是同一条**：两边都有基准 event 起止且共用 K 线（同一次形状，Q02 定的，照旧），或块所在的这一处就是补认记下的样本日，满足一条就算；「两边都没有基准 event 起止也算」那一条拿掉。前端 `annotate/headCuts.ts` 与后端 `path2_web/annotation/heads.py` 必须同一结果。防的是：页面上显示的补认和会话摘要读到的不是同一份。
- **记样本日，不记样本编号**：编号带机器名，样本删了重建会换号；日期在两台机器上都一样（Q04「推荐理由」）。
- **存储只加一个可选键**：键名 `sample_date`，只跟补认一起出现，日期不晚于训练段末日；存储认「是不是同一份」的规矩（只比用户那段）不变；旧形状的记录照旧收（spec 第 0 节红线：旧形状的存储规则不收紧）。真标注里切法记录 0 份（Q04 普查），不需要迁移。
- **悬停说明中英两版**照 `.claude/rules/ui-tip-bilingual.md`（如有改到）。

## What to build

- 前端：
  - 正样本 note 行首上新补一份补认时，记下这张正样本的样本日（`stores/lineDraft.ts`、`stores/sampleNote.ts` 一带）。
  - 补认对回块的认法改成上面那两条（`annotate/headCuts.ts` 的 `sameRef`、`sameAdd`、`blockHasCut` 一带）；块要知道自己所在的这一处是哪一天（正样本的这一处就是样本日那一天）。
- 后端：
  - 存储（`path2_web/annotation/store.py`）：切法记录的形状校验收 `sample_date`（只在补认上、日期合法、不晚于训练段末日）；前端 `annotate/model.ts` 的记录类型同步。
  - `heads.py` 的 `block_hits_cut`（及 `block_cuts`）改认法；调用处带上这一行所在的地方（`revision.py` 会话摘要「逐行的行首」「切法记录」一带、`changes.py`）。
- 两边模块说明里「两边都没有 ref 也算」的句子照新认法改。
- 文字：旧 spec `.scratch/annotation-path2/spec.md` 6.13「否认、补认」那一条（现在写着「两边都没有 `ref` 也算」）、说明书 `.scratch/annotation-path2/manual.md` 里的同一句，照新认法改；新文字列进完成记录。

## Scope and exclusions

- 不改拨过、认可、否认那一份的认法（Q01 定的），不改补认在哪里出现（票 26 定的）。
- 不做「一份补认挂几个样本日」（Q04 路线 A「代价与后果」：以后 app 完全没认出的地方常有成对的正样本时再考虑）。
- 不动 `docs/research/` 与已关闭的票里的历史文字。

## Acceptance criteria

单测与 e2e 都在临时后端加临时标注目录上：

- 同一只股票、同一个 app，两张正样本，app 在两天都没有 hit 也没有候选：第一张挂 `step`、`add`、拖一段、存；第二张挂 `step`，块上 `add` 不亮、不带第一张的日期；第二张自己补一份不相交的日子能存；两份各自显示在自己的样本上（Q04「证据」里票 26 执行者的复现改成这一例的期望）。
- 拿掉重挂：一张正样本补认后存下，把 `step` 从行首拿掉再挂上，块按当前版重取（让当前版在这里认出形状、块带上基准 event 起止），这份补认仍在这个样本上显示、点得掉。
- 同一次形状（两边都有基准 event 起止且共用 K 线）的两张正样本照旧共用一份补认（Q02 的行为不变）。
- 后端：`block_hits_cut` 对上面三种情形与前端结果一致（单测各一例）；存储收带 `sample_date` 的补认、拒不在补认上的 `sample_date` 与格式不对的日期，不带 `sample_date` 的旧形状补认照旧收。
- `git grep -n -E '两边都没有 ?(ref|基准 event 起止)?也算' -- path2_web path2_web_ui/src .scratch/annotation-path2` 为空。
- 前端构建（`npm run build`，含类型检查）通过；前端、后端单测全过；e2e 比基线没有新增失败；全量 `run_suite.py run` 只剩登记过的已知失败。
- 改动文件里 grep `docs/research` 为空。

## Validation responsibility

- 无。

## 完成记录

- **合回**：`impl/28-add-by-sample-date` 用 `--no-ff` 合进 `annotation-path2`，合并提交 b3005cb。测过的版本 8435960（全量、相关测试、sample-note e2e 都在这一版上跑过；之后两个提交只改 `evidence/28/test-runs.md`，`git diff --quiet 8435960 <分支尖> -- . ':!.scratch' ':!docs' ':(exclude,glob)*.md'` 成立）。拿合回锁时调度分支停在 2c824cd（本票认领那一提交），是本票分支的祖先，不用另合。
- **做了什么**：
  - 存储（`path2_web/annotation/store.py`）：切法记录多一个可选键 `sample_date`，排在可选键最后；只许跟 `add` 一起出现，日期照别的日期一样查（YYYY-MM-DD、真实日期、不晚于训练段末日）。不带它的补认照旧收（旧形状不收紧）；存储认「是不是同一份」仍只比用户那段，没动。前端 `annotate/model.ts` 的 `AnnCut`、`cutValue` 同步，键序同后端。
  - 认法（前后端同一条）：补认对回块，node 相同，且两边都有基准 event 起止、共用 K 线（同一次形状），或块所在的这一处就是补认记下的样本日；「两边都没有也算」拿掉。后端 `heads.block_hits_cut` / `block_cuts` / `block_cut` 多一个必传参数（这一行所在记录是哪一天），新加 `heads.record_day`（样本是样本日、反馈为 None）；前端 `annotate/headCuts.ts` 的 `sameRef` 只认两边都有且相交，`sameAdd` / `blockHasCut` / `cutsOfLines` 多一个参数。调用处：`revision.py` 的「逐行的行首」、「按原子分组」、`_hanging_lines`，`changes.py` 的 `_to_stretch`，前端删反馈时的 `cutsOfLines`（反馈传 null）、`stores/lineDraft.ts` 各处。
  - 新补时记下样本日：`stores/lineDraft.ts` 的宿主多一个可选的 `sampleDay`（只有样本 note 给：`d.date`）；新补一份补认记下它；已有的补认（草稿里的或存下的）重拖日期、点掉再点回时照它原来的 ref 和样本日，不跟着块改——块按当前版重取后带上了 ref，原来不带 ref 的那份照样只靠样本日认。等你在主图上拖一段时记的是那份补认自己的 node、ref、样本日（原来记块的 ref），按 `sameAdd` 找块。
  - 会话摘要：补认说了什么后面写「（样本日 X 的正样本说的）」；「切法记录」一节的来源一行，带样本日的写「样本日 X 的正样本上补的（记录里存着）；挂着它的行：…」，没记样本日的补认不再套用「从副图 band 上起的」那句（见审查）。`changes.py` 的切法记录字段变化自动带上 `sample_date`（说明文字补上了）。
  - 文字：两边模块说明（`heads.py`、`headCuts.ts`、`lineDraft.ts`、`sampleNote.ts`、`bandCut.ts`、`lineHeads.ts`、`store.py`）照新认法改；旧 spec 6.13、说明书照新认法改（新文字见下）。
- **验收项**：
  - 「两张正样本，app 两天都没有 hit 也没有候选：第二张 `add` 不亮、不带第一张的日期；第二张自己补一份不相交的能存；各自显示」：单测 `tests/stores.sample-note.spec.ts`「补认按形状或样本日认」第 1 例；e2e `sample-note` 第 7 例；后端 `test_annotation_heads.py::test_add_on_two_unrecognised_samples_stays_with_its_own_sample`，摘要 `test_annotation_revision.py::test_round_digest_reads_which_sample_said_each_add`（两个样本各列各的、来源写对样本）。
  - 「拿掉重挂：块按当前版重取、带上基准 event 起止，补认仍在这个样本上显示、点得掉」：单测同组第 2 例；e2e 第 8 例（预置当时的 none 块与不带 ref 的补认，在另一族认得出形状的买点日上；断言重取的块带 ref）；后端 `test_add_still_found_after_block_regains_ref`。
  - 「同一次形状的两张正样本照旧共用一份补认」：单测同组第 3 例；后端 `test_add_shared_by_samples_on_one_shape`；e2e 第 6 例的预置补认在审查后记下 A 的样本日，在 B 的正样本上按同一次形状认回、点得掉（审查时这一例还没有 e2e，见下）。
  - 这几例是翻面的：旧认法下第二张样本的 none 块和第一张的补认都不带 ref，按「两边都没有也算」必亮；重取后块带 ref、补认不带，必认不回。
  - 「后端 `block_hits_cut` 对三种情形与前端一致；存储收带 `sample_date` 的、拒不在补认上的与格式不对的，不带的旧形状照收」：`test_annotation_heads.py` 三例 + `record_day` 一例；`test_annotation_store.py` 往返一例（键序）、拒收五例（拨过的带、否认带、格式错、不是真实日期、晚于训练段末日）；前端 `annotate.head-cuts.spec.ts` 同三种情形。
  - 「验收 grep 为空」：空（另用宽一点的写法也查过 tests 和前端整个目录，空）。
  - 「前端构建通过；前后端单测全过；e2e 比基线没有新增失败；全量只剩已知失败」：`npm run build` 在 bce1efb 通过，之后的提交没动 `path2_web_ui/src/`，不必重跑；前端单测 164 个文件 2365 例全过（bce1efb；8435960 上相关测试与全量里的前端单测整套也都过）；e2e 票 26 那 16 个 spec 全过（63 例，含本票新加 2 例；名字过滤多带进的 shift-pair-feedback 场景 1 超时，它要本机 outputs 里 2026-07-11 的那份扫描和固定端口上的后端，和本票无关、不在基线集里，没登记进清单）；审查修改后 sample-note 8 例全过；全量 8435960 上 `final: known=5 ok=206`，2455 例全跑完，没有新的已知失败。
  - 「改动文件里 grep `docs/research` 为空」：新加的行里代码、测试、注释、文档 0 处（只有两份审查报告陈述「没有引用」）。
  - 逐条命令与版本见 `evidence/28/test-runs.md`。
- **e2e 环境**：同票 26，用系统 Chrome（暂存目录里一份临时配置）；端口临时改 8128 / 5228、已改回并取消 skip-worktree；只用临时后端加临时标注目录，没碰 8001 / 5171、没写 `annotations/`，没有留下的进程。
- **D18（`detail`）的具体化**：原文「块所在的这一处就是补认记下的样本日（正样本的这一处就是样本日那一天）」。新值：只有样本记录的这一处算「一天」（取样本日，正负样本都算，新补只在正样本上）；反馈（哪怕只框了一天）、副图 band 上起的面板不算，只按同一次形状认。理由：「说它的那一处」指的是那个正样本；单日反馈也按日期认的话，前后端要各自从范围推「是不是一天」，band 上起的这一处是一个事件、不是一个日子，两边容易推出不同结果；按「是不是样本」判，前端由宿主给、后端看记录有没有 `start`，两边是同一条。spec 不改。
- **审查**：两份报告在 `evidence/28/review-standards.md`、`evidence/28/review-spec.md`。
  - 需求轴改了两处：会话摘要里没记样本日的补认找不到挂着它的行时，来源不再说「从副图 band 上起的，或挂它的反馈已删」（票 26 后 band 上不新补认），改成「没有：挂它的那一行已删或不再挂这个 node，或它连基准 event 起止也没带，哪一行都认不回」，加了一例；「同一次形状照旧共用」补上 e2e（第 6 例预置补认记下 A 的样本日）。
  - 规范轴：没有违反成文规范；四条坏味道都没改，理由：① `day` 显式传参——样本日是记录的、块不带它，前后端同一条签名，必传让漏传的调用处直接报错（本票就靠它抓到一处漏传）；② `record_day` 与 `revision._record_near` 不合并——后者给的是一段范围，前者是一天，`round_checks._record_text` 是另一件事；③ `SpanWait` 的 add 保持扁平——形状和原来一样，只多一个可选的样本日，现有测试按这个形状断言；④ 命名——`sample_date` 是 spec 定的存储键名，`record_day`（后端从记录取）、`sampleDay`（前端宿主给）、`day`（参数）是取它的函数和参数。
- **改了的共享机制**：`heads.block_hits_cut` / `block_cuts` / `block_cut` 的签名（多一个必传的 `day`）；新函数 `heads.record_day`；前端 `sameRef` 的含义（两边都没有不再算），`sameAdd` / `blockHasCut` / `cutsOfLines` 的签名；`LineDraftHost` 多一个可选的 `sampleDay`；`SpanWait` 的 add 记那份补认自己的 ref 与样本日；切法记录可选键 `sample_date`（`AnnCut`、`CutDraft` 同步）。还没开始的票：没有（快照里 28 张完成 27、进行中只有本票），没有条文要改。
- **新起的名字**：存储键 `sample_date`（spec 定的）；后端函数 `record_day`；前端宿主选项 `sampleDay`，`lineDraft.ts` 内部的 `dayOf`、`waitsOn`。都是代码内部名，不进词表。
- **新上的固定文字**：界面上没有新文字。会话摘要（给会话读的）新加三句：补认后的「（样本日 X 的正样本说的）」；来源一行「样本日 X 的正样本上补的（记录里存着）；挂着它的行：…」，没有时「没有（那个样本已删，或那一行已不挂这个 node）」；没记样本日的补认「这份补认没记样本日，只能按挂着它的行推」与上面那句「没有：…哪一行都认不回」。
- **旧 spec `.scratch/annotation-path2/spec.md` 改后的新文字**（6.13「否认、补认」那条里的一段；照「上线时同步改」给你看一眼）：
  > 补认存成 `seen` 为空、带 `add` 的切法记录（起止都带或都不带，`ref` 照块，记下说它的那个正样本的样本日 `sample_date`）。补认不绑事件组、不按日期认，按这次形状或说它的那个样本认（2026-12-05 改，原子反馈 spec 第 3 节「同一次形状同一 node 只存一份」）：同一个 node，且补认的 `ref` 和块的 `ref` 都有、共用 K 线（同一次形状），或块所在的这一处是样本、样本日就是补认记下的 `sample_date`；只有一边有 `ref`、或两边都没有，又不是说它的那个样本时不算。所以同一只股票上几个 app 什么都没认出的正样本各补各的、互不显示；把 node 从行首拿掉重挂、块按当前版重取带上 `ref` 后，说它的那个样本照样认得回、点得掉；`none` 块上补的、不带日期的补认重开也都认得回；一块最多同时对着两份——……（后面照旧）
- **说明书 `.scratch/annotation-path2/manual.md`**（⑤「反馈」里 `add` 那一条的末尾）：
  > 再点 `add` 就收回。补认不认日期，认的是「这一次形状」或「说它的那个正样本」：同一次形状上挂同一个 node 的块，重开都显示这一份补认——不论在反馈、正样本还是 band 上；说它的那个正样本上，这个 node 的块也总显示它，哪怕 app 后来在这里认出了形状、你把 node 从行首拿掉重挂过。不论块上现在有没有事件，`add` 都亮着、日期照写，点它收回、点日期重拖。同一只股票上几个 app 什么都没认出的正样本各补各的，互不显示；在一个上补过，再到另一个上拖一段和它相交的日子，`need` 会写 `cut`、存不了。
- **验证契约**：D18 的「待验证 · 检查（`AF-V8`）」——本票的单测、e2e 参与，不收口，状态保持未验证。
- **产物**：报告与测试记录在 `evidence/28/`（已提交）；worktree 里被忽略的只有 `.venv`、`node_modules`、`dist` 等构建产物，删 worktree 时随之删掉。

## Comments

- 2026-12-05 调度会话：Q04 用户选 A 后由调度会话起草。人审：无，全部可机检（写自建议）。`Blocked by: none`；上游票 26 的 `未安排人审：`（`add` 悬停新文字顺不顺）与本票的认法无关，本票不建在它上面。不是任何票的前置。
