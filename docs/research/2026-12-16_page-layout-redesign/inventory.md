层级：研究　|　盘点员 inventory　|　2026-12-16　|　代码基线：分支 annotation-path2 @ 41ec571a

# 标注网页全部控件、提示与显示维度盘点

## 0. 这份盘点做了什么、说明什么、不说明什么

- **做了什么**：逐个读了 `path2_web_ui/src/` 下页面骨架上的组件（页头、图区上方的深色条、提示条、K 线图上的叠加物、左栏、右栏、浮层与对话框、快捷键、浏览器里记住的设置），把每个控件、提示、面板列成一行，写清它管什么、在哪几档出现、占多大地方、多常用。又按「它在回答用户哪个问题」把它们归成 12 个维度，并量了四档下 K 线上方被占掉的高度。
- **说明什么**：
  - 现在的页面里，同一个维度被拆到好几处管；
  - 同一处又混着好几个维度。深色条一条就管 5 个维度，第 3 节的交叉表是直接证据。
  - 还能看出哪些控件是设一次就不动的（记在浏览器里），哪些是每看一张图都要点的。
- **不说明什么**：
  - 频率大多来自代码证据（有没有快捷键、记不记住、代码注释写的设计意图），不是使用统计。
  - 对话记录对控件频率基本没有区分力（见第 7 节），标「推测」的就是猜的。
  - 像素都是按 CSS 估算，再拿两张旧的测试截图对过数，没有在用户的屏幕上实测。用户的视口是从 Chrome 设置和他贴的截图推算的，约宽 1640–1750、高 820–890 CSS 像素（第 5 节）。

档名缩写（全文通用）：`ann` = annotate，`cmp` = compare，`app` = 顶栏切过去的现算 app，`scan` = 扫描结果。代码里只有三个 `mode` 值，`scan` 是 `mode === 'app'` 加上来源是扫描文件（`stores/view.ts:276-281`，`annotating` = ann 或 cmp）。lead 说的「看法」就是代码里的「档」。

---

## 1. 先看这几条：直接影响方案的事实

1. **深色条一条混了 5 个维度**（`ChartArea.vue` 的 `.header-row`，约 35px，cmp / app / scan 才有）：
   - 显示档位 `in_hit / qualified / detected`，管画什么；
   - 副图缩放 `− 1.0× + ↺`，管怎么画；
   - `Topology / Sidebar / Slider`，管摆哪些面板；
   - scan 下的 active pattern 下拉，管看哪个 pattern；
   - scan 下的参数 chip，管扫描任务。

   ann 下这条整条不出现，所以 ann 下没有显示档位，cmp 下只剩 `Topology` 一个面板开关。
2. **peaks 是唯一「每看一张图都要重新点」的显示开关**：
   - 默认关，换股票、离开 ann / cmp 就自动关，也不记在浏览器里（`stores/refLayers.ts:1-8`）；
   - 代码写明这样做的理由是「防参照层常开、把眼睛往算出来的东西上带」；
   - 结果是：用它的话，点击次数随看图张数增长。放进二级对话框会把这个成本翻倍。
   - 别的显示开关（显示档位、三个面板开关、副图缩放）都记在浏览器里，设一次就不动。
3. **拓扑面板是 K 线上方最高的一块**，用 `render/topology.ts` 的布局函数实算：
   - new_step 有 5 个 node，排成缩进树，图高 218px，面板约 **252px**；
   - bottom_burst 约 **192px**。

   面板里还藏着一个显示维度：点节点切这个 node 在副图上显不显示（`view.toggleNode`）。在整个 `src` 下 grep 过，排除反馈面板、样本 note 里的同名方法后，只有 `TopologyControl.vue:140` 调它。面板一关，这个能力就够不到了。
4. **提示条没有高度上限，出现、消失时 K 线跟着伸缩**：
   - `.ann-notices` 没有 `max-height`；
   - 一块提示里有几条就多几行，每行约 18px；
   - 它处在 grid 的 auto 行里，K 线在 1fr 行，所以提示条一出一收，K 线高度就跟着变。这一条是从 CSS 推断的，没有实测。
   - 占地的提示分两类，两类都占 K 线上方的行：
     - **要确认才走的**：用户截图里的 `same_name`，以及 `conflict`、`url`、`save rejected`；`data_fingerprint`、`annotations` 没有按钮，条件在就一直在。
       - `same_name` 只有点了 ok 才在浏览器里记下「看过」（`stores/annotation.ts:599-602、671-673`）。
       - 所以不点 ok 它就一直挂着，刷新后还会再出。
       - 内容本身只在升级时数一次，点过 ok 就永不再出。
     - **每次动作都冒一下的**：`deleted / rename / to text / to current / merge … undo` 这一行。每次删除、改名、退回、合并都会出现，一直挂到点 ok、撤销、做下一次同类动作或刷新为止。
5. **工具点亮一次只能用一次**：box / point / feedback 用完自动熄灭（`TopBar.vue` 模块说明）。box 有 `Shift+B`，feedback 有 `Shift+F`，point 没有快捷键。
6. **三档来回切被记为高频，却没有快捷键**：依据是页头规格「用户定下的」第 1 条的理由，见第 7 节出处。三档按钮在页头中段。
7. **右栏的显隐在不同档由不同的控件管**：
   - ann / cmp 的标注侧栏：靠栏边的小箭头或 `Shift+R` 收起；
   - app / scan 的诊断侧栏：靠深色条上的 `Sidebar` 按钮，没有箭头和快捷键。
8. **页面上有四个不同意思的「pattern」**：
   - 页头的 `pattern` 选择：当前 pattern，新放的样本归它；
   - 深色条的下拉：scan 的 active pattern；
   - 左栏的 `Patterns` 勾选：scan 列表显示哪几列；
   - 页头 `next` 一格里另一个 pattern 的名字。

---

## 2. 总表

