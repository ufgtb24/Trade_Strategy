# 正样本 note 接新编辑器，盲看记录接得上

Status: ready-for-agent
Progress: done
Blocked by: 10, 16
Claimed: 2026-11-30 parallel-tickets ticket-18 @ worktree impl/18-sample-note-editor

## Purpose

正样本里写的「稳定了」和反馈里的同一件事连得上；正样本上拨的切法和反馈里的是同一份；以后造盲看作答时直接装这个编辑器。

## Source

- [spec](../../feedback-atom-concept/spec.md)：第 8 节；第 1 节「一个组件三处用」；第 5 节正样本、盲看记录的 `lines`；第 14 节第 4 条（`owned`）；「agent 默认」D14、D15、D16；Testing Decisions 第 6 条「正样本 note 用新编辑器、拨的进同一份切法记录」；Out of Scope「盲看作答界面本身」。
- 决定票：[票 03](../../feedback-atom-concept/issues/03-atom-feedback-scope.md)（正样本 note 接新编辑器，取代票 08 里「这一版不接」）。

## Inherited Direction

- 共用执行边界全部。
- **正样本 note 能嵌原子、挑整行、挂 node**；挂的 node 和反馈里一样可拨，拨出的进同一份切法记录，范围不受样本日限（D15）。**不挂现象时段**：「依据在哪几天」由成员框给，它已是这个用处，而且管着不越过样本日。
- **正样本、盲看里挑整行是复制、不共享**（D14）：盲看作答创建后不能改，共享的「各处一起改」改不动它；issue 只用在反馈上。
- **盲看作答界面本身不在本 spec**（旧 spec 6.5 第二段），本票只保证编辑器组件和存储接得上。造它时要定的「旧 spec 6.5 作答时不画 app 的 band 和 hit 跨度」与「行首默认显示 app 切的起止」的冲突、以及 D16（行首能拨到的范围不越过露出来的日子），都留到那时，本票在完成记录里写明留着。
- 正样本面板换成新编辑器是动到你已有东西的一条（第 14 节），上线时在交付说明里告诉你。

## What to build

- 正样本面板（`selection` 页）的 note 换成新编辑器与行首（无现象时段）。
- 一个装着编辑器、对着盲看记录的组件级测试，证明能接上、存进去后改不了。

## Scope and exclusions

- 不造盲看作答界面与抽样。

## Acceptance criteria

- e2e（临时后端加临时标注目录）：正样本 note 里嵌原子、挑整行（复制，不出 `all` / `only this`）、挂 node 并拨；拨出的切法记录与反馈里同一 node、相交的那份是同一份；派生的 `note` 正确；没有现象时段按钮。
- 组件级测试：编辑器装在盲看记录上能写一次；再改被存储拒（08 的规则）。
- 「上线时同步改」分给本票的条目改好：`path2_web` 行首词条末尾加正样本、盲看那句；旧 spec 5.5 `selection` 页 `note`、6.5「抽样」加有切法记录的股票、「存储」加盲看记录的 `lines`。旧 spec 改后的新文字列进完成记录。
- 交付说明里告诉你正样本面板换成了新编辑器（第 14 节）。
- 前端单测全过，e2e 比基线没有新增失败；改动文件里 grep `docs/research` 为空。
- `未安排人审：正样本面板顺不顺手；原因：存下的东西由测试核对，用起来不顺只改界面；23 那张表你会逐行看到换过去的正样本 note`

## Validation responsibility

- 无单独的一条；它是 `AF-V1` 等的前置（「界面与存储全部」）。

## 完成记录

