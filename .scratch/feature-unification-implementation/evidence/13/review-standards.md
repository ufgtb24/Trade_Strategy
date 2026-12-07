# 票 13 Standards 审查（f23c1b2...HEAD）

## 硬性违规

没有确定的硬性违规。已核对的几项：悬停全部走 `bi` / `tipText`，术语写词表第一名称（特征、引用、定义、对照窗）；新加的固定文字（`same_name`、`contained`、`box×n · attr×m`、`words×n`）是 `ann-sym` 等宽字体，特征名用 `ann-biz` 或 `.word`（正常字体、浅灰底）；文字全是黑色；改动文件里 grep `docs/research` 没有结果；新加的「原子」只出现在词表对照窗词条和 spec 对照窗段里，属于票 14 的范围，执行边界第 5 条允许。

## 文档规范方面（判断项）

1. `annotate/hints.ts` 模块说明里有「对照窗眼下按写下的字翻」「整行照旧按档」「marked 照旧只数……（行里的退出已不是主动引用」。这和 CLAUDE.md「文档只反映当前代码状态，不写开发历史、不写未实现的设计」不符：「眼下」暗示以后要改（票 14），「照旧」「已不是」是在和旧版比。建议改成直接写现状。
2. `.scratch/feedback-atom-concept/spec.md` 的 D13 写了「不再是名字的纯文字」，annotation-path2 spec 写了「12-07 起原子那一列并进特征」。问题同上一条，但这两份 spec 原本就有「（11-12 改）」这类日期标注的写法，可以接受。
3. `words×n` 把 feedback 原话和 sample 原话里的处数加成了一个数，而 `path2/GLOSSARY.md:134` 的「特征」词条写着「次数分三种，互不相加」。spec 第 7 节写的是「原话里用过几处」，算是 spec 认可了这种合并，但和词表字面冲突，建议在完成记录里点明。起名排序用的 `countOf`（框、属性、原话三样相加）情况相同，只影响排序，问题更轻。

## Fowler 味道（都是判断项）

- **Duplicated Code**：`FeatureSeen.vue` 的 `glossTip` 和 `BoxPanel.vue` 的 `suggestTip` 一字不差。`box×{{ it.box }} · attr×{{ it.attr }}`、`·`、`words×{{ it.places }}` 这三个 span，以及 `.counts` / `.ln-hint-counts` 和 `.seen-kind` / `.ln-hint-kind`（`min-width: 5.6em`）这两组样式，在 `LinesEditor.vue` 和 `FeatureSeen.vue` 里各写了一遍。
- **Repeated Switches**：`same_name` / `contained` 有两张悬停表，`HINT_SEEN`（LinesEditor）和 `KIND_TIP`（FeatureSeen），说法不同。结果是同一个原话编辑器里，浮着的列表和工具行下面的列表对同一个 `same_name` 给出两种解释。键类型的字面量也重复了三处，可以换成 `NonNullable<HintItem['seen']>`。
- **Middle Man**：`markHints` 只是转调 `seenOf(pool, ctx, text)`；`lineDraft.ts` 新增的 `mappedOf` 和 `hintPool` 也只是转发 `useHintPoolStore()`，`feedback.ts` 和 `sampleNote.ts` 可以直接用这个 store。
- **Data Clumps / Shotgun Surgery**：`pattern`、`selfId`、`copyOnly`、`mapped` 在 `HintSource` 和 `HintCtx` 里各声明一遍，`ctxOf` 再逐个字段搬过去。只加一个 `mapped`，就要改 hints.ts、LinesEditor、feedback、sampleNote、lineDraft、BoxPanel 六处。
- **Refused Bequest（近似）**：`HintItem` 用一个 `kind` 加一串可选字段，line 条目用不上 `fids`、`box`、`attr`、`peek`、`seen`、`near`。于是 `hintTitle` 只能靠 `gloss!` 非空断言，`FeatureSeen` 只能靠 `it.seen ?? 'same_name'` 兜底。改成按 `kind` 区分的联合类型，这两处就不需要了。