列的意思：**维度**用第 3 节的编号；**档**写出现在哪几档，「灰」表示看得见但点不了；**占地**按 CSS 估算；**频率**写「高 / 中 / 低」加依据。依据的记号：
- 〔码〕代码行为或注释写的意图；
- 〔键〕有快捷键；
- 〔存〕记在浏览器里，设一次就不动；
- 〔话〕用户在对话记录里的话；
- 〔规〕记在规格里的用户决定；
- 〔原〕原始问题.md；
- 〔推〕推测。

### 2.1 页头 `TopBar.vue`（整宽一条，`flex-wrap` 会折行）

| 编号 | 管什么 | 维度 | 控件类型 | 档 | 占地 | 频率与依据 |
|---|---|---|---|---|---|---|
| H1 | `symbol` 输入框：输代码回车打开那只股票；带全部股票的下拉候选；不在列表里报 `not_found` | D1 | 输入 + 下拉候选 + 一次性状态徽章 | 全部 | 约 160px 宽 | 中〔推〕：找图主要靠左栏清单和题，输代码是补充；〔话〕12-12 10:24 用户说只有第一轮要自己选股票 |
| H2 | `random`：从股票池 × 训练段随机抽一段图，记进左栏 random 页；正在取、失败时旁边挂状态 | D1 | 按钮 + 一次性状态 | 全部 | 约 60px | 中（首轮）〔话〕同上：第一轮用 rally 或 random |
| H3 | `mode`：`annotate / compare / app │ scan`；compare、app 在当前 pattern 没有能用的 app 时变灰 | D2 | 按钮组（单选） | 全部 | 约 300px | annotate / compare / app 三档间切换：高〔规〕页头规格「用户定下的」第 1 条的理由；无快捷键〔码〕。scan：低〔规〕11-11 用户确认「扫描界面只是偶尔用的调试工具」 |
| H4 | app 名与运行状态（`loading` / `load_failed`），跟在 mode 后面 | D2 / D8 | 常驻状态 + 一次性状态 | cmp、app | 约 70px | 看一眼即可，系统推送 |
| H5 | `tool`：`box / point`，cmp 另有 `feedback`；都不亮时拖动是平移 | D5 | 按钮组（点亮一次用一次） | ann、cmp | 约 140–220px | 高〔码〕标注的主动作；〔键〕`Shift+B`、`Shift+F`，point 无键 |
| H6 | `pattern`：当前 pattern（`PatternPicker`），下拉里有 `unsorted · n`、`+ new` | D2b | 下拉 | ann、cmp（`v-if="annotating"`；模块说明只写了 annotate，与代码不符） | 约 180px | 低〔存〕记在浏览器里（`annotation.current_pattern.v1`）；〔推〕一轮只做一个 pattern |
| H7 | `ref peaks`：画出 bo 检测找到的峰，正在取 / 取不到 / 空时挂状态 | D3 | 勾选 + 一次性状态 | 全部显示；app、scan 灰 | 约 80px | 低到中〔推〕；默认关、换股票自动关〔码〕，所以用的话每张图点一次 |
| H8 | `next`：当前 pattern 的一轮走到第几步、步名、该谁、还有几道题没答；当前 pattern 没轮在走时显示别的 pattern 并写出它的名字；取失败写 `load_failed` | D6 | 常驻状态（只悬停，不能点） | 全部 | 约 270px | 看的频率高〔话〕用户三次问「现在需要我干啥 / 接下来该干啥 / 现在是不是可以新一轮」（12-12 10:06、12-13 11:52、12-14 06:01） |
| H9 | `tip en / zh`：悬停说明的语言 | D7 | 按钮组 | 全部 | 约 100px | 低〔存〕`tip_lang.v1` |
| H10 | `not_found`（symbol 没找到） | D8 | 一次性状态 | 全部 | 约 80px | 系统推送，改输入即消失 |

页头整行高约 31px（两张测试截图实测：1280 宽的 scan 档、2560 宽的 cmp 档都是一行约 30–32px）。一行的总宽用截图量：
- 1280 宽的 scan 截图里，整行到 `zh` 结束约在 1025px，其中 `next` 和 `tip` 两组约占 355px；
- 11-16 的 cmp 截图里，到 `peaks` 结束约在 1080px，那时还没有 `next` 和 `tip`。

| 档 | 一行总宽（截图量 + 推算） |
|---|---|
| ann | 约 1320–1350px |
| cmp | 约 1460–1500px（多 feedback 按钮和 app 名） |
| app | 约 1100px |
| scan | 约 1025px（实测） |

`next` 一组的宽度随步名、pattern 名变。视口窄于约 1350px（ann）/ 1500px（cmp）时，页头会折成两行，约 59px；1280 宽时这两档都会折行。

### 2.2 图区上方的深色条 `ChartArea.vue .header-row`（`mode !== 'annotate'`）