- **日期**：2026-11-30。合并提交 c46f5f8b（`--no-ff` 合回 `impl/18-sample-note-editor` 尖 fc456e95；最后一处代码改动在 5b5508b4，之后只加测试记录）。调度分支自认领那一提交 46a057fd 起没前进，合回前合进来是 already up to date，合并后的树与测过的一样。
- **做法**：反馈面板 store 里「行、行首块、切法草稿、补认的等待」那一块原样搬进一个共用的组合函数 `path2_web_ui/src/stores/lineDraft.ts`（`useLineDraft`），反馈面板接它、对外名字不变；正样本的 note 另起一个宿主 `stores/sampleNote.ts` 也接它。两处只差宿主给的几样（这一处、存下的基准 event 起止、见到的段的旧退路、切法记录按哪个 app 和 pattern 认、挂不挂得了），所以同一次形状同一 node 在反馈里拨的和样本上拨的认的是同一份切法记录，没有第二套认法。
- **做了什么**：
  - `selection` 页选中样本时，`note` 从一格失焦即存的单行框换成和反馈面板同一个编辑器（`components/LinesEditor.vue`，`tid="sample"`）：上面一排 `nodes` 按钮挂到当前行的行首，下面一行一行写原话；可以标原子、从提示里挑原子、特征和写过的整行；行首的日期照反馈面板那样拨（先点再滚 / ↑↓、Shift 加速、空格认可、Backspace 回到没动、`×n`、`deny`、`add` 在主图上拖一段给日期）。
  - 存：Enter 或页脚 `save`；样本与行首拨出的切法记录同一批写（`stores/annotation.ts` 新的 `saveSampleNote`，取代原来失焦即存的 `setSampleNote`；它和 `saveFeedback` 共用新抽出的两个小函数取切法记录编号、出切法记录的操作）。只写了字的照旧存成一段 `note`；挂了行首、标了原子或挑来整行的存成 `lines`，`note` 由它派生（`annotate/model.ts` 的 `withSampleNote`，存储与页面同一个换法）；什么都没写存成不带 `note`；挂了行首或标了原子却一个字都没写存不了（`need` `text`）；拨到和同一 node 上另一份相交存不了（`need` `cut`）。存了按存下的重开一份草稿。
  - 按键：焦点在 note 这一块里时照反馈面板同一个判法（`components/feedbackPanel.ts` 的 `panelKeyAction`）：Enter 存（提示列表开着时是挑提示）；Esc 先收起提示、再退出「等你在图上拖一段」，最后丢掉没存的改动、焦点离开；按键都挡在这一块里，不往页面的全局快捷键传（Delete 不删框、PageUp / PageDown 不换股、Enter 不开反馈面板……）；在别处拖了一下（平移、补认在主图上拖日期）焦点还回原处，点一下不还（同反馈面板）。
  - 主图上拖一段（补认的日期）在样本 note 等着时交给它（`components/KlineChart.vue` 两行接线）；dev 下的 e2e 钩子多了 `__e2e.sn`。
  - 盲看作答界面不造；编辑器与存储接得上由组件测试证明（见验收）。
