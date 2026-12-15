# 几样判断改读现在的值

Status: ready-for-agent
Progress: in-progress
Claimed: 2026-12-15 parallel-tickets ticket-09 @ worktree impl/09-judgments-read-current-values
Blocked by: 08

## Purpose

他改口之后，升级题、还作不作数、回不来的写法、读法过时这几样判断按他现在的话走，不再翻全部历史、只认最早一句或全部句子。

## Source

- spec `.scratch/skill-led-annotation/spec.md`：§2.7 全部各条；§6.4「靠翻账本历史算的几样判断去掉或改写」。
- D33。
- 采用表 `.scratch/skill-led-annotation/research/spec-adoption.md` 第二节：「不再作数先问你、脚本把关」「回不来的写法要有他明说」。

## Inherited Direction

- 共用执行边界全部。
- **「还作不作数」是一个现在的值**，带他的原话、脚本核（11-18 用户定照留），能撤回。防：现在同意之后撤不回。
- **回不来的写法只看定义里有没有他明说「这样就算这次失败」**（`path2/GLOSSARY.md:198`），不再翻账本里的出局核对句。防 J 类：暂时利空写成出局。
- **出处那句定义被改了，只标「要重译」**，下一轮重译，不每轮重复报同一句旧读法过时。
- **node 改名时把引旧名的地方一并换成新名**，不留改名链。
- **找他以前提到某特征的话，在三个住处现在的话里找**（定义、他在页面上写的、账本里「用户说的」与待办），不翻全部历史。
- D33 是 `detail`，由重放核；§2.7 里旧 4 轮没有数据的几条由本票的单元测试核（待验证 · 检查）。

## What to build

照 §2.7 逐条改写判断与存法：

- 某条反馈的升级题怎么答过：每条反馈一个现在的答法；
- 某条反馈还作不作数：一个现在的值，能撤回；
- 回不来的写法有没有他的话撑着：只看定义；
- 条件的译法：每条一个现在的值，出处那句改了标成要重译；
- node 改名：引旧名处一并换；
- 切法题答了什么、对着哪份切法记录、哪句已写进定义：存成有结构的值；
- 旧反馈换成新写法那一批：不再记账本，要比「答题之后他的反馈改没改过」直接拿标注的批次比；
- 增删特征定义条目前找他以前的话：在三个住处现在的话里找。

`references/ledger.md` 里相应几段跟着改。

## Scope and exclusions

- 账本形状在 08；题的结束检查在 15；迁移真账本在 23、25。

## Acceptance criteria

- [ ] §2.7 每条至少一个测试：他先说 A、后改口 B，判断按 B 走。
- [ ] 「还作不作数」：同意后能撤回，撤回后按撤回走；没带他原话的写不进。
- [ ] 定义里删掉「这样就算这次失败」那句后，回不来的写法不再被认可。
- [ ] 重放（04）旧 4 轮：每处不同都能由「改读现在的值」解释，逐项写进完成记录；§2.7 各条里旧 4 轮没有数据的（至少「还作不作数」「node 改名」），重放报「一样」不算核过，完成记录逐条写明由哪条单元测试核（D33 的待验证由重放与这些测试合起来核）。
- [ ] 无人审：全部可机检。

## Validation responsibility

- 无。

## Comments

- 2026-12-14 拆票：人审规划按 `docs/agents/review-planning.md` 写（无人审）。
- 待决 2026-12-14（parallel-tickets，ticket-04）：见 [Q01](../questions/Q01-replay-old-rounds-blind-spots.md)
- 2026-12-14 08 合回后补（parallel-tickets，ticket-08）：
  - 新账本在 `path2_web/annotation/ledger.py`（形状见模块说明），旧格式的识别在 `ledger_legacy.py`。下面这些代码还只读旧格式会话段（`conditions` / `tags` / `verdicts` 与固定句），在新格式账本上会悄悄读成空、不报错；本票改读现在的值时一并改，最迟在 23 迁移落盘之前：`round_checks.py`（逐天判断与原因标签约 329、564、1459、1474、1572、1812 行；条件行约 586、853、1236、1416、1487、1517 行；约 1267、1274 行两处提示「用 ledger.py reads」，这个子命令已没有，新的是 `ledger.py cond <where> --segment … --lines …`）、`revision.py`（约 1295、1670、1910、2598 行）、`feature_checks.py`（引条目、四项、考题，约 524 行）、`feature_write.py`（decisions）、`standardized.py`（`/annotations/changes` 的标准化）、`.claude/skills/annotation-round/scripts/feature_check.py`、`write_feature_definition.py`（约 63 行）。
  - 08 已做、本票直接用：`counts <反馈>` 一处的值（no / yes，撤回就写 yes，带原话）；`ledger.set_tag(…, "redefined")` 要求这条反馈现在的 `counts` 是 no；`escalation <组>` 一处一个现在的答法；`ledger.rename_node` 把账本里引旧名的地方就地换掉、不留改名链。
  - 缺口：标注里写着的旧 node 名（行首、切法记录）账本改不了，新格式又不留改名链；`line-heads.md` 第 13 节「读的时候：账本里记了 node 改名的……顺着它对到现在的名字再读」那段还是旧账本的做法；`writing-app.md` 第 3 节第 8 条也写着「行首、切法记录存的仍是旧名」。读标注时旧名怎么对到新名，本票定。
  - 条件（`by_session.conditions` 每条一个现在的值）里还没有「出处那句改了、要重译」的标记，本票加。
  - `references/ledger.md` 的「他说的：一处的值」「条件」「原因标签」「node 改名」几节是 08 写的现状，本票改判断时跟着改。
- 2026-12-14 12 合回时补（parallel-tickets，ticket-12）：「哪句已写进定义」不用存进账本：会话代写的批次在标注里带标记（store「会话代写的批次」），状态 `drafted`、`authorship.line_authors`、改了什么的 kind `drafted` 项就能回答；「第三次增删条目」也改数带标记的批次（`write_feature_definition.py` 报）。核「账本 …」出处的两处仍只读旧格式会话段：`draft.ledger_rows`（原 `write_feature_definition._ledger`）与 `feature_write._ledger_quotes`；新格式账本上读成空，这种出处一律找不到、拦下。改读现在的值时一并改（23 迁移后起草要用，见 23 的同日 Comment）。
- 2026-12-14 13 合回时补（parallel-tickets，ticket-13）：§2.7 末条「增删特征定义条目前找他以前提到这个特征的话：在三个住处现在的话里找」可直接用 `path2_web/annotation/attach.py`。
  - `entries(state, pattern, session=…, values=ledger.now(…), questions=…)` 列出当下有效的全部句子：定义、他在页面上写的、账本里他说的与待办，各带挂在哪个特征下。
  - `in_scope(…, [特征编号])` 取点名那个特征的；四项核对 ② 改读它即可。
  - `feature_checks._records` 已改名为公开的 `user_texts`。
  - 账本一处的值多了可带的 `features`（会话判的挂哪）。
- 放行 2026-12-15（parallel-tickets）：Q01
- 2026-12-15 11 合回时补（parallel-tickets，ticket-11）：`references/ledger.md` 里 `say` 那一段已由 11 改过：`days` 要带凭据（`--transcript`，会话里答逐天题的再加 `--question`；规则一），`answer <逐天题号>` 只收 drop / later，「你判的逐天」改成经 `days.py apply` 记。09 改相应几段时照现在的字接着改，别覆盖这几处。账本新加的 `by_session.overruled` 存的是 skill 判过、被他在对话里改掉的那几天，不是他的话。