| 编号 | 管什么 | 维度 | 控件类型 | 档 | 占地 | 频率与依据 |
|---|---|---|---|---|---|---|
| C1 | 显示档位 `in_hit / qualified / detected`：副图上画到多深 | D3 | 按钮组（单选） | cmp、app、scan | 约 280px | 低〔存〕`path2_web_ui.level`；〔原〕用户说显示控制是低频操作 |
| C2 | active pattern 下拉：扫描文件里看哪个 pattern | D2b | 下拉 | scan | 约 110px | 低〔规〕扫描偶尔用 |
| C3 | 参数 chip（`ParamsChip`）：浏览 / 探索态、脏标记 ●、`✎` 开参数抽屉、参数和快照不一致时的 ⚠ / ? | D11 | 状态 + 按钮 | scan（加载了扫描、有快照时） | 约 140px | 低〔键〕`Shift+P` 开抽屉；〔规〕扫描偶尔用 |
| C4 | 副图竖直缩放 `− 1.0× + ↺`（从 KlineChart 传送过来的） | D3b | 按钮组 + 读数 | cmp、app、scan | 约 110px | 中到低〔存〕`kline-band-zoom-v1`，cmp 单记一份、默认 2.0×；〔键〕副图上 `Shift+滚轮` 也能调 |
| C5 | `Topology`：显示 / 隐藏拓扑面板 | D4 | 开关按钮 | cmp、app、scan | 约 80px | 低〔存〕`panels.v1` |
| C6 | `Sidebar`：显示 / 隐藏诊断侧栏 | D4 | 开关按钮 | app、scan（cmp 不出） | 约 75px | 低〔存〕 |
| C7 | `Slider`：显示 / 隐藏 K 线下方的缩放滑块 | D4 | 开关按钮 | app、scan（ann、cmp 滑块常显） | 约 60px | 低〔存〕 |
| C8 | 休眠草稿条 `DormantDraftBanner`：上次没扫描的参数草稿，逐个恢复 / 丢弃 | D8 / D11 | 常驻提示（有草稿就在） | scan | 约 29px 一行，黄底 | 低〔码〕只在刷新后残留草稿时出现 |

整条高约 35px（截图实测 30→65）。深色底，配色与页头不同（`#1a1a2e`）。

### 2.3 拓扑面板 `TopologyControl.vue`（`mode !== 'annotate' && showTopology`）

| 编号 | 管什么 | 维度 | 控件类型 | 档 | 占地 | 频率与依据 |
|---|---|---|---|---|---|---|
| T1 | pattern 的 DAG 图（node 与边、父子缩进树、边上的规则） | 信息 | 常驻面板 | cmp、app、scan | new_step 约 252px 高、219px 宽；bottom_burst 约 192px 高、510px 宽（布局函数实算 + 内边距与说明行） | 低〔存〕开关记在浏览器里 |
| T2 | 点节点：这个 node 在副图上显 / 隐（`view.toggleNode`） | D3 | 节点即开关 | 同上 | — | 低〔推〕；只有这里能切；只在页面内存里，换扫描文件时清空 |
| T3 | 双击节点：拉这个 node 的诊断；点边标签：弹 miss_reasons 卡片 | D9 | 手势 + 弹出卡片 | 同上 | 卡片约 150px+ | 低〔推〕调试用 |
| T4 | 说明行「点节点=显隐切换 · 双击=诊断 · …」 | 信息 | 常驻小字 | 同上 | 约 17px | — |

### 2.4 提示条 `AnnotationNotices.vue`（`annotating`，即 ann、cmp；app、scan 没有）

逐条的关闭方式、会不会日常反复出现，见第 4 节。这里只列它们属于哪个维度：

| 编号 | 提示 | 维度 | 控件类型 | 占地 |
|---|---|---|---|---|
| N1 | `annotations unavailable / load_failed` | D8 | 常驻提示，没有 ok | 一行，约 34px |
| N2 | `data_fingerprint mismatched` | D8 | 常驻提示，没有 ok | 一行 |
| N3 | `conflict ×n` + 每条一行（种类、名字、later、earlier） | D8 | 一次性提示块 + ok | (n+1) 行 |
| N4 | `same_name ×n` + 每个特征一行（名字、places n）——用户截图的那块 | D8 | 一次性提示块 + ok | (n+1) 行；×2 约 74px |
| N5 | `url …`（直达链接没跟成） | D8 | 一次性提示 + ok | 一行 |
| N6 | `deleted … undo`（删框、样本、反馈、特征） | D8 + 撤销 | 一次性提示 + undo + ok | 一行 |
| N7 | `to text / rename / to current … undo` | D8 + 撤销 | 一次性提示 + undo + ok | 一行 |
| N8 | `merge … undo` | D8 + 撤销 | 一次性提示 + undo + ok | 一行 |
| N9 | `save rejected` + 每条原因一行 | D8 | 一次性提示块 + ok | (k+1) 行 |

其他系统消息：
- **toast**（`ChartArea.vue`，`view.showToast`）：底部居中浮着，3.5 秒自动消失，不占布局。来源：`Shift+C` 复制、扫描固化工作副本、参数抽屉、扫描历史的打开或复制失败。各档都有。
- **`no_scan`**：scan 档没加载扫描时盖住图区的一行字。

### 2.5 K 线图上与图边的东西 `KlineChart.vue`

主图、副图里画的内容不在这次改动范围里，只列叠在图上和贴在图边的控件。

| 编号 | 管什么 | 维度 | 控件类型 | 档 | 占地 | 频率与依据 |
|---|---|---|---|---|---|---|
| K1 | 主图顶上正中：股票代码 + 复制按钮 | D1（状态）/ D12 | 常驻标题 | 全部（开着股票时） | 占主图顶部留白 40px（`MAIN_GRID_TOP`） | 看：高；复制：中〔推〕 |
| K2 | `框选` 按钮：时段框选诊断 | D9 | 开关按钮（浮在主图左上） | app、scan | 浮层，不占行 | 低〔键〕`Shift+,` |
| K3 | 十字线 `CrosshairOverlay` | D10 | 跟鼠标 | 全部 | — | 自动 |
| K4 | K 线下方的缩放滑块（echarts dataZoom） | D1（视窗） | 滑块 | ann、cmp 常显；app、scan 看 C7 | 22px，连日期刻度共 60px（关掉时 20px） | 中〔推〕；拖动平移、滚轮也能达到同样效果 |
| K5 | 主图与副图之间的分界条 `ResizableDivider`：拖动改副图高度，双击回到默认 | D3b | 拖动条 | 全部 | 约 6px | 低〔存〕`panels.v1.subHeightOffset` |
| K6 | 显示栏 `WalkStatusBar`：选中的那一个拆成九格（kind / node / date / name / diff / in / ←→ / ↑↓ / Esc）；cmp 最右多一个 `feedback` 按钮 | D10；按钮属 D5 | 常驻状态条 + 按钮 | cmp、app、scan | 18px 高，整宽 | 看：高〔码〕「常驻，不常驻的话每点一下主图伸缩一次」；按钮：中，与 Enter、双击等价 |
| K7 | 右键菜单：复制 instance_id、`Debug …`、复制 driver 脚本 | D9 / D12 | 右键菜单 | app、scan（ann、cmp 不弹，`handleContextMenu` 第 724 行） | 浮层 | 低〔推〕开发调试 |
| K8 | 鼠标旁的小提示：改起止停在样本日、拖出的范围里没有买点等 | D8 | 一次性浮字 | ann、cmp | 浮层 | 自动 |
| K9 | 作答面板 `FeedbackPanel`：对选中的那一个写反馈（nodes、stretch、lines、issues、status、skill 判的日子……） | D5 | 浮动面板（可拖） | cmp | 浮层，默认贴在显示栏上沿往上长 | 高（反馈轮）〔码〕Enter、双击、显示栏按钮、feedback 工具四个入口 |
| K10 | cut 面板 `CutPanel`：副图 band 上选中一个事件时，改切法记录 | D5 | 浮动面板 | cmp | 浮层 | 中〔推〕 |
| K11 | 拖动中的竖带：feedback 范围、选中反馈的范围、Shift 拖复制的范围 | D5 / D12 | 跟手势的视觉 | cmp（前两种）、全部（后一种） | 浮层 | 自动 |

