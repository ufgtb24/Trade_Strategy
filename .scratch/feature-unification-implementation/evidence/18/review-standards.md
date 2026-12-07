# 票 18 Standards 轴审查（61a7e41...HEAD）

## 违反成文规范

- **`path2_web_ui/src/components/BoxPanel.vue:186` `NOTE_MARKS_TIP`（偏硬）**：中文版写的是「和特征名一样的字」，英文版却写成 "the words equal to the name of a 特征"。依据是 `.claude/rules/ui-tip-bilingual.md` 翻译规则第 1 条：术语中英两版都写词条第一名称，这里对应的词条是特征名，见 `path2/GLOSSARY.md:137`；已有写法可参考 `LinesEditor.vue` 的 `TO_TEXT_AUTO_HINT`，写作 "(a 特征名)"。下面紧挨着的 `noteFeatTip` 两版都是「特征 X 的名字」，前后对得上，没有问题。
- **`path2_web_ui/src/annotate/exits.ts:133` `exitsToggled`（轻微）**：docstring 给 `text` 和 `seg` 写了 `@param`，漏了 `items`。依据是 CLAUDE.md「编码规范 · Docstrings」：函数要说明参数。

没发现问题的几项：
- 配色：线、横线、悬停框全是 `--ink` 黑，只靠线型区分，符合 color-vision。
- 用户文字：用 `ann-biz`（正常字体、浅灰底），符合 ui-text-style。
- 悬停说明：全部写成 `bi()` 并经 `tipText`，同一句英文的中文译法和 `LinesEditor` / `AtomPeek` 已有的一致。
- 改动文件里 grep `docs/research` 为空。
- `featureDigestOf.py` 由测试调起，用 `sys.argv` 取参数合规。

## 判断题（基线坏味道）

- **重复代码**：`annotate/textMentions.ts:28` 的 `textSegs`，和 `annotate/atomPeek.ts` 里 `peekLineSegs` 的循环几乎一样：都是 `utf16Offsets`、`byId`、`plain()` 闭包、`mentions` 循环，再算 `defined`。这次已经把退出那半抽成了 `exitsToggled`，切段这半却又复制了一份。`TextSeg`（第 23 行）和 `PeekSeg`（`atomPeek.ts:220`）也是同一种形状。
- **重复代码（CSS）**：`annotationPanel.css:34-37` 的 `.ann-feat` / `.ann-exit`，和 `AtomPeek.vue` 的 `.peek-feat` / `.peek-exit`、`LinesEditor.vue` 的 `.ln-feat` / `.ln-exit` 逐条相同，成了第三份。共用样式放进了公共文件，旧的两份却没有并过来。
- **基本类型偏执**：`exits.ts:134` 写的是 `seg: { kind: string; s: number; e: number }`，丢了 `kind` 的联合类型，全靠 `seg.kind === 'exit'` 这个字面串判断；传进 `'text'` 也会被当成引用去退出。
- **中间人 / 接口不对称**：`definitionExitsToggled`（`textMentions.ts:64`）和 `blindExitsToggled`（`atomPeek.ts:264`）都只剩一行转手。store 的两个入口也不对称：`setBlindExits(id, exits)` 收算好的清单，`toggleDefinitionExit(fid, seg)`（`stores/annotation.ts:1250`）收点的那一段、在 store 里自己算。
- **依赖私有函数**：`e2e/featureDigestOf.py:22` 用 `from path2_web.annotation.revision import _digest_features` 导入了下划线开头的私有函数；别的 e2e 辅助脚本都没有这样做，这个函数一改名，这里会悄悄失效。
- **重复显示（最多算一条）**：`BoxPanel.vue:113` 在输入框下面把整句 note 又显示了一遍，和 ui-text-style「不重复界面上已显示的内容」有些冲突。不过这条规则管的是固定文字，票上也写明允许这种做法，并且留给人审；这里只记一笔。
