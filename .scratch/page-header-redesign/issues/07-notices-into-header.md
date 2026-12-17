# 提示条搬进页头的通知区

Status: ready-for-agent
Progress: done
Claimed: 2026-12-16 parallel-tickets ticket-07 @ worktree impl/07-notices-into-header
Blocked by: 03, 05

本文件中所有项目内路径均相对 repo root。

## Purpose

来了提示，K 线图不再被往下挤：提示按「要不要用户动手」分四类放进页头的通知区，被拒的最急、会自己展开，撤销那一行一直摊开、位置不变。

## Source

- spec `.scratch/page-header-redesign/spec.md`：「用户定下的」第 7 条（全部，含休眠草稿条、在哪几块显示、为什么放页头）；第 1 条页头里的通知区与撤销那一行的位置；第 8 条「休眠草稿条」一行；「约束」的「页头」压法第 1、2 步、「不打断作答面板」表中通知区与撤销那一行两行、「`Esc`」、界面文字与配色；「验收」前端单元测试「通知分类与合并」、页面测试中通知相关项。
- 示意稿：`docs/research/2026-12-16_page-layout-redesign/repro/mockup.html`。
- 现有代码：`path2_web_ui/src/components/AnnotationNotices.vue`（九种提示与撤销那一行的保留规矩）、`DormantDraftBanner.vue`、`ChartArea.vue`（`.notices-row` 与 toast）、票 05 建的三种弹层共用开关规矩。

## Inherited Direction

- **四类与放法照 spec 第 7 条的表**：被拒（`save rejected`，小块加粗框 `save rejected N ▾`，一出来自动展开原因的下拉，点外面收回成小块，小块留到点 `ok`）；一直成立的状态（标注读不到、数据指纹不符，小块、不带 `ok`、悬停写原因、条件消失自己走）；看一眼点掉的清单（`conflict`、`same_name`、`url`，小块只写种类和条数，点开下拉里有明细和 `ok`）；撤销那一行（摊开一行，固定在通知区最右、tip 左边）。
- **撤销那一行永远不收进下拉，也不做成几秒就消失的浮出提示**。理由：它是这几种操作唯一的撤销入口，又没有时限；自动消失等于删掉一种能力，收进下拉撤一次要多点一下、位置还会随别的通知变。保留规矩同现在：留到撤、点 `ok`、做下一次同类动作或刷新。
- **`save rejected` 自动展开时**：不抢键盘焦点（用户可能正在 note 或作答面板里打字）；正在拖框、拖反馈的竖带时不弹，松手再展开；点外面收回成小块时这一下点击照常落到下面，不被吃掉。
- **紧急程度不靠颜色**（用户色盲，红黄分不清）：被拒加粗边框且会自己展开；其余小块普通黑边框；撤销那一行不带框，前面一道竖线和小块隔开。
- **照旧的**：toast 仍浮在底部正中；挂在控件旁的小状态（random 正在取、`not_found`、app 的 `loading`、peaks 的 `loading`）不搬。
- **休眠草稿条**缩成扫描块通知区的 `dormant_drafts N ▾`，下拉里逐个 `restore` / `discard`；原来黄底中文的样子不合界面规则，一并改掉。
- **在哪几块显示**：标注的通知在标注块三种看法下都显示（现在 app 下不显示，这是用户已认可的改变）；扫描块只显示扫描的通知；切回标注块，没点掉的还在。
- **页头宽度不够时依次压**：① 小块（被拒、状态、清单，以及票 08 要加的 `other`）合成一个 `notices N ▾`，下拉里全列；被拒那块在里面时合成的这块照样自己展开；② 撤销那一行截短说明，先截名字，最后连种类词也收进悬停；`undo` `ok` 永远露在外面、位置不变。高度只看宽度、不看来了几条通知（理由：用着用着 K 线不会跳）。整条折两行由票 10 做。
- **不打断作答面板**：小块、它们的下拉、下拉里的 `ok` 不关；撤销那一行的 `undo` `ok` 照现在（to text / rename / to current 的不关，deleted、merge 的关）。
- **通知下拉接入票 05 的弹层共用规矩**：一个时刻一个、`Esc` 先关它。
- 界面文字、悬停两版照 spec「约束」；新起的名字照 `GLOSSARY-MAP.md`「命名规则」、不进词表（D8）。D6：`data-testid` 不变。

## What to build

- 页头通知区与撤销那一行；九种提示按四类放进去；图上方不再有提示条。
- 休眠草稿的 `dormant_drafts N ▾`（替掉票 05 留下的暂放行）。
- 分类与合并做成可单测的纯函数，留出 `other` 这一种小块的位置（票 08 填）。
- 页头宽度不够时的第 ①、② 步。