### 2.6 左栏 `LeftPanel.vue`

| 编号 | 管什么 | 维度 | 控件类型 | 档 | 占地 | 频率与依据 |
|---|---|---|---|---|---|---|
| L1 | 栏边 `ColumnEdge`：拖动改露出宽度；小箭头收起 / 打开 | D4 | 拖动条 + 箭头 | 全部 | 10px 宽；左栏最少 220px、最多半屏 | 低〔存〕`panels.v1.leftCollapsed / leftWidth`；〔键〕`Shift+L` |
| L2 | 找图清单页签 `rally / random / charts / questions`（questions 带没答的道数） | D1 / D6 | 页签 | ann、cmp、app | 一行约 26px | 中到高〔推〕；questions 页签：〔话〕12-14 14:03「在一个界面中答题的感觉很好」 |
| L3 | rally 页：大涨段表（symbol / date / rise 可排序、patterns、boxes），悬停 patterns 列出算进来的样本 | D1 | 表格 + 悬停浮层 | 同上 | 填满左栏 | 中（首轮）〔话〕12-12 10:24；排序不记 |
| L4 | random 页：这次抽过的图 | D1 | 表格 | 同上 | 同上 | 中（首轮） |
| L5 | charts 页：全部标过的股票 | D1 | 表格 | 同上 | 同上 | 中〔推〕 |
| L6 | questions 页 `QuestionList`：一道题一行，点开就地答；顶上 `answered … undo / ok`；会话贴的说明（remarks，可点 wrong） | D6 / D5 | 列表 + 就地答题区 | 同上 | 同上 | 高（答题那一步）〔话〕同 L2；〔码〕PageUp / PageDown 挨个开题 |
| L7 | 翻页键：在当前页签上按 PageUp / PageDown 挨个换图 | D1 | 快捷键 | 同上（左栏收起时也有效） | — | 高〔键〕〔码〕 |
| S1 | scan 左栏：`Patterns` 勾选（扫描列表显示哪几个 pattern 的列） | D3c / D2b | 勾选列表 | scan | 每个 pattern 一行 | 低 |
| S2 | `扫描 ⚙`（开扫描配置对话框）、`打开历史 …`（开扫描结果对话框） | D11 | 按钮 | scan | 一行约 34px | 低〔规〕 |
| S3 | 扫描进度 `n/N · hit_stocks k` + `停止扫描 ✕`；结束后写 done / 取消 / 失败 | D11 / D8 | 常驻状态 + 按钮 | scan | 一行 | 低 |
| S4 | 搜索框 `搜索 symbol…` + 命中数 + `×`；不点它直接敲字母也会搜 | D1 | 输入 | scan | 一行约 30px | 中（在 scan 里）〔键〕 |
| S5 | 扫描结果表：两级表头（pattern、num / r / d）点表头排序；右键表头开字段菜单；悬停 pattern 表头弹统计浮窗；PageUp / PageDown 切股 | D1 / D3c | 表格 + 右键菜单 + 悬停浮窗 | scan | 填满 | scan 里高；字段菜单低〔存〕`visibleFields` |

### 2.7 右栏

| 编号 | 管什么 | 维度 | 控件类型 | 档 | 占地 | 频率与依据 |
|---|---|---|---|---|---|---|
| R0 | 右栏栏边：拖动改宽；标注侧栏另有小箭头收起 | D4 | 拖动条 + 箭头 | 全部（有右栏时） | 10px；标注侧栏默认 320px（最少 300），诊断侧栏默认 280px（最少 220），最多半屏 | 低〔存〕`annWidth / detailWidth / annCollapsed`；〔键〕`Shift+R`（只管标注侧栏） |
| R1 | 标注侧栏页签 `selection / features / pattern / feedback`；在图上选中东西时自动翻到 selection | D5（D10） | 页签 | ann、cmp | 一行 | 中〔码〕会自动翻页；停在哪页记进 `last_view` |
| R2 | selection 页：框（`BoxPanel`：起止、特征、定义、member_of、parent、属性、note）、样本（`SamplePanel`：judgment、note 编辑器、成员链、others）、cmp 下的选中卡与聚焦样本 | D5 | 面板 | ann、cmp | 填满 | 高〔码〕画框、放样本后都落在这里 |
| R3 | features 页：整张特征表，rename、merge、delete、to current、auto_match、`places`（开对照窗）、全部收起 / 展开 | D5 | 面板 | ann、cmp | 填满 | 中〔推〕；收起状态〔存〕`itemCollapse.v1` |
| R4 | pattern 页：pattern 定义编辑器、样本计数、特征区、样本表；unsorted 时是归类页 | D5 | 面板 | ann、cmp | 填满 | 中〔推〕 |
| R5 | feedback 页：当前 pattern 的全部反馈按特征分组，状态底色，`places`，`to current` | D5 / D6 | 面板 | ann、cmp（词表写「cmp 多一页 feedback」，与代码不符） | 填满 | 高（反馈轮）〔推〕 |
| R6 | 诊断侧栏 `DetailSidebar`：选中卡；时段 / 配对 / debug 查询卡；`dropped_hits`；node 漏斗（每个 node 三档计数，展开候选表）；hit 列表；hit_trace | D9 | 面板 | app、scan（开了 `Sidebar`） | 填满 | 低〔推〕调试用；〔存〕开关 |

