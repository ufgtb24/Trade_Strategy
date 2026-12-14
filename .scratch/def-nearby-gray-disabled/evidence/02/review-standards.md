# 票 02 规范审查（Standards）

范围：`d1a5ebb...HEAD`（04d4aa9、76729bd、76b6fbd、5291f52），只读，未改源码。

## 有成文规则的问题

1. **灰着的按钮悬停没写原因（硬，按钮本身是旧缺口）**：`KlineChart.vue` 副图缩放的 −、+、↺ 三个按钮，这次把它们的灰样子并进了 `App.vue` 的统一样子（删了 `.band-zoom-btn:disabled`），但灰着时悬停仍只写动作。本票自己的证据 `disabled-sweep.json` 里，`band-zoom-reset` 灰着、悬停是 `reset to 2.0×`。`WorkingCopyDrawer.vue` 的 save as 也一样，灰着时悬停是 `T.saveAs`。这违反 `~/.claude/rules/ui-text-style.md`「此刻点不了的按钮……悬停仍说明原因」。本次在 `manual.md` 新写的「此刻点不了的按钮……悬停写为什么点不了」把这说成全界面都成立，和代码对不上（CLAUDE.md 注「文档只反映当前代码状态」）。

## 和规则相关的判断题

2. `BoxPanel.vue` 的 `USE_NAME_OFF_TIP`、`ADD_ATTR_OFF_TIP`（「type a name in the box first / 先在框里打一个名字」）：这个面板里 box、框处处指标注的框（如「这个框标的特征」），这里却指输入框，读的人会以为要往图上的框里写。本次文档自己用的就是「输入框」，建议悬停也改成 input、输入框。
3. `ScanConfigDialog.vue` 的 `START_OFF_TIP.filter`（「see the red line above / 见上面的红字」）：靠颜色名指位置，而 `color-vision.md` 写明用户不靠色相分颜色；英文说「行」、中文说「字」，两版也不一致。
4. `App.vue` 新注释「灰也不拿去表示别的状态」：同一段变量说明里写着 `--ink-off` 也用于没选上的状态，两句互相矛盾。另外，入库代码引用了仓库外的私有路径 `~/.claude/rules/...`。

## 坏味道（都是判断题）

5. Duplicated Code：`biJoin([bi('cannot save yet: ', '还存不了：'), …])` 在 CutPanel、FeedbackPanel、SamplePanel 各写了一遍，可以放进三者已在共用的 `feedbackPanel.ts`。
6. Duplicated Code：ScanResultDialog 三个按钮各写一遍 `selected.size !== 1 ? ONE_ONLY_TIP : null`。KlineChart 的「复制 driver 脚本」在两个分支里本来就整段相同，这次又各加了一份同样的 `:disabled`/`:title`。BoxPanel、LinesEditor 也把同一个条件在灰和悬停两处各写一次。ScanConfigDialog 的 `startOff`（一个 computed 同时管灰和悬停原因）更好，可以照它统一。
7. Duplicated Code：「点不了」的样子在 `annotationPanel.css` 的 `.ann-chip.crosses`（灰字、`--line` 边）又手抄了一份，TopBar 的 `.chk.off` 也是。以后改统一样子，得记着改三处。
8. Mysterious Name（小）：LinesEditor 的 `emptyLine` 存的是下标，却只拿来判 `>= 0`，改成布尔值的 `hasEmptyLine` 更直白。

## 查过、不算问题

- 代码里引用 `.scratch/.../spec.md` 是现有惯例，不是 `docs/research`。
- `spec.md` 的「12-08 加」沿用了该文件的写法。
- 悬停的双语格式由测试强制。
- 证据里不带提交号：那属于完成记录，审查之后再写。
