## 19 类各一行

| 类 | 防的错 | 旧代码拦下(处) | 真跑接住 | 构造测试 | 随 spec 改 | 没走到实质内容 | 重放核不了 | 没接住 | 旧代码哪几道 → 新代码由什么接 |
|---|---|---|---|---|---|---|---|---|---|
| A | 改之前的对照丢了，或新旧两版混着读 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 旧 4 轮里一处没拦过(没有真材料证明新流程接住了它) |
| B | 他的话、留给下一轮的题、变坏的结论悄悄没了 | 59 | 21 | 14 | 24 | 0 | 0 | 0 | 走完:报告没有「下一轮要问你的」(2 处)→ 随报告删(§4.3);题跨轮常驻,交还前的检查第 1 项；遗留题:上一份报告「下一轮要问你的」逐条进第二段(14 处)→ 题在答题那一块跨轮常驻;交还前的检查第 1 项(开轮时还摆着的题不见了拦)；升级:最近两份报告都没改好的组进第二段(6 处)→ 交还前的检查第 3 项(还在买却没去处 → orphan 题)、第 4 项(连着两轮改了还在买 → escalation 题)；清单 / 走完:同一次形状上还有没评的日子,要有 unjudged: 去处(逐天题)(15 处，旧材料早于这种记号)→ §3.4 每轮由 skill 判(days.py);交还前的检查第 12 项:还有 skill 没判、也没摆题的日子拦；清单 / 走完:正样本的话要有去处(K1)(2 处，旧材料早于这种记号)→ 改成逐条反馈的去处(21 去留表 K1，调度定 A);样本的话没有机检；清单 / 走完:原话里每处引用要有去处(K1)(5 处，旧材料早于这种记号)→ 改成逐条反馈的去处(21 去留表 K1，调度定 A);摘要照列引用；清单 / 走完:多行 note 每一行要有去处(K1)(15 处，旧材料早于这种记号)→ 改成逐条反馈的去处(21 去留表 K1，调度定 A):还在买的反馈由交还前的检查第 3 项管 |
| C | 会话把自己的读法记成他的 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 旧 4 轮里一处没拦过(没有真材料证明新流程接住了它) |
| D | 交给他的事实错了 | 12 | 0 | 12 | 0 | 0 | 0 | 0 | 清单 / 走完:出题前那次事实核对要有结果(12 处，旧材料早于这种记号)→ 摆题、贴说明的闸:没有对得上这一份的核对结果就拒摆(questions.place / remarks.write) |
| E | 读错他的意思 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 旧 4 轮里一处没拦过(没有真材料证明新流程接住了它) |
| E2 | 特征定义和引它的条件脱节 | 31 | 13 | 0 | 0 | 18 | 0 | 0 | 自查 / 清单:还没对到 node 的特征要在清单里写明(12 处)→ 自查照列、不拦(21 去留表「自查：还没对到 node 的特征」，调度同意)；例图考题:定义不是四段写法、没有例图(18 处)→ 例图考题照留；例图考题:账本没引这个特征的条目,考题跑不了(1 处)→ 例图考题照留 |
| F | 白占他的时间 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 旧 4 轮里一处没拦过(没有真材料证明新流程接住了它) |
| G | 该让他看见的看不见 | 3 | 3 | 0 | 0 | 0 | 0 | 0 | 走完:基准 node 对不上、没挂标签,报告里要交代(1 处)→ 交还前的检查「要做的」照列(21 去留表原因标签，调度定 A)；走完:已经不买了却还挂着原因标签(2 处)→ 交还前的检查「要做的」照列(21 去留表原因标签，调度定 A) |
| H | 用了当天之后才知道的信息 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 旧 4 轮里一处没拦过(没有真材料证明新流程接住了它) |
| I | app 只贴着标过的股票改 | 4 | 4 | 0 | 0 | 0 | 0 | 0 | 开头判断:定格前先看没标过的股票(4 处)→ 开头判断照样指去看没标过的股票(挪到定格后挑图时) |
| J | 暂时利空写成出局 | 6 | 0 | 0 | 4 | 2 | 0 | 0 | 出局清单核对 / 清单 / 走完:清单没有出局清单块(2 处)→ 出局清单随清单删(21 去留表，调度定 A);J 由 SKILL「改 app」、writing-app 第 11 节、§4.7 管；出局清单核对:会话定的上限没有他的话撑着,进第二段问(4 处)→ 随清单删(21 去留表，调度定 A);§4.7「问他一次」靠 SKILL;交还那几句报新加或改了的上限 |
| K | 切错段在下游打补丁，或改切法和别的改动混一轮 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 开头判断:账本里有待实施的改切法 → 新开一轮只改切法(1 处)→ 开头判断按待办 single_task: cut 照样改道 |
| L | 为让结果好看拧门槛 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 旧 4 轮里一处没拦过(没有真材料证明新流程接住了它) |
| M | app 声明写法不报错却悄悄错 | 7 | 7 | 0 | 0 | 0 | 0 | 0 | 自查 / 走完:mapping.yaml 有问题(2 处)→ 自查照留；走完:没写基准 node,反馈状态判不了(1 处)→ 自查报 mapping 有问题;version_diff 算不出;交还前的检查报错退出；自查:app 的测试没过(4 处)→ 自查照留 |
| N | 内部词、编号漏到他面前 | 4 | 1 | 0 | 0 | 3 | 0 | 0 | 更正后的核对:报告里没有「更正：」(3 处)→ 随报告删;交还那几句存过不覆盖；走完:报告「引用读成了什么」正文里有内部编号(1 处)→ 随报告删(§4.3);发给他的字先查内部词(internal_words,交还那几句、说明、题面) |
| O | 账本、标注或没提交的改动被写坏 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 旧 4 轮里一处没拦过(没有真材料证明新流程接住了它) |
| P | 会话自己放行，或压缩后凭印象做事 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 旧 4 轮里一处没拦过(没有真材料证明新流程接住了它) |
| Q | 代写定义写成他的话，或弄丢他在定义里标过的东西 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 旧 4 轮里一处没拦过(没有真材料证明新流程接住了它) |
| T | 检查本身拦错，或流程卡住 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 旧 4 轮里一处没拦过(没有真材料证明新流程接住了它) |
| 合计 | | 127 | 50 | 26 | 28 | 23 | 0 | 0 | |