- **验收**（测试记录与截图在 `evidence/18/`）：
  - e2e `e2e/sample-note.spec.ts`（新，5 例，临时后端加临时标注目录）：正样本 note 里嵌原子、挑整行（复制，存时不出 `all` / `only this`，只记 `from`、不带共享标识，源头反馈不动）、挂 step 并拨；A 上反馈拨过的那一份，B 上正样本挂 step 时块显示的就是它，再拨编号不变、两头都在，重开 A 的反馈块上两头都是拨过的；派生的 `note` 等于各行连起来；挂 node 之前、拨过之后样本页都没有带 `stretch` 字样的控件；焦点在行首日期上 Delete、PageDown、Enter 不触发页面快捷键；Esc 逐层退；annotate 下只改字照样存、行首与切法记录不变；行首 `add` 在主图上拖日期、焦点还回原话、Enter 存成带起止的补认。
  - 组件级测试：`tests/components.lines-editor-blind.spec.ts` 在 jsdom 里把编辑器装在一条盲看记录上（共用逻辑 + 编辑器，这一处是盲看那一天），挂 step、打字、标原子写出的盲看记录与前后端共用例子 `tests/path2_web/fixtures/blind_lines_editor_v1.json` 的 `create` 逐键相同，再打一个字写出的与 `change` 相同；`tests/path2_web/test_annotation_blind_editor.py` 把 `create` 写进临时标注目录通过、重放原样，再写 `change` 整批被拒、原因恰好一条 `blind_immutable`（08 的规则）。
  - 单测：`tests/stores.sample-note.spec.ts`（新，11 例）、`tests/annotate.draft-lines.spec.ts` 新加 3 例（`optionalNoteContent`）。
  - 前端单测全过（155 个文件 2142 例）；`vue-tsc` 0 错误；e2e 比基线没有新增失败：基线 46a057fd 上 12 个现有 spec 49 例 47 过，两处失败是 `feedback.spec.ts:641` 拖竖带边的光标（票 15～17 记过的偶发）与 `columns.spec.ts:428`（scan 档要真后端，环境性）；改后同 12 个 spec 加新 spec 54 例 52 过，失败的还是这两处（ca9e8d8d 上那一遍光标那例过了）；5b5508b4 改了共用逻辑后重跑 feedback-cuts、feedback-deny-add、sample-note、feedback-panel-keep、feedback-hints 23 例全过。全量 `run_suite.py run` 在 43d06f85、5b5508b4 上各一次：`known=3 ok=207`，2405 例全跑完，失败的只有清单里的已知失败。改动文件新加的行里 grep `docs/research` 为 0。
  - 因行为有意改变而改的现有断言：`tests/stores.annotation.spec.ts` 那一例的 `setSampleNote(id, '放量不够')` 换成 `saveSampleNote(id, { note: '放量不够' })`，断言不变。
  - 代码审查：两份报告在 `evidence/18/review-standards.md`、`evidence/18/review-spec.md`。改了：共用逻辑的模块说明不写还没造的盲看作答；说明书不写「和以前一样」；两个面板交给编辑器的两组改动（`lineOps` / `headOps`）放进共用逻辑、两边都用它；样本 note 的按键改用反馈面板同一个判法；补上拖完还焦点；`NoteContent` 一个类型、`sameSampleNote` 一个比法；去掉没人用的返回值与转手；补了行首 `add` 在主图上拖日期的 e2e。没改的：词表那句「正样本的 note、盲看作答也有行首」是 spec「上线时同步改」给定的原文，照抄；样本宿主为取存后的 `≠app` 核对事实读反馈 store 的 `cutChecks`（状态接口只有反馈 store 在取，另取一份会重复请求）；两个面板里点 node 按钮后把光标放进那一行、试过保存才标缺什么这几行写法相似，但各管各的界面，合并要再抽一层组件，不值。审查之后合回前又核出一处并改了（5b5508b4）：compare 下选中别的 pattern 的样本时，它存下的行首原来会去认当前 pattern 那个 app 的切法记录，现在宿主说挂不了时按样本自己 pattern 的 app 认（反馈不受影响）；拨了没存、在样本页改了 pattern 时按存下的重开，拨的不写。
- **交付说明**（spec 第 14 节第 4 条，`owned`）：
  - 正样本面板的 `note` 换成了新编辑器：和反馈面板同一个，一行一行写，能标原子、挑写过的原子和整行；在 `compare` 里、样本属于当前 pattern、这只股票的 app 跑完时，能给一行挂 node 并拨它的日期，拨出的和反馈里拨的是同一份切法记录；不挂现象时段（依据在哪几天由成员框给）；挑来的整行是复制，不和别处共享，改字也不问 `all` / `only this`。
  - **存法变了，老流程会丢字**：以前写完点别处就存了（失焦即存）；现在要按 Enter（或点页脚的 `save`）才存，有没存的改动时页脚写 `unsaved`。没按 Enter 就换了选中的样本、点了图上空白（会取消选中）、或连按 Esc，没存的都丢掉（同反馈面板关掉不存）。annotate 下「放样本、写 note、接着放下一个」这样连着做，要在放下一个之前先按 Enter。
  - 盲看作答界面还没造，造的时候直接装这个编辑器。
