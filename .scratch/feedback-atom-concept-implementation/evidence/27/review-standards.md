# 票 27 代码审查：Standards 轴

审查对象：`git diff 87a35a3...HEAD`（分支尖 7cd3196）。mattpocock-skills code-review 1.3.1 派出的独立子代理，原文照录。

---

**Standards 轴审查：票 27（`87a35a3...HEAD`）**

结论：没有严重违规。只有 1 处硬伤，是一条注释还在引用已改名的规格小节；另有 4 处可酌情处理。代码里没有残留：`cutSpan` 的 import、`dialed`、`stretchOfCut`、`withdrawn`、`HeadOps.toStretch`、`HeadView.toStretch` 和两条 `TO_STRETCH_*` 悬停都已删干净。还在用的 `isAdd`、`isBlank`、`setStretch`、`stretchable`、`.ln-ctl` 都有别处引用，不算死代码。

**(a) 违反成文规范**

1. **硬伤（轻微）**：`path2_web_ui/src/stores/lineDraft.ts:38`
   - 模块说明里现象时段那一条仍写着「原子反馈 spec 第 2 节「两种槽」「起一行」「两个控件」」。原子反馈 spec 里这一节已改名为「显示时段」，而且现在只讲 `dates`。
   - 这次改动改了同一段的第 41–42 行，测试和 e2e 文件头里的同一出处也都换成了「显示时段」，唯独这里漏了。
   - 依据：`CLAUDE.md`「文档只反映当前代码状态」。
   - 建议：这一条讲的是现象时段，直接删掉「两个控件」即可，不必换成「显示时段」。

2. **可酌情**：`.scratch/annotation-path2/spec.md:1070` 新加了「（2026-12-05 去掉原来块上的 `to stretch`）」，这是开发历史，与 `CLAUDE.md`「不写开发历史」字面冲突。不过这份 spec 本来就有逐条标日期改动的写法（同一段里就有「2026-11-30 曾照…补上过」），所以只算口径冲突，不算硬伤。

3. **可酌情**：`lineDraft.ts:41-42` 写「拨出的段不搬成现象时段（要改说位置，先 Backspace…）」，是在说明一个已不存在的功能，属于历史的余影。它也可以当成防止有人把功能加回来的约束说明，留不留都行。

4. **可酌情**：`FeedbackPanel.vue:51` 行名 `stretch` 紧挨着按钮 `+stretch`，字面重复，碰到 `~/.claude/rules/ui-text-style.md`「不重复界面上已显示的内容」。但行名和按钮文字都是票里写定的（用户的决定），以票为准。

**已核对、合规的地方**

- 新悬停 `STRETCH_ROW_TITLE` 合规。它照 `ui-tip-bilingual.md` 写成 `bi(en, zh)`；术语「现象时段」中英两版都照抄第一名称，英文冠词用 `a`；「without saying how any node is cut」的中文和 `STRETCH_OFF_TIP` 已有译法一致，符合规则 5。
- 行名 `stretch` 是名词、等宽，和 `nodes` 同一写法，符合 ui-text-style。

**改动之外的残留**

`.claude/rules/ui-tip-bilingual.md:26` 的界面标签举例里还列着 `to stretch`，这个按钮已经不存在了，建议换个例子或直接删掉。

**(b) 代码坏味道（都只是判断，不算违规）**

- **Message Chains / Duplicated Code**：`tests/components/FeedbackPanel.spec.ts` 和 `e2e/feedback.spec.ts` 都用同一串 `nextElementSibling` 来断言「行名 → 行」挨着排：
  ```ts
  const stretchKey = nodesRow.element.nextElementSibling as HTMLElement
  const stretchRow = stretchKey.nextElementSibling as HTMLElement
  ```
  这把测试绑死在 DOM 的相邻顺序上。好在票要求验证「紧接其下」，不改也可以接受。
- 单测里 `expect('toStretchHead' in fb).toBe(false)` 这类断言把已删掉的内部名字写进了测试。票明确允许「改成断言没有」，所以只提一下，不算问题。
