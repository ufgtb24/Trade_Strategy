# 票 02 代码审查:Standards(code-review skill,mattpocock-skills 1.3.1)

固定点 `283185e41a9886774ff0abc315cedb194ef3c222`,审到 `6dfac8a0`。子代理原文如下。

## Standards review: shared name-and-definition block (FeatureNameDef), 283185e4...HEAD

Translation consistency (rule 5) checks out: `def (on)`, `saved when you leave the box`, `to read, write or edit it`, `unclear which 特征`, and the empty/same tips all match the wording already used elsewhere. I found no `docs/research` references. Colors and the monospace-versus-plain-font split follow the rules.

### Hard violations: doc text doesn't match the code (CLAUDE.md: "文档只反映当前代码状态"; docstrings explain purpose)

1. **`path2_web_ui/src/components/FeedbackPage.vue:198-204`**: the module docstring is garbled. The new `def` bullet was spliced over the start of the "定位" bullet. `- 定位(stores/atomLocate.ts;` is gone, and the text now runs "…不关作答面板。反馈面板原话编辑器工具行的 `locate` 发起):把那处引用…", with an unmatched `)`. The base commit had this as a separate bullet at line 189.
2. **`FeedbackPage.vue:96`** (unchanged line, made stale by this change): `<!-- rename 的确认:同特征页 ✎ 打开的那一块 -->`. The ✎ on the features page now only edits the definition, so this comment is false.
3. **`renameTips.ts` header**: it says it holds "改名确认(./FeatureRename.vue)里还没有特征记录的说法那几句". `FeatureRename.vue` doesn't import it; it defines its own `DRAFT_ONLY_TIP` and `U_PROBLEM_TIP.stored` / `.absent`.

### Judgement calls against documented standards

- **Glossary first name (`ui-tip-bilingual.md` rule 1)**: `RENAME_TIP` says "change the name of this 特征", but the glossary headword for a feature's name is 特征名 (`TO_TIP` already writes "the new 特征名"). Existing tips are inconsistent about this, so it's soft.
- **Development history in docs**: `FeatureNameDef.vue` says nameTid is "各处沿用原来的". The header of `e2e/feature-name-def.spec.ts` says "实施票 02" and "`.scratch/def-nearby-gray-disabled` 票 01 留下的那条路".

### Code smells (all judgement calls)

- **Duplicated Code**
  - The stored/absent tip sentences appear twice, identically: `renameTips.ts` (`RENAME_STORED_TIP`, `RENAME_ABSENT_TIP`) and `FeatureRename.vue` (`U_PROBLEM_TIP`). The same holds for `RENAME_UNRECORDED_TIP` and `DRAFT_ONLY_TIP`.
  - Inside `FeatureRename.vue`, the `empty` / `same` tips are repeated in two maps (lines 197-198 and 215-216).
  - In the store, `unrecordedRenameOff` and `unrecordedRenameProblem` repeat the same `view.value` / `draftTexts()` / `unlinkedStored` setup.
- **Primitive Obsession / Repeated Switches, `FeatureRename.vue`**: the props are an optional `fid` plus an optional `name`, with `props.fid ?? ''`, `fid!`, a placeholder `'empty'` value, and `!props.fid` checks repeated across about six computeds and `confirm`. `FeatureNameDef.vue` already builds the proper type (`{ fid } | { name }`), but it is flattened at the boundary.
- **Repeated Switches**: two different mappings from "why rename is off" to a tooltip. `FeatureNameDef.off` uses a ternary chain; `FeatureRename` uses `U_PROBLEM_TIP`.
- **Coupling to another component's internals**
  - `DefinitionPanel.vue` depends on the child's private class names: `t.closest('.fnd-row')` and `:deep(.fnd-row)` / `:deep(.feature-rename)`.
  - `BoxPanel.vue` `.fnd-key { flex: 0 0 76px; margin-right: 4px }` hard-codes the `76px` key column and the 8px gap from `.ann-kv` in `annotationPanel.css`.
- **Mysterious Name**: the prop `rename?: 'id' | 'name'` reads as a name, not as a mode for how to find the feature to rename. `unrecordedOff` gives no hint that it answers "why is the button disabled".
