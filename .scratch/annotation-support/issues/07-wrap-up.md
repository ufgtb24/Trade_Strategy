# 给他看的说明照新流程重写，旧路核干净

Status: ready-for-agent
Progress: in-progress
Claimed: 2026-12-24 parallel-tickets ticket-07 @ worktree impl/07-wrap-up
Blocked by: 03, 05, 06, 08

本文件中所有项目内路径均相对 repo root。

## Purpose

用户忘了「工具不对时去哪说、之后会怎样」时，翻开那份通俗解释就是现在的样子；代码和规则里不留两条路并存。

## Source

- [spec](../spec.md) 第 11 节第 2 条；第 10 节全表；「上线以后要做、但不写进任何说明的」；User Story 33。
- U8、U9；「验证契约」V13、V14。
- `docs/agents/issue-tracker.md`「Artifact boundaries」末段：后来的人必须守住的行为和理由，要在这一批最后一张票完成前写进代码。
- 现有文件：`docs/explain/标注工具找问题与修问题_通俗解释.md`；`.claude/skills/annotation-fix/scripts/rules.py`。

## Inherited Direction

- **通俗解释要重写，不是换词**：它讲的是整个流程，流程变了。照 `write-user-doc` 的写法。
- **文档只写现在的样子**，不写以前怎样、为什么改。
- **不靠新设字数上限防膨胀**（U9）：客服和 annotation-fix 不设；用满一轮后由他打 `/slim-rules`。这件事不写进任何说明，只留在完成记录和自动记忆里：它是一次性的，写进说明会沉积。

## What to build

- 重写那份通俗解释：两个对话各管什么；在标注对话里顺口说了会怎样；客服那边三个选项；最多两个维修窗口、哪个先好先换上；看图点头才换；大件单独做；客服关了怎么办；看板在哪看、四组各是什么意思。
- 照第 10 节右栏逐项核一遍有没有留下的，有就删掉。
- 核 spec 里带「防什么」「为什么」的几条都已写在对应的模块说明或测试里；缺的补上。
- 上线后要做的两件（数 V14、提醒他打 `/slim-rules`）记进完成记录和自动记忆，写明什么时候做、怎么数。

## Scope and exclusions

- 不改行为。核出行为不对的，照实施票规则写问题。
- V14 不在本票里做：要等上线后用满一轮。
- 不改词表。

## Acceptance criteria

- [ ] V13（本票关）：第 10 节右栏的名字，和其中点到的旧句子，在代码、测试、说明里搜不到（`.scratch/`、`docs/research/` 不算）；`rules.py count` 小于 spec「现状」表里动手前的数，`LIMIT` 等于做完时的数。搜了什么、结果如何写进完成记录。
- [ ] 通俗解释里每一步照着现在的说明和脚本核过；流程图画得出来；派 `first-reader` 读过，读错的改掉。
- [ ] 说明之间对得上：annotation-round、annotation-support、annotation-fix 三份说明，annotation-round 的 `README.md`，页面悬停、看板，说到「去哪说」「谁来问」「几个窗口」时说法一致。
- [ ] 自动记忆里有一条写明：上线后第一轮交还时数 V14（怎么数照 spec），把结果告诉他，同时提醒他打 `/slim-rules`；和它矛盾的旧记忆改掉。
- [ ] 全量照实施票规则跑。
- [ ] 改动文件里 grep `docs/research` 为空。
- 未安排人审：通俗解释他读着懂不懂；原因：没有别的步骤用它，读不懂随时能改。

## Comments

- 2026-12-23 写票：人审照 `docs/agents/review-planning.md` 定。
- 2026-12-23 写票：另一台机器（upc）要拉到同一版再用标注工具；旧代码读得出新字段、只是不认，会把没问过他的也当成攒着的。汇报时提一句。
- 2026-12-24 加前置 08（维修看板）：通俗解释要讲到它，旧路也要等它删完再核。