- **新上的固定文字与悬停**（D5，给你过目；原文照抄）：
  - `nodes`（悬停 `every node of the app, in band order: click one to put it on the current line's head (on a new line below if the current one already has text), click again to take it off. Nodes can be put on in compare, on a sample of the current pattern, once the app has run on this symbol`）；按钮悬停是 mapping 里这个 node 的原话，挂不上时只列行首挂着的、悬停 `on a line head here; click to take it off`，当前 app 里已没有的 `not in the current app`；一个按钮都没有时灰字 `none`，悬停按情形 `nodes can be put on line heads in compare` / `this sample is not under the current pattern, so its app is not the one shown` / `the app is still running on this symbol, or could not run`。
  - `note`（悬停 `note on this sample, in your own words, one line per point; may stay empty. Enter saves; Shift+Enter starts a new line; Esc drops the changes not saved`）。
  - 页脚：`unsaved`（悬停 `the note or the line heads here differ from what is saved`）、`save`（悬停 `save (Enter); Shift+Enter starts a new line; Esc drops the changes not saved`）；试过保存后 `need`（悬停 `missing before it can be saved`）后跟 `text`（悬停 `a line has a head or an atom: write something on at least one line, or clear the note`）或 `cut`（悬停同反馈面板，前面写是哪几个 node）。
- **默认与读法**（`detail`）：
  - 样本的「这一处」是样本日那一天（point）：块里的见到的段取这一天买的 hit 的，这一天不买时退到候选、空白；样本不存基准 event 起止，块的 ref 退到这里基准 node 的事件起止（D18）；退路没有「写反馈那一版存下的段」那一档（那是反馈存下的）。票 22 / 23 标准化正样本 note 时，块的四样要按同一口径取（这一处 = `{target: point, start: 样本日, end: 样本日}`，存下的基准 event 起止为空）。
  - 切法记录按哪个 app 认：compare 下样本属于当前 pattern 时取现算的 app；annotate 下、或样本不属于当前 pattern 时，取样本 pattern 的 mapping 写的 app（所以 annotate 下存下的行首照样显示拨过的日子）。挂 node、拨只在 compare 且样本属于当前 pattern 时能做（node 按钮来自当前 pattern 的 app）。
  - 草稿去留：换了选中、取消选中、删了样本、样本换了 pattern 时按存下的重开或清掉，没存的丢掉；不做失焦即存（补认要去主图上拖一段，失焦即存会半路存掉），也不跨选中留草稿（照你「没存就丢可以接受」的偏好）。
  - 只写字的仍存成一段 `note`（同反馈 D11 只改字存回旧形状），带换行的也照存（会话侧摘要把它压成一行读，`path2_web/annotation/revision.py` 的 `_one_line`）。
  - D14（挑整行是复制）由 e2e 第 2 例核过；D15（拨的范围不受样本日限）由单测核过（终点拨过样本日照样拨得动、存得下）。
- 未安排人审：正样本面板顺不顺手；原因：存下的东西由测试核对，用起来不顺只改界面；23 那张表你会逐行看到换过去的正样本 note
- 未安排人审：负样本的 note 也是这个编辑器，同样能挂 node、拨切法；原因：样本页的 note 只有一格，正负样本共用，换 judgment 时不该换编辑器、丢结构；会话侧读 `lines` 已把负样本算进去（`path2_web/annotation/heads.py`「这个 pattern 带 lines 的记录(反馈不论来源、正样本与负样本)」）；spec 只写了正样本，负样本上的行首和原子算不算数、会话怎么读由你定，改的话只在样本宿主的 `attachable` 加一条 judgment
- **留着的**（造盲看作答界面时定，spec Out of Scope 与本票方向）：旧 spec 6.5 规定作答时不画 app 的 band 和 hit 跨度，而行首默认显示 app 切的起止，两条对不上；D16（盲看里行首能拨到的范围不越过露出来的日子）。本票只证明编辑器与存储接得上。
- **改了的共享机制**：
  - `stores/feedback.ts` 里行、行首、切法草稿、补认等待的逻辑搬进 `stores/lineDraft.ts`（`useLineDraft`），反馈 store 对外的名字不变，另多交出 `lineOps` / `headOps`（反馈面板改用它们）；切法记录按哪个 app 认多了一条「宿主说挂不了时走宿主给的」（反馈恒挂得了，行为不变）。
  - `stores/annotation.ts`：`setSampleNote` 换成 `saveSampleNote`（整个换掉 note 与 lines、切法记录同一批写）；`saveFeedback` 取切法记录编号、出操作的两段抽成 `cutOpsFor` / `cutWriteOps` 共用。
  - `annotate/model.ts` 新加 `NoteContent`、`withSampleNote`、`sameSampleNote`；`annotate/draftLines.ts` 新加 `optionalNoteContent`。
  - `components/KlineChart.vue`：主图拖一段先交给反馈面板，没在等再交给样本 note；`__e2e` 多 `sn`。
  - 重核了用到它们的未开始票 12、14、22、23，没有条文因此变假，没改票面。给后来者的提醒：12 的 `+stretch` 只该出在反馈面板（样本行不收现象时段，存储也拒），`e2e/sample-note.spec.ts` 断言样本页没有带 `stretch` 字样的控件；14 在 band 上拖横杠端头时，样本 note 也是一个装编辑器的宿主，切法草稿在 `useLineDraft` 里。