### 2.8 浮层与对话框

| 编号 | 管什么 | 维度 | 控件类型 | 档 | 占地 | 频率与依据 |
|---|---|---|---|---|---|---|
| F1 | 对照窗 `AtomPeek`：一处一处翻引用了某个特征的原话和小 K 线；盲看标记上能逐处退出 / 恢复 | D5（查看） | 浮动窗（可拖、可调大小、置顶） | ann、cmp | 默认盖在副图一带 | 中〔推〕；位置和大小〔存〕；窗里 ←/→ 翻 |
| F2 | 参数抽屉 `WorkingCopyDrawer`：三源对照表 + monaco 编辑区 | D11 | 浮动抽屉（可拖、可调大小） | scan | 大 | 低〔键〕`Shift+P`；离开 scan 自动关 |
| F3 | 扫描配置 `ScanConfigDialog`：区间、workers、label horizon、首次穿越 k、价格、成交量、名称、ticker regex、pattern 多选与参数源 | D11 | 模态对话框 | scan | 模态 | 低〔存〕选过的 pattern、参数源 |
| F4 | 扫描结果 `ScanResultDialog`：历史扫描表（Name / Hits / Median / FP / Size），Rename、Copy Name、Open、Delete | D11 | 模态对话框 | scan | 模态 | 低 |
| F5 | 停止扫描 `StopScanDialog`：保存 / 丢弃 / 继续 | D11 | 模态对话框（Esc、点外面不关） | scan | 模态 | 低 |
| F6 | 拓扑面板里点边标签弹出的 miss_reasons 卡片 | D9 | 内嵌卡片 | cmp、app、scan | 面板内往下长 | 低 |
| F7 | 扫描表头悬停的统计浮窗 `PatternStatsTooltip` | D11 | 悬停浮窗 | scan | 浮层 | 低 |
| F8 | 侧栏里就地展开的小块：改名确认 `FeatureRename`、合并预览 `MergePreview`、定义编辑 `DefinitionPanel`、原话编辑器 `LinesEditor` 的提示列表 | D5 | 就地展开 | ann、cmp | 侧栏内 | 中〔推〕 |

### 2.9 快捷键与鼠标手势（看不见的控件）

| 编号 | 键 / 手势 | 做什么 | 档 | 来源 |
|---|---|---|---|---|
| G1 | `Shift+L` | 收起 / 打开左栏 | 全部 | `columnKeys.ts` |
| G2 | `Shift+R` | 收起 / 打开标注侧栏 | ann、cmp | 同上 |
| G3 | `Shift+B` | 点亮 / 熄灭 box 工具 | ann、cmp | `KlineChart.vue:1283` |
| G4 | `Shift+F` | 点亮 / 熄灭 feedback 工具 | cmp | `KlineChart.vue:1290` |
| G5 | `Shift+C` | 把选中的那一个（没选中时是当前日）写成一行复制 | 全部 | `KlineChart.vue:1298` |
| G6 | `Shift+P` | 开关参数抽屉 | scan | `ChartArea.vue:118` |
| G7 | `Shift+,` | 开关框选 | app、scan | `klineBrushKey.ts` |
| G8 | `Delete` | 删选中的框；没有框时删选中的反馈 | ann、cmp | `ChartArea.vue:142` |
| G9 | `Enter` | 对选中的那一个开作答面板；选中的是 band 上的事件时开 cut 面板 | cmp | `KlineChart.vue:1309` |
| G10 | `Esc` | 一下退一层：右键菜单 → 面板 → 亮着的工具 → Shift 配对 → 选中往外退一层 → 全清 | 全部 | `KlineChart.vue:1334` 起 |
| G11 | `← →` / `↑ ↓` | 有选中时按键走动：跨天 / 同一天换一个 | 有 app 选中时（cmp、app、scan） | `walkKey.ts` |
| G12 | `PageUp / PageDown` | 左栏当前页签挨个换图；scan 里在扫描列表上换股 | 全部（分两套） | `FinderList.vue`、`SidebarResultList.vue` |
| G13 | 直接敲字母或数字 | 跳进扫描列表的搜索框 | scan | `SidebarResultList.vue:274` |
| G14 | 拖动主图 / 滚轮 | 平移 / 横向缩放（echarts 自带） | 全部 | — |
| G15 | `Ctrl+滚轮` | 右端不动的横向缩放 | 全部 | `klineCtrlZoom.ts` |
| G16 | 副图上 `Shift+滚轮` | 副图竖直缩放（同 C4） | 全部注册；ann 下效果未核 | `KlineChart.vue:999` |
| G17 | 主图上按住 `Shift` 拖一段 / 点一天 | 复制这一段 / 这一天的日期 | 全部 | `shiftCopyGesture.ts` |
| G18 | `Shift+点` 两个事件记号 | 配对查询（为什么没连上） | app、scan | `KlineChart.ts:34` |
| G19 | 双击事件记号 | 开作答面板 | cmp | `KlineChart.ts` 的 `handleAppDblClick` |
| G20 | 双击主副图分界条 | 副图高度回到默认 | 全部 | K5 |
| G21 | 右键扫描表头 | 字段菜单 | scan | S5 |
| G22 | 编辑器里 `Shift+Enter` / `Alt+M` / `Ctrl+Z` | 另起一行 / 标成原子 / 撤销 | 反馈面板、样本 note、定义 | `LinesEditor.vue` |
| G23 | 对照窗里 `← →` | 翻上一处 / 下一处 | 对照窗有焦点时 | F1 |

