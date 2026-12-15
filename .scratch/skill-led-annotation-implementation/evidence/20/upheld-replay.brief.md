# 重放 new_step:A = HEAD,B = <目录 B>

源仓库 <source>;轮次 2026-11-16-1, 2026-11-16-2, 2026-11-19-1, 2026-12-11-1;共 124 秒
- 代码 A:HEAD → 提交 126c5edb8426(+wt 表示另带了那个工作目录没提交的改动与新文件)
- 代码 B:<目录 B> → 提交 126c5edb8426+wt(+wt 表示另带了那个工作目录没提交的改动与新文件)
- 比之前的替换:两边 checkout 根目录 → <checkout>;临时目录 → <tmp>;源仓库 → <source>;今天 2026-12-15 → <today>,今天的时刻 → <today>T<time>;pytest 耗时 → <t>s;round 文件去掉 code_version
- 护栏:真标注目录 已有的文件没变;没有多出来的;轮次目录 没变;源仓库 git status 前后一样

## 2026-11-16-1

- A(18 秒):重放定格读到的快照(seen、样本)和原来那一轮一样;走完那几步的账本取 2026-11-16-2.mapping-before.yaml
- B(18 秒):带上了 <目录 B> 没提交的改动;重放定格读到的快照(seen、样本)和原来那一轮一样;走完那几步的账本取 2026-11-16-2.mapping-before.yaml

| 步 | 说明 | 结果 | 秒(A / B) |
|---|---|---|---|
| `copy` | 副本核对 | 一样 | 1 / 1 |
| `open` | 开头判断(定格前) | 一样 | 1 / 1 |
| `pool` | 抽看没标过的股票 | 跳过(没带 --pool) | 0 / 0 |
| `freeze` | 定格 | 一样 | 6 / 6 |
| `state.frozen` | 这一轮的状态(定格后) | 一样 | 0 / 0 |
| `digest` | 摘要 | 一样 | 0 / 0 |
| `legacy` | 遗留题 | 一样(两边都没走到实质内容) | 0 / 0 |
| `escalation` | 升级 | 一样(两边都没走到实质内容) | 0 / 0 |
| `outbound` | 出局清单核对 | 一样(两边都没走到实质内容) | 0 / 0 |
| `plan.before` | 处理清单漏项(出题前) | 一样(两边都没走到实质内容) | 0 / 0 |
| `plan` | 处理清单漏项 | 一样(两边都没走到实质内容) | 0 / 0 |
| `state.planned` | 这一轮的状态(清单后) | 一样 | 0 / 0 |
| `selfcheck` | 自查 | 一样 | 3 / 3 |
| `features` | 例图考题 | 一样(两边都没走到实质内容) | 2 / 2 |
| `report` | 改版报告(对重新定格的) | 一样(两边都没走到实质内容) | 0 / 0 |
| `report.original` | 改版报告(对原来的 round 文件) | 一样(两边都没走到实质内容) | 0 / 0 |
| `diff` | 这一版变了什么(对重新定格的) | 一样(两边都没走到实质内容) | 0 / 0 |
| `diff.original` | 这一版变了什么(对原来的 round 文件) | 一样(两边都没走到实质内容) | 0 / 0 |
| `finish` | 走完 | 一样(两边都没走到实质内容) | 0 / 0 |
| `amend` | 更正后的核对 | 一样(两边都没走到实质内容) | 0 / 0 |
| `state.closed` | 开头判断(走完后) | 一样 | 0 / 0 |

## 2026-11-16-2

- A(17 秒):重放定格读到的快照(seen、样本)和原来那一轮一样;走完那几步的账本取 2026-11-19-1.mapping-before.yaml
- B(17 秒):带上了 <目录 B> 没提交的改动;重放定格读到的快照(seen、样本)和原来那一轮一样;走完那几步的账本取 2026-11-19-1.mapping-before.yaml

