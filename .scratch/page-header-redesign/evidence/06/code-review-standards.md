# 票 06 规范审查（Standards）

范围：`git diff 73db75d5...HEAD`，不含 png 与 `.test-suite-e2e` 生成行。

## 硬违规

**1. `TITLE_TIP` 的术语没用词表第一名称**：`path2_web_ui/src/components/TopologyWindow.vue:54-56`。依据是 `.claude/rules/ui-tip-bilingual.md` 翻译规则 1（中英两版都写第一名称）和规则 5（同一说法照已有译法写）。
- 中文版「点节点切显隐 · 双击节点拉诊断 · … · 悬停节点看类级阈值」里，「节点」出现三次。`node` 的第一名称就是 `node`（`path2/GLOSSARY.md:76`），已有译法也写 node：`DisplaySettings.vue:125`「在拓扑面板里点 node 改的是同一个开关」。应改成「点 node 切显隐 …」。
- 英文版 "click an edge label" 用了 edge，但第一名称是「边」（`path2/GLOSSARY.md:86`），已有写法是 `DetailSidebar.vue:239` "each 边 holds"。应改成 "click a 边 label"。
- 这一条只管悬停说明。注释和 docstring 里写「节点」不算违规，词表正文自己也写「点节点切显隐」（`path2_web/GLOSSARY.md:56`）。
- 把握较低的一处："its diagnosis"/「拉诊断」对应 `node 诊断`（`path2/GLOSSARY.md:99`）。照规则 1 应两版都写 `node 诊断`，但仓里没有先例，算判断题。

## 判断题（坏味道）

**2. 注释写了开发历史，还留着一行空的 grid**：`ChartArea.vue:126`「(第 2 行空着,高 0:拓扑面板已改成浮窗 TopologyWindow,不占行)」，`:131` `grid-template-rows: auto auto auto 1fr` 仍是四行。CLAUDE.md「文档只反映当前代码状态，不写开发历史」原本是对文档说的，所以不算硬违规。建议把空着的那一行收掉、注释只写现状。

**3. 留下没人接的 emit（Speculative Generality / 死代码）**：`TopologyControl.vue:42-43,97` 的 `emit('hover-node', …)`。它唯一的接收方是 ChartArea 里那个空的 `onHoverNode`，这次删掉了；`TopologyWindow` 挂 `<TopologyControl />` 时也没接它。（`.hint` 样式还在被 75、76、80 行用，不算残留。）

**4. Duplicated Code**
- `e2e/topology-window.spec.ts:45` 的 `openAnnotate` 和 `display-popover.spec.ts:46` 的逐行相同；`enterLinked` 只差末尾两三行。这个 spec 已经从共用的 `./displayPopover` 引了 `openDisplay`/`closeDisplay`，这两个函数也该收进去。`putFixture`、`viewOf` 各 spec 各抄一份是现有惯例（39 处），不计。
- `tests/components/TopologyWindow.spec.ts:19` 的 PointerEvent polyfill 是第三份，前两份在 `components.floating-panel.spec.ts` 和 `components.resizable-divider.spec.ts`。
- `RESIZE_TIP`（`TopologyWindow.vue:58`）和右下角三角把手的 CSS（`:133-137`）照抄了 `AtomPeek.vue:229、309-311`。

**5. Feature Envy，轻微**：`TopologyWindow.vue:73` 的 `document.querySelector('.kline-wrap-v2 .main-chart')` 直接伸进 KlineChart 的 DOM。不过 `AtomPeek.vue:120` 也这样做（取 `.sub-outer`），属于沿用现有做法。

## 查过、没问题的
- 界面文字：窗头 `topology` 和 `×` 是等宽黑字；原来的说明行挪进了悬停提示，符合 `ui-text-style.md`。
- 配色：没有新加的有色文字或色块。
- `docs/research`：diff 里 grep 结果为空。
- 后端、走势语义：没碰；前端没有为具体事件类型写分支。