没有快捷键的高频动作：切三档（H3）、point 工具（H5）、翻标注侧栏页签（R1）、切显示档位（C1）、peaks（H7）。

---

## 3. 维度清单

每个维度写清两件事：
- 它是**状态**（看一眼就够）还是**动作**（要点）；
- 变化由**用户**发起还是**系统**推送。

| 维度 | 回答用户的问题 | 状态 / 动作 | 谁发起 | 现在由哪些控件管（编号） | 散在几处 |
|---|---|---|---|---|---|
| D1 | 看哪只股票、哪段图 | 动作为主；当前股票是状态（K1） | 用户 | H1、H2、L2–L7、S4、S5、K4、G12–G15、直达链接（失败时 N5）、刷新后回到上次（`last_view`） | 页头、左栏、图下、键盘 4 处 |
| D2 | 用哪一档 | 状态 + 动作 | 用户（compare、app 能不能用由系统定） | H3、H4 | 页头 1 处 |
| D2b | 当前是哪个 pattern | 状态 + 动作 | 用户 | H6（当前 pattern）、C2（scan 的 active pattern）、S1（scan 列表的列）、H8 里另一个 pattern 的名字 | 4 处，意思各不相同 |
| D3 | 图上画什么 | 动作，设好后是状态 | 用户 | C1 显示档位、H7 peaks、T2 node 显隐 | 3 处：页头、深色条、拓扑面板；三者能用的档互不相同 |
| D3b | 图怎么画（尺寸） | 动作 | 用户 | C4 副图缩放、G16、K5 分界条、C7 滑块显隐 | 深色条、图中间、滚轮 3 处；缩放 cmp 与其他档各记一份 |
| D3c | 列表显示什么 | 动作 | 用户 | L3 rally 排序、S1、S5 字段菜单与排序、R3 / R5 条目收起 | 左栏、右栏 |
| D4 | 页面摆哪些面板、多宽 | 动作，设好后是状态 | 用户 | C5、C6、C7、L1、R0、G1、G2、F1 位置 | 深色条、两条栏边、键盘；右栏显隐按档分两套（见第 1 节第 7 条） |
| D5 | 做标注（框、样本、反馈、切法、特征、定义） | 动作 | 用户 | H5、G3、G4、G8、G9、G19、K6 的按钮、K9、K10、R1–R5、F1、F8 | 页头、图上、显示栏、右栏、浮层 |
| D6 | 流程走到哪、我该干什么 | 状态 | 系统（会话推进） | H8、L2 的题数、L6、R5 的状态底色 | 页头、左栏 |
| D7 | 偏好 | 动作（极少） | 用户 | H9 | 页头 1 处 |
| D8 | 系统通知 | 状态；有的要点 ok 或 undo | 系统 | N1–N9、toast、H4 / H7 / H10 / H2 的状态徽章、C8、S3、K8 | 页头（徽章）、提示条、深色条下（C8）、左栏（S3）、底部（toast） |
| D9 | 为什么没命中（诊断） | 动作 + 结果面板 | 用户 | T3、K2、G7、G18、K7、R6、F6 | 拓扑面板、图上、右键、右栏 |
| D10 | 选中的是哪一个、能往哪走 | 状态 + 键盘动作 | 用户 | K6 显示栏、G10、G11、K3 | 图中间 |
| D11 | 扫描任务 | 动作 + 进度状态 | 用户；进度由系统推送 | C2、C3、C8、S2、S3、F2–F5、F7、G6 | 深色条、左栏、浮层 |
| D12 | 复制 | 动作 | 用户 | K1 复制按钮、G5、G17、K7、F4 的 Copy Name | 图上、键盘、右键 |

### 3.1 交叉表：一处控件管了几个维度

| 地方 | 管的维度 | 个数 |
|---|---|---|
| 页头 | D1、D2、D2b、D3（peaks）、D5（tool）、D6、D7、D8（徽章） | 8 |
| 深色条 | D3（档位）、D3b（缩放）、D4（三个开关）、D2b（scan）、D11（scan） | 5 |
| 拓扑面板 | 信息（DAG）、D3（node 显隐）、D9（双击、边标签） | 3 |
| 显示栏 | D10（九格）、D5（feedback 按钮） | 2 |
| 左栏 | D1、D6（questions）、D5（答题）；scan 下 D1、D3c、D11 | 3–4 |

### 3.2 同一维度被拆开的地方（「解耦合混乱」的具体样子）

- **D3 画什么**：
  - peaks 在页头，只在 ann / cmp 能用；
  - 显示档位在深色条，只在 cmp / app / scan 有；
  - node 显隐藏在拓扑面板里，面板关着就够不到。

  三样都在决定图上画什么，却分在三个地方，能用的档也互不重叠。
- **D4 面板开关**：
  - 拓扑、诊断侧栏、滑块的开关在深色条；
  - 左右栏收起在栏边箭头和键盘；
  - 标注侧栏与诊断侧栏的显隐方式不同。
- **D3b 副图多高**：分界条（拖）、缩放按钮、`Shift+滚轮` 三处，后两者是同一个量，分界条是另一个量（主副图分界），用户未必分得清。
- **D2b pattern**：四处同名不同义，见第 1 节第 8 条。
- **D8 通知**：
  - 状态徽章散在页头各组旁边；
  - 提示条只在 ann / cmp 有；
  - scan 的通知在深色条下（C8）和左栏（S3）；
  - toast 在底部。

---