| 步 | 说明 | 结果 | 秒(A / B) |
|---|---|---|---|
| `copy` | 副本核对 | 一样 | 0 / 0 |
| `open` | 开头判断(定格前) | 一样 | 0 / 0 |
| `pool` | 抽看没标过的股票 | 跳过(没带 --pool) | 0 / 0 |
| `freeze` | 定格 | 一样 | 6 / 6 |
| `state.frozen` | 这一轮的状态(定格后) | 一样 | 0 / 0 |
| `digest` | 摘要 | 一样 | 0 / 0 |
| `legacy` | 遗留题 | 一样(两边都没走到实质内容) | 0 / 0 |
| `escalation` | 升级 | 一样(两边都没走到实质内容) | 0 / 0 |
| `outbound` | 出局清单核对 | 一样(两边都没走到实质内容) | 0 / 0 |
| `plan.before` | 处理清单漏项(出题前) | 一样(两边都没走到实质内容) | 0 / 0 |
| `plan` | 处理清单漏项 | 一样(两边都没走到实质内容) | 0 / 0 |
| `state.planned` | 这一轮的状态(清单后) | 一样 | 0 / 0 |
| `selfcheck` | 自查 | 一样 | 2 / 2 |
| `features` | 例图考题 | 一样(两边都没走到实质内容) | 2 / 2 |
| `report` | 改版报告(对重新定格的) | 一样(两边都没走到实质内容) | 0 / 0 |
| `report.original` | 改版报告(对原来的 round 文件) | 一样(两边都没走到实质内容) | 0 / 0 |
| `diff` | 这一版变了什么(对重新定格的) | 一样(两边都没走到实质内容) | 0 / 0 |
| `diff.original` | 这一版变了什么(对原来的 round 文件) | 一样(两边都没走到实质内容) | 0 / 0 |
| `finish` | 走完 | 一样(两边都没走到实质内容) | 0 / 0 |
| `amend` | 更正后的核对 | 一样(两边都没走到实质内容) | 0 / 0 |
| `state.closed` | 开头判断(走完后) | 一样 | 0 / 0 |

## 2026-11-19-1

- A(38 秒):重放定格读到的快照(seen、样本)和原来那一轮一样;走完那几步的账本取 2026-12-11-1.mapping-before.yaml
- B(38 秒):带上了 <目录 B> 没提交的改动;重放定格读到的快照(seen、样本)和原来那一轮一样;走完那几步的账本取 2026-12-11-1.mapping-before.yaml

| 步 | 说明 | 结果 | 秒(A / B) |
|---|---|---|---|
| `copy` | 副本核对 | 一样 | 0 / 0 |
| `open` | 开头判断(定格前) | 一样 | 0 / 0 |
| `pool` | 抽看没标过的股票 | 跳过(没带 --pool) | 0 / 0 |
| `freeze` | 定格 | 一样 | 9 / 9 |
| `state.frozen` | 这一轮的状态(定格后) | 一样 | 0 / 0 |
| `digest` | 摘要 | 一样 | 2 / 2 |
| `legacy` | 遗留题 | 一样(两边都没走到实质内容) | 0 / 0 |
| `escalation` | 升级 | 一样(两边都没走到实质内容) | 0 / 0 |
| `outbound` | 出局清单核对 | 一样(两边都没走到实质内容) | 0 / 0 |
| `plan.before` | 处理清单漏项(出题前) | 一样(两边都没走到实质内容) | 0 / 0 |
| `plan` | 处理清单漏项 | 一样(两边都没走到实质内容) | 0 / 0 |
| `state.planned` | 这一轮的状态(清单后) | 一样 | 0 / 0 |
| `selfcheck` | 自查 | 一样 | 2 / 2 |
| `features` | 例图考题 | 一样(两边都没走到实质内容) | 2 / 2 |
| `report` | 改版报告(对重新定格的) | 一样(两边都没走到实质内容) | 0 / 0 |
| `report.original` | 改版报告(对原来的 round 文件) | 一样(两边都没走到实质内容) | 0 / 0 |
| `diff` | 这一版变了什么(对重新定格的) | 一样 | 9 / 9 |
| `diff.original` | 这一版变了什么(对原来的 round 文件) | 一样 | 9 / 9 |
| `finish` | 走完 | 一样(两边都没走到实质内容) | 0 / 0 |
| `amend` | 更正后的核对 | 一样(两边都没走到实质内容) | 0 / 0 |
| `state.closed` | 开头判断(走完后) | 一样 | 0 / 0 |

## 2026-12-11-1

- A(49 秒):重放定格读到的快照(seen、样本)和原来那一轮一样;走完那几步的账本取源仓库里 new_step 现在的 mapping.yaml(这一轮之后没有下一轮的 mapping-before)
- B(50 秒):带上了 <目录 B> 没提交的改动;重放定格读到的快照(seen、样本)和原来那一轮一样;走完那几步的账本取源仓库里 new_step 现在的 mapping.yaml(这一轮之后没有下一轮的 mapping-before)