## Scope and exclusions

- 不改各种提示的产生条件、内容和撤销本身的行为，只改放在哪、长什么样。
- 不做 `other` 通知（08）、页头整条折两行与总高度验收（10）。

## Acceptance criteria

- [x] 前端单测：分类——九种提示各落进哪一类；合并——小块合成 `notices N` 时撤销那一行永不进合并块、被拒在里面时合成块标为自己展开；撤销那一行的截短次序（先名字、后种类词，`undo` `ok` 始终在）；中英两版各断言一次。
- [x] 页面测试：来了 `same_name`、`conflict`、`save rejected`、撤销那一行，K 线区上沿与高度不变（量 DOM）。
- [x] 页面测试：`save rejected` 出来时下拉自己展开、焦点留在原来的输入框里（在 note 里打字不断）；拖框时出现的等松手才展开；点外面收回成小块，这一下点击落到了下面的控件上；点 `ok` 后小块消失。
- [x] 页面测试：开着作答面板时点通知小块、开下拉、点下拉里的 `ok`，面板不关；下拉开着时按一下 `Esc` 只关下拉；开下拉会关掉开着的显示设置弹层。
- [x] 页面测试：app 下也能看到标注的通知；扫描块只看到扫描的通知，切回标注块没点掉的还在；`dormant_drafts N ▾` 里 `restore` / `discard` 能用。
- [x] 用到提示条、休眠草稿条的现有页面测试与前端单测改到新位置后通过。
- [x] `tip-text.coverage.spec.ts` 通过；完成记录列出本票新起的界面名字（D8）。
- [x] 前端单测、全量照实施票规则跑；合回前跑按改动挑出的页面测试。
- [x] 改动文件里 grep `docs/research` 为空。

## 完成记录

2026-12-17 ticket-07。合回提交 `0d938625`（`--no-ff` 合 `impl/07-notices-into-header`，分支尖 `1c767314`）。全量与挑出的页面测试跑在分支尖 `1c767314` 上（已合进票 06）。

**做成的样子**
- 图上方不再有提示条、休眠草稿条。页头中段与 `tip` 之间余下的宽度是通知区（`NoticeArea.vue`），内容靠右；它的宽度由页头余下的宽度定、高度定死，来了几条通知页头都不变高。
- 九种提示分四类（分类、合并、截法是纯函数 `components/noticeLayout.ts`）：
  - 被拒：`save rejected N ▾`，粗边框（加粗的部分画在框外、不占高度）加粗字，一来就自己展开原因的下拉；
  - 一直成立的状态：`annotations unavailable` / `load_failed`、`data_fingerprint mismatched`，普通黑框，没有下拉、不带 `ok`，悬停写原因；
  - 清单：`conflict N ▾`、`same_name N ▾`、`url 1 ▾`，点开下拉里是明细和 `ok`；
  - 撤销那一行（`UndoRow.vue`，由 `AnnotationNotices.vue` 改名拆出）：不带框，前面一道竖线，摊在通知区最右、`tip` 左边，保留规矩不变。
- 被拒自己展开：用 `pop.open`，不动键盘焦点；鼠标键按着时等松手再展开（`components/pointerHeld.ts`，window 捕获阶段记按下、松开、取消、失焦）；自己展开的，点外面收回时这一下落到下面（passThrough 只在自己展开时为真）。每份被拒只弹一次，切块回来不再弹。小块留到点 `ok`：之后的保存不再清掉它（见下「改了的共享机制」），拖框松手存下新框时被拒照样展开。
- 下拉照弹层共用规矩（`stores/popovers.ts`），key 为 `notice:<种类>` 与合成块的 `notice:merged`：一次一个、`Esc` 只关下拉、开下拉关掉显示设置；那种通知没了时下拉跟着关（免得之后点外面的一下被白吞）。小块、下拉、下拉里的 `ok` 挂 `data-feedback-keep`，点它们作答面板不关、也不夺焦点；撤销那一行的 `undo` `ok` 照旧（to text / rename / to current 的不关，deleted、merge 的关）。
- 页头宽度不够时依次压：① 小块合成 `notices N ▾`（N 是块数），下拉里逐节全列，被拒在里面时合成块同样粗框、自己展开；② 撤销那一行先把名字截成省略号（64px），再把名字和说明收进悬停，最后连种类词也收进悬停，`undo` `ok` 永远露着；收起了几段时，整行和 `undo`、`ok` 的悬停都先写整行说明。压到哪一步按实测宽度定：宽度或内容一变，从不压起一步步试（直接改通知区的 `data-*` 当场量，中间步骤不画出来）。
- 在哪几块显示：标注块三种看法都显示标注的通知和撤销那一行（app 下现在也显示）；扫描块只显示 `dormant_drafts N ▾`，下拉里逐个 `restore` / `discard`；黄底中文条去掉。通知状态都在 store 里，切回标注块没点掉的还在。

