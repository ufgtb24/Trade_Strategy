# 票 07 审查：Standards 轴

范围：`git diff f194ae37...HEAD`（不含 `.test-suite-e2e`）。路径相对 `path2_web_ui/`。

## 违反成文规范

1. **[硬]** `e2e/notice-area.spec.ts:9` 写「(提示不再放在图上方)」，是开发历史。违反 CLAUDE.md「文档只反映当前代码状态，不写开发历史」；票 05 审查时已从测试里删过同类说法。改法：删掉括号。
2. **[硬]** `src/components/noticeLayout.ts:11-12` 写「另一个 pattern 有轮在走时的 other(…由流程导航填)」。现在没有任何地方产出 other，`NoticeDetail` 也没有对应分支，这句是把未实现的设计当现状写，违反同一条（「不写未实现的设计」）。留 other 的位置是票要求的，所以只改注释，写成「预留的 other 小块，眼下没有来源」。
3. **[中等把握]** `NoticeDetail.vue:35-36`、`52-53`、`85-86`：小块自己的下拉里，头一行把小块再写一遍（小块写 `conflict 3 ▾`，下拉头一行写 `conflict ×3`，同一个数还用了两种写法）。违反 ui-text-style「不重复界面上已显示的内容」。合成的 `notices N` 下拉里才需要这一行；可以只在合并时显示，或者统一成一种写法。

## 代码异味（都属判断题）

- **Duplicated Code**
  - `NoticeArea.vue:11` 与 `:15` 的 `:title` 表达式一模一样，而且 15 行的 `annotations` 分支永远走不到（状态小块没有下拉）。
  - `UndoRow.vue:221-234` 的 `rowDesc` 把模板里的整行文字重拼了一遍（`box/boxes`、`annotated cut kept`、merge 格式），改一处就得记着改另一处。
  - `NoticeArea.vue:172-178` 的 `apply()` 重写了模板 `:4-5` 绑定的四个 `data-*`。
  - `.key/.val/.ok/.biz` 这几条样式在 `NoticeDetail.vue:186-189` 和 `UndoRow.vue:248-251` 里逐字重复。
- **Repeated Switches / Shotgun Surgery**：每种小块的信息散在七处：`CHIP_KEY`、`CHIP_ORDER`、`NOTICE_CLASS`（noticeLayout）、`TID`（NoticeArea）、`chipTip` 的 switch（noticeTips）、`noticeChips` 的 if 链，以及 `NoticeDetail` 的 v-if 链。票 08 填 other 时这些都要动。建议并成一张按种类索引的表。
- **Speculative Generality**
  - `pointerHeld.ts:301` 导出的 `pointerHeld()` 没有调用方。
  - `sortChips` 的导出也没有外部调用方，而且 `noticeChips` 和 `fitNotices` 各排了一次序。
  - `NoticeFit.chips` 只有测试读；组件一直渲染全部小块，靠样式藏起。
  - `MergedChip.count` 恒等于 `chips.length`。
- **Mysterious Name**
  - `UndoParts.kind` 是布尔值（种类词露不露），名字却像名词。它在 `NoticeArea.vue:5` 写成 `data-kind="true/false"`，而 `UndoRow.vue:6` 的 `data-kind` 放的是删掉的东西是哪种，同名不同义。建议改成 `kindShown`。
  - `NoticeArea.vue:110` 的 `fitNotices(chips, 1)`、`:152` 的 `keyOf('save')` 是魔法值。
  - 导出的 `SAVE_TIP` 和 FeedbackPanel、DefinitionPanel 里各自的局部 `SAVE_TIP` 重名。
- **死结构**：`ChartArea.vue:130` 的网格仍是四行，其中第 1、3 行永远是空的，只靠 `:3`、`:9`、`:126` 的「空着(…在页头的通知区)」注释撑着，注释本身也带搬迁痕迹。建议收成两行、重新编号。

## 已核对、不报

- `dormant-banner` 这个 testid（票 D6 要求不变）。
- `+` 行里的 `.scratch/…spec.md`（原有文字，这次只换了组件名）。
- 原样搬过来的悬停文字。
- 「never scanned」（已有先例，按普通动词处理）。
- 配色：没有靠色相区分的地方，紧急程度靠加粗与框宽表达，符合 color-vision。
- 点不了的按钮变灰由 App.vue 全局的 `button:disabled` 管。
