**Standards 审查报告（票 05，3038e9ce..HEAD）**

**硬违规（有成文规则）**

1. `QuestionList.vue:12` 的 `{ empty: qs.status === 'load_failed' }` 把出错状态染成了灰字。这违反 ui-text-style「灰字只留给空着或没选上的状态」。`FinderList.vue:14` 的同类写法只给 `empty` 染灰。
2. `FeedbackPage.vue` 的 `ROW_ASKED_TIP` 中文版两处写「反馈」。词表第一名称是 `feedback`（`path2_web/GLOSSARY.md:78`），违反 ui-tip-bilingual 翻译规则 1。已有先例是 `feedback.ts:341` 写「这条 feedback」。
3. `GET /questions` 的 `problems` 是后端拼出的纯中文固定句，如「文件名不是「日期-题号.json」」「格式版本是…」。它经 `QuestionList.vue:76` 的 `rawTip` 进悬停，en 档下也显示中文。ui-tip-bilingual「后端」一节要求另出 `problems_bi`，先例是 mapping 的 `problem_bi`。不算完全硬的地方：「读不出（{e}）」里夹的异常原文可算透传数据。
4. `stores/annotation.ts:384-388` 的 `askedKeys` 插在 `lineShareOps` 的说明和函数之间。结果那段说明挂到了 `askedKeys` 上，`lineShareOps` 没了说明（违反 CLAUDE.md 编码规范的 docstring 要求）。
5. 语义已变、注释没跟着改，违反「文档只反映当前代码状态」。store.py 自己定义「他自己挑的」只指 picked，以下几处仍写「不是 picked」或「用户自己挑的」，代码却已认 asked：
   - `model.ts:162`、`model.ts:190`
   - `atomPeek.ts:48`
   - `annotation.ts:386`、`940`、`950`、`955`、`1055`
   - `feedback.ts:450`、`621`、`628`
   - `FinderList.vue:77`：注释写「三页」，现在是四页

   这些行大多在 hunk 外，但是本次改动让它们失真的。

**判断项（Fowler 基线）**

- **Mysterious Name**：
  - 后端 `OWN_SOURCES` 指 picked 加全部 asked，`own_feedback()` 指 picked 加答 neg 的 asked。两者都叫 own 却是两个集合，`feature_checks.py` 里混着用。
  - 前端 `pickedRows`、`allPicked`、featureRename 里的 `const picked = !isBlindMark(f)`、hints 里的 `source: 'picked'`，现在都包含 asked。
  - `_LATER_KINDS` 和回答取值 `later`、`LATER_CHOICES` 撞词。
- **Repeated Switches**：picked、答「是」的 asked、答「不是」的 asked、盲看标记这四类，靠 `isOwnFeedback`、`!isBlindMark`、`source === 'asked'` 分散判断，各处取哪个不统一。比如 atomPeek 把答「是」的作答当 feedback；hints 把它记成 picked，`share` 却为假。用一个共享的分类函数就能收拢。
- **Duplicated Code**：
  - store.py 的 `_seq_key` 和 questions.py 的 `_seq` 形状相同。
  - FinderList 的 `currentPage` 和 QuestionList 的 `isCurrent` 都写了 `questionKey(...) === questionKey(qs.current...)`；store 里已有 `currentKey`，可以直接暴露这个判断。
- **同一作答两套取值**：存储里是 `answer: pos/neg`，题、会话输出和界面用 `yes/no`。这接近 GLOSSARY-MAP 命名规则 2「一格只用一个名字」。
- **命名规则 1、3**：spec D19 只定了 `questions`、`drop`、`later`，下面两个是实现时自选的：
  - 题字段 `recommend` 是动词，字段宜用名词。
  - `unlabeled` 这个阶段修饰词应取 annotate 的过去分词，即 `unannotated`。
- **标志参数**：`saveProblems(d, editing, noteOptional)` 连着两个布尔。
- `QuestionList.vue:23` 写死了 `buy`，没读 `q.type`。
- questions.py 模块说明里有「他 2026-11-17 定」。带日期的决策出处是 skill markdown 的惯例，path2_web 代码里没有先例。

**合规项**

- store.py「没用到时一个新键都不出现」做到了：`replies` 和 `revs.reply` 只在用到时出现。
- `feedbackValue` 的键序和 `AnnReply` 的键序都与后端一致。
- skill 脚本用 argparse 在允许范围内。
- 前端判断照抄后端，这在文档里写明了，不算违规。

**词表**：`feedback` 词条仍写「来源记 picked」，新界面词 `questions`、`asked` 还没有词条。按 CLAUDE.md，这里只向用户提示要不要进词表，不改文件。
