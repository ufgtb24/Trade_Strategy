# 团队共用说明（每位 teammate 开工先整读本文件和 `原始问题.md`）

本文件中所有项目内路径均相对 repo root。本次任务文件夹：`docs/research/2026-11-20_line-head-node-period/`。

## 要打磨的是什么

用户在标注工具里写反馈。2026-11-18 的原子反馈研究定了：一处反馈由几行组成，每行 = 行首 + 原话（原话里可嵌原子）。行首放 0～n 个 node，显示的是 app 当版认出的起止；只有基准 node（`path2/GLOSSARY.md:152`，new_step 是阶跃）的两头能用滚轮拨，拨出来的就是「切法陈述」；别的 node 不能拨、也不联动。

用户现在提了两条新决定（原话见 `原始问题.md`）：
1. **行首的 node 和时段解耦**：默认显示 node 的时段，但两者的绑定可以调；各有独立开关，可以只挂 node、只挂时段，或者两个都挂。
2. **不该只有基准 node 能拨**：不能拿已有的使用记录来判断功能要不要；拨 node 的两头可以用来快速纠正 node event 的切法，而且现在工具里用户没有别的办法告诉会话 node 该怎么切。

任务：把这两条打磨周全，定下界面该怎么做、annotation-round（`.claude/skills/annotation-round/`）该怎么做，并回答两件事：给用户省了哪些标注和反馈的功夫，给会话多了哪些精确的信息。

## 方法规则（用户本次明确要求，违反即返工）

- **判据是「理论上能不能用到」，不是「过去用没用到」。** 用量、出现次数、「数据里 6 处全在阶跃上」都不能作为砍掉或推后一项功能的理由。
- 一项功能只能因为**结构性理由**被砍掉或合并：
  - 它和另一种说法重复，用户的意思不增加；
  - 它让同一个意思能存成两份互相矛盾的陈述，又没有办法化解；
  - 它违反项目的不变量：前端不认识具体走势，按 node 分轨、按 where 分列，不为任何具体事件类型写分支；后端只做投影（见 `CLAUDE.md`「代码地图」path2_web 一节）。
- **只因为代价（开发量、点击数）想砍的，不自己砍。** 写明代价，留给用户定。
- 两份旧研究里「出现 ≥ N 处再放开」这类用后验证项，要改写成「会话读对没有」这类判据，不再拿用量作闸。
- 要拿两份旧研究的论证当输入，但它们满篇是用量式的论证（「6 处全在阶跃」「≥ 2 处再放开」）。引用时逐条判断它属于结构性理由还是用量理由，用量理由不继承。

## 范围

- 在范围内：行首（node、时段、切法陈述）的数据契约、界面交互、图上显示、存储与每版核对；annotation-round 怎么读、怎么分组、怎么记账、怎么核对、怎么转 write-detector；它和原子分组、概念找痕迹的范围怎么接上。
- 不重开：编辑器形态（行首表单 + 原话里嵌原子，用户已定）；原子的定义和原子库；概念的定义（读法 + 痕迹清单）。只写它们和行首怎么接。
- 用户上一条回复里 lead 的初步读法列在 `原始问题.md` 末尾，**只是待打磨的提案，不是结论**，逐条可推翻。

## 必读材料