## 按轮、按种

| 轮 | 种 | 类 | 旧材料早于记号 | 处数 | 真跑接住 | 构造测试 | 随 spec 改 | 没走到实质内容 | 重放核不了 | 没接住 |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-11-16-1 | `pool-first` | I |  | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| 2026-11-16-1 | `outbound-no-block` | J |  | 1 | 0 | 0 | 0 | 1 | 0 | 0 |
| 2026-11-16-1 | `mapping-problem` | M |  | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| 2026-11-16-1 | `no-reference` | M |  | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| 2026-11-16-1 | `report-no-next` | B |  | 1 | 0 | 0 | 1 | 0 | 0 | 0 |
| 2026-11-16-1 | `app-tests` | M |  | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| 2026-11-16-1 | `feature-unlinked` | E2 |  | 5 | 5 | 0 | 0 | 0 | 0 | 0 |
| 2026-11-16-1 | `feature-not-four` | E2 |  | 4 | 0 | 0 | 0 | 4 | 0 | 0 |
| 2026-11-16-1 | `amend-no-correction` | N |  | 1 | 0 | 0 | 0 | 1 | 0 | 0 |
| 2026-11-16-2 | `pool-first` | I |  | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| 2026-11-16-2 | `outbound-no-block` | J |  | 1 | 0 | 0 | 0 | 1 | 0 | 0 |
| 2026-11-16-2 | `ref-unexplained` | G |  | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| 2026-11-16-2 | `tag-stale` | G |  | 2 | 2 | 0 | 0 | 0 | 0 | 0 |
| 2026-11-16-2 | `report-no-next` | B |  | 1 | 0 | 0 | 1 | 0 | 0 | 0 |
| 2026-11-16-2 | `app-tests` | M |  | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| 2026-11-16-2 | `mapping-problem` | M |  | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| 2026-11-16-2 | `feature-unlinked` | E2 |  | 4 | 4 | 0 | 0 | 0 | 0 | 0 |
| 2026-11-16-2 | `feature-not-four` | E2 |  | 4 | 0 | 0 | 0 | 4 | 0 | 0 |
| 2026-11-16-2 | `amend-no-correction` | N |  | 1 | 0 | 0 | 0 | 1 | 0 | 0 |
| 2026-11-19-1 | `pool-first` | I |  | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| 2026-11-19-1 | `legacy` | B |  | 4 | 0 | 4 | 0 | 0 | 0 | 0 |
| 2026-11-19-1 | `escalation` | B |  | 2 | 2 | 0 | 0 | 0 | 0 | 0 |
| 2026-11-19-1 | `outbound-ask` | J |  | 2 | 0 | 0 | 2 | 0 | 0 | 0 |
| 2026-11-19-1 | `unjudged` | B | 是 | 5 | 5 | 0 | 0 | 0 | 0 | 0 |
| 2026-11-19-1 | `feature-unlinked` | E2 |  | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| 2026-11-19-1 | `sample-note` | B | 是 | 2 | 0 | 0 | 2 | 0 | 0 | 0 |
| 2026-11-19-1 | `mention` | B | 是 | 5 | 0 | 0 | 5 | 0 | 0 | 0 |
| 2026-11-19-1 | `line` | B | 是 | 15 | 0 | 0 | 15 | 0 | 0 | 0 |
| 2026-11-19-1 | `factcheck` | D | 是 | 6 | 0 | 6 | 0 | 0 | 0 | 0 |
| 2026-11-19-1 | `app-tests` | M |  | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| 2026-11-19-1 | `feature-not-four` | E2 |  | 4 | 0 | 0 | 0 | 4 | 0 | 0 |
| 2026-11-19-1 | `amend-no-correction` | N |  | 1 | 0 | 0 | 0 | 1 | 0 | 0 |
| 2026-12-11-1 | `pool-first` | I |  | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| 2026-12-11-1 | `cut-only` | K |  | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| 2026-12-11-1 | `legacy` | B |  | 10 | 0 | 10 | 0 | 0 | 0 | 0 |
| 2026-12-11-1 | `escalation` | B |  | 4 | 4 | 0 | 0 | 0 | 0 | 0 |
| 2026-12-11-1 | `outbound-ask` | J |  | 2 | 0 | 0 | 2 | 0 | 0 | 0 |
| 2026-12-11-1 | `unjudged` | B | 是 | 10 | 10 | 0 | 0 | 0 | 0 | 0 |
| 2026-12-11-1 | `factcheck` | D | 是 | 6 | 0 | 6 | 0 | 0 | 0 | 0 |
| 2026-12-11-1 | `report-internal-ids` | N |  | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| 2026-12-11-1 | `app-tests` | M |  | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| 2026-12-11-1 | `feature-unlinked` | E2 |  | 2 | 2 | 0 | 0 | 0 | 0 | 0 |
| 2026-12-11-1 | `feature-not-four` | E2 |  | 6 | 0 | 0 | 0 | 6 | 0 | 0 |
| 2026-12-11-1 | `exam-unrunnable` | E2 |  | 1 | 1 | 0 | 0 | 0 | 0 | 0 |

