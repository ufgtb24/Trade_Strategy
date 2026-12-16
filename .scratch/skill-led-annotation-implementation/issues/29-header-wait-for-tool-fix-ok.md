# 开轮后等他对工具修改回「好」时，页头和会话开头说该他

Status: ready-for-agent
Progress: done
Claimed: 2026-12-16 parallel-tickets ticket-29 @ worktree impl/29-header-wait-for-tool-fix-ok
Blocked by: none

## Purpose

开轮后会话把两轮之间修好的工具改动说给他、等他回「好」的那段时间，页头和会话每条消息的开头都写着该他做什么，他不会以为在等 skill 而干等。

## Source

- spec `.scratch/skill-led-annotation/spec.md`：§1.2「次序」（开轮 → 先把待合的工具修改说给他、他回「好」后合进来 → 记话、定格……）与每条消息开头写该谁做什么；§7.1「进度显示」（写这一步该谁做什么、做完怎么告诉会话）；D2（`owned`：四步名与显示）。
- 现在的判法：`path2_web/annotation/round_step.py`（会话记了开轮就算第 2 步，该谁取自 `path2_web_ui/src/annotate/progress.ts` 的 `STEPS`，第 2 步固定是 `skill`）；SKILL.md 第 2 步第 1 条（先撤他说过不对的、跑 `tool_fixes.py brief`、他回「好」后 `apply`）。
- 25 完成记录「交给别处的」第 3 条；出处 `evidence/25/tell.md` ①-10 第 1 条。

## Inherited Direction

- 共用执行边界第 1～4、9～12、16 条；第 2 条里「25 之前不写真账本」一句已过时。
- **四步名与步数不动**：`look` / `ask` / `answer` / `revise` 是他 2026-12-15 过目定的（25 完成记录「新词」）。改它们要开问题文件。防：他学会的词又变。
- **不新起页面上的词**：用页面上已有的 `you` / `skill` 与悬停说明；要起新词就停下开问题文件（§7.2 新词是 `owned`）。
- **后端只做投影**（项目 CLAUDE.md 代码地图 path2_web 的边界红线）：等他回话这件事由会话侧记下，后端只读出来给页面，不自己推断。
- **两台机器都读得了**（共用执行边界第 10 条）：会话侧新记的东西，旧代码读到时报错或忽略，不读错成别的步。
- **一轮进行中不换规矩**（§0）：合回前确认没有开着的轮；有就等交还之后再合。

## What to build

- 开轮后，有待合的工具修改、会话已经把说明发给他、他还没回话时：页头 `next` 一格的该谁写 `you`，悬停写这时该他做什么（在会话里回「好」，或说哪条不要），会话那条消息的开头一句也写该他回话。他回话、会话往下走之后，回到现在的样子（第 2 步、该 `skill`）。没有待合的工具修改时一切照旧。
- 记法、清法、显示在第几步由执行者定，写进 `round_step.py` 与 SKILL.md 第 2 步第 1 条；页面照 `progress.ts` 现有的写法加这一种情形。

## Scope and exclusions

- 只管开轮时等工具修改这一段；别的步该谁不动。

## Acceptance criteria

- [x] 会话侧单元测试：记了「等他回话」之后读出该他；他回话后（合了、或说了不要）回到该 skill；没有待合修改时不记。
- [x] 前端单元测试：这种情形下页头显示该 `you`、悬停两版写着在会话里回「好」或说哪条不要；其余步照旧（`TopBar.next.spec.ts` 照过）。
- [x] 页面测试 `progress-cell.spec.ts` 加上这一种情形；按改动挑出的页面测试与全量合回前各跑一次。
- [x] 旧代码读到新记的东西不读错（照共用执行边界第 10 条写进验收：拿现在的代码读一次，报错或照旧显示第 2 步该 skill）。
- [x] 未安排人审：等他时页头悬停与会话开头那句的说法看不看得懂；原因：只经页面与会话显示，改字不用重做别的，用的时候看（SL-V2「两轮之间只开着页面时知不知道下一步」那一项）。

## 完成记录