**行为说明与和票面字面不同的地方**
- 被拒的下拉只在自己展开时让点外面那一下落到下面；用户自己点开的，点外面照其余下拉吞掉。票 05 的说法是 passThrough「给不是用户点开、自己弹出来的弹层用」，审查也指出静态登记时用户点开后点外面会关掉作答面板。
- 小块自己的下拉不再写头一行（小块上已经写着）；合成的 `notices N` 下拉里每节的头一行同小块上的字（如 `conflict 1`，旧提示条写 `×1`）。示意稿 4(c) 合成下拉里列的是小块本身，这里改成就地展开各节明细：点小块再开第二个下拉会关掉合成的这个（一次一个），就地展开省一下，被拒那节默认就在。
- 下拉挂在小块下面、右沿对齐小块（同示意稿），在用户的宽度下会盖住图头最右的 `display` 按钮：下拉开着时要先 `Esc` 或点别处才点得到 `display`（规格要求的「开下拉会关掉显示设置」这一向照常）。
- `url` 的小块写 `url 1 ▾`（种类加条数，同别的清单）。
- 悬停里五处「图上方有 undo」（merge、rename confirm、features 页 delete、to current、all to text）改成「页头有 undo」（英文 `undo is in the page header`）。

**D6**：testid 不变：`notice-save`、`notice-annotations`、`notice-fingerprint`、`notice-conflict`、`notice-same-name`、`notice-url`（小块外层；状态小块就是它自己）、各 `*-ok`、`notice-save-reason`、`notice-same-name-row` / `-feature` / `-places`、撤销那一行的全部（`notice-undo*`、`notice-to-text*`、`notice-merge*`、`notice-cuts-kept`）、`dormant-banner`、`dormant-restore-<pid>`。新 testid：小块按钮 `<外层>-chip`、下拉里那一节 `<外层>-list`（自己的下拉和合成下拉里同名）、`notice-merged` / `-chip` / `-list`、`notice-area`、`dormant-discard-<pid>`、`dormant-draft`。去掉 `annotation-notices`。页面测试辅助 `e2e/noticeArea.ts` 的 `openNotice` 两种排法都认。

**新起的界面名字（D8，交票 10 汇总）**：通知区 `notices`、`dormant_drafts`、`restore`、`discard`。`other` 只在分类、先后、testid（`notice-other`）里占了位置，界面上还没有（票 08）。

**改了的共享机制**（核对过未开始的票 08、09、10，条文都仍成立，没改）
- `stores/annotation.ts` 的 `commit` 不再一开头清掉 `saveError`：被拒留到点 `ok`，之后的保存不清它，再被拒整份换成新的原因。原来每做一个动作就清，和票面「小块留到点 `ok`」、这个 store 自己的模块说明「一直显示到点 ok」都不合，而且会让拖框时来的被拒在松手存下新框时直接没了、展开不了。单测 `stores.annotation.spec.ts` 补了「之后的保存不清掉它」；全仓断言 `saveError` 为空的页面测试都在没被拒的流程上，照过。
- `TopBar.vue`：中段与 `tip` 之间的 `spacer` 换成 `NoticeArea`。
- `ChartArea.vue`：提示条、休眠草稿条两行去掉；合进票 06 后图上方三行都空了，网格收成一行（图那一列与右栏）。
- 新组件、模块：`NoticeArea.vue`、`NoticeDetail.vue`、`UndoRow.vue`（原 `AnnotationNotices.vue`）、`noticeLayout.ts`、`noticeTips.ts`、`pointerHeld.ts`；删 `DormantDraftBanner.vue`。
- 给票 08 接 `other`：`noticeLayout.ts` 的 `NoticeSnapshot` / `noticeChips` 加一项，`NoticeDetail.vue` 加一节，`noticeTips.ts` 的 `chipTip` 加一句；`other` 的小块上有浅灰底的名字，`chipLabel` 只出纯文字，小块的画法要另写。
- 页面测试清单 `.test-suite-e2e` 照代码重写（新 `notice-area` 单元）。

