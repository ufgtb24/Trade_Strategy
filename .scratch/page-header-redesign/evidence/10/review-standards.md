# 票 10 规范审查（code-review 的 Standards 子代理，审 722aee40...d0ae3727）

**(a) 违反成文规范**

1. **硬违规：注释写了开发历史。** 依据是 CLAUDE.md「文档只反映当前代码状态，不写开发历史」。命中三处：
   - `path2_web_ui/src/components/headerFit.ts` 第 23–24 行：「不超过改版前的 71（页头 31 + 留白 40）…不比改版前矮」
   - `path2_web_ui/e2e/header-heights.spec.ts` 第 11 行「改版前是 71」、第 169 行「不比改版前的 71 多」

   `≤ 71` 这个断言可以留，注释改成写现在的上限。
2. **名字重了（判断题，有成文依据）。** 依据是 `GLOSSARY-MAP.md`「命名规则」第 2 条「一个名字只占一格」。
   - 词表里「显示档位 / level」已经有主，`view.level` 用的就是它。
   - 新加的 `data-level`、`level`、`chartHeaderLevel`、`CHART_LEVEL_MIN`、「第几档」，指的却是图头压到第几档。
   - headerFit.ts 第 16–21 行同一段里，「档位」两种意思都出现了：「截档位、nodes」和「分四档」。「第 1 步」也指了两件事：截 display 摘要，和收 app 名。

**(b) 坏味道（都是判断题）**

- **Speculative Generality**：`CHART_TWO_ROWS` 导出了却没人用，样式和测试都直接写 3。
- **Duplicated Code**：header-heights.spec.ts 里的 `putNotices`、`waitChart`、`openAnnotate`，和 notice-area.spec.ts 里的同名或同用途函数逐字重复，可以收进已有的 `e2e/noticeArea.ts`。
- **Shotgun Surgery（轻）**：「第几档藏什么」散在三处（CSS 选择器、`keysHidden` 的 `>= 2`、e2e 里按字符串比较的 `lv < '2'`）。四个高度 27/51/32/61 散在两个组件、注释和测试里。
- **小处**：`useWidthLevel` 的 docstring 写「按最宽的那一档（0）」，但页头传进去的是 1。

悬停说明中英两版、翻译规则、配色、引用研究目录这几条已查过，没有违反。