## 逐处

| 轮 | 种 | 对象 | 旧代码哪几步报的 | 去处 | 依据 |
|---|---|---|---|---|---|
| 2026-11-16-1 | `pool-first` | - | open | 真跑接住 | 开头判断 |
| 2026-11-16-1 | `outbound-no-block` | - | finish、outbound、plan、plan.before | 没走到实质内容 |  |
| 2026-11-16-1 | `mapping-problem` | - | finish、selfcheck | 真跑接住 | 自查、version_diff 算不出 |
| 2026-11-16-1 | `no-reference` | - | finish | 真跑接住 | 自查、version_diff 算不出 |
| 2026-11-16-1 | `report-no-next` | - | finish | 随 spec 改 |  |
| 2026-11-16-1 | `app-tests` | - | selfcheck | 真跑接住 | 自查 |
| 2026-11-16-1 | `feature-unlinked` | w-pc-8 | selfcheck | 真跑接住 | 自查照列(不拦) |
| 2026-11-16-1 | `feature-unlinked` | w-pc-19 | selfcheck | 真跑接住 | 自查照列(不拦) |
| 2026-11-16-1 | `feature-unlinked` | w-pc-26 | selfcheck | 真跑接住 | 自查照列(不拦) |
| 2026-11-16-1 | `feature-unlinked` | w-pc-40 | selfcheck | 真跑接住 | 自查照列(不拦) |
| 2026-11-16-1 | `feature-unlinked` | w-pc-88 | selfcheck | 真跑接住 | 自查照列(不拦) |
| 2026-11-16-1 | `feature-not-four` | w-pc-8 | features | 没走到实质内容 |  |
| 2026-11-16-1 | `feature-not-four` | w-pc-11 | features | 没走到实质内容 |  |
| 2026-11-16-1 | `feature-not-four` | w-pc-26 | features | 没走到实质内容 |  |
| 2026-11-16-1 | `feature-not-four` | w-pc-40 | features | 没走到实质内容 |  |
| 2026-11-16-1 | `amend-no-correction` | - | amend | 没走到实质内容 |  |
| 2026-11-16-2 | `pool-first` | - | open | 真跑接住 | 开头判断 |
| 2026-11-16-2 | `outbound-no-block` | - | finish、outbound、plan、plan.before | 没走到实质内容 |  |
| 2026-11-16-2 | `ref-unexplained` | f-pc-90 | finish | 真跑接住 | 交还前的检查「要做的」(不拦) |
| 2026-11-16-2 | `tag-stale` | f-pc-89 | finish | 真跑接住 | 交还前的检查「要做的」(不拦) |
| 2026-11-16-2 | `tag-stale` | f-pc-93 | finish | 真跑接住 | 交还前的检查「要做的」(不拦) |
| 2026-11-16-2 | `report-no-next` | - | finish | 随 spec 改 |  |
| 2026-11-16-2 | `app-tests` | - | selfcheck | 真跑接住 | 自查 |
| 2026-11-16-2 | `mapping-problem` | - | selfcheck | 真跑接住 | 自查、version_diff 算不出 |
| 2026-11-16-2 | `feature-unlinked` | w-pc-8 | selfcheck | 真跑接住 | 自查照列(不拦) |
| 2026-11-16-2 | `feature-unlinked` | w-pc-19 | selfcheck | 真跑接住 | 自查照列(不拦) |
| 2026-11-16-2 | `feature-unlinked` | w-pc-40 | selfcheck | 真跑接住 | 自查照列(不拦) |
| 2026-11-16-2 | `feature-unlinked` | w-pc-88 | selfcheck | 真跑接住 | 自查照列(不拦) |
| 2026-11-16-2 | `feature-not-four` | w-pc-8 | features | 没走到实质内容 |  |
| 2026-11-16-2 | `feature-not-four` | w-pc-11 | features | 没走到实质内容 |  |
| 2026-11-16-2 | `feature-not-four` | w-pc-26 | features | 没走到实质内容 |  |
| 2026-11-16-2 | `feature-not-four` | w-pc-40 | features | 没走到实质内容 |  |
| 2026-11-16-2 | `amend-no-correction` | - | amend | 没走到实质内容 |  |
| 2026-11-19-1 | `pool-first` | - | open | 真跑接住 | 开头判断 |
| 2026-11-19-1 | `legacy` | 1 | legacy | 构造测试 | tests/path2_web/test_annotation_backlog.py::test_lost_questions_from_the_opening_are_stopped |
| 2026-11-19-1 | `legacy` | 2 | legacy | 构造测试 | tests/path2_web/test_annotation_backlog.py::test_lost_questions_from_the_opening_are_stopped |
| 2026-11-19-1 | `legacy` | 3 | legacy | 构造测试 | tests/path2_web/test_annotation_backlog.py::test_lost_questions_from_the_opening_are_stopped |
| 2026-11-19-1 | `legacy` | 4 | legacy | 构造测试 | tests/path2_web/test_annotation_backlog.py::test_lost_questions_from_the_opening_are_stopped |
| 2026-11-19-1 | `escalation` | i-pc-1 | escalation | 真跑接住 | 交还前的检查:f-pc-72 上一轮第 3 项 orphan、f-pc-74 上一轮第 3 项 orphan |
| 2026-11-19-1 | `escalation` | i-pc-2 | escalation | 真跑接住 | 交还前的检查:f-pc-95 上一轮第 3 项 orphan |
| 2026-11-19-1 | `outbound-ask` | plateau.max_days | outbound | 随 spec 改 |  |
| 2026-11-19-1 | `outbound-ask` | plateau.max_step_bars | outbound | 随 spec 改 |  |
| 2026-11-19-1 | `unjudged` | f-pc-111 | finish、plan、plan.before | 真跑接住 | 交还前的检查第 12 项 |
| 2026-11-19-1 | `unjudged` | f-pc-112 | finish、plan、plan.before | 真跑接住 | 交还前的检查第 12 项 |
| 2026-11-19-1 | `unjudged` | f-pc-113 | finish、plan、plan.before | 真跑接住 | 交还前的检查第 12 项 |
| 2026-11-19-1 | `unjudged` | f-pc-74 | finish、plan、plan.before | 真跑接住 | 交还前的检查第 12 项 |
| 2026-11-19-1 | `unjudged` | f-pc-104 | finish、plan、plan.before | 真跑接住 | 交还前的检查第 12 项 |
| 2026-11-19-1 | `feature-unlinked` | w-pc-19 | finish、plan、plan.before、selfcheck | 真跑接住 | 自查照列(不拦) |
| 2026-11-19-1 | `sample-note` | s-pc-105 | finish、plan、plan.before | 随 spec 改 |  |
| 2026-11-19-1 | `sample-note` | s-pc-47 | finish、plan、plan.before | 随 spec 改 |  |
| 2026-11-19-1 | `mention` | f-pc-107/2/1 | finish、plan、plan.before | 随 spec 改 |  |
| 2026-11-19-1 | `mention` | f-pc-94/1/1 | finish、plan、plan.before | 随 spec 改 |  |
| 2026-11-19-1 | `mention` | f-pc-108/1/1 | finish、plan、plan.before | 随 spec 改 |  |
| 2026-11-19-1 | `mention` | f-pc-108/2/1 | finish、plan、plan.before | 随 spec 改 |  |
| 2026-11-19-1 | `mention` | f-pc-95/1/1 | finish、plan、plan.before | 随 spec 改 |  |
| 2026-11-19-1 | `line` | f-pc-109/1 | finish、plan、plan.before | 随 spec 改 |  |
| 2026-11-19-1 | `line` | f-pc-109/2 | finish、plan、plan.before | 随 spec 改 |  |
| 2026-11-19-1 | `line` | f-pc-109/3 | finish、plan、plan.before | 随 spec 改 |  |
| 2026-11-19-1 | `line` | f-pc-111/1 | finish、plan、plan.before | 随 spec 改 |  |
| 2026-11-19-1 | `line` | f-pc-111/2 | finish、plan、plan.before | 随 spec 改 |  |
| 2026-11-19-1 | `line` | f-pc-107/1 | finish、plan、plan.before | 随 spec 改 |  |
| 2026-11-19-1 | `line` | f-pc-107/2 | finish、plan、plan.before | 随 spec 改 |  |
| 2026-11-19-1 | `line` | f-pc-107/3 | finish、plan、plan.before | 随 spec 改 |  |
| 2026-11-19-1 | `line` | f-pc-108/1 | finish、plan、plan.before | 随 spec 改 |  |
| 2026-11-19-1 | `line` | f-pc-108/2 | finish、plan、plan.before | 随 spec 改 |  |
| 2026-11-19-1 | `line` | f-pc-108/3 | finish、plan、plan.before | 随 spec 改 |  |
| 2026-11-19-1 | `line` | f-pc-112/1 | finish、plan、plan.before | 随 spec 改 |  |
| 2026-11-19-1 | `line` | f-pc-112/2 | finish、plan、plan.before | 随 spec 改 |  |
| 2026-11-19-1 | `line` | f-pc-113/1 | finish、plan、plan.before | 随 spec 改 |  |
| 2026-11-19-1 | `line` | f-pc-113/2 | finish、plan、plan.before | 随 spec 改 |  |
| 2026-11-19-1 | `factcheck` | 1 | finish、plan、plan.before | 构造测试 | tests/path2_web/test_annotation_factcheck.py::test_place_refuses_without_or_with_a_failing_check_and_places_after_fix |
| 2026-11-19-1 | `factcheck` | 2 | finish、plan、plan.before | 构造测试 | tests/path2_web/test_annotation_factcheck.py::test_place_refuses_without_or_with_a_failing_check_and_places_after_fix |
| 2026-11-19-1 | `factcheck` | 3 | finish、plan、plan.before | 构造测试 | tests/path2_web/test_annotation_factcheck.py::test_place_refuses_without_or_with_a_failing_check_and_places_after_fix |
| 2026-11-19-1 | `factcheck` | 4 | finish、plan、plan.before | 构造测试 | tests/path2_web/test_annotation_factcheck.py::test_place_refuses_without_or_with_a_failing_check_and_places_after_fix |
| 2026-11-19-1 | `factcheck` | 5 | finish、plan、plan.before | 构造测试 | tests/path2_web/test_annotation_factcheck.py::test_place_refuses_without_or_with_a_failing_check_and_places_after_fix |
| 2026-11-19-1 | `factcheck` | 6 | finish、plan、plan.before | 构造测试 | tests/path2_web/test_annotation_factcheck.py::test_place_refuses_without_or_with_a_failing_check_and_places_after_fix |
| 2026-11-19-1 | `app-tests` | - | selfcheck | 真跑接住 | 自查 |
| 2026-11-19-1 | `feature-not-four` | w-pc-8 | features | 没走到实质内容 |  |
| 2026-11-19-1 | `feature-not-four` | w-pc-11 | features | 没走到实质内容 |  |
| 2026-11-19-1 | `feature-not-four` | w-pc-26 | features | 没走到实质内容 |  |
| 2026-11-19-1 | `feature-not-four` | w-pc-40 | features | 没走到实质内容 |  |
| 2026-11-19-1 | `amend-no-correction` | - | amend | 没走到实质内容 |  |
| 2026-12-11-1 | `pool-first` | - | open | 真跑接住 | 开头判断 |
| 2026-12-11-1 | `cut-only` | - | state.closed | 真跑接住 | 开头判断(走完后) |
| 2026-12-11-1 | `legacy` | 1 | legacy | 构造测试 | tests/path2_web/test_annotation_backlog.py::test_lost_questions_from_the_opening_are_stopped |
| 2026-12-11-1 | `legacy` | 2 | legacy | 构造测试 | tests/path2_web/test_annotation_backlog.py::test_lost_questions_from_the_opening_are_stopped |
| 2026-12-11-1 | `legacy` | 3 | legacy | 构造测试 | tests/path2_web/test_annotation_backlog.py::test_lost_questions_from_the_opening_are_stopped |
| 2026-12-11-1 | `legacy` | 4 | legacy | 构造测试 | tests/path2_web/test_annotation_backlog.py::test_lost_questions_from_the_opening_are_stopped |
| 2026-12-11-1 | `legacy` | 5 | legacy | 构造测试 | tests/path2_web/test_annotation_backlog.py::test_lost_questions_from_the_opening_are_stopped |
| 2026-12-11-1 | `legacy` | 6 | legacy | 构造测试 | tests/path2_web/test_annotation_backlog.py::test_lost_questions_from_the_opening_are_stopped |
| 2026-12-11-1 | `legacy` | 7 | legacy | 构造测试 | tests/path2_web/test_annotation_backlog.py::test_lost_questions_from_the_opening_are_stopped |
| 2026-12-11-1 | `legacy` | 8 | legacy | 构造测试 | tests/path2_web/test_annotation_backlog.py::test_lost_questions_from_the_opening_are_stopped |
| 2026-12-11-1 | `legacy` | 9 | legacy | 构造测试 | tests/path2_web/test_annotation_backlog.py::test_lost_questions_from_the_opening_are_stopped |
| 2026-12-11-1 | `legacy` | 10 | legacy | 构造测试 | tests/path2_web/test_annotation_backlog.py::test_lost_questions_from_the_opening_are_stopped |
| 2026-12-11-1 | `escalation` | f-pc-112/1 | escalation | 真跑接住 | 交还前的检查:f-pc-112 上一轮第 3 项 orphan |
| 2026-12-11-1 | `escalation` | w-upc-120 | escalation | 真跑接住 | 交还前的检查:f-pc-110 上一轮第 3 项 orphan、f-pc-114 上一轮第 3 项 orphan |
| 2026-12-11-1 | `escalation` | w-upc-121 | escalation | 真跑接住 | 交还前的检查:f-pc-112 上一轮第 3 项 orphan |
| 2026-12-11-1 | `escalation` | w-upc-122 | escalation | 真跑接住 | 交还前的检查:f-pc-111 上一轮第 12 项 没判的日子、f-pc-113 上一轮第 12 项 没判的日子 |
| 2026-12-11-1 | `outbound-ask` | plateau.max_days | outbound | 随 spec 改 |  |
| 2026-12-11-1 | `outbound-ask` | plateau.max_step_bars | outbound | 随 spec 改 |  |
| 2026-12-11-1 | `unjudged` | f-pc-104 | finish、plan、plan.before | 真跑接住 | 交还前的检查第 12 项 |
| 2026-12-11-1 | `unjudged` | f-pc-111 | finish、plan、plan.before | 真跑接住 | 交还前的检查第 12 项 |
| 2026-12-11-1 | `unjudged` | f-pc-112 | finish、plan、plan.before | 真跑接住 | 交还前的检查第 12 项 |
| 2026-12-11-1 | `unjudged` | f-pc-113 | finish、plan、plan.before | 真跑接住 | 交还前的检查第 12 项 |
| 2026-12-11-1 | `unjudged` | f-pc-74 | finish、plan、plan.before | 真跑接住 | 交还前的检查第 12 项 |
| 2026-12-11-1 | `unjudged` | f-upc-116 | finish、plan、plan.before | 真跑接住 | 交还前的检查第 12 项 |
| 2026-12-11-1 | `unjudged` | f-upc-117 | finish、plan、plan.before | 真跑接住 | 交还前的检查第 12 项 |
| 2026-12-11-1 | `unjudged` | f-upc-118 | finish、plan、plan.before | 真跑接住 | 交还前的检查第 12 项 |
| 2026-12-11-1 | `unjudged` | f-upc-129 | finish、plan、plan.before | 真跑接住 | 交还前的检查第 12 项 |
| 2026-12-11-1 | `unjudged` | f-upc-130 | finish、plan、plan.before | 真跑接住 | 交还前的检查第 12 项 |
| 2026-12-11-1 | `factcheck` | 1 | finish、plan、plan.before | 构造测试 | tests/path2_web/test_annotation_factcheck.py::test_place_refuses_without_or_with_a_failing_check_and_places_after_fix |
| 2026-12-11-1 | `factcheck` | 2 | finish、plan、plan.before | 构造测试 | tests/path2_web/test_annotation_factcheck.py::test_place_refuses_without_or_with_a_failing_check_and_places_after_fix |
| 2026-12-11-1 | `factcheck` | 3 | finish、plan、plan.before | 构造测试 | tests/path2_web/test_annotation_factcheck.py::test_place_refuses_without_or_with_a_failing_check_and_places_after_fix |
| 2026-12-11-1 | `factcheck` | 4 | finish、plan、plan.before | 构造测试 | tests/path2_web/test_annotation_factcheck.py::test_place_refuses_without_or_with_a_failing_check_and_places_after_fix |
| 2026-12-11-1 | `factcheck` | 5 | finish、plan、plan.before | 构造测试 | tests/path2_web/test_annotation_factcheck.py::test_place_refuses_without_or_with_a_failing_check_and_places_after_fix |
| 2026-12-11-1 | `factcheck` | 6 | finish、plan、plan.before | 构造测试 | tests/path2_web/test_annotation_factcheck.py::test_place_refuses_without_or_with_a_failing_check_and_places_after_fix |
| 2026-12-11-1 | `report-internal-ids` | - | finish | 真跑接住 | 新代码的查内部词在旧报告这一节上查到 12 个编号(old_report_words.py) |
| 2026-12-11-1 | `app-tests` | - | selfcheck | 真跑接住 | 自查 |
| 2026-12-11-1 | `feature-unlinked` | w-pc-19 | selfcheck | 真跑接住 | 自查照列(不拦) |
| 2026-12-11-1 | `feature-unlinked` | w-upc-120 | selfcheck | 真跑接住 | 自查照列(不拦) |
| 2026-12-11-1 | `feature-not-four` | w-pc-8 | features | 没走到实质内容 |  |
| 2026-12-11-1 | `feature-not-four` | w-pc-11 | features | 没走到实质内容 |  |
| 2026-12-11-1 | `feature-not-four` | w-pc-26 | features | 没走到实质内容 |  |
| 2026-12-11-1 | `feature-not-four` | w-pc-40 | features | 没走到实质内容 |  |
| 2026-12-11-1 | `feature-not-four` | w-upc-126 | features | 没走到实质内容 |  |
| 2026-12-11-1 | `feature-not-four` | w-upc-128 | features | 没走到实质内容 |  |
| 2026-12-11-1 | `exam-unrunnable` | w-pc-115 | features | 真跑接住 | 例图考题 |

## 新代码在旧材料上多拦的(旧代码那一轮没拦这条反馈)

- 2026-12-11-1 交还前的检查 orphan:f-pc-95
- 2026-12-11-1 交还前的检查 escalation:f-pc-72
