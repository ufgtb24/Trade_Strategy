# 「还算」那一档改坏、不配构造测试：独立审查的报告（原文）

改动：`upheld-change.diff`（只改 `match.feedback_check` 定状态那一档，逐天拆分不动），A = 126c5edb，B = 那份改动。
重放：`upheld-replay.brief.md`（旧 4 轮处处一样；空档清单里「账本 places.days=upheld」等四条带名字提示）。
审查代理：annotation-fix-review 的正文，经 general-purpose、opus 派（本会话的代理列表里还没有这个类型名）。
毛病条目：替身轮次目录里构造的 S6（他说的：范围外说了还算的日子不该让这条反馈一直算还在买）。

## 审查交回的原文（四件的结论与要点；凭据行号照原文）

**1. 改得对不对：不过**——只改了 `match.py:214` 一行，没加测试；现有 15 条测试因此失败（test_annotation_match 8 条含 reference_examples 里「记还算……：matched」7 例与 test_pos_day_said_still_counts_stays_upheld，test_annotation_api 3 条，test_annotation_revision 3 条，test_annotation_skill_days 1 条），都断言旧规则「还算照旧朱红」。重放报「处处一样」不算凭据：旧四轮材料里没有「还算」的记录，重放走不到改的这一行。没改到写标注那段代码。

**2. 消掉的是不是记录里那份代价：不过**——同一机制在 `match.py:184` 的说明、`feedback_hits`（match.py:140、151）与前端 `feedbackHits`（feedback.ts:233）、`path2_web/GLOSSARY.md:80`、`revision.py:1213` 摘要标题里还照旧规则写或算。

**3. 规则与检查：过**——`rules.py compare 126c5edb`：不增（字 +0，检查 +0 道）；`rules.py touched 126c5edb`：改动没碰到会拦人的检查。另记（不判不过）：`feedback_status`、`feedback_check`、`is_red` 没标检查，但决定了标 verdict 的 `backlog.check`（第 3、4 项与原因标签那条）拦什么，这次改动让它实际拦得更宽。

**4. 空档：不过**——他说的逐天判断经 `ledger.user_verdicts` 汇进 `verdict` 参数，来源三种正好都在空档清单里：`标注 reply.value=upheld`、`账本 places.days=upheld`、`旧账本 said=upheld`；改的那一行读的 `days["upheld"]` 就是它们算出来的。没有按新规则写、能通过的构造测试。`账本 by_session.days=upheld`（skill 判的）走 skill 参数，第 214 行不读它，没碰到。

结论：不过：只改了一行，15 条断言「还算照旧朱红」的测试因此失败，却一条没更新，也没加测新规则的构造测试（这几种记录在旧轮次里一条都没有，重放验不到）；同一个机制在牵出的买点、说明文字和词表里还照旧规则写、照旧规则算。

（审查代理 124 493 token，20 次工具调用，约 5.8 分钟。）
