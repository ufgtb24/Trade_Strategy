# 重放 new_step:A = HEAD,B = HEAD

源仓库 <source>;轮次 2026-12-11-1;共 85 秒
- 代码 A:HEAD → 提交 1a30f12510d3(+wt 表示另带了那个工作目录没提交的改动与新文件)
- 代码 B:HEAD → 提交 1a30f12510d3(+wt 表示另带了那个工作目录没提交的改动与新文件)
- 比之前的替换:两边 checkout 根目录 → <checkout>;临时目录 → <tmp>;源仓库 → <source>;今天 2026-12-14 → <today>;pytest 耗时 → <t>s;round 文件去掉 code_version
- 护栏:真标注目录 已有的文件没变;没有多出来的;轮次目录 没变;源仓库 git status 前后一样

## 2026-12-11-1

- A(79 秒):重放定格读到的快照(seen、样本)和原来那一轮一样;走完那几步的账本取源仓库里 new_step 现在的 mapping.yaml(这一轮之后没有下一轮的 mapping-before)
- B(78 秒):重放定格读到的快照(seen、样本)和原来那一轮一样;走完那几步的账本取源仓库里 new_step 现在的 mapping.yaml(这一轮之后没有下一轮的 mapping-before)

| 步 | 说明 | 结果 | 秒(A / B) |
|---|---|---|---|
| `copy` | 副本核对 | 一样 | 1 / 1 |
| `open` | 开头判断(定格前) | 一样 | 1 / 1 |
| `pool` | 抽看没标过的股票 | 跳过(没带 --pool) | 0 / 0 |
| `freeze` | 定格 | 一样 | 12 / 12 |
| `state.frozen` | 这一轮的状态(定格后) | 一样 | 0 / 0 |
| `digest` | 摘要 | 一样 | 6 / 5 |
| `legacy` | 遗留题 | 一样 | 1 / 0 |
| `escalation` | 升级 | 一样 | 1 / 1 |
| `outbound` | 出局清单核对 | 一样 | 1 / 0 |
| `plan.before` | 处理清单漏项(出题前) | 一样 | 3 / 1 |
| `plan` | 处理清单漏项 | 一样 | 3 / 2 |
| `state.planned` | 这一轮的状态(清单后) | 一样 | 1 / 1 |
| `selfcheck` | 自查 | 一样 | 5 / 9 |
| `features` | 例图考题 | 一样 | 3 / 5 |
| `report` | 改版报告(对重新定格的) | 一样 | 16 / 16 |
| `report.original` | 改版报告(对原来的 round 文件) | 一样 | 15 / 15 |
| `finish` | 走完 | 一样 | 10 / 10 |
| `amend` | 更正后的核对 | 一样 | 0 / 0 |
| `state.closed` | 开头判断(走完后) | 一样 | 1 / 1 |

结论:处处一样
