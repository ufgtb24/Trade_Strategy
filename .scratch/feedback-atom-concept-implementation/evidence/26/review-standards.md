# 票 26 代码审查：标准轴

审查对象：`impl/26-add-only-on-sample-none` 相对分叉点 bc64df4a 的改动（提交 d8abb46…1cefc15）。由 code-review skill 派出的独立子代理完成，下面是它的报告原文，末尾是执行者的处理。

## 报告原文

整体守规矩，只有一处硬违规：同一条规则改了大半，`heads.py` 漏了一处旧说法。其余是判断题。

已核对、没问题的几项：
- 所有改动的悬停文字都是中英两版一起改的（`blockTitle`、`addTitle`、`PROBLEM_HINT.end`），英文版里的术语沿用词表第一名称（事件、主图）。
- 新增内容没有引用研究目录，也没出现词表 `_Avoid_` 里的词。确认、补认陈述、node 块、形状起止都查过。
- `path2_web/GLOSSARY.md` 是原行改写，手册里引的 `:132` 行号没有错位。
- e2e 文件头写「票 26」，和已有 e2e 写票号的惯例一致，不算违规。

### 硬违规

1. `path2_web/annotation/heads.py:282`（`hit_user_spans` 的 docstring）还留着旧意思：「补认说的是这次形状上还该有另一个,不是这个 hit 里这个 node 该怎么切,不算。」同一文件第 16 行、`match.py:23`、`headCuts.ts` 都已改成「这里该有一个」，唯独这里漏了；和词表新写的「补认也只有一种意思：这里该有一个」矛盾。违反项目 `CLAUDE.md`「文档只反映当前代码状态」与「编码规范 · 术语」。

### 判断题

2. `.claude/skills/annotation-round/references/line-heads.md:74` 改后写「补认只来自正样本」，但代码仍会显示、保留以前在反馈、band 上存下的补认；被删掉的「同一处已有事件、又补认一块，读成『还该有另一次』」正好是读这些旧记录的口径。建议补一句旧记录怎么读。
3. 重复代码：买点 node 的判断散在三处（`lineDraft.ts` 的 `addHead`、`addDatesHead`，以及 heads 里的 `buy ? null`）。可以并进 `addAllowed`。
4. 重复代码：`LinesEditor.vue` 里 `blockHint` 的 `!!h?.add && !!props.headOps` 和模板 `v-if="headOf(i, j)?.add && headOps"` 是同一个条件。
5. 名字表意不清：`host.addable`（这一处能新补一份）和 `addAllowed`（块上给不给 `add` 按钮）读起来都是「能补认」。
6. 开关型参数：`blockTitle(node, seen, from?, addable = false)` 末尾的布尔参数在调用处读不出意思。程度轻，可以接受。
7. 注释重复（轻微）：「补认只在正样本 none 块上新补」在 8 处注释里各写了一遍；`sampleNote.ts` 模块头第 17 行和第 91 行行内注释几乎一字不差，行内那句可以删。
8. spec 里写了改动历史，不算违规：旧 spec 一直沿用带日期的修订注记，属于决策记录。

## 执行者的处理（提交 357eec0）

- 1 改了：`heads.py` 那句改成「补认说的是这里该有一个(没买到的地方)」。
- 3 改了：买点 node 的判断并进一个函数（改名 `showsAdd`），`heads`、`addHead`、`addDatesHead` 只调它。
- 4 改了：编辑器里加 `addShown(h)`，块的悬停和模板都用它（模板另留 `headOps &&`，类型检查要靠它收窄）。
- 5 改了：宿主选项改名 `addOnNone`（这一处的 none 块能不能新补），块上给不给 `add` 的函数叫 `showsAdd`；`blockTitle` 的参数改名 `withAdd`。
- 7 改了：删掉 `sampleNote.ts` 的行内重复注释，其余各处的说明各管各的模块，留着。
- 2 没改：票面「文字与会话侧」逐字给定了这一条的改法（去掉那句、补「补认只来自正样本」）；真标注里一份切法记录都没有（调度会话 2026-12-05 查过），没有要按旧口径读的记录。
- 6 没改：只在一处调用，改成选项对象不值。
- 8 不用改。
