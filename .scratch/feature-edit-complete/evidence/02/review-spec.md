# 票 02 代码审查:Spec(code-review skill,mattpocock-skills 1.3.1)

固定点 `283185e41a9886774ff0abc315cedb194ef3c222`,审到 `6dfac8a0`。子代理原文如下。

I found one real D12b gap and two broken comments. The other points you asked me to trace hold up. I traced all of this by reading the code; I didn't run any new tests (review was read-only).

**(c) Looks done but wrong in one path**

1. **D12b only covers clicking `rename` while the box is being written.** Spec: 「要保证定义不落在旧名上、不另建一个旧名的特征」.
   - The failure path is for a phrase that has no feature record yet. The user clicks `rename` first, with the definition box not focused. Then they click into the definition box, type, and click `confirm` with the mouse.
   - `DefinitionPanel.vue:226` (`onRootDown`) cancels the button's mousedown, so the definition box keeps focus.
   - `FeatureRename.vue:152` then calls `renameUnrecorded` → `close()` → `returnToNote`. That blurs the box, and `flush` (`DefinitionPanel.vue:153`) emits `write(<old words>, null, text)`. The `writing` value was captured at focus (`:131`), so `writeDefinition` creates a feature with the old name holding the definition. The drafts now say the new name.
   - Features that already have a record are safe, because the id was captured.
   - The Enter path is blocked rather than wrong: clicking into the rename input blurs the box first, so it shows `recorded` and the user has to cancel and rename again.
   - Smaller point: the `rename` tooltip `RENAME_UNRECORDED_TIP` ("no 特征 is made, there is no undo") is wrong when a definition is being written, since the click then creates a feature and does a full rename that can be undone (`FeatureNameDef.vue:8`).

**Checked and correct**
- **D12b ordering:** `toggle` runs `settle()` (which saves the definition) before it chooses what to rename. `commit` updates the state straight away, so `sameName` already sees the newly created feature.
- **D6b:** the button is grey and the tooltip explains why.
- **「[」 list panel:** it gets no `writable`/`renamable`, so there is no `rename`.
- **Enter/Esc:** FeedbackPanel lets inputs inside `[data-def-panel]` keep these keys. Focus goes back to the original line, covered by unit tests and e2e 5.
- **Old def-nearby ticket-01 path:** covered by e2e 3.
- **`docs/research`:** grep on the changed files is empty.
- **Executor choices:** no `rename` in the sidebar panel matches D11 「改名照旧是组头的 rename」. Sample-note and pattern-definition panels getting `rename` fits 「凡是能改特征的地方，名字和定义都能改」. The box-panel span2 layout is fine.

**Module docs** (spec: 「各相关组件与 store 的模块说明」)

2. In the `FeedbackPage.vue` module doc, the new `def` bullet replaced the opening of the old `locate` bullet, 「- 定位(stores/atomLocate.ts;」. Line 203 now runs "…不关作答面板。反馈面板原话编辑器工具行的 `locate` 发起):…" straight on, so the `locate` bullet has lost its head.
3. The template comment at `FeedbackPage.vue:96` still says 「同特征页 ✎ 打开的那一块」.

**(b) Not asked for**
- On the `features` page, the old single `editing` ref is gone, so each block has its own `open` state. Several rename confirmations can now be open at once, each grabbing focus on mount. Before, only one could be open. The spec doesn't mention this.

**(a) Missing or partial**
- The completion record listing the new fixed text and the bilingual tooltips (「新上的固定文字与悬停中英两版列进完成记录」) isn't written yet. It's due at merge.
- The spec-wide acceptance 「存了之后建出的是新名字的特征」 isn't shown in e2e 1, which cancels the feedback instead of saving it. Ticket 02's own acceptance doesn't list this, and ticket 01's tests may already cover it.

The screenshots in `evidence/02/` match the brief: one per entry point plus the two box-panel tooltips.
