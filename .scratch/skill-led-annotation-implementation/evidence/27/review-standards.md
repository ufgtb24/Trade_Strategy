# 票 27 独立审查：规范一轴

审的是 `git diff e159529e0155d3b07ccb36e640c648397cfae44c...HEAD`，当时 HEAD = 5b726008（本票分支 impl/27-peek-asked-source）。审查子代理看不到执行过程，以下为它的报告原文。

---

未发现硬违规。改动的悬停中英两版都写了。asked 答 no 的那句，中英两版都照侧栏反馈页 ROW_ASKED_TIP 已有的译法写，符合 ui-tip-bilingual 第 5 条。`asked`、`yes`、`no`、`questions` 都是界面上已有的标签，没有新起词（第 2 条）。改动外的其余文件里也没有过时的三种种类写法。

**判断题（坏味道）**

1. path2_web_ui/src/components/AtomPeek.vue 的 showStatus，属于 Duplicated Code。条件 `feedback || (asked && answer==='neg')` 把 model.ts 的 isOwnFeedback 重写了一遍。后者有 43 处调用，又与后端 own_feedback 同步，这里却改从有损的 kind、answer 拷贝推出来。后端只允许 pos、neg，所以眼下两者结果一致，但定义一变这里就会对不上。建议在 allPlaces 里用 isOwnFeedback(f) 算出一个标记，或直接调用它。
2. 同文件的 ASKED_TIP，属于 Duplicated Code。no 那句与 FeedbackPage.vue 的 ROW_ASKED_TIP 逐字重复，两处要一致只靠一句注释维系。可以抽成一个共用常量。
3. atomPeek.ts 的 allPlaces 与 AtomPeek.vue 的 metaTip，属于 Primitive Obsession。答案取不到时默认按「不是」处理，这一步写了两处：allPlaces 里的三元式和 metaTip 里的 `?? 'neg'`。用按 kind 区分的联合类型就能把 answer 定成必有。不过沿用了现有 `judgment?` 的写法，问题偏轻。
4. atomPeek.ts 模块说明里，第 11 行的「用户写的 feedback」包含 asked，第 18 行却把种类 feedback 定成只有自己挑的，同一词两义。

小问题：注释行明显过长（第 19 行），没有成文规则可依。

---

## 处理

- 1：改了。allPlaces 用 isOwnFeedback(f) 算出 `own`，showStatus 只读它。
- 4 与「注释行过长」：改了。模块说明第 11 行改成「他自己挑的、题带出的作答、盲看标记」，PeekPlace 那段重新折行。
- 2：不改。抽共用常量要改侧栏反馈页 FeedbackPage.vue（侧栏那句带「照常改」的尾巴，要拆开），票写明只改对照窗，并行的票也约定本票只碰对照窗的文件；两处译法一致已由 ui-tip-bilingual 第 5 条管着。
- 3：不改。allPlaces 对 asked 恒写 answer，`?? 'neg'` 只为类型；照现有 `judgment?` 的写法，换成按 kind 区分的联合类型要动 PeekPlace 的全部用处，超出本票。