| 步 | 说明 | 结果 | 秒(A / B) |
|---|---|---|---|
| `copy` | 副本核对 | 一样 | 0 / 0 |
| `open` | 开头判断(定格前) | 一样 | 1 / 0 |
| `pool` | 抽看没标过的股票 | 跳过(没带 --pool) | 0 / 0 |
| `freeze` | 定格 | 一样 | 11 / 11 |
| `state.frozen` | 这一轮的状态(定格后) | 一样 | 0 / 0 |
| `digest` | 摘要 | 一样 | 5 / 5 |
| `legacy` | 遗留题 | 一样(两边都没走到实质内容) | 0 / 0 |
| `escalation` | 升级 | 一样(两边都没走到实质内容) | 0 / 0 |
| `outbound` | 出局清单核对 | 一样(两边都没走到实质内容) | 0 / 0 |
| `plan.before` | 处理清单漏项(出题前) | 一样(两边都没走到实质内容) | 0 / 0 |
| `plan` | 处理清单漏项 | 一样(两边都没走到实质内容) | 0 / 0 |
| `state.planned` | 这一轮的状态(清单后) | 一样 | 0 / 0 |
| `selfcheck` | 自查 | 一样 | 2 / 2 |
| `features` | 例图考题 | 一样 | 3 / 3 |
| `report` | 改版报告(对重新定格的) | 一样(两边都没走到实质内容) | 0 / 0 |
| `report.original` | 改版报告(对原来的 round 文件) | 一样(两边都没走到实质内容) | 0 / 0 |
| `diff` | 这一版变了什么(对重新定格的) | 一样 | 11 / 11 |
| `diff.original` | 这一版变了什么(对原来的 round 文件) | 一样 | 11 / 11 |
| `finish` | 走完 | 一样(两边都没走到实质内容) | 0 / 0 |
| `amend` | 更正后的核对 | 一样(两边都没走到实质内容) | 0 / 0 |
| `state.closed` | 开头判断(走完后) | 一样 | 1 / 1 |

## 空档

被重放各轮读到的材料里一条都没有的记录(两边各用自己代码的格式定义数,各轮相加):改动碰到这些记录的处理时,重放报「一样」不算验过。

- 标注 annotated_cut
- 标注 reply
- 标注 sample.judgment=neg
- 标注 feedback.source=asked
- 标注 feedback.source=random
- 标注 feedback.source=added
- 标注 feedback.source=removed
- 标注 feedback.source=tuned_added
- 标注 feedback.source=tuned_removed
- 标注 feedback.answer=neg
- 标注 feedback.answer=off_pattern
- 标注 feedback.answer=pos
- 标注 reply.value=drop
- 标注 reply.value=later
- 标注 reply.value=choice
- 标注 reply.value=approve
- 标注 reply.value=reject
- 标注 reply.value=wrong
- 标注 reply.value=upheld(改动的行里出现了「upheld」,只作提示)
- 标注 reply.value=cleared
- 标注 drafted
- 账本 places.cut
- 账本 places.segment
- 账本 places.counts
- 账本 places.answer
- 账本 places.sample
- 账本 places.days=upheld(改动的行里出现了「upheld」,只作提示)
- 账本 places.counts=no
- 账本 places.counts=yes
- 账本 places.escalation=accept
- 账本 places.escalation=hindsight
- 账本 places.sample=pos
- 账本 places.sample=neg
- 账本 by_session.days(改动的行里出现了「days」,只作提示)
- 账本 by_session.overruled
- 账本 by_session.days=upheld(改动的行里出现了「upheld」,只作提示)
- 账本 by_session.days=cleared
- 账本 by_session.overruled=upheld(改动的行里出现了「upheld」,只作提示)
- 账本 by_session.overruled=cleared
- 账本 by_session.tags=for_tuning
- 账本 by_session.tags=not_worth
- 账本 by_session.tags=accepted
- 账本 by_session.tags=redefined
- 旧账本 head=for_tuning
- 旧账本 head=declined
- 旧账本 outbound=invalidation
- 旧账本 between.setback
- 旧账本 said=upheld(改动的行里出现了「upheld」,只作提示)
- 旧账本 said.setback
- 旧账本 cut=keep
- 旧账本 cut=intended
- 旧账本 cut=casual
- 旧账本 cut=separate
- 旧账本 cut=absent
- 旧账本 cut=merge
- 旧账本 cut=text_dates
- 旧账本 cut=to
- 旧账本 cut=prevail
- 旧账本 cite.use=require
- 旧账本 cite.by=user
- 旧账本 feature_source.by=session
- 旧账本 feature_source.by=user
- 旧账本 cut_ref
- 旧账本 node 改名
- 账本 node 改名:新格式改名时就地换名、不留记录,数不出来:重放核不了


结论:处处一样