- 原子反馈研究：`docs/research/2026-11-18_atomic-feedback/`。`final_report.md`（第 0、5、7、8、9、10 节）、`design.md`（尤其 3.2～3.4、第 4 节、第 6 节第 12、18、19 条、第 7 节、`:140`、`:346`、`:347`）、`critique.md`（B.4 第 8 条）、`session.md`（3.2）、`evidence.md`。冲突时以 `design.md` 为准，编辑器形态一处以 `final_report.md` 为准。用户读的是 `final_report_白话版.md`。
- 概念研究：`docs/research/2026-11-19_concept-definition/final_report.md`（第 2、5、7、9、14 节）、`design.md`。概念的痕迹要在某个范围里找，这个范围现在是行首 node 那一段。
- 地图与票（只读）：`.scratch/feedback-atom-concept/map.md`，`issues/02-inline-atom-editor-cost.md`、`issues/03-atom-feedback-scope.md`、`issues/04-concept-scope.md`、`issues/07-current-flow-trial-round.md`。
- 标注工具现行规格（已批准）：`.scratch/annotation-path2/spec.md` 的 1.11～1.14、6.13、6.14（反馈），以及 `.scratch/annotation-path2/manual.md`。
- 词表：`path2/GLOSSARY.md`、`path2_web/GLOSSARY.md`，查词先 grep 再只读那一段。几个要先知道的词：node `path2/GLOSSARY.md:76`，复合事件 `:62`，where `:79`，基准 node `:152`，member box `:176`，训练段 `:124`，验证段 `:127`，基准 event 起止 `path2_web/GLOSSARY.md:83`，issue `path2_web/GLOSSARY.md:88`。
- 代码（只读）：`path2_web_ui/src/components/FeedbackPanel.vue`（现在的 note 是普通 textarea；`onDocDown` 按住 Shift 会关面板）；`path2_web/annotation/`（`store.py` 的 `read_annotations`，以及反馈状态、基准 event 起止的比对，自己 grep）；`path2_apps/new_step/`（`mapping.yaml` 声明基准 node；`dag_spec.py` 的 node 与边）。`path2_apps/new_step/` 工作区里有用户未提交的改动，一个字都不要动。
- annotation-round（只读）：`.claude/skills/annotation-round/SKILL.md`，`references/checklist.md`（「先怀疑切法」）、`references/ledger.md`、`references/between-rounds.md`、`references/writing-app.md`，`scripts/`。
- 第 3 轮产出（只读，当「现行流程哪里读错」的证据用）：`outputs/annotation_rounds/new_step/2026-11-19-1.report.md` 及同目录的同轮文件。不要替票 07 写答案。

## 两个要回答的维度

每一项设计都要分开写两栏：
- **用户省了什么**：少点几下、少打哪些字、哪些话不必再用文字绕着说、哪些误写不再可能发生。
- **会话多了什么**：多拿到哪条确定的信息（以前要猜、或者根本拿不到）、拿到后它的哪一步做法变了、能核对什么。

## 验收：回放

- **真实案例**（只证明没弄坏）：GOVX（f-pc-107，阶跃终点应在最高点、08-01 后持续阴跌）、JZ（f-pc-108，用户写阶跃 01-05→01-13，app 存的是 01-04→01-11）、CPOP、CYPH、派发横跨阶跃与新平台、第 1 轮「底部平稳」框画在阶跃前好几个月而 app 的旧平台固定只取 15 天。案例细节见 `docs/research/2026-11-18_atomic-feedback/design.md` 第 6 节和 `evidence.md`。
- **构造例**（这类才对应用户的判据）：契约表里真实数据够不到的每一格各造一例，写明用户想说什么、在界面上怎么点、存下什么、会话怎么读。构造例可以借训练段里真实的图（用 `.claude/skills/annotation-round/scripts/look.py` 或读扫描结果），也可以纯文字描述。

## 边界（硬约束）

- 层级：**研究**。产出是结论文档，全部写进本任务文件夹。代码全是一次性的：独立脚本、单文件原型放本文件夹的 `repro/`。必须在真实应用里跑的原型，放进单独的 worktree，不合并；用完删掉，或在报告里写明分支名。当前工作区的正式代码保持原样。
- 不碰 `.claude/`，不改地图、票、旧规格、两份旧研究报告、词表。新词一律标「临时说法」，起名之后走 `/grill-with-docs`，不写进词表。
- `annotations/` 只读，只经 `path2_web/annotation/store.py` 的 `read_annotations` 读，不自己解析文件。不用 playwright 对真标注工具做任何写操作；要试写操作，只在临时后端上做。
- 只用训练段的图；验证段一次都不读。
- 需要换网络出口时只能停下来报告：不得切代理节点或分组，不得改 Clash 配置，不得跑会切节点的脚本（如 `scripts/data/data_download.py`）。
- 写给用户的部分用白话，不打比方；词表里的词照用，并带「文件:行号」。用户只做方向上的决定：阈值、条数、容差、界面文字一律给默认值并标「待验证」，不留给用户定。