合回 `b53d3bf7`（票分支 `impl/29-header-wait-for-tool-fix-ok`，尖 `7a7b54c8`：本票提交 `e2b37448`～`ff0e5bcf` 加合进调度分支的 `7a7b54c8`）。

### 做了什么

- **记法**：新文件「等回话记号」`<轮次目录>/<pattern>/waiting.yaml`，内容 {schema, pattern, brief, at, machine}，brief 是那份说明记录的编号。由 `tool_fixes.brief` 存下说明记录（有东西要他回话）时调 `round_step.mark_waiting` 记；没记开轮、有开着的轮时不记；没东西要他回话时 brief 不存说明记录，也就不记。
- **清法**：`tool_fixes.apply` 把说明记成说过之后去掉（合了，或他说的不要都已 decline）；不跑 apply 就往下走时（他没表态，或打印「没合：」之后他说照旧开），会话跑新命令 `round_step.py replied <P>` 去掉；`clear_opened`（定格、提前结束、cancel）连它一起去掉。apply 被拒时不去掉（仍在等他定怎么处理）。
- **作数范围**：只在开轮记号还作数、这个 pattern 没有开着的轮、记号不早于开轮记号时作数（`round_step.pending_waiting`）。旧代码那台机器的出口只去掉开轮记号、留下它，下一次开轮时也不作数。读不出按没在等算，带上原因（页面悬停「注意」一行）。
- **显示**：仍是第 2 步 `ask`（步数按他的感受算，开轮之后、定格之前都是出题中），该谁换成 `you`，悬停换成等他回话那一段：中英两版都写「在会话里回『好』，或说哪条不要」（`path2_web_ui/src/annotate/progress.ts` 的 `WAITING_TIP`）。GET /progress 每个 pattern 多一个 `waiting`（说明编号，不在等为 null）；前端缺这个字段时按不在等算。
- **会话侧**：`round_step.words_of` 给会话的步名与该谁（等他时「该他回话(工具修改:回「好」或说哪条不要)」）；`round_step.py show` 写在等哪份说明；开头判断（`round_checks._opened_lines`）在等他时多一行，续跑的会话照它接着等他，不往下定格。
- **skill 文字**：SKILL.md 第 2 步第 1 条（发说明那条与等他时每条消息开头写该他回话、例句；apply 去掉记号；不跑 apply 就往下走时先跑 replied）；`references/resume.md` 命令表加 `replied` 一行与一段说明；`references/between-rounds.md` 第 8 节「他回了话」那条加一句不跑 apply 就往下走时跑 replied（两路审查都指出这里漏了清法，补上）。

### 执行者定的（票面「记法、清法、显示在第几步由执行者定」）

- 没从说明记录的 `replied` 为空推断：他没表态时不跑 apply，`replied` 一直为空，页头会一直写该他直到定格；票里要求等他这件事由会话侧记下、后端只读。也没往 `opened.yaml` 加键：旧代码要求键集合全等，会读成第 1 步加「读不出」，不符合第 10 条。
- 触发口径：说明记录存下就记，包括只有「没修好」、只有要他定的题、只有批次清单变了的情形。这几种没有要合的修改，比票面「有待合的工具修改」宽，但会话同样要等他回话才跑 apply（`tool_fixes.py` 说明：「没东西要他回话时不存说明记录」），等他时就该写该他。悬停因此写「工具修改的情况」，不写「会改什么」。规格审查指出这一点（`evidence/29/review-spec.md` (c)1），照它的建议在这里写明，并补测试 `test_no_merge_but_something_to_reply_still_waits`。

### 验收与测试（都在合进调度分支之后的 `7a7b54c8` 上跑，工作区干净）

