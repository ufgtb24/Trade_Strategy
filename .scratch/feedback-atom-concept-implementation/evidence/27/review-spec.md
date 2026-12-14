# 票 27 代码审查：Spec 轴

审查对象：`git diff 87a35a3...HEAD`（分支尖 7cd3196）。mattpocock-skills code-review 1.3.1 派出的独立子代理，原文照录。

---

这张票按 spec 基本做全了，我没找到会挡合并的问题，只有几处要记进完成记录或顺手改的小地方。下面三类都是读代码得出的结论；构建、单测、e2e 和全量测试我没有跑。

**(a) 漏做或只做了一半：没有实质缺口**

逐项核过的结果：
- `+stretch` 单独成了 `stretch` 一行，紧挨在 `nodes` 下面。按钮的 testid、亮着和虚线框的样式、三种悬停都没变；新行名的悬停用了 `bi(en, zh)`。
- `to stretch` 连同下面这些都删干净了：悬停文字、`HeadView.toStretch`、`toStretchHead`、`withdrawn`，以及 `feedback.ts`、`bandCut.ts` 里接它的地方。
- 后端、`changes.py`、`revision.py`、`SKILL.md` 都没碰。
- 验收 grep 结果为空。
- 截图里两行都在，拨过一头的块上也没有 `to stretch`。

两条要写进完成记录：
- 验收里有一条「改动文件里 grep `docs/research` 为空」。照字面不成立：旧 `spec.md` 本来就有 12 处引用，这次 diff 一处也没加。这次改它是票里要求的，所以只需要在记录里说明。
- 构建、单测、e2e、`run_suite` 这几条验收我是只读审查，没有验证过。

**(b) 票里没要求的改动**

- 票里写的是「`to stretch` 那一例改成断言按钮不存在」。`e2e/feedback-stretch.spec.ts` 那一例实际改得更多：在断言按钮不存在之外，又走了一遍「Backspace 撤回那一头，再 `+stretch` 拖一段」的替代路径，还查了 D7 悬停。这条路径正是票里写的替代做法，加得合理，这里只是点明一下。
- 说明书把「三行」改成「四行」，旧 spec 里从 band 起的面板那条也去掉了 `to stretch`。这两处是必要的同步，不算越界。

**(c) 看起来做了、但有小瑕疵**

1. `path2_web_ui/src/stores/lineDraft.ts:38` 的模块说明还在引 spec 的小节名「两个控件」，可 spec 已经改成：
   > 「**显示时段**（`dates`）：只管显示 / 收起……」

   这次的测试和旧 spec 都已经改用「显示时段」，这一处漏了。
2. `.claude/rules/ui-tip-bilingual.md:26` 的界面标签示例里还列着 `to stretch`。它不在验收 grep 的范围里，改不改都行。
3. 这一条是 spec 自己的事，不怪实施的人。D5 只写了
   > 「现象时段按钮 `+stretch`」

   新的固定行名 `stretch` 没有进 D5。票的 Comments 里写了「截图与新加的悬停文字列进完成记录给用户过目」，建议把这个行名也一起列进去。
