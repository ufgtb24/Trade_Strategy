# 团队共用背景（lead 写，2026-11-19）

> **更正（framework 核实）**：第 1 节把 tracked、「至少 k 条成立」列为现有机制，但代码里没有实现，只在 `.scratch/annotation-path2/spec.md:79`、`:984` 和词表里出现；`path2/dag/where.py` 只有 attr / all / any / not_ / child / children。另外，代码里 mapping 一个特征只能对一个 node（`path2_web/mapping.py:258-277`），和 `path2/GLOSSARY.md:144` 的说法不一致。
> **更正（evidence2 核实）**：「底部平稳」的特征定义三条全是几何描述，不带金融解读；带金融解读的特征只有「触底放量」。底部平稳的金融含义（吸筹、套牢盘）只出现在 JZ 反馈 note 和 pattern 定义 11-17 加的那句里。所以检验定义的第二个例子应以「触底放量」为主，底部平稳作为「几何定义 + 金融含义散在别处」的对照。`.claude/skills/eval-discipline/SKILL.md` 不存在，评估口径改取 CLAUDE.md「评估纪律」一行和 `.claude/skills/feature-study/SKILL.md`。2026-08-11 超涨派发原报告在工作区和 git 里都找不到，无法复核。

本文件只放事实、约束和待答问题，不放结论。用户原话见同目录 `原始问题.md`，它是全流程的基准锚点。本 brief 中所有项目内路径均相对 repo root。

## 0. 产出形状（最终报告要按这个交）

1. 用户的每一条看法给判断（对 / 部分对 / 不对，理由），每一个疑惑给回答。
2. 「概念」的定义：它是什么、不是什么。
3. 有没有必要。「它是一种约定、不是一个数据结构」「没必要」都是合法结论。
4. 有必要时怎么实现：只到需求层（放在哪一层、存什么、谁写、怎么用、怎么改、和现有东西的关系），不写代码。
5. 它会推翻或修改上一轮研究 `docs/research/2026-11-18_atomic-feedback/final_report.md` 里的哪些结论（已知一条：第 7 节「推断第一批不能点」）。

## 1. 现有的、和「概念」相关的东西（事实，自己去读）

**词表**（`grep -n` 定位后只读那一段，引用带行号）：
- `path2/GLOSSARY.md`：派发（33）、node（76）、where（79）、pattern（73）、detector（50）、复合事件（62）、确认型 / 回顾型（59）、确认根（56）、特征（133）、特征名（137）、定义 / 特征定义（141，「意思一旦定下就不改，要改就另起一个特征」）、mapping（144）、tracked（184，含「有一个就行 / 凑够几样就行」= 至少 k 条成立）、invalidation / 出局（197）、setback / 暂时利空（202）。
- `path2_web/GLOSSARY.md`：feedback、issue 等界面词。
- 根目录 `GLOSSARY-MAP.md`「命名规则」。

**分层红线**（CLAUDE.md「代码地图」）：
- `path2/` 框架不认识任何具体走势，走势语义只出现在 `path2_apps/` 的声明里。
- 但 `path2/atoms/distribution.py`（单根派发 detector）就在框架层里，名字带着金融含义。这是「概念该放哪一层」的现成先例，要先解释它和红线的关系。
- web 后端是纯投影层，不含走势语义。
- 嵌套机制：见 memory `project_path2_nesting_mechanism.md`（substitution ≠ subsumption，子 pattern 物化但不进图）。memory 目录：`/home/yu/.claude/projects/-home-yu-PycharmProjects-Trade-Strategy/memory/`。

**用户现有的特征词与定义**（经 `read_annotations` 读到的当前状态，6 个）：
- 底部平稳：「股票跌到长期相对低位 / 波动率相对于前期明显变小 / 相对于之前的下跌趋势，股价基本保持水平不变」（三条）。
- 站上新平台、放量、平台交界放量、新平台有很长下影线。
- 触底放量：「在一路下跌后，放量，然后下跌趋势不再延续，似乎是通过放量来支撑住下跌」（带了一句金融解读）。
- 没有「派发」这个特征词。pattern 只有 new_step 一个（定义 191 字，没提派发）。

**派发在系统里现有的落点**（同一个意思，散在几处）：
- 词条 `path2/GLOSSARY.md:33`：意思 +「痕迹不止一种」。
- `path2/atoms/distribution.py`：只认单根高位放量收阴带长上影。
- `path2_apps/new_step/mapping.yaml` 第 26、48 行：`plateau.no_dump`「机构已经派发获利（冲高后几天之内把阶跃涨幅吃掉大半，这一次之后不再买）」。它是用户 11-16 两轮之间定的 invalidation，门槛 0.7 待验证。
- 用户原话 → mapping 行 → where 的一条完整链路：`docs/research/2026-11-18_atomic-feedback/evidence.md` 第 115、121 行。第 121 行是现存的冲突：GOVX 把「慢慢吐回去」当派发证据，而第 1 轮用户定过慢慢吐回去只算 setback。
- 反馈 note 里「机构在获利、派发、离场」这类推断写了 5 次、落在 7 只股票上，但分别指阶跃前、阶跃本身、阶跃后（同一 evidence.md 第 51、62 行）。