- 会话侧单元测试：`tests/path2_web/test_annotation_round_step.py`（`test_waiting_for_his_reply_is_step_two_his_turn`、`test_waiting_mark_follows_the_opening_mark`、`test_unreadable_waiting_mark_counts_as_not_waiting`、`test_old_code_ignores_the_waiting_mark`、`test_cli_replied_clears_the_waiting_mark`，GET /progress 一条改成带 `waiting`）；`tests/path2_web/test_annotation_tool_fixes.py`（brief 记、apply 去掉；全说不要再 apply 也去掉；没东西要回话不记、没记开轮不记；apply 被拒仍在等；没合却要回话照样等）。
- 前端单元测试：`path2_web_ui/tests/components/TopBar.next.spec.ts` 加两条（等他时 `step 2/4 ask you`、悬停两版、回了话回到 `skill`；`waiting` 只在第 2 步起作用、旧后端缺字段按不在等算），原有各条照过。
- 页面测试：`path2_web_ui/e2e/progress-cell.spec.ts` 加开轮后等他回话那一段（临时后端与临时轮次目录；记号直接调 `round_step.mark_waiting` 写，brief 那条路由 tool_fixes 的单元测试管），单跑通过。
- 全量：`run_suite.py run` ok 225、known 5（均为已登记的已知失败），没跑的为 0。按改动挑出的页面测试（改到 `path2_web/` 挑中全部 64 个单元）：ok 63、known 1（`e2e-miss-detection-walkthrough`，已登记）。
- 旧代码兼容：`evidence/29/compat.md`。分叉点 `6d00c32d` 的代码读本票写的开轮记号加等回话记号：第 2 步「出题中，该你」，GET /progress 照旧（没有 `waiting`），`mark_opened` 照旧当已记过；旧代码的出口只去掉开轮记号，新代码随后读成第 1 步，再开轮时那份旧记号不作数。没读错成别的步。没在 upc 上真跑。
- 未安排人审：等他时页头悬停与会话开头那句的说法看不看得懂（同票面那一行，用的时候并进 SL-V2 的进度一项看）。

### 新起的名字（都不上界面）

界面上没有新词，仍是 `step 2/4`、`ask`、`you`。数据与会话侧：文件 `waiting.yaml`、GET /progress 字段 `waiting`、`round_step.py` 的子命令 `replied`。

### 改了的共享机制

`round_step.Status` 多一个可缺省字段 `waiting`；`round_step.clear_opened` 连等回话记号一起去掉；`tool_fixes.brief` / `apply` 多了记、去掉等回话记号这一步；GET /progress 多一个字段。本 store 没有未开始的票要核。

### 审查

两份报告：`evidence/29/review-standards.md`、`evidence/29/review-spec.md`。照改的：brief / apply 函数说明写上记、去掉记号；记号文件头补上随开轮记号去掉的出口；SKILL.md 去掉讲机制的半句（「页头随之写第 2 步该他」，删了它会话做法不变）；between-rounds.md 第 8 节补清法，并把「没合：」之后照旧开也算进去；两处一样的删文件代码并成一个；悬停措辞改成「工具修改的情况」。没改的坏味道与理由：
- `waiting` 字段装的是说明编号：为 null 即不在等，值写明在等哪份，和 `opened_at` 一样是可空的事实；改名要前后端、测试一起动，收益小。
- `WAITING_WHO` 装的是一句话：它就是会话侧「该谁」那一格要打印的内容。
- 会话侧外壳为拼步名造 `Status(step=1)`：只在外壳两处，另起一个只收步号的入口反而多一份。
- 前端 `waiting?` 可缺省与旧后端测试：后端随 `.py` 改动自动重启，页面不刷新时可能短暂对着旧进程；代价只是一个问号。
- `waiting()` 与 `opened()` 的形状校验相近：键与字段各不相同，合成一个要加参数。
- 记、清的说法分写在命令说明、模块说明、SKILL、resume.md、between-rounds.md：各管一类读者，删掉哪一处那类读者就找不到。

### 合回前

主目录没有开着的轮：只读查 `round_step.open_rounds(outputs/annotation_rounds)` 为空，`new_step` 没有开轮记号，状态第 1 步（2026-12-16）。

## Validation responsibility

- 无验证契约条目；用的时候并进 SL-V2 的进度一项看。

## Comments

- 2026-12-16 开票：用户在 25 收尾后说「没人接收的小事开票」。人审照 `docs/agents/review-planning.md` 的推荐写（没有 build-on point，记成未安排人审）；照用户级 CLAUDE.md 直接发布。和 28 都改 SKILL.md，不同时跑（不是技术前置）。
