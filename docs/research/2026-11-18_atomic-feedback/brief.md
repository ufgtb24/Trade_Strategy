# 团队共用背景（lead 写，2026-11-18）

本文件只放事实与待答问题，不放结论。用户原话见同目录 `原始问题.md`，它是全流程的基准锚点。

## 1. 现在的反馈是什么样（事实）

- 词条：`path2_web/GLOSSARY.md` 的 feedback / 反馈、基准 event 起止、issue / 问题、upheld/cleared/unjudged、pos_sample（`grep -n` 定位后读段）。
- 规格：`.scratch/annotation-path2/spec.md` §1.11、§1.12（反馈），§1.14（复制指代）；票 `.scratch/annotation-path2/issues/16-reference-node.md`、`17-unreviewed-same-shape-days.md`。
- 用户说明书：`.scratch/annotation-path2/manual.md`「#### 反馈：对 app 已经买了的地方挑刺」一节。
- 界面：`path2_web_ui/src/components/FeedbackPanel.vue`（顶部 docstring 讲清了面板）。用户说的「issues 列表中的选项」= 面板里的 `issues` 一行：当前 pattern 已有的 issue（note + 点出的 node + 处数），点一条就让这一处共享那份 note 和 node。另有 `nodes` 一行 node 按钮（可多选），和一个必写的 note 文本框；node 按钮与 note 文字之间没有任何对应关系。
- 一条 feedback = 一处（一只股票的一段日期 / 一个买点 / 一族）+ 一个 issue（note + nodes）；多处可共享一个 issue。颜色（朱红/浅黄/浅蓝）、逐天判断、改版报告都挂在 feedback / issue 上。
- 当初为什么把作答收成「note + node」：`docs/research/2026-11-09_feedback-design-review/`、`docs/research/2026-11-10_feedback-unify-and-session-skill/` 的 `final_report.md`。

## 2. 和「可复用、有定义、对到 node」相关的现有概念（事实）

都在 `path2/GLOSSARY.md`：特征、特征名、定义 / 特征定义、mapping / map（级 must / optional / must_not / excluded）、reference node / 基准 node、negative sample（理由写在 note 里或画成 member box、属性）、member box、invalidation / 出局、setback / 暂时利空。另有 tracked。

## 3. 会话这边（事实）

- skill：`.claude/skills/annotation-round/SKILL.md`（289 行）+ `references/`（checklist.md、ledger.md、between-rounds.md、writing-app.md、resume.md）+ `scripts/`。红线 7：由 issue 推出的新条件，初始门槛按用户那句话的字面意思取。
- 研究：`docs/research/2026-11-17_annotation-round-first-principles/final_report.md`、`docs/research/2026-11-16_annotation-round-reflection/`。
- 历次改版报告：`outputs/annotation_rounds/new_step/2026-11-16-1.report.md`、`2026-11-16-2.report.md`（同目录可能有账本等）。

## 4. 用户的真实数据（只读）

- 标注在 `annotations/`（配置键 `annotation_dir`，见 `configs/path2_web.yaml`）。**只经 `path2_web/annotation/store.py` 的 `read_annotations(cfg)` 读**（把批次文件重放成当前状态），不自己解析文件，不改、不删、不写任何文件。
- 不用 playwright 对真标注工具做任何写操作（点整行会点中 delete）。看界面只读代码，必要时看截图。

## 5. 团队要回答的判别性问题（不是结论，是要验证的）

1. **复用假设成立吗？** 用户说「原子反馈适用场景非常广泛」。把现有全部 note 拆成原子，数同一原子跨股票出现几次。样本小，只报计数，不报比例。
2. **结构化的增量在哪？** 会话自己就能把一段话拆成几条。逐项验证结构化真正带来的三类增量：省输入；文字难表达的东西（时段边界）；跨股票的稳定身份（同一原子在不同股票上是同一件事）。不默认「结构化就对会话有利」。
3. **和现有概念的关系**：特征、特征定义、mapping 的 must_not、负样本理由、框，已经是「可复用、有定义、对到 node」的东西。「原子反馈库」是新概念，还是它们的延伸 / 同一样东西？必须给明确答案。
4. **滚轮调时段是另一类陈述**：它说的是「app 把这段切得不对」，不是「这里买有什么不对」。对照：反馈「用户不用分认错还是定义缺」的原则、基准 event 起止、annotation-round「先怀疑切法」、转 write-detector 的出口。还要定：存绝对日期还是相对当版 event；换版后怎么读。
5. **issue 身份的全部消费方**：颜色、逐天判断、升级、处理清单、反馈页分组、出局核对。一条反馈含多条原子、多个 node 之后以谁为单位，决定 annotation-round 改多少。
6. **完备性**：用户的例子有三层——观察（持续下降、持续放量）、推断理由（疑似机构盈利过程本身、不是资金注入）、定位（日期、node）。查原子库会不会丢：量级词（红线 7 按原话字面取门槛）、推断理由、跨 node 的关系、不落在任何 node event 上的时段（例子第 3 条「2023-01-13 后持续阴跌」）。
7. **别把已否掉的设计无意加回来**：先读 11-09、11-10 的研究，弄清当初为什么收成「note + node」。

## 6. 产出约定

- 只往 `docs/research/2026-11-18_atomic-feedback/` 写文件；不改 spec、GLOSSARY、skill、代码；不做原型。
- 「原子反馈」等新词不进词表，只在报告里提示「要不要进词表」。
- 写给用户的部分只留方向选择；数值取默认并标「待验证」。