**测试**
- 前端单测：209 个文件 2950 条全过（含 `tip-text.coverage.spec.ts`）；`vue-tsc -b` 无错。
- 全量（`run_suite.py run`，`1c767314`）：ok=225，known=5，都是清单里已登记、与本票无关的旧失败。
- 按改动挑出的页面测试（同一提交，67 个单元）：66 ok，1 known（`miss-detection-walkthrough`，共用数据里没有 `datasets/pkls/`）。量 K 线区上沿与高度的 `notice-area`、`scan-tier`、`topology-window`、`display-popover` 都在合并后的代码上过了；`dev-ui-replication` 截图基线不用重拍。
- 新加：单测 `tests/components/noticeLayout.spec.ts`（分类、在哪块、合并、截短次序、悬停中英各一次）、`tests/components.notices-dormant.spec.ts`；页面测试 `e2e/notice-area.spec.ts`（5 例，对应验收各条；1640×850 下来了四种通知 K 线区上沿、高度与页头高度不变，1100 宽下合并加截短同样不变；按着鼠标平移、用 box 拖框时来了被拒，松手才展开）；`scan-tier.spec.ts` 加 `restore`、`discard`。改到新位置的旧测试：单测 `notices-same-name`、`notices-tips`（原 `annotation-notices-*`）、`delete-undo-hints`、`features-delete`、`feedback-page`、`feedback-page-rename`、`rename-with-drafts`、`feedback-clicks`、`components/scan-tier`；页面测试 `annotate-boxes`、`annotate-direct-links`、`feedback`、`feedback-featurize`。
- 截图：`evidence/07/notices-header-1640.png`（四种通知、被拒自己展开）、`notices-header-1100.png`（合成 `notices 3` 与截短的撤销那一行）、`notices-save-rejected.png`（作答面板开着时被拒展开、note 里接着打字）、`notices-app.png`。
- 改动文件里 grep `docs/research` 为空。

**审查**：两份报告在 `evidence/07/review-standards.md`、`review-spec.md`。

已改的：
- 压到底时整行说明也进 `undo`、`ok` 的悬停（原来只挂在行上，只剩两个按钮时几乎悬停不到）；
- 被拒下拉的 passThrough 只在自己展开时为真；
- 小块自己的下拉不重复头一行，合成下拉里头一行的写法同小块；
- 去掉没人用的 `pointerHeld()`、`NoticeFit.chips`、`MergedChip.count`，`sortChips` 不导出；
- `UndoParts` 的 `details` / `kind` 改名 `detailsShown` / `kindShown`，通知区上的 `data-*` 改成 `data-undo-*`（原 `data-kind` 和撤销那一行的 `data-kind` 撞名）；
- `MERGE_LEVEL`、`SAVE_KEY` 取代魔法值；导出的 `SAVE_TIP` 改名 `SAVE_REJECTED_TIP`；
- 状态小块以外的小块悬停去掉走不到的分支；
- 注释去掉开发史和「由流程导航填」这种未实现的说法；
- 页面测试补「用户点开的被拒、点外面被吞」和「合并着时被拒自己展开」；
- 被拒留到点 `ok`（审查指出拖框时的被拒松手就被下一次保存清掉、展开不了），见「改了的共享机制」。

没改的坏味道及理由：
- `UndoRow` 的 `rowDesc` 与模板各写一遍整行文字：模板要逐段分类名（截短靠它），悬停要一整句纯文字，从 DOM 取字又会把收起的段落漏掉，两处就地写更直白。
- `refit` 里直接写 `data-*`、模板也绑同一组：试的时候要当场量、不能等 Vue 重绘，模板那份管初次渲染和单元测试；两边都走 `fitNotices`，不会写出不同的值。
- 每种小块的信息分在几处（种类词、先后、分类、testid、悬停、明细）：票 08 只需在快照、明细、悬停三处加 `other`，前三处已占好位置；并成一张表要把要读 store 的悬停也塞进去，不值。
- `.key` `.val` `.ok` 的样式在 `NoticeDetail` 与 `UndoRow` 各一份：各组件 scoped 样式，同项目里其余组件的写法。
- 网格的「死行」：合进票 06 后已收成一行。

- 未安排人审：撤销那一行截短时名字收成 64px 宽的省略号是否够认；原因：只有用户使用中判断得了，后面没有票在它上面做判断（票 10 只管折两行）。
- 未安排人审：通知下拉在用户宽度下盖住图头 `display` 按钮、要先收起下拉才点得到，用起来顺不顺手；原因：只有用户使用中判断得了，改法（下拉换个落点）不影响别的票。

## Comments

- 2026-12-16 写票：人审来源——本票没有只有用户能判断、又有 build-on point 的部分（样子照规格指定的示意稿与 spec 文字，行为由测试判明），不设人审闸。