## 4. 提示条细账

| 编号 | 关掉的办法 | 日常会不会反复出现 | 关掉后记不记 | 触发来源 |
|---|---|---|---|---|
| N1 annotations | 没有按钮，条件消失才走 | 不会（标注目录读不到才有） | — | 系统故障 |
| N2 data_fingerprint | 没有按钮，条件在就一直在 | 不会；但一旦有就常驻 | — | 标注对着另一份训练段副本做 |
| N3 conflict | ok | 少：两台机器同步后才有。〔话〕12-14 02:40「我现在换到 pc 电脑上了」，换机器是它的来路 | 记（`ack_conflicts.v1`），每条冲突只提示一次 | 同步 |
| N4 same_name（用户截图） | ok | 内容只在升级时数一次；但**不点 ok 就一直挂着，刷新也还在**（只在点 ok 时记「看过」） | 点 ok 后记（`upgrade_same_name_seen.v1`），之后永不再出 | 升级时的同名 |
| N5 url | ok | 少 | 不记 | 直达链接跟不成 |
| N6 / N7 / N8 deleted · rename / to text / to current · merge … undo | undo 或 ok；同一时刻只有一条（`stores/annotation.ts:1079` 等处互相清空） | **会**：每次删、改名、退回、合并都出 | 不记，刷新消失 | 用户自己的动作 |
| N9 save rejected | ok | 少 | 不记 | 后端校验 |

提示条最多堆多高：

- 提示块横排、放不下时换行。一行的高度取这一行里最高的那块，不是各块高度相加。
- 单行提示一块约 25px，加上容器内边距和下边线，整条约 34px。
- 带列表的块（N3、N4、N9）每多一条多约 20px：
  - `same_name ×2` 约 74px；
  - `same_name ×5` 约 134px；
  - 冲突 10 条约 240px。
- 没有高度上限，也没有滚动。
- 横向能并排几块取决于宽度。按 1280 宽估，`deleted … undo` 一行约 450–600px，和一个列表块能并排。
- 典型的最坏情形：刚换机器打开，冲突列表加同名列表加一行 undo，约 100–250px。

---

## 5. 纵向空间账：K 线上方从上到下占了什么

视口宽度未知，按两种宽度算：
- 窄 = 1280px（e2e 快照的视口）；
- 宽 = 2560px（11-16 cmp 快照的视口）。

两张快照都对上了「页头约 31px、深色条约 35px、主图顶部留白 40px」。下表是像素，「—」表示这一档没有。

| 从上到下 | ann | cmp | app | scan |
|---|---|---|---|---|
| 页头 H | 31（窄屏折成两行约 59） | 31（窄屏约 59） | 31 | 31 |
| 深色条 C | — | 35 | 35 | 35 |
| 休眠草稿条 C8 | — | — | — | 0 / 约 29 |
| 拓扑面板 T（开时） | — | 0 / 约 192–252 | 0 / 约 192–252 | 0 / 约 192–252 |
| 提示条 N | 0 / 34 / 74+ | 0 / 34 / 74+ | — | — |
| 主图顶部留白（代码标题；app、scan 另有浮着的 `框选`） | 40 | 40 | 40 | 40 |
| **合计：常态（拓扑关、没提示）** | **71**（窄 99） | **106**（窄 134） | **106** | **106** |
| **合计：拓扑开（new_step）+ 一个两行列表提示** | 145（窄 173，ann 没有拓扑） | **432**（窄 460） | 358 | 358–387 |

K 线下方（参考，不在「上方」账里）：

| 从上到下 | ann | cmp | app | scan |
|---|---|---|---|---|
| 日期刻度 + 滑块 | 60 | 60 | 60（关掉 Slider 时 20） | 同 app |
| 主副图分界条 | 约 6 | 约 6 | 约 6 | 约 6 |
| 显示栏 | — | 18 | 18 | 18 |
| 副图 | 用户特征轨 | 用户区 + app 区 | 同 scan | — |

副图高度另算。主图至少保留 300px（`MAIN_MIN_H`），副图再高也只在自己的容器里滚动。

**用户实际的视口（应 critic 追问补查，只读）**：

- 前面用的两张测试截图不是用户的屏幕：
  - 2560×1440 那张来自 e2e spec 里写死的 `test.use({ viewport: { width: 2560, height: 1440 } })`（`e2e/annotate-compare.spec.ts:108` 等十来个 spec）；
  - 1280×720 那张是 Playwright 的默认视口。
- 用户平时用的 Chrome（本机 `~/.config/google-chrome/Default/Preferences`）：
  - 窗口是最大化的；记下的工作区是 2192×1201，单位是 Chrome 的逻辑像素，对应主屏 DP-0（帧缓冲 4384 宽 ÷ 2）；
  - `Xft.dpi` 是 192，即缩放 2 倍；
  - `localhost` 单独设了网页缩放 125%（`zoom_level` 1.224）。
- 所以一个 CSS 像素约等于屏幕上 2.5 个像素。用户 12-16 贴的截图里同一行字量出来约 2.44，对得上。
- 由此推算视口，网页里能用的 CSS 像素：
  - 宽：主屏约 **1750**；副屏 HDMI-0 约 1640。12-16 那张整宽页头截图（页头一行到 `zh` 为止约 1500）对得上副屏。
  - 高：约 **820–890**。算法是屏幕高减去系统顶栏，再减去 Chrome 的标签栏和地址栏，最后除以 1.25。
- 结论：用户屏幕上四档页头都放得下一行，1280 宽时的折行不会发生。但视口只有八九百高，K 线上方的占用比按 1440 算的重得多。
- 待验证：Chrome 标签栏和地址栏的高度按约 87 逻辑像素估，开了书签栏再少约 25。用户哪块屏上开标注工具，两块都有可能。

