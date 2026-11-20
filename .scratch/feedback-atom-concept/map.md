# 原子反馈与概念：让会话读准你的反馈

## Destination

用户写的反馈能被会话准确、少歧义地读懂，同一件事在不同股票、不同 pattern 之间能复用。本图终于一份能拆实施票的 spec，覆盖原子反馈第一批和概念第一步；选股价值检验（交 feature-study）、跨 pattern 的概念代码、概念套概念，以及用工具写具体 pattern 内容（如 new_step 定义里按派发的各种痕迹写出局还是暂时利空、吸筹这类第二个概念）不在图上。

## Notes

- 起点：两份研究报告，各票按它们来，不重新论证。
  - 原子反馈：`docs/research/2026-11-18_atomic-feedback/final_report.md`（已按概念研究就地修改，改动处标「11-19 概念研究修改」）；冲突时以同目录 `design.md` 为准，编辑器形态一处以 `final_report.md` 为准。
  - 概念：`docs/research/2026-11-19_concept-definition/final_report.md`；冲突时以同目录 `design.md` 为准；第 14 节是给本图的交接要点。
  - 用户读的是两处同目录的 `final_report_白话版.md`，和用户讨论时用白话版的说法。
  - 不必再开 research 票的已有事实：代码能力见概念研究 `framework.md`；数据与历史见两处 `evidence.md`；要动的代码清单见概念研究 `final_report.md` 第 9 节与 `design.md` 9.7。
  - 研究目录是临时的：票和 spec 可以引用它；按 spec 写出的代码、测试、文档不得引用（项目 `CLAUDE.md`「计划必须自包含」）。
- 2026-11-19 用户已定，不再问：
  - 原子反馈和概念放同一个 effort、同一张地图。
  - 编辑器形态 = 行首表单 + 原话里嵌原子（原子反馈 `final_report.md` 第 7 节）。研究留了「代价太高就退回纯表单式」的退路；建图会话的理解是，既然形态是用户定的，动用退路要先问用户。
  - 新词不直接写进词表，起名走 `/grill-with-docs`。
  - 本图新开、出自己的 `spec.md`。旧图 `.scratch/annotation-path2/`（标注工具本身，spec 已批准）照旧有效；本图定下后，旧 spec 里因此不再成立的条款（第 11 节 U9「特征定义的锁何时放开」，1.11～1.14、6.13、6.14 里反馈面板与特征定义锁的条款）和 `.scratch/annotation-path2/manual.md` 相应段落就地改写，只留一份现行规则。合成 spec 时照 `docs/agents/spec-synthesis.md` 做采用表。
- 用词：以 `path2/GLOSSARY.md`、`path2_web/GLOSSARY.md` 为准，对用户说话带「文件:行号」；查词先 grep 再只读那一段。「原子」「概念」「读法」「痕迹」「切法陈述」是两份研究的临时说法，未进词表；票「起名：原子、概念、痕迹、读法、切法陈述，以及 issue 改义」定之前照用并标明是临时说法。
- 票的规矩见 `docs/agents/decision-tickets.md`（认领、先和用户对倾向、答案经用户批准后才动地图、别的票和词表）。每张讨论票照例调 grilling 和 domain-modeling 两个技能；起名票走 `/grill-with-docs`；研究票由子代理调 research 技能，结论写进 `research/<NN>-<slug>.md`；原型票调 prototype 技能，代码放 `prototypes/`。
- 对用户：用户是方向的决策者，不是参数的决定者。阈值、条数、容差、界面文字这类给默认值并标「待验证」，不问。提问用 AskUserQuestion，推荐项放第一个、标签末尾标「(推荐)」；用户在问「为什么」或要求澄清时只回答，不紧接着挂选择题。说话用白话、不打比方。配色照 `~/.claude/rules/color-vision.md`。
- 只读约束：`annotations/` 只读，只经 `path2_web/annotation/store.py` 的 `read_annotations` 读，不自己解析文件；不用 playwright 对真标注工具做写操作，要试写操作只在临时后端上做。
- Costly resources: 验证段（每读一次都算一次检查、记次数，要用户放行）；用户手标的标注（`annotations/`，会话只读）；用户在标注之外留下的原话：pattern 定义、会话账本里用户的原话和逐天判断；词表里用户已学会的词。
- agent 默认（不开票，合成 spec 时列为 agent 默认、用起来再调，数值一律待验证）：两份研究报告的数值默认（原子反馈 `final_report.md` 第 8 节表、概念 `final_report.md` 第 13 节）；痕迹编号格式；提示弹出时机；面板上的固定文字；账本来源记法；核对脚本的输出样式；面板开着时按住 Shift 会关面板、草稿丢失（`path2_web_ui/src/components/FeedbackPanel.vue` 的 `onDocDown`）必须修。

## Decisions so far

<!-- 每张已定的票一行：- [<票名>](issues/<NN>-<slug>.md): <一句话要点> -->

## Not yet specified

- 会话侧（annotation-round 里「读 note、翻成条件」那一半）第一批改多少：原子反馈 `final_report.md` 第 6 节「要改」列了候选清单，改哪些等票「new_step 下一轮照现行流程读最新 4 条反馈：会话拆得对不对」的结果和票「原子反馈做不做、第一批多大」的答案。
- 概念在新编辑器里怎么点、悬停显示什么，以及「note 里只写派发」靠行首 node 能兑现到什么程度：等原子反馈和概念两张「做不做」票都定。
- 切法陈述在反馈面板以外的入口：不买的地方也可能切错（第 1 轮会话诊断正样本 KULR 2024-03-27 没买到是阶跃切晚一天，这是会话的诊断、不是用户说的；原子反馈 `final_report.md` 第 9 节第 11 条）。等原子反馈票定了切法陈述做不做。

## Out of scope

- 选股价值检验（把派发清单当闸，被砍掉的买点后来是不是更差）：交 feature-study，Destination 划出。
- 跨 pattern 的概念代码、概念套概念、单独的概念库：Destination 划出，概念研究也判为过度设计或等第二个 pattern。
- 用工具写具体 pattern 内容：new_step 定义里按派发痕迹写后果、把「高位派发出局」写进定义、GOVX 的慢慢吐回去在 new_step 里出局还是暂时利空、吸筹这类第二个概念的建立。这些是使用工具，照旧在 annotation-round 的两轮之间做。派发作为试点在图内，只到票「派发的读法与清单：你用自己的话写一遍，会话照清单去认」为止。
