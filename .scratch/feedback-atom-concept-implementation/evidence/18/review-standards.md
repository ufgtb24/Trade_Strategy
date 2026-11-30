# 票 18 独立审查：规范轴（code-review skill，Standards 子代理）

审查范围：`git diff 46a057fda46c...HEAD`（impl/18-sample-note-editor，到 ca9e8d8d）。子代理只看 diff 与规范文件，看不到执行过程。原文照录：

我把这次改动对照了项目 CLAUDE.md、`.claude/rules/`、`GLOSSARY-MAP.md` 的「命名规则」，以及用户级的界面文字风格和配色规则。触犯成文规范的有 2 处，第三处偏弱；其余都是代码坏味道，属于判断题。

**一、触犯成文规范（依据都是 CLAUDE.md「文档只反映当前代码状态，不写开发历史、不写未实现的设计」）**

1. `path2_web_ui/src/stores/lineDraft.ts:3-4` 的模块说明写了「现在有两处……以后的盲看作答也接这里。三处的差别只由宿主给的几样决定」。生产代码里只有两个宿主（反馈面板、样本 note），盲看作答还没做，测试文件头也自己写了「盲看作答界面还没造」。这句写的是未实现的设计，「三处」也和代码对不上。
2. `path2_web/GLOSSARY.md:115` 新加了「正样本的 note、盲看作答也有行首」。目前真正存在的只有两样：存储能收带 `lines` 的盲看记录，以及测试里搭的一个盲看宿主；盲看作答的界面没有。这条算硬还是算软交给你判断。另外这句只说「正样本」，但 `sampleNote.ts` 写明负样本的 note 也用同一个编辑器，前后说法不一致。
3. （偏弱，同一条规则里「不写开发历史」那半）`.scratch/annotation-path2/manual.md:303` 写了「存法和以前一样」。

**二、坏味道（都是判断题，按严重程度排）**

1. **重复代码，两个面板之间。** `SamplePanel.vue:214-230` 里的 `lineOps`、`headOps` 和 `FeedbackPanel.vue:306-322` 几乎逐行相同，只是 `fb.` 换成了 `sn.`；`toggleNode`、`tried`/`trySave`、`known`/`nodeTitle` 也是同样的写法。更要紧的是 `onNoteKey`（`SamplePanel.vue:247`）自己又判了一遍 Enter、Esc、按住不放、修饰键、输入法组字，而反馈面板是交给 `feedbackPanel.ts:44` 的 `panelKeyAction` 判的。规则以后只要改一处，两个面板就会对不上。
2. **同一个数据形状写了三遍。** `{ lines?: AnnLine[]; note?: string }` 分别出现在 `annotation.ts:90` 的 `SampleNote`、`model.ts:315` 的 `withSampleNote` 参数、`draftLines.ts:198` 的 `optionalNoteContent` 返回值里，后两处应该直接用 `SampleNote`。
3. **重复判断「note 有没有改」。** `annotation.ts:663` 和 `sampleNote.ts` 里算 `dirty` 的地方，都是把存下的值和换上新 note 的值各转成 JSON 字符串再比，可以合成一个函数。
4. **只是转手。** `sampleNote.ts:145` 的返回对象逐个转出 `lineDraft` 的二十来个成员，组件里的 `lineOps`/`headOps` 又包了一层，一共三层纯转发。反馈面板的 store 保留旧名字是有意的，我没算它；但 `sampleNote` 是新写的，可以考虑直接把 `lineDraft` 或现成的操作对象交出去。
5. **返回了没人用的东西。** `useLineDraft` 返回的 `setLines`、`shapes`、`ver`，两个宿主和测试都没有用到（三个调用方都只按 `变量.成员` 取，没有解构）。
6. **为一个字段引入整个反馈 store。** `sampleNote.ts` 引入反馈 store 只为了取 `cutChecks`，样本 note 的 store 因此依赖了反馈面板的 store。

`lineDraft.ts` 里 `putCut`/`putAdd`、`cutOf`/`addOf` 的重复是从 `feedback.ts` 原样搬过来的，属于原有问题，这次不计。

**三、合规的部分**

- 界面固定文字（`nodes`、`need`、`text`、`cut`、`unsaved`、`save`、`none`）都是标识符写法，解释放在悬停提示里，和反馈面板一致。
- 没用颜色区分东西：已不在当前 app 里的 node 按钮用虚线边框标出，灰字 `none` 只用在空状态。
- 没有越过后端只做投影的边界；`.scratch/annotation-path2/spec.md` 里那批 `D14/D15/D18`、「spec 第 8 节」的引用是代码里原有的惯例，不在 `docs/research` 禁止引用的范围内；新增注释都是中文；e2e 测试用的是临时后端，没碰真的 `annotations/`。