**「金融规律能不能帮选股」的现有证据**（只有这些，都是当时的快照）：
- memory `project_bb_v1_overdist_distribution.md`（2026-08-11）：「派发在 burst 形态量里不可观测」「事前识别派发且不误伤原理上不存在」，唯一强信号是回踩确认后破位。原报告 `docs/research/2026-08-11_超涨派发过滤/` 已不在，复核不了的要标「无法复核」。
- memory `project_path2_app_optimization_workflow.md`：现有 score 是波动率读数、pattern 无方向性优势。
- memory `project_fundamental_gate_vs_anchor.md`、`project_tb_v1_revert_toxic_gate.md`。
- 评估纪律：`.claude/skills/eval-discipline/SKILL.md`。任何「好 / 坏」判断都要有基线对照，孤立数字不下结论。

**会话这边**：
- `.claude/skills/annotation-round/SKILL.md`（第 10 行：会话判断的依据只有四样，其中有「用户的 pattern 定义与特征定义」；第 23 行：会话只写 pattern 定义，特征定义只能用户自己在页面上改）。
- 同目录 `references/writing-app.md`（mapping 怎么写）、`references/between-rounds.md`。
- 改版报告与账本：`outputs/annotation_rounds/new_step/`。

**之前的相关研究**（读 `final_report.md` 即可，按需深入）：
- `docs/research/2026-11-18_atomic-feedback/`：原子反馈。上一轮刚定「结构叠在原话上」「推断不做成可点条目」。
- `docs/research/2026-10-30_annotation-naming/`：特征、特征名、定义等词的来历。
- `docs/research/2026-11-05_annotation-app-correspondence/`：标注与 app 对不上。
- `docs/research/2026-11-17_shift-check-vs-setback/`：出局与暂时利空的边界，会话替用户判的教训。
- `docs/research/2026-11-09_feedback-design-review/`、`2026-11-10_feedback-unify-and-session-skill/`：为什么不让用户先分类。

## 2. 约束（每条都必须守）

- **path2 是独立业务**：讨论里不引入旧选股流水线的概念（mining、TPE、因子框架之类）。用户说的「股票选择器」指 path2 的 pattern / app 选出买点，不是因子选股。
- **真实数据只读**：标注只经 `path2_web/annotation/store.py` 的 `read_annotations(cfg)` 读（`cfg` 来自 `configs/path2_web.yaml`；返回值的当前状态在 `['state']` 下），不自己解析文件，不改、不删、不写任何文件。不用 playwright 对真标注工具做任何写操作。
- **代理红线**：任何修改代理节点配置的操作都要用户针对那一个操作亲自批准。不跑 `scripts/data/data_download.py`。需要换出口就停下报告。
- **只写本目录**：`docs/research/2026-11-19_concept-definition/`。不改 spec、GLOSSARY、skill、代码、mapping；不碰 `.claude/`。
- **新词不进词表**：「概念」「认法」等只在报告里提示「要不要进词表」。讲机制时优先用词表里的词，带 `文件:行号`。
- **不替用户定参数**：数值取默认并标「待验证」，只把方向选择留给用户。

## 3. 判别性问题（要验证的，不是结论）

1. **必要性**：说出一件「概念」能做、而「特征 + pattern 定义 + mapping」做不到的事。说不出，它就只是一种约定。
2. **金融那一部分起什么作用**：用户说概念 =「几何化 + 金融理念 + 用户抽象总结」。金融理念到底改变了哪个决定（把哪些痕迹归成一件事？之后该出局还是暂时不买？下一次该去找什么新痕迹？）。一个决定都不改，它就只是个标签。
3. **「node / pattern 完全几何化、不含金融理念」对不对**：金融理念现在在哪（detector 名字与 docstring、词条、特征定义、pattern 定义、mapping 说明、反馈 note），是「没有」，还是「有，但没有一个可复用、可检查的形式」？
4. **「股票选择看金融规律不看几何规律」对不对**：path2 唯一的输入是 K 线（价、量）。金融规律只能经由它在 K 线上的痕迹被用上。这句话该怎么改准？对选股的价值能不能下结论？能下到什么程度？
5. **「和 path2 数据结构正交」对不对**：一个概念对多种 node 组合，一种 node 组合是否也会对多个概念（多对多）？现有机制（特征 ↔ mapping、复合事件、嵌套 pattern、至少 k 条成立）已经承接了多少？
6. **放在哪一层**：语言层（note）、标注数据层（特征及其定义）、会话层（annotation-round 的账本、mapping）、app 层（`path2_apps/`）、框架层（`path2/`，受红线约束）。每一层放什么、为什么。
7. **模块化（小概念组成大概念）**：有没有数据上的需要？还是过度设计？
8. **怎么演化**：用户想「遇到 XXX 也算派发」一点点打磨。这和「特征定义意思定下不改」（`path2/GLOSSARY.md:141`）冲突吗？改一处时，用到它的每个 pattern 怎么办？
9. **跨 pattern 复用**：现在被标注的只有 new_step 一个 pattern，跨 pattern 复用没有数据。bb_v1、bottom_burst 是早期不经标注做出来的 app，里面也有派发类的东西，算不算证据？
10. **别把已否掉的设计加回来**：不让用户先分类（11-09、11-10）；会话不把自己的判断记到用户名下（11-17）；特征定义只由用户写（SKILL.md 第 23 行）。

**定义不能只拟合「派发」一个例子**：至少再拿「底部平稳」或「触底放量」检验一遍。

**两种「有用」要分开论证**：
- 和 cc 达成共识、省话、少误读：可以拿标注数据论证。
- 对选股有用：没有基线对照不能下结论。只能写成假设，并写清 feature-study 会怎么检验它。
