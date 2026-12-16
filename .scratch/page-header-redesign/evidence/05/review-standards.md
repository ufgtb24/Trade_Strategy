# 票 05 代码审查：规范轴（code-review skill，固定点 0c030443，审到 5a2ca2aa）

审查员报告原文（路径相对 path2_web_ui/）：

**硬违规（成文规范）**

1. `src/stores/popovers.ts` 模块说明写了还不存在的使用方：「图头的显示设置、页头的流程面板与通知的下拉都照这一套开关」「同一类有好几个下拉时(各种通知各一个)」，passThrough 的说明「自己弹出来、不是用户点开的下拉」。只有 DisplaySettings.vue 用它。违反 CLAUDE.md「文档只反映当前代码状态…不写未实现的设计」。机制和 passThrough 本身没问题，只是措辞。
2. 测试里写开发历史（同一条）：`tests/components/ChartArea.panels.spec.ts:3`「图上方不再有深色副图控件条」；`e2e/display-popover.spec.ts:8`「取代图上方的深色副图控件条」，`:72` 的 describe、`:82` 的标题「没有深色条」；`tests/components/scan-tier.spec.ts:104` 残留 `// 深色条里不再有`（不在改动行内，条已不存在，注释过时）。
3. `NODES_KEY_TIP` 一个词两种说法（ui-tip-bilingual 第 1 条）：英文 "clicking a node"，中文「点节点」。`node` 是第一名称（`path2/GLOSSARY.md:76`），中文应写「点 node」。
4. `BAND_ZOOM_TIP` 翻译了界面上显示的按键（第 2 条）：界面上写 `Shift+wheel`，中文悬停写「Shift+滚轮」。
5. 灰字给了不是控件的东西（`DisplaySettings.vue` 的 `.key.off`、`.kbd.off`）：字段名和按键提示变灰。ui-text-style.md 只许空态与点不了的按钮用灰。
6. 可能：`LEVEL_KEY_TIP` 冒号前写「显示档位」而不是界面上的 `level`（第 2 条「标签: 解释」冒号前照写）。边界情况：显示档位是 level 词条的第一名称。

**判断题（坏味道）**

- 重复 / 重复分支：右栏收起在 `ChartArea.onRightToggle` 与 `columnKeys.ts` 各写一份 if/else，可做成 panels 的一个动作。
- 重复：`peaksKey.ts` 与 `columnKeys.ts` 的修饰键判断一模一样，可进 keyGuard.ts。
- 重复：`.zoom-btn` 的样式与占位的 `−` `+` `↺` 抄了 KlineChart.vue 的 `.band-zoom-btn`。
- 重复分支：模板里 `appRows ? X_TIP : APP_ONLY_TIP` 出现 8 次，`{ off: !appRows }` 7 次。
- 重复（测试）：六个单测文件 12 处内联点开 display；e2e 有共用的 displayPopover.ts，单测没有。
- 名字不清：`appRows` 是「这种看法画 app 的输出」的布尔；`.pk` 放 peaks 摘要却撞了词表的 pk；`.dsum` 看不懂。

**查过没问题**：注释中文；改动行里没有 docs/research、票号、D 编号；颜色只有黑和灰，没有色相；「看法」「作答面板」「档位」改动前代码里已在用；hide 译收起已有先例；英文测试名仓库里已有。