- **上线时同步改**（分给本票的条目，新文字原样列出；旧 spec 是 `.scratch/annotation-path2/spec.md`）：
  - `path2_web/GLOSSARY.md` 行首词条末尾加：「正样本的 note、盲看作答也有行首；正样本上不挂现象时段，依据在哪几天由成员框给。」
  - 旧 spec 5.5「`selection` 页」一条换成：「**`selection` 页**：可以改样本的 `pattern`、`judgment`、`note`，也可以 `delete`。`note` 和反馈的作答面板是同一个编辑器（6.13「作答面板」，`.scratch/feedback-atom-concept/spec.md` 第 1、8 节）：一行一行写，可以标原子、从提示里挑原子和写过的整行；每行前面的行首可以挂 node，挂的 node 和反馈里一样能拨，拨出的进同一份切法记录（同一次形状同一 node 只一份），能拨到的日子不受样本日限；不挂现象时段（依据在哪几天由成员框给）；挑来的整行是复制，只记从哪一处挑来，不和别处共享。挂 node、拨只在 `compare` 下、样本属于当前 pattern、这只股票的 app 跑完时能做，`annotate` 下只能写字、标原子、挑整行，存下的行首照样显示。Enter 存，Esc 先收起提示、再退出「等你在图上拖一段」，最后丢掉没存的改动；换了选中的样本，没存的改动丢掉。`note` 可以不写；只写了字的照旧存成一段 `note`，挂了行首、标了原子或挑来整行的存成 `lines`，`note` 由它派生。」
  - 旧 spec 6.5「抽样」第一条换成：「从训练段全池抽当前版本 app 的 hit；不抽有样本、有反馈记录（6.13）或有切法记录（6.13「记录」）的股票；以前揭开过的 hit 不再进随机部分；每份清单里同一只股票最多一张（待验证）；」
  - 旧 spec 6.5「存储」在「来源不是 `picked` 的记录创建后答案和理由不能改、不能删（6.13 的校验已按来源分开）。」后加：「理由和反馈一样可以一行一行写、带行首与原子，存成盲看记录的 `lines`（形状同 6.13「记录」里一行一行的原话，`note` 由它派生；挑来的整行是复制、不带共享标识），创建后和 `answer`、`note` 一样不能改、不能删；行首上拨的切法照常存进切法记录（另一种记录，不动盲看记录）。」
- **票面外顺带改的文档**：说明书 `.scratch/annotation-path2/manual.md`「在 `selection` 页」一条，写上 note 新编辑器的用法与存法（合回后原来「`note` 写一句」就不对了）。
- **局限**：e2e 第 5 例断言的是「拖完焦点在原话里」，分不出是还回来的还是没离开过；样本换了 pattern 后，存下的行首仍是原来那个 app 取的块（只是不再拿当前 app 去认它的切法）；「没有现象时段按钮」在 12 合进来之前一定成立，之后才起守护作用。
- **验证契约**：本票不是任何一条的家；它是 `AF-V1` 等「界面与存储全部」的前置之一，家在 21。
- **产物**：代码与测试在 `path2_web_ui/`、`tests/path2_web/`；证据 `evidence/18/`（两份审查、测试记录、截图 `sample-note-panel.png`）。没有写共享位置，没碰 `annotations/`；e2e 只写系统临时目录；worktree 里 `path2_web_ui/test-results/` 是 playwright 的临时输出，不留。

## Comments

- 人审行写自拆分时的建议，用户 2026-11-22 批准拆分时一并认可。
