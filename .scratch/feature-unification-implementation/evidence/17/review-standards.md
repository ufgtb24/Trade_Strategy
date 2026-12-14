# 票 17 代码审查：Standards 轴

这份是 code-review skill（mattpocock-skills 1.3.1）派出的独立审查子代理的报告。

- 固定点：`1516814`，即本票分支与 `annotation-path2` 的分叉点。审到 `e31eec8`。
- 对照的标准：仓库根 `CLAUDE.md`（编码规范、词表规则、代码地图边界、实施产出不沾研究目录）、`~/.claude/rules/ui-text-style.md`、`~/.claude/rules/color-vision.md`、`docs/agents/` 下的票规则、`GLOSSARY-MAP.md` 命名规则，以及 skill 自带的坏味道清单。

下面先是报告原文，处理结果在文末。

---

**一、违反文档化标准的地方（硬违规，严重度低）**

有 4 处注释和代码对不上了。依据是 CLAUDE.md 的「文档只反映当前代码状态……当代码与文档冲突时一律以代码为准」，以及「Docstrings：……类/函数说明用途、参数、算法逻辑」。

1. `path2_web_ui/src/annotate/atomToText.ts:64`：atomPlaces 的说明还写「按四类分开」。接口已经加了 `patterns`，接口自己的注释也改成了「五类」。
2. `path2_web_ui/src/components/FeedbackPage.vue:331`：placesOf 的注释还是「(四类)」。
3. `FeedbackPage.vue:176`：模块说明列「有面板开着没存」时只列了三样，漏了 definition。`stores/openDrafts.ts` 已经改成四样。
4. `path2_web_ui/src/stores/annotation.ts:71`：模块说明里 atomToText 还写「反馈(不分 pattern)与样本里」，漏了 pattern 定义。这一行不在改动范围里，是被这次改动弄旧的；同文件约 1006 行的函数说明已经改了。

**另附一条，不算违规：** 新增注释里约 17 行用了「原子」。按字面，`path2/GLOSSARY.md:135` 把「原子、atom」列进了 `_Avoid_`。但这些都是代码注释，指的是存储里的 `{atom}` 元素，属于内部字段名；这一层原有代码也大量这么写（`atomText.ts` 就有 57 处）。界面文字、manual、spec 里新增的句子没有出现这类词。

**二、Baseline smell（都是判断题）**

- **可能的 Duplicated Code**：`stores/patternDefinition.ts` 里 lineOps 那几样（setLines、focus、setText、split、mergeUp、restore、fresh）和 `stores/lineDraft.ts:180-218` 几乎逐行相同，注释里也自己写了「同 stores/lineDraft.ts 的那几样」。可以抽成一个共用的 helper，操作对象是带 lines、cur、fresh 的草稿。不过先例两边都有：`feedback.ts` 委托给 lineDraft，`bandCut.ts` 则自己写了一套。
- **可能的 Duplicated Code**：`PatternPanel.vue` 的 onDefKey 和 `SamplePanel.vue:282` 的 onNoteKey 结构一样，只差 Esc 那一层处理。
- **可能的 Duplicated Code / Repeated Switches**：「定义里有回车符的 pattern 不能改」这条规则写了两遍，分别在 `atomToText.ts` 的 editableRecords（`!p.definition.includes('\r')`）和 `featureRename.ts` 的 textRecords（`editable: !p.definition?.includes('\r')`）。按记录种类分支取行、写值的逻辑也散在 recordWriteOps、`featureMerge.ts` 的 textLines 和 mentionKindOf 三处。只要一处改了，报给用户的处数和实际改的就会对不上。可以收成一张按种类的表：怎么读行、怎么写值、算哪种引用、能不能改。
- **可能的 Shotgun Surgery**：「能改的地方 = feedback、sample、pattern 定义」这份枚举，以悬停文字的形式散在 6 个组件约 15 条 `bi()` 里（AnnotationNotices、FeatureRename、FeaturesPanel、FeedbackPage、MergePreview、ToCurrentName）。这次加一类要逐条改，下次还得这样。AtomPlaces 和 RenameCounts 的零值字面量也各要改两处。
- **可能的 Mysterious Name**：同一个桶在三处叫三个名字：AtomPlaces 里叫 `patterns`，RenameCounts 和界面上叫 `pattern_definition`，EditableKind 里叫 `pattern`。中间靠 mentionKindOf 来回换。

**三、查过、没有问题的**

- 改动里没有引用 `docs/research`。
- e2e 辅助脚本从 `sys.argv` 取参数：它是测试调起的，不归「不用 argparse」那条管。
- 后端 `changes.py` 的改动只做存储层的比对，没碰纯投影层的红线。
- 新增的界面固定文字 `pattern_definition n` 是标识符风格，解释放在悬停里，没有新增配色。
- 两份词表的词条改得一致；`path2_web/GLOSSARY.md` 没有逐个列确认行上的键，所以不涉及「词表跟界面走」那条。
- 代码注释里写「票 N」是仓库里已有的普遍写法，没有报。

---

## 处理（提交 `c364096`）

- **4 处注释**：都改了。atomPlaces 改成「按五类分开」，placesOf 改成「(五类)」。FeedbackPage 模块说明的「有面板开着没存」补上 pattern 定义。annotation.ts 模块说明的 atomToText 补上 pattern 定义。
- **「原子」一词**：不改。它指存储里的 `{atom}` 元素，是代码注释里的内部字段名，同层原有代码一直这么写。界面、说明书、spec 里新加的句子都没用它。
- **「定义里有回车符的不改」写了两遍**：收成一处。`annotate/model.ts` 新增 `definitionEditable`，`atomToText.ts` 和 `featureRename.ts` 都改用它，以后报的处数和实际改的不会因为只改一边而对不上。
- **按记录种类分支散在几处**：不改。每种记录的读写是两件事：读的是 `patternLines` / `copyAnnLine`，写的是 `patternValue(withDefinitionLines(...))` / `feedbackValue` / `withSampleNote`。写的分支只在 recordWriteOps 一处；featureMerge 的 textLines 读的是后端 `texts`，形状不同；mentionKindOf 只是一行名字对照。现在收成一张表，要改动 feedback、sample 两条已有的路，超出本票范围。
- **lineOps 和 lineDraft 重复**：不改。lineDraft 管的是带行首、挑整行、共享行的反馈草稿，抽共用 helper 就得改它和 feedback 草稿这条已有的路。仓库里 `bandCut.ts` 也是自己写一套，有先例。
- **onDefKey 和 onNoteKey 结构相同**：不改。两者 Esc 的处理不同：定义丢掉没存的改动，样本 note 收起面板。各自留在装编辑器的组件里更直白。
- **悬停文字散在 6 个组件**：不改。每条悬停说的是各自确认里的那几项，中英两版是写死的句子；收成共享片段会让每句的语序和措辞受牵制。
- **同一个桶三个名字**：不改，三处各有出处：
  - `patterns` 和同一接口里的 group、samples、other、blind 一样，是复数的编号列表；
  - `pattern_definition` 是界面上的键，和 MentionKind 一致；
  - `pattern` 是后端记录种类 `kind: 'pattern'`。
