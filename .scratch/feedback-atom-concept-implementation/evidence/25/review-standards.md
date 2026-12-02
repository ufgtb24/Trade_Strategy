# 票 25 代码审查：编码规范轴

审查对象：`git diff 90850853...01f6980c`（impl/25-drop-set-definition 相对 annotation-path2 分叉点），code-review skill（mattpocock-skills 1.3.1）派出的独立子代理。规范来源：项目 CLAUDE.md（编码规范、工作原则）、`.claude/rules/`，加 skill 自带的坏味道基线。

## 子代理报告（原文略整理）

这次改动本身没有违反任何成文规范，也看不出 Fowler 列的那些坏味道。只有一处删了函数后留下的旧注释，它在 diff 之外、是之前就有的，建议另行处理。

**path2_web_ui/src/stores/annotation.ts**
- 删除 `setDefinition` 的那一处：「── 词表 ──」分节下还有 `renameFeature`、`previewMerge`、`applyMerge`、`unmerge`，没有变成空标题。它用到的 `baseOf`、`featureValue` 在别处仍有调用，没有留下没人用的 import。
- 返回对象那一处：只是去掉一项，没有别的问题。
- `git grep setDefinition`（排除 `.scratch`、`docs/research`）结果为空。

**path2_web_ui/tests/stores.annotation.spec.ts**
- 只删了一例。文件头注释本来就没提定义这条行为，不用改；`base()` 里的数据其他用例还在用。
- 改定义仍有测试兜着：`tests/components.definition-field.spec.ts` 会检查定义格送出的那一批写入。

**需要另行处理的一处（diff 之外，之前就有）**
- `path2_web_ui/src/components/BoxPanel.vue:120` 的文件说明还写着：「定义:这个词还没有定义时留一格写,写下就不再改(意思变了另起一个词)」。现在这个组件实际挂的是 `DefinitionField`，走的是随时能改的 `editDefinition`，这句话和现行行为正好相反。违反项目 CLAUDE.md「文档只反映当前代码状态」与「编码规范·Docstrings」；票 25 的目的是「免得以后读代码的会话以为定义定下就不能改」，这行注释恰好会造成这个误读。

**坏味道基线：** 没有。

## 执行者处理

- 照「规范违反：修掉」改了这处，并顺带 grep 出同样过时的 `path2_web_ui/src/components/FeaturesPanel.vue:53`「定义:还空着时留一格写,写下就不再改。」一并改：两处都改成「还空着时留一格写,写下后点 ✎ 随时能改」并指向 `DefinitionField.vue`。只改文件头注释，不动行为。
