# 票 12 代码审查：规范一轴

审的是 `9e9b882...e09b866..d04aebb`（分支 `impl/12-sidebar-feature-groups` 相对分叉点），子代理只读、看不到实施过程。下面是它的报告原文。

我审完了这次改动（只读，没动任何文件）。主要问题有两处：新写的注释还在用词表已经退役的「原子」，词表里「对照窗」那条也被这次改动弄得和现在的界面对不上了。另外有几处属于判断项。

**一、违反成文规范**

1. **新加的注释用了退役词「原子」**（违反项目 `CLAUDE.md` 编码规范里的术语一条；`path2/GLOSSARY.md:135` 把「原子、atom」列在 `_Avoid_`，按里面的说法，这些地方该写「主动引用」）：
   - `path2_web_ui/src/annotate/atomToText.ts:46`：`一行原话里有没有字为 words 里任一个的原子。`
   - `atomToText.ts:53`、`:89`：`@param words 原子的字…`、`要退回的原子的字`
   - `path2_web_ui/src/stores/annotation.ts:66`：`与样本里引用这个特征的原子`；`:952` 同样如此
   - `path2_web_ui/src/stores/atomLocate.ts:5`：`原子落进的是它指的那个特征的组`

   「原子反馈 spec」是文档名，不算。「按原子分组时记下的收起状态」说的是浏览器里存下的旧数据，算判断项。

2. **词表被这次改动弄得过时**（违反 `CLAUDE.md`「文档只反映当前代码状态」）：同一份文件里，这次改了 issue 词条，但 `path2_web/GLOSSARY.md:140`（对照窗）还写着「侧栏 `feedback` 页原子组组头的 `places`」，而原子组已经不存在了。

**二、判断项（规范边缘）**

- `FeedbackPage.vue:51`：`对照窗按特征在后面的票` 写的是还没做的设计，规范要求不写未实现的设计。
- `stores/itemCollapse.ts:13`：`分组依据从原子换成了特征` 是开发历史的写法。它说明的兼容行为（旧的收起状态不读）是真实存在的，可以只保留「不读、从全部展开起」这半句。
- 这次没改、但现在挂在特征组按钮上的悬停说明仍是「this 原子」：`PEEK_TIP`（`FeedbackPage.vue:430`），以及暂时点不了的 rename 那几条（`:396`–`:399`）。它们原本就有，现在过时了。

**三、代码坏味道（都是判断项）**

- **Duplicated Code**：
  - 「这一组要退回哪些字」写了两遍：`FeedbackPage.vue:329` 的 `wordsOf`，和 `annotation.ts:962` 的 `fids.length ? markedWordsOf(r, fids) : [atom]`。
  - 认引用用的特征清单与名字历史，在 `FeedbackPage.vue:245` 和 `atomLocate.ts:27` 各拼了一遍。
  - `atomLocate.ts:32` 又写了一遍 picked 过滤（`stores/feedback.ts:605` 已有 `pickedRows`），还整套重算 `feedbackGroups`，只为判断某个组名在不在。
- **Mysterious Name**：
  - `FeedbackGroup.auto`（`feedback.ts:538`）存的是反馈编号，而 `ToTextRecord.auto`（`atomToText.ts:44`）存的是特征编号，同名不同义。
  - `atomToText(atom, fids)` 的第一个参数现在装的是特征名。
- **Primitive Obsession**：`featureGroupOf`（`feedback.ts:558`）的 `state: string` 拿来和字面量 `'exited'`、`'marked'` 比较。

**四、查过没有问题的**

- 新加的悬停说明都用 `bi()` 写了中英两版，术语用词表的第一名称；关键英文短语和已有的译法一致。
- 新的 `auto` 标记用标识符风格，没有加颜色，色盲配色一条不涉及。
- 实现里没有引用 `docs/research`。
- 两个 e2e 都在临时后端、临时标注目录上跑；核对现有标注的那个脚本只读拷贝，不碰真的 `annotations/`。
- `.scratch` 规格里带日期的改动记录，是这些文档原本就有的写法，不算违规。
