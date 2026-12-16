# skill 文字跟上交还前检查：反馈的第五种去处、只做一件事的一轮不查去处、索引里的票号残句

Status: ready-for-agent
Progress: done
Claimed: 2026-12-16 parallel-tickets ticket-28 @ worktree impl/28-skill-text-destinations
Blocked by: none

## Purpose

会话照 annotation-round 的文字做事时和交还前检查的判法一致：检查放行的反馈不会被会话多出一道题，只做一件事的一轮不会被会话按普通轮去找去处。

## Source

- spec `.scratch/skill-led-annotation/spec.md`：§4.2「还在买的反馈必有去处」；§1.5 与 D31（只做一件事的一轮）。
- 交还前检查现在的判法：`path2_web/annotation/backlog.py` 模块说明第 3 条（五种去处，第五种是他对升级题现在的答法为接受 / 当天看不出，`STANDING`；只做一件事的一轮这一项不查）。
- 15 完成记录的两条「未安排人审」（第五种去处、只做一件事的一轮整项不查）；25 完成记录「交给别处的」第 2 条；出处 `evidence/25/tell.md` ①-10 第 5、8 条。

## Inherited Direction

- 共用执行边界第 1～4、6、11、12、16 条。
- **一轮进行中不换规矩**（§0）：合回前确认没有开着的轮；有就等交还之后再合。防：一轮前后按两套规矩做。
- **只改字、不改判法**：照代码现在的判法写，不动检查本身。两处判法（第五种去处、只做一件事的一轮整项不查）是 15 定的、还没经他审，这张票不替他定，只让文字和代码一致。
- **规则不净增**：改写现有句子，不加新规矩；每条留下的规矩照旧标它防的类（§6.1）。

## What to build

1. `.claude/skills/annotation-round/SKILL.md` 第 4 步第 7 条「每条还在买的反馈都有去处」：写全五种，并写明只做一件事的一轮这一项不查。
2. `.claude/skills/annotation-round/references/questions.md`「交还前的检查」表里还在买的反馈那一行：同上。
3. SKILL.md「说明索引」状态列：去掉「各节细则票 16 填」「票 22 删去说不出防什么的条款」这类票号残句，写成现在的状态。

## Scope and exclusions

- 不改检查代码、不改别的 references；不改 description。

## Acceptance criteria

- [x] 两处文字与 `backlog.py` 模块说明第 3 条的判法逐项对得上（五种去处、只做一件事的一轮不查）。
- [x] `grep -n "票 [0-9]" .claude/skills/annotation-round/SKILL.md` 为空。
- [x] 规则总量不增加：`uv run python .claude/skills/annotation-fix/scripts/rules.py compare <开工时的提交>` 报的总量不涨；涨了的每处在完成记录里说明为什么省不掉。
- [x] 全量测试合回前跑一次。
- [ ] 未安排人审：无（他不读 skill 文字；判法本身的人审是 15 的两条，不在本票）。

## Validation responsibility

- 无验证契约条目。

## 完成记录

合回 01eef8e6（票分支尖 6f03356a）。只改 skill 文字，判法没动（`git diff 8a9db625 01eef8e6 -- path2_web/` 为空）。

### 做了什么

1. `.claude/skills/annotation-round/SKILL.md` 第 4 步第 7 条：去处写全五种，第五种写成「升级题他现在答的是接受或当天看不出」（读的是账本里升级题现在的答法，不是同名的原因标签）；写明只做一件事的一轮这项不查；标（B、K）。
2. `references/questions.md` 交还前检查表那一行：同上，反着写成「什么都没有」的五样，第五种写「升级题他现在没答成接受或当天看不出」（没答过的也在内）；只做一件事的一轮这项不查；标（B、K）。
3. 同一文件另两处随之改写（票面没点名；不改就和表打架，规则总量是减的）：`orphan` 题型「从哪来」原列四样，改成「还在买的反馈没有去处（见「交还前的检查」）」；表下只做一件事的一轮那条原写「按设计不碰的反馈不要求有去处」，比判法窄（整项不查），这半句并进表里那一行，那条只留「不算进连着两轮」。
4. SKILL.md 说明索引：between-rounds.md 和五份照留说明两行的状态写成「现行」（16、22 都已 done，between-rounds.md 第 1～8 节都有内容）。

### 验收

- 逐项对照：`evidence/28/text-vs-check.md`（五种去处与「整项不查」各对到两处文字的行和 `_has_destination`、`STANDING`、交还前检查里只做一件事的一轮的守卫）。
- 票号残句：`grep -n "票 [0-9]" .claude/skills/annotation-round/SKILL.md` 在 6f03356a 上为空。
- 规则总量：`rules.py compare 8a9db625`（开工提交）在 6f03356a 上、合调度分支之前跑：82164 → 82160，少 4（字 -4，检查道数不变）。调度分支自认领后没动，合进来是 Already up to date，总量里没有别的票的字。
- 全量：6f03356a 上 `run_suite.py run`，complete=true，ran 2926，ok 225 个文件，known 5 个文件（8 条，都是清单里已登记的：缺 `datasets/pkls` 三条、throwback_v4 四条、self_contained 一条），没有新失败、没有没跑的。页面测试 `select_tests.py --manifest .test-suite-e2e` 挑出 0 个（只改 skill 文字）。相关测试：选测脚本挑出 0 个，补跑读 skill 目录的三个测试文件 294 条通过。
- 合回前没有开着的轮：主目录只读跑 `round_state.py --pattern new_step`（标注里只有 new_step 一个 pattern）：4 轮都已交还，结论「新开一轮」。
- 未安排人审：无（同票面）。

### 独立审查

`evidence/28/review.md`（两份报告原样存）。改了的：豁免原先只标 B、它是为只做一件事的一轮让路，两处都改标（B、K）；表里第五种原写「答的不是」，读着像要先有一个答法，改成「没答成」。没改的坏味道：
- 两处都写全五种（同一条规矩写两遍）：票「What to build」第 1、2 项点名要两处都写全；`orphan` 题型行已改成指向检查表，不再是第三处。
- 表里写「升级题」、下一行写 `escalation` 题：「升级题」是 `references/ledger.md` 记这件事用的名字，第五种去处读的正是那个账本值；改成 `escalation` 题要多约 10 字，规则总量会涨。

### 改了的共享机制与先前结论

无（只改 skill 文字）。未开始的票里没有要改的条文。

### 交给别处的

- `path2_web/annotation/backlog.py` 的 `_orphan_problems` 拦下时的提示仍只列四样去处（检查代码，本票不改；拦下时五样确实都没有，提示没说错，只是少说一样）。
- `.claude/skills/annotation-round/scripts/freeze.py` 模块说明里「交还前的检查据此不要求按设计不碰的反馈有去处」比判法窄（判法是整项不查）。
- 只做一件事的一轮里，交还前检查还跳过「新挪出来、他没评过的日子」与「上一轮挪出去、这一轮回来的那一处」两项（`backlog.py` 模块说明第 12、9 项），`references/questions.md` 表里这两行没写；本票只管去处那一项。
- `references/digest.md:8`、`references/between-rounds.md:90`、`:94` 还写着「票 05」「票 16」（本票不改别的说明）。
- 判法本身（第五种去处、只做一件事的一轮整项不查）的人审仍是 15 完成记录的两条「未安排人审」，本票没替他定。

## Comments

- 2026-12-16 开票：用户在 25 收尾后说「没人接收的小事开票」。人审照 `docs/agents/review-planning.md` 的推荐写；照用户级 CLAUDE.md 直接发布。和 29 都改 SKILL.md，不同时跑（不是技术前置）。
