# 票 10 规范审查（`git diff 8344357...HEAD`）

## 违反成文规范（硬）

1. **悬停用了本 diff 自己退役的「原子」**。依据：`ui-tip-bilingual.md` 规则 1，以及 CLAUDE.md「术语」。本 diff 在 `path2/GLOSSARY.md` 特征词条的 _Avoid_ 里加了「原子、atom —— 已退役」；spec D10 规定，说原话里那一处时改用「引用」。
   - `AnnotationNotices.vue:153` `SAME_NAME_TIP` 是整条新写的："a 原子 you marked" /「你标的原子」。
   - `TO_TEXT_TIP` 新增的中文半句（:149）、`TO_TEXT_UNDO_TIP`（:162）："make it a 原子 again"。
   - 可权衡之处：这条提示讲的是旧版标下的东西，而且票 19 会统一清扫「原子」。
2. **英文版把词表外的「原话」写成了中文**。依据：规则 7（词表外的词按普通词翻）；以前的英文悬停一律写 "your (own) words"。
   - `FeaturesPanel.vue:91`："in 原话"。
   - `FeedbackPage.vue:362`："in 原话"。
3. **页签名没照界面写**。依据：规则 2。`FeedbackPage.vue:372/375` 写的是 "The 特征 page" /「特征页」，但这个页签在界面上显示的是 `features`。

## 判断项

4. 「主动引用」「引用」在英文版里保留中文，「自动匹配」却译成了 auto-match（新增 12 行）。同一词条里的几种状态待遇不一样；而词表 `path2_web/GLOSSARY.md:109` 的英文行写的是 "自动匹配"，D10 也要求两版都写中文术语。
5. 悬停里写了票号和还没做的设计。
   - `FeaturesPanel.vue:91` 写了 "(ticket 16)"，`FeedbackPage.vue:362` 写了 "(ticket 15)"。
   - manual.md 写了「要等特征改名做好…再开」。
   - 这碰到 CLAUDE.md「不写未实现的设计」，但票 10 明文要求写这句，所以不算硬违。
6. 注释里有开发史措辞：`FeedbackPage.vue:184`「它原来那一行…代码还在,没有入口」。

## 坏味道（均为判断）

- **Duplicated Code**
  - `AUTO_MATCH_OFF_TIP` 在 `FeaturesPanel.vue:98` 和 `FeedbackPage.vue:367` 逐字重复。
  - `featureRecords.ts` 里 `markedWords`（:55）和 `markedPlaces`（:136）走的是同一套流程（recordMentionLines → mentions → 只留 marked）。
  - 测试辅助函数 `noteOf` / `fb` 在两份 `*.feature-records.spec.ts` 里各写了一遍。
- **Speculative Generality**
  - `setAutoMatch(fid, on)`（`stores/annotation.ts:972`）的所有调用方都传 `true`。
  - rename 那一整套没有入口的 UI 还留着：`askRename`（:332）、改字那一行、`RENAME_TO_TIP`。
- **Mysterious Name**
  - `stores/annotation.ts:949` 写了 `const places = toTextRecord(...)`，后面接着用 `places.places`。
  - `LinesEditor.vue:358/360` 的 `ATOM_WHAT` / `ATOM_HINT` 现在讲的已经是主动引用。
  - `FeedbackPage.vue:304` 的 `offOf` 看名字猜不出用途。
- **Divergent Change（轻）**：`stores/annotation.ts` 这次为三件互不相关的事一起改：补建时预留序号、自动匹配开关、升级同名提示。

## 不报

- 新增行里没有 `docs/research` 引用。
- 词表行号（如 :113→114）逐条核过，都指对了。这种连带改动是仓库规定要求的，所以不按 Shotgun Surgery 算。
- 代码注释里的 spec 节号 / D 编号有先例。
- 两份 spec 里的日期改动标注沿用了 spec 原有的写法。
- 新加的固定文字是标识符风格，没有新增颜色。