- lead 另从本机估了一份：页面约宽 2190、高 1150，已扣浏览器顶栏，浏览器缩放未知。这份没算 localhost 的 125% 网页缩放，除以 1.25 后约宽 1750、高 920，和上面的推算一致。
- 125% 确实作用在标注工具上，有两条旁证：
  - annotation-round 给的链接默认就是 `http://localhost:<端口>/`（`scripts/version_diff.py:40`）；
  - 截图比例 2.44，更接近 2.5（有 125% 缩放），不是 2.0（没有缩放）。

占视口高度几成（850、920 两列是推算的实际，1150、1440 两列只作对照）：

| 情形 | 像素 | 约 850 高 | 约 920 高（lead 的数 ÷ 1.25） | 1150 高（lead 的数，未计网页缩放） | 1440 高（测试截图） |
|---|---|---|---|---|---|
| ann 常态 | 71 | 8% | 8% | 6% | 5% |
| cmp 常态 | 106 | 12% | 12% | 9% | 7% |
| cmp 拓扑开（new_step）+ 两行列表提示 | 432 | **51%** | **47%** | 38% | 30% |
| app / scan 拓扑开（new_step） | 358 | 42% | 39% | 31% | 25% |

读法：
- cmp 是最挤的一档。深色条、拓扑面板、提示条三样可以同时出现。
- new_step 的拓扑是缩进树，比 bottom_burst 还高 60px。
- 拓扑面板高度随 pattern 的结构变，不是固定的。

---

## 6. 浏览器里记住的设置（localStorage）

| 键 | 记什么 | 属于哪个维度 |
|---|---|---|
| `path2_web_ui.panels.v1` | Topology / Sidebar / Slider 开关；主副图分界的偏移；左栏收起与宽度；标注侧栏收起与宽度；诊断侧栏宽度 | D4、D3b |
| `path2_web_ui.level` | 显示档位 | D3 |
| `kline-band-zoom-v1`、`…-compare` | 副图缩放（cmp 单记一份） | D3b |
| `path2_web_ui.tip_lang.v1` | tip 语言 | D7 |
| `path2_web_ui.last_view.v1` | 档、股票、回前三档落哪只、加载的扫描、标注侧栏页签 | D1、D2 |
| `path2_web_ui.annotation.current_pattern.v1` | 当前 pattern | D2b |
| `path2_web_ui.annotation.ack_conflicts.v1` | 看过的冲突 | D8 |
| `path2_web_ui.annotation.upgrade_same_name_seen.v1` | 看过同名提示 | D8 |
| `path2_web_ui.itemCollapse.v1` | features、feedback 页条目的收起 | D3c |
| `path2_web_ui.visibleFields` | 扫描表的字段 | D3c |
| 对照窗位置大小（`useFloatingPanel` 的 key） | 对照窗摆在哪、多大 | D4 |
| `p2wc:*`（`scan:selectedPatterns`、`scan:paramSource:*`、`drawer:anchorKind`、工作副本草稿） | 扫描配置与参数抽屉 | D11 |

刻意**不记**的：
- peaks（防常开）；
- node 显隐（只在页面内存里）；
- rally 排序；
- 选中、图窗缩放、当前日。

---

## 7. 频率证据的出处与局限

- **对话记录**：`outputs/annotation_rounds/new_step/transcripts/` 三个会话（12-11 到 12-14）。
  - 去掉 teammate 消息、任务通知和 skill 注入后，用户亲手打的有 87 条。
  - 它们几乎都在谈 annotation-round 的流程和 skill，不谈页面控件。peaks、拓扑、Sidebar、Slider、显示档位、缩放、tip 语言一次都没出现。
  - 所以这批记录对控件频率**基本没有区分力**，「没提到」不等于「少用」。
  - 用得上的只有四条：
    - 三次问「现在需要我干啥 / 接下来该干啥 / 现在是不是可以新一轮」（D6 流程状态要一眼看得到）；
    - 12-12 10:24「只有第一轮的标注需要用户选股票（rally 或者 random），第二轮开始…会话会帮用户选」（找图清单以首轮为主，之后靠题）；
    - 12-14 14:03「在一个界面中答题的感觉很好」（questions 页）；
    - 12-14 02:40 换机器（冲突提示的来路）。
  - 第 1–3 轮的对话已被清掉（README），没有更早的证据。
- **规格里记的用户决定**：这些是当时的决定记录，不是现行约束（`.scratch/` 的效力见 `docs/agents/issue-tracker.md`「Artifact boundaries」）。
  - `.scratch/annotation-path2/spec.md:310`：「前提是扫描界面只是偶尔用的调试工具（你确认过）」，11-11。
  - `.scratch/page-header-redesign/spec.md`「用户定下的（2026-12-16）」第 1 条的理由写着「比对买点时要在三种看法间来回切很多次…用户很少用扫描」。这是会话记录的用户决定及理由，不是逐字原话。
  - 同一规格里 D 开头的那张表是会话定的默认，不是用户说的。例如 D13「这几样设好就很少动」是会话的判断。
- **原始问题.md**：用户原话「显示控制是低频操作」，这是用户自己的判断。
- **代码证据**：记在浏览器里，说明设一次就不动；有快捷键，说明设计时当作常用；peaks 每张图重置是代码注释写明的设计意图。

---

## 8. 附：盘点时顺手看到的文档与代码不一致

只报告，不改。

- `path2_web/GLOSSARY.md`「标注侧栏」词条写「`compare` 多一页 `feedback`」。代码里 feedback 页在 ann、cmp 下都有（`AnnotationSidebar.vue`、`FeedbackPage.vue` 模块说明）。
- `TopBar.vue` 模块说明写 pattern 组「annotate 下」。代码是 `v-if="annotating"`，cmp 下也有。
- 词表「标注侧栏」词条写 app、scan 两档的右栏是诊断侧栏。实际它是要开了 `Sidebar` 才出，默认关。

本次没有统计性的及格线，也没有量出副产品，不登记 `docs/feature_candidates.md`。
