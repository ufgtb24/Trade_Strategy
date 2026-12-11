# 票 05 代码审查 · Standards 轴

审查范围：`git diff 0ee44071...bbfd93d6/ae845560`（code-review skill 派出的子代理，看不到执行过程）。原文照录。

**结论：没有硬违规，只有四条判断题。**

**（a）对照成文标准，没有硬违规**
- `.test-suite-e2e` 只删了手写区里那条已知失败登记，生成区的 `cmd:e2e-annotate-rally-random` 没动，符合文件头「生成部分别手改」。
- 新加的注释和 docstring 都是中文。`measureRowH` 的 docstring 写清了用途、为什么量第二行、量出 0 时怎么办，符合 CLAUDE.md「编码规范」。
- 新的单元测试放在 `tests/components/`，和已有的 `SidebarResultList.multi.spec.ts` 同一目录。
- 这次没有改悬停说明，`ui-tip-bilingual.md` 管不到。也没有为旧扫描文件写兼容代码，`scan-file-no-backcompat.md` 同样不涉及。

**（b）坏味道，都是判断题**
1. **可能是 Duplicated Code。** 测试里的 `isDataRow`（排除 `.vpad`、`.preview-row`）和组件 `measureRowH` 里的 `'tr:not(.vpad):not(.preview-row)'` 是同一个「数据行」定义，写在两处。组件以后再加一种非数据行时，测试里的假排版会悄悄对不上。
2. **轻微的命名问题。** 测试常量叫 `ROW_H = 27`，和组件刚退役的 `ROW_H` 同名、但不是同一个意思，读的人容易以为是组件常量的镜像。
3. **术语漂移（不算硬违规）。** 测试标题、文件头和组件注释写的是「扫描列表」，`path2_web/GLOSSARY.md:12` 的说法是「扫描结果列表」。它不在 `_Avoid_` 里，所以只是建议。
4. **产品代码提到了测试环境。** `SidebarResultList.vue` 第 334 行的注释写着「（还没有数据行、jsdom）」，`jsdom` 是单元测试的运行环境。建议删掉。

## 处理
- 1 不改：测试里的假排版是照真实浏览器独立建模的，故意不从组件取选择器；组件多一种非数据行时，假排版本来就该跟着按浏览器的样子改。
- 2 改：测试常量改名 `REAL_ROW_H`、`REAL_ROW_H_AFTER_PAD`。
- 3 改：测试文件头改「扫描结果列表」；组件注释里没有这个词。e2e 用例标题是原有的，不动。
- 4 改：删掉「jsdom」。
