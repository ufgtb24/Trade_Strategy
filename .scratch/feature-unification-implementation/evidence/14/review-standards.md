# 票 14 代码审查：规范

审 d29ad28...HEAD（HEAD 为 2aa463f）。

**(a) 成文规范**
1. LinesEditor.vue 三条 `LOCATE_*` 悬停：「on the sidebar's feedback page」「在侧栏 feedback 页」。违 ui-tip-bilingual.md 翻译规则 1：应写词表第一名称「标注侧栏」（path2_web/GLOSSARY.md:61；ChartArea.vue:86 已这样写）。是旧措辞，本票重写这三句时没改。
2. .scratch 两份 spec 新增「12-07 改成按特征」「（12-07 改）」。违 CLAUDE.md「文档只反映当前代码状态，不写开发历史」；沿用了文件里已有的「12-06 加」，属轻。

**(b) 坏味道（判断）**
- Duplicated Code：e2e/feature-peek.spec.ts 照抄 feedback-atom-peek.spec.ts 的 `MAPPING`、`waitChart`、`putFixture`、`seed` 等约 20 个助手（逐字相同），宜收进 annotateHelpers.ts。
- Duplicated Code：annotate/atomPeek.ts 的 `peekRefsOf` 与 feedback.ts 的 `groupRefsOf` 函数体都是 `({ features: r?.state.features ?? [], history: r?.name_history?.by_name })`；`noteLines` 重复 exits.ts `recordMentionLines` 里按换行拆 note。
- Duplicated Code：LinesEditor.vue 的 `curRef` 与 `curTarget` 各拼一遍「主动引用 + 自动匹配」跨度再 `spanAt`；FeedbackPanel.vue、SamplePanel.vue 各写一份 `places = { count, open }`，只差 selfId 来源。
- Mysterious Name：`curRef` 的 Ref 与同文件、同 store 的 `refs`（特征清单 + 名字历史）撞名；库内「引用」一贯叫 mention。
- Speculative Generality：`mentionsFeature` 导出只供测试用。

其余文件（escLayers、hints、各 store、词表、manual、单测）未见问题；atom 命名留给票 19，不计。
