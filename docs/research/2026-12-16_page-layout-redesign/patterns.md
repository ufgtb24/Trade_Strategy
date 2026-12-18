层级：研究

# 商业软件怎么摆「显示控制、面板、偏好、通知、流程、模式」：调研与可搬的通用做法

调研对象：看盘（TradingView、thinkorswim、MetaTrader 5、Bloomberg Terminal）、标注（CVAT、Label Studio、Prodigy）、开发（VS Code、JetBrains IDE）、设计（Figma），外加几份设计规范（NN/g、Material、Apple HIG、Atlassian、JetBrains 平台 UI 准则）当判据。

**出处三档**，逐条标在句末：
- `[文档]`：给了 URL，且检索到的原文支持这句话；
- `[界面事实·无文档]`：我确定产品就是这样，但没找到文档原文；
- `[未核实]`：拿不准，或来源互相矛盾，别当事实用。

说明：`[文档]` 的依据是网页检索返回的原文摘录，没有逐页打开全文。所以个别句子和所附 URL 的对应不保证一一精确；同一句话附了多个 URL 时，是这几页合起来支持它。

**一个贯穿全文的前提：桌面软件和网页不一样。** 一半调研对象是桌面程序（MT5、thinkorswim、JetBrains、VS Code 桌面版），它们靠操作系统的菜单栏（View、Tools > Options）兜住大量低频项。本页面是网页，没有这条菜单栏；网页上对应的是 Figma 的主菜单 / Actions menu、VS Code 标题栏右侧的 Customize Layout 按钮、TradingView 左上角的主菜单这类「一个按钮展开的菜单」。下面凡是说「菜单」，搬到本页面都是指这种按钮菜单。

---

## 1. 「图上画什么」放在哪、用什么控件

### 各软件怎么做

**TradingView**
- 图表设置对话框：点上方工具栏或图底部的齿轮、或双击价格线打开，分 Symbol、Status line、Scales and lines、Appearance/Canvas 几个页签，管价格格式、时区、图例里显示哪些值、网格和刻度线显隐、背景与字号 `[文档]` [Supercharts 入门](https://www.tradingview.com/support/solutions/43000746464-getting-started-with-supercharts/)。第四个页签叫 Appearance 还是 Canvas，官方与第三方说法不一 `[未核实]`。
- 单个指标的显隐：在图左上角的图例（legend）里，鼠标悬停时才冒出 Hide（眼睛）、Settings、Remove 三个按钮 `[文档]` [显示图例按钮](https://in.tradingview.com/support/solutions/43000539711)、[图例改版博客](https://www.tradingview.com/blog/en/the-new-chart-legend-redesign-14700)。每个副图（pane）自己的图例也挂在该 pane 左上角，叠在画布上，不另占一条 `[界面事实·无文档]`。
- 一类东西整体隐藏：左侧画图工具栏有个 Hide 菜单，可分别藏画线、指标、持仓与订单，或全藏；整体隐藏不改各条画线自己的显隐设置 `[文档]` [显示/隐藏所有画线](https://www.tradingview.com/support/solutions/43000484608-how-to-show-hide-all-drawings-on-the-chart/)。
- 顶部工具栏放高频项：品种搜索、指标、时间周期 `[文档]` [Charting Library: Toolbars](https://www.tradingview.com/charting-library-docs/latest/ui_elements/Toolbars/)。底部条放时间范围、时区 `[文档]` 同上；底部的 log / auto 刻度开关 `[未核实]`。

**thinkorswim**
- 齿轮打开 Chart Settings，其中 General 页签管「研究指标显不显示、交易记号、吸附」等，对所有图生效 `[文档]` [General Settings](https://toslc.thinkorswim.com/center/howToTos/thinkManual/charts/Chart-Style-Settings/general)。
- 图头另有 Style 菜单（图类型、价格类型、存取样式）；**Style 菜单里出现哪些项由用户在 Chart Settings 里点选「捷径图标」决定**——低频设置留在对话框，用户自己常用的那几项被「提拔」到一步可达的菜单里 `[文档]` [Customizing Style Menu](https://toslc.thinkorswim.com/center/howToTos/thinkManual/charts/Chart-Style-Settings/customizingstyle)。
- 图头一排：品种、Time frame、Style、Drawings、Studies、Patterns、Chart settings `[文档]` [Charts FAQ](https://toslc.thinkorswim.com/center/faq/Charts)。

**MetaTrader 5**
- F8 打开图表属性窗，里面有 Show grid、Show trade levels 等勾选 `[文档]` [Chart Settings](https://www.metatrader5.com/en/terminal/help/charts_advanced/charts_settings)。
- 同一个「显示网格」同时有 Ctrl+G 快捷键和 Charts 菜单里的 Grid 开关；交易位、交易历史的显隐能从图上右键菜单直接切 `[文档]` [Hot Keys](https://www.metatrader5.com/en/terminal/help/start_advanced/hotkeys)、[Chart Management](https://www.metatrader5.com/en/terminal/help/charts_advanced/charts_manage)。

**CVAT**
- 外观（Color by、Fill Opacity、Outlined borders、Show bitmap）放在右侧 Objects sidebar 底部的 Appearance 区，不在设置对话框里 `[文档]` [Objects sidebar](https://docs.cvat.ai/docs/annotation/annotation-editor/objects-sidebar/)。
- 亮度、对比度、网格放在 Image settings 面板，默认收着，点画布底部的图标展开 `[文档]` [Workspace](https://docs.cvat.ai/docs/annotation/annotation-editor/main-screen/)。
- 设置对话框（用户菜单 > Settings，或 F2）的 Workspace 页签里也有显示类开关，如 Always show object details `[文档]` [Settings](https://docs.cvat.ai/docs/annotation/annotation-editor/settings/)。第三个页签名 `[未核实]`。

**Label Studio**
- 每个区域（region）的显隐在 Regions 面板里逐条点 `[文档]` [Hotkeys and settings](https://labelstud.io/guide/hotkeys)。
- 标注界面的齿轮打开设置：快捷键开关、区域上显示标签名、文本行号、面板布局与显隐 `[文档]` [Label and annotate data](https://labelstud.io/guide/labeling)。

### 通用做法

**做法 1-1：把「显示哪一类东西」和「它长什么样」分两处。**
- 「长什么样」（颜色、字号、格式、刻度样式）几乎都进对话框或设置面板：TradingView、thinkorswim、MT5 都是。
- 「显示哪一类东西」分两种：
  - 按单个对象的显隐，贴着对象本身，一步到位：TradingView 图例的眼睛、Label Studio Regions 面板的逐条显隐；
  - 按整类的显隐，**对话框里有完整的一份，常切的那几个另给一个一步可达的入口**：MT5 的网格（F8 里 + Ctrl+G + Charts 菜单）、MT5 的交易位（F8 里 + 右键菜单）、TradingView 的 Hide 菜单、thinkorswim 让用户把常用项提拔进 Style 菜单。

解决什么问题：对话框负责「找得到全部」，一步入口负责「常用的不绕路」。两者不矛盾，同一个开关可以有两个入口。

适用前提：要先分清哪个开关是「看图过程中会反复切」、哪个是「设一次很久不动」，这得看实际使用，不能按名字猜。

**和原始问题第 7、8 条的关系（照实写）。** 证据支持第 8 条的「显示设置对话框」：所有看盘软件都有这样一个对话框。但证据**不**支持「显示类一律两级」：每一家都给看图中途要切的几项留了一步入口。所以 `ref peaks`、显示档位 `in_hit / qualified / detected` 该不该只放对话框，取决于用户看图时切它们的频率。若是一张图上反复切着对照，按惯例它们该在一步可达的位置，对话框里再放一份。这个频率要问用户或量，不要预设。

**做法 1-2：每个副图的控件叠在副图自己的左上角，不单独占一条。**
TradingView 每个 pane 的图例和 Hide、Settings 按钮都叠在画布左上角，悬停才显示按钮。

解决什么问题：控件就近，而且纵向一像素都不占。本页面 K 线图上方那条深色副图控件条正是反例。

适用前提：控件数少，一个 pane 两三个；用户熟练，不需要按钮常显来提醒。叠层会挡住 pane 左上角一小块数据，图例要半透明或可收起。

---

## 2. 面板显隐、布局放在哪

### 各软件怎么做

**VS Code**
- View > Appearance 菜单收着 Side Bar、Status Bar、Activity Bar 的开关和 Panel 位置 `[文档]` [Custom Layout](https://code.visualstudio.com/docs/configure/custom-layout)。
- 标题栏最右有 Customize Layout 按钮，一个下拉里集中所有面板开关和 Zen Mode、Full Screen 等 `[文档]` 同上。该页面检索摘要显示是较旧版本，具体菜单项可能已变 `[未核实]`。
- Ctrl+B 切 Primary Side Bar `[文档]` [User interface](https://code.visualstudio.com/docs/editing/getting-started/userinterface)。
- Activity Bar 上点当前已激活的图标会收起 Side Bar `[界面事实·无文档]`。

**JetBrains IDE**
- 工具窗口的按钮排在窗口四边的工具窗口条上，点一下开、再点收；Alt+1 这类快捷键直达；Shift+Esc 收当前，Ctrl+Shift+F12 一键收全部、再按恢复 `[文档]` [Tool windows](https://www.jetbrains.com/help/idea/tool-windows.html)。
- 工具窗口条本身、Status Bar、Navigation Bar 的显隐在 View | Appearance `[文档]` 同上，以及 [New UI](https://www.jetbrains.com/help/idea/new-ui.html)。

**Figma**
- Ctrl+\ 隐藏全部界面（左右栏、工具栏），Ctrl+Shift+\ 把左右栏收成最小；选中对象时右栏临时展开、取消选择后又收回 `[文档]` [Hide or minimize the UI](https://help.figma.com/hc/en-us/articles/41414918021271-Hide-or-minimize-the-UI)。

**MetaTrader 5**
- Ctrl+T 切 Toolbox，Ctrl+N 切 Navigator `[文档]` [Hot Keys](https://www.metatrader5.com/en/terminal/help/start_advanced/hotkeys)。View 菜单里的对应项，检索到的是 MetaEditor 的帮助，不是交易终端的 `[未核实]`。

**TradingView**
- 画图工具栏整条的显隐在左上角主菜单里，是一个滑块开关 `[文档]` [启用/禁用画图工具栏](https://www.tradingview.com/support/solutions/43000512928-how-can-i-enable-disable-the-drawings-toolbar/)。右侧有 widget bar 放 Watchlist、Details、News `[文档]` [Toolbars](https://www.tradingview.com/charting-library-docs/latest/ui_elements/Toolbars/)。

**Bloomberg Terminal**
- Launchpad 把一组面板存成「视图」，可指定开机时打开哪个 `[文档]` [Getting Started in Launchpad（大学图书馆指南）](https://my.lerner.udel.edu/wp-content/uploads/BB-Getting-Started-in-Launchpad.pdf)。

### 通用做法

**做法 2-1：面板的开关放在面板出现的那条边上，另有一个集中的「布局」入口和快捷键。**
- 边上的开关：VS Code Activity Bar、JetBrains 工具窗口条；
- 集中入口：View > Appearance、Customize Layout；
- 快捷键：Ctrl+B、Alt+1、Ctrl+\。

面板开关不和「图上画什么」放一个菜单。

解决什么问题：用户想收左栏时，眼睛本来就在左边；开关就在那儿，不用去页头找。集中入口兜底：面板收没了、边上的开关也看不见时，从那里找回来。

适用前提：面板个数少（本页面是左栏、右栏，或许加一个拓扑面板）时，「边上的开关 + 一个快捷键」就够了，集中的布局菜单可有可无。

**做法 2-2：一个「全收 / 全放」的总开关。**
JetBrains 的 Ctrl+Shift+F12、Figma 的 Ctrl+\、VS Code 的 Zen Mode 都是：一下子把画布让到最大，再按一下原样恢复。

解决什么问题：看大图时不必逐个关面板，看完也不必逐个找回来。

适用前提：只有画布是主角的工具才值得做；本页面的 K 线主图符合。

---

## 3. 偏好设置（语言、主题）放在哪

### 各软件怎么做

**VS Code**：设置编辑器管大多数偏好 `[文档]` [Settings](https://code.visualstudio.com/docs/configure/settings)；界面语言另有专门的 Configure Display Language 命令，写进的是 argv.json 而不是 settings.json `[文档]` [Display Language](https://code.visualstudio.com/docs/configure/locales)；Activity Bar 底部的齿轮（Manage）打开设置、主题 `[界面事实·无文档]`。

**JetBrains**：Ctrl+Alt+S 打开 Settings 对话框，主题在 Appearance & Behavior > Appearance；另有 Ctrl+` 的 Quick Switch Scheme 弹层，可以快速切主题、配色、视图模式 `[文档]` [User interface themes](https://www.jetbrains.com/help/idea/user-interface-themes.html)、[IDE viewing modes](https://www.jetbrains.com/help/idea/ide-viewing-modes.html)。

**thinkorswim**：右上角 Setup > Application Settings，General 页签里有 Look and feel（明暗、字号、配色）和 Language，**和图上的齿轮 Chart Settings 是两个入口** `[文档]` [thinkorswim Setup](https://toslc.thinkorswim.com/center/howToTos/thinkManual/Getting-Started/thinkorswim-Setup)。

**MetaTrader 5**：平台设置在 Tools > Options；**反例**：界面语言不在 Options 里，在 View > Language。这两句来自 MT5 官方帮助和发布说明的检索摘要（[Fundamental Analysis](https://www.metatrader5.com/en/terminal/help/charts_analysis/fundamental)、[发布说明](https://www.metatrader5.com/en/releasenotes/page2)），但具体哪一页的原文支持哪一句没有逐页核对 `[未核实]`。

**Figma**：微调步长等偏好在主菜单 > Preferences `[文档]` [Set nudge values](https://help.figma.com/hc/en-us/articles/4404575206295-Set-small-and-big-nudge-values)。**反例**：深色模式不在 Preferences，在 Actions menu 的视图类命令里（「Use dark mode」）`[文档]` [Actions menu](https://help.figma.com/hc/en-us/articles/23570416033943-Use-the-actions-menu-in-Figma-Design)。

**TradingView 网页版**：主题是左上角主菜单里的一个滑块 `[文档]` [Dark theme](https://www.tradingview.com/support/solutions/43000478062-how-to-enable-disable-dark-theme/)；界面语言在哪 `[未核实]`。

**CVAT**：页头用户菜单 > Settings，或 F2 `[文档]` [Settings](https://docs.cvat.ai/docs/annotation/annotation-editor/settings/)。

**Prodigy**：主题、侧栏显示哪些信息、历史条数都写在配置文件 prodigy.json 里，`[文档]` [Web Application](https://prodi.gy/docs/api-web-app)；界面上是否也能改，是我从「只写在配置里」推断的 `[未核实]`。

**Bloomberg**：个人默认（时区、币种、自动补全等）由一个专门的功能码管理，常见写法是 PDF `[文档]` [SFU 图书馆 tips](https://www.lib.sfu.ca/system/files/32883/bloomberg_tips_tricks_shortcuts.pdf)；也有指南写作 PDFU `[未核实]`。

### 通用做法

**做法 3-1：全局偏好和「这张图怎么显示」分两个入口；全局偏好放在应用级的菜单（用户菜单、主菜单、Setup）里，不放在工作工具栏上。**
thinkorswim 的 Setup 和 Chart Settings 分开，是最干净的样板。判据是作用范围：
- 偏好对整个程序、所有图都一样：语言、主题、快捷键；
- 显示设置跟着「现在看的这张图、这个任务」走。

解决什么问题：页头上每个控件都在提醒「这是你工作中要用的东西」，作用范围不同的东西并排摆，用户就得自己分辨哪个管全局、哪个管这张图。原始问题里「tip en/zh 为啥和 Topology / Sidebar / Slider 放一起」正是这一条：悬停说明的语言作用于整个页面，属于全局偏好；面板开关属于布局。光凭作用范围不同，就不该并排。tip 语言切得多不多（例如是否会为了对照中英说明来回切），按做法 6-1 不能按类别预设，待问用户；切得多的话，就放在应用菜单第一层（做法 3-2），仍不和面板开关并排。

适用前提：只要有超过一两项全局偏好就成立。如果全局偏好只有一项（比如只有 tip 语言），可以不单开设置页，放进一个应用菜单或「显示设置」对话框底部的独立小节，但不和面板开关并排。

**做法 3-2（反例给的修正）：偏好不是一律藏深。** 用户确实常切的偏好，可以放在应用菜单的第一层。Figma 的深色模式、MT5 的 View > Language、JetBrains 的 Quick Switch 都是这样；但它们仍然在菜单里，不在工作工具栏上。

---

## 4. 系统通知放在哪（重点：不挤占主画布纵向空间）

本页面 K 线图上方的提示条现在混着几种性质不同的消息。我只对提示条组件的模板做了一次 grep，按其中的测试标记粗译，大致有：标注读不出、指纹不符、冲突清单、`same_name` 清单、链接问题、删除后的撤销、转文字后的撤销、合并后的撤销、保存失败。确切的种类和叫法以 inventory 的盘点为准；下表最后一列只是示意怎么对号。商业软件不按「是不是提示」把它们放一处，而是**按消息的性质分流**。下面先列各家，再按性质归纳。

### 各软件怎么做

**VS Code**
- 通知从右下角浮出，分 information、warning、error、progress；准则要求只在必要时发、一次只显示一条、多条合成一条、每条都给「Do not show again」；低优先级的进度放状态栏 `[文档]` [Notifications](https://code.visualstudio.com/api/ux-guidelines/notifications)。
- 状态栏右侧有铃铛，点开是通知中心，收着所有通知；开 Do Not Disturb 后弹窗不再浮出，但都还在通知中心里 `[文档]` [User interface](https://code.visualstudio.com/docs/editing/getting-started/userinterface)、[1.69 发布说明](https://code.visualstudio.com/updates/v1_69)。DND 是否也压住 error 弹窗，新旧文档说法不一 `[未核实]`。
- 进度通知被关掉而操作还在跑时，进度转到状态栏上继续显示 `[文档]` [1.43 发布说明](https://code.visualstudio.com/updates/v1_43)。
- 状态栏左侧放「整个工作区」的状态，右侧放「当前文件」的状态；准则要求克制，条目少 `[文档]` [Status Bar](https://code.visualstudio.com/api/ux-guidelines/status-bar)。

**JetBrains**
- 平台准则把通知分三种：要求立刻处理的用 alert；重要但不急、能绑到某个具体组件（编辑器、工具窗口、对话框）上的用 banner，最多两句话、两个操作，绑不到具体组件就不该用 banner；其余用右下角 balloon，「不打断工作流」 `[文档]` [Notifications](https://plugins.jetbrains.com/docs/intellij/notification-types.html)、[Banner](https://plugins.jetbrains.com/docs/intellij/banner.html)、[Balloons](https://plugins.jetbrains.com/docs/intellij/notification-balloons.html)。
- 用户可按事件组设弹法：balloon、sticky balloon、只进 Notifications 工具窗口、不弹 `[文档]` [IDE Notifications](https://www.jetbrains.com/help/idea/notifications.html)。

**Gmail**（撤销型确认的典型）：发送后左下角出现「Message sent」，带 Undo 和 View message，撤销窗口 5～30 秒可设 `[文档]` [Send or unsend](https://support.google.com/mail/answer/2819488)。

**Material Design 的 snackbar 准则**：出现在屏幕底部、短暂、不挡用户继续浏览；同一时刻只显示一条；要让用户反悔就给一个 Undo；带操作的 snackbar 应停留到用户处理或关掉；网页上不要只用自动消失的 snackbar，要另有就地的反馈 `[文档]` [M3 Snackbar guidelines](https://m3.material.io/components/snackbar/guidelines)。

**Figma**：画布底部会冒出黑色小提示，用户在论坛抱怨关不掉 `[文档]` [论坛帖](https://forum.figma.com/t/how-do-you-disable-this-canvas-alert/18857)；插件接口 figma.notify 在底部显示约 3 秒 `[文档]` [figma.notify](https://developers.figma.com/docs/plugins/api/properties/figma-notify)。这些提示里是否带 Undo `[未核实]`。Google Docs 的撤销提示 `[未核实]`。

**CVAT**：Save 按钮本身显示保存进行中，保存状态挂在保存按钮上 `[文档]` [Menu and Navigation Bar](https://docs.cvat.ai/docs/annotation/annotation-editor/navbar/)。

**Atlassian 设计系统**：flag（角落小卡片）用于确认、提醒这类不需要多少交互的消息；会丢数据、丢功能的严重消息用 banner；必须立刻处理的用 modal；与某个任务步骤相关的重要信息用就地的 inline message `[文档]` [Flag](https://atlassian.design/components/flag/usage)、[Modal dialog](https://atlassian.design/components/modal-dialog/usage)。

**NN/g**：被动通知（不要求用户做什么）的典型形态是图标上的计数记号（badge）或角落里的小型非模态弹层；它们容易被忽略，所以关键信息不能只靠它；通知与某个元素有关时，把记号挂在那个元素上 `[文档]` [Indicators, Validations, and Notifications](https://www.nngroup.com/articles/indicators-validations-notifications/)。

### 按消息性质分流（通用做法）

| 性质 | 商业软件的做法 | 纵向代价 | 本页面里大致对得上的 |
|---|---|---|---|
| A. 刚做完的操作的确认，带撤销 | 底部浮出的 snackbar / toast，一次一条，带 Undo；有操作时不自动消失或停留够长（Gmail、Material） | **0**，但浮层会盖住画布一角 | 删除、合并、转文字之后的撤销 |
| B. 一直成立的状态（不处理也能继续干活） | 状态栏上的一个小条目或图标，点开看详情（VS Code 状态栏、CVAT 的 Save 按钮自带状态） | 若已有状态栏：**0**；为它新开一条状态栏：固定一行 | 标注读不出、指纹不符 |
| C. 要用户看一眼、点掉的，带多行明细 | 计数记号挂在已有控件上（铃铛、相关按钮），明细收在点开的面板或工具窗口里（VS Code 通知中心、JetBrains Notifications 工具窗口、NN/g 的 badge） | **0**（记号）；明细只在点开时占地方，而且是浮层或侧栏 | 冲突清单、`same_name` 清单 |
| D. 必须先处理、否则会丢东西 | alert / modal，或页面顶部的 banner（JetBrains alert、Atlassian banner 和 modal） | banner 把内容往下推一条；modal 不占，但挡住一切 | 保存失败 |

表里没归的「链接问题」：如果它是用户刚打开某个链接后的一次性告知、没有撤销，就归 A 的浮层，但要点掉才消失，不自动消失。如果它的意思是这个链接一直打不开，就归 B。具体是哪种，以 inventory 的盘点为准。

**做法 4-1：只有 D 类配得上「推开画布」；A、B、C 都有不占纵向空间的放法。**
本页面现在的毛病是把 C 类（`same_name` 那种带多行明细的清单）当成 D 类处理：做成 banner，常驻在画布上方，于是挤压 K 线图。按惯例：
- C 类应缩成一个带数字的记号；
- 明细进弹层，或进已有的右侧栏；
- 记号最好挂在跟它相关的控件上，例如 `same_name` 关乎特征名，可以挂在特征列表旁（NN/g 的「记号挂在相关元素上」，JetBrains 的「banner 绑得到具体组件才用」）。

**做法 4-2：A 类撤销提示用一条底部浮层，一次只留一条。**
- 带 Undo 的浮层不要几秒就消失（Material 原话：带操作的停到用户处理；网页上不要只靠自动消失）；
- 新的一条顶替旧的；
- 浮层放在画布上最不碍事的角落。K 线图右侧是最新数据，左下角通常比右下角好，这一点要按本页面的实际图看。

**做法 4-3：要有一个「错过的消息去哪找」的地方。**
VS Code 的通知中心、JetBrains 的 Notifications 工具窗口都是这个角色：浮层消失或被关掉以后，消息还在。对只有一个用户的小工具，这不必是完整的通知中心；点开记号能看到最近几条就够了。

**适用前提与注意：**
- 严重程度不能只靠颜色表达。VS Code、JetBrains 惯用红、黄来区分 error 和 warning，这对本页面的用户不成立：用户色盲，按冷暖和深浅分颜色，见用户级配色规则。Bloomberg 也因为估计有约 2 万用户色觉异常，把涨跌配色改成了蓝和红 `[文档]` [Designing the Terminal for color accessibility](https://www.bloomberg.com/company/stories/designing-the-terminal-for-color-accessibility/)。区分性质要靠位置、图标、文字标识符，以及是否带按钮。
- 浮层会盖住画布。消息频繁、而且盖住的恰是要看的数据时，状态栏那一行的固定代价反而划算。本页面的撤销提示是用户自己操作后才出现的，频率由用户控制，浮层合适。
- 「一次只显示一条」的前提是消息之间互不依赖；冲突清单这种要逐条看的，用 C 类的「记号 + 明细」，不要排成一串 toast。

---

## 5. 流程、步骤进度放在哪

### 各软件怎么做

- **NN/g 论向导**：向导适合用户不熟、或很少做的流程；对常做这件事的用户，应另给更快的路径。步骤指示器要展示全部步骤并标出当前一步，通常横排在页面顶部，或竖排在左侧 `[文档]` [Wizards](https://www.nngroup.com/articles/wizards/)、[Navigation: You Are Here](https://www.nngroup.com/articles/navigation-you-are-here/)。长时间、估不出百分比的流程，列出已完成和剩下的步骤、标出当前步 `[文档]` [Designing for Long Waits](https://www.nngroup.com/articles/designing-for-waits-and-interruptions/)。
- **Atlassian progress tracker**：横排步骤条，步骤有四种状态：已到过、当前、未到、不可用；有紧凑的间距档 `[文档]` [Progress tracker](https://atlassian.design/components/progress-tracker/examples)。
- **Prodigy**：进度放在左侧栏的进度小部件里，显示已标数量和进度，可选显示接受、拒绝、跳过各多少；侧栏同时有最近十条决定的历史，可点回去改 `[文档]` [Web Application](https://prodi.gy/docs/api-web-app)。
- **CVAT**：任务的状态（New、In Progress、Completed 等）不常驻，从页头的 Menu 里改；任务列表页用进度条按阶段显示 `[文档]` [Menu and Navigation Bar](https://docs.cvat.ai/docs/annotation/annotation-editor/navbar/)、[Tasks](https://docs.cvat.ai/docs/workspace/tasks-page/)。
- **Label Studio**：标注流（label stream）连续推下一个任务；有没有常驻的进度显示 `[未核实]` [Label and annotate data](https://labelstud.io/guide/labeling/)。
- **VS Code**：低优先级的后台进度放状态栏 `[文档]` [Status Bar](https://code.visualstudio.com/api/ux-guidelines/status-bar)。
- **JetBrains 新界面**：页头工具栏放 Project、VCS（当前分支）、Run 这几个小部件，一眼看到「现在在哪个项目、哪个分支、跑着什么」，点开是下拉操作 `[文档]` [New UI](https://www.jetbrains.com/help/idea/new-ui.html)。

### 通用做法

**做法 5-1：熟练用户反复走的流程，常驻的是一行紧凑步骤条（全部步骤用短词排开、标出当前步），逐步说明和数字收进点开的面板；不要带上一步 / 下一步和逐步说明的向导形态。**

证据：
- NN/g 一面说向导（带逐步说明和上一步、下一步）适合不熟、少做的流程，一面要求「列出全部步骤并标出当前步」；
- Atlassian 的 progress tracker 有紧凑间距档；
- Prodigy 的侧栏进度常显但很小。

**和用户第 1 条的关系：相容。** 第 1 条定的样子正是上面的形态：
- 四步排开、标当前步、每步写该谁；
- answer 那步带题数，再加轮次和「在修」「待合」；
- 说明和本轮数字进点开的面板。

这里没有理由偏离。如果为了省宽度只留当前一步（像 JetBrains 页头 VCS 小部件那样只显示一个状态），那才算偏离第 1 条：代价是看不到下一步该谁，换来的只是几个词的宽度。不推荐。

适用前提：步骤个数少（四步）且固定、用户熟。如果流程会分叉，或步骤经常变，逐步说明常显的价值就回来了。

**做法 5-2：进度小部件放在页头左侧，或状态栏左侧（作用于整个工作区的位置），不放进画布区域。**
VS Code 状态栏「左边放工作区级、右边放文件级」的分法可以照搬：流程、轮次是整个会话级的，K 线图上的读数是当前图级的。

---

## 6. 高频和低频怎么分层；对话框和弹出层各适合什么

### 各软件怎么做

**一步可达（高频）**
- 常驻工具栏：TradingView 顶部的周期、指标，thinkorswim 图头一排；
- 快捷键：VS Code 的 Ctrl+B，JetBrains 的 Alt+1，MT5 的 Ctrl+G、Ctrl+T、Ctrl+N。

出处见第 1、2 节。

**两步（低频）**
- 设置对话框：TradingView 齿轮、thinkorswim Chart Settings、MT5 F8、JetBrains Ctrl+Alt+S；
- 菜单：View > Appearance、Figma Actions menu。

**用户把常用项提拔到一步**：thinkorswim 的 Style 菜单捷径（见第 1 节），以及 My Tools 工具条（最多 25 个按钮）`[文档]` [My Tools](https://toslc.thinkorswim.com/center/howToTos/thinkManual/charts/Useful-Tools/My-Tools)；JetBrains 右键 Add to Main Toolbar `[文档]` [New UI](https://www.jetbrains.com/help/idea/new-ui.html)。

**NN/g 的渐进披露**：常用的放第一层，少用的放第二层；用使用频率数据决定谁放哪层；第二层太多会让人被导航拖累 `[文档]` [Progressive Disclosure](https://www.nngroup.com/articles/progressive-disclosure/)。

**对话框与弹出层的判据**
- Apple HIG：popover 用于少量信息或几项相关功能，交互后会消失，所以功能要少；适合宽屏 `[文档]` [Popovers](https://developer.apple.com/design/human-interface-guidelines/popovers)。sheet / 对话框用于「做完一件有范围的事再回来」 `[文档]` [Sheets](https://developer.apple.com/design/human-interface-guidelines/sheets)。
- NN/g：模态只在「不处理就没法继续」时用；不关键的用非模态。表单不要放在点外面就会关的非模态弹层里，容易误关丢输入 `[文档]` [Modal & Nonmodal Dialogs](https://www.nngroup.com/articles/modal-nonmodal-dialog/)。
- Atlassian：popup 用于少量信息加控件；modal 用于需要立刻完成的任务，用得越少越好，也不该装复杂交互或大表格 `[文档]` [Modal dialog](https://atlassian.design/components/modal-dialog/usage)。
- 实例：
  - JetBrains Quick Switch 在高亮某个主题停 3 秒就预览效果 `[文档]` [User interface themes](https://www.jetbrains.com/help/idea/user-interface-themes.html)；
  - CVAT 的 Image settings 是画布底部展开的非模态面板，调亮度时图就在旁边 `[文档]` [Workspace](https://docs.cvat.ai/docs/annotation/annotation-editor/main-screen/)；
  - TradingView 设置对话框打开时改动是否实时反映到图上 `[未核实]`。

### 通用做法

**做法 6-1：按「看图过程中会不会切」分层，不按「是不是显示类」分层。**
- 一张图上来回切着对照的：一步，常驻按钮或快捷键；
- 换一种工作方式时才动、或设一次就不动的：两步，菜单或对话框。

同一个开关可以两处都有（见做法 1-1）。

解决什么问题：「显示控制都是低频」这个判断对一部分显示项成立，对另一部分不成立。按类别一刀切，会把高频项也藏起来，用户每次都要多点一下。

适用前提：要知道每个开关的实际使用频率。商业软件靠使用数据，这里只有一个用户，直接问他或看他的操作最便宜。

**做法 6-2：弹出层（popover）还是对话框，看两件事：改的时候要不要同时看着图，改动是不是立即生效。**
- 选 popover（非模态、锚在按钮下、点外面就关）：改了立即在图上看到效果；项目少，一屏放得下；没有要填写的文本输入。显示开关、档位、peaks 这类勾选项多半属于这一类。
- 选对话框（居中，可以是模态）：项目多，要分组或分页签；改动要一起确认或取消；有文本输入，误关会丢输入。
- 折中做法（CVAT Image settings 那种）：非模态的面板，开着时图照样能看能操作。

适用前提：本页面屏幕宽、显示项十来个以内，按 Apple HIG 的说法正是 popover 的适用场景。

---

## 7. 「模式 / 工作区」怎么切换

### 各软件怎么做

- **Blender**：页顶 Topbar 上一排 workspace 页签（Layout、Modeling、Sculpting…），每个页签是一整套面板布局；点页签切换，Ctrl+PageUp/PageDown 轮换 `[文档]` [Workspaces](https://docs.blender.org/manual/en/latest/interface/window_system/workspaces.html)。
- **CVAT**：页头右侧一个 Workspace 下拉，选 Standard、Attribute annotation、Single Shape、Tag annotation、Review，每种模式开放不同的操作 `[文档]` [Menu and Navigation Bar](https://docs.cvat.ai/docs/annotation/annotation-editor/navbar/)、[Manual QA](https://docs.cvat.ai/docs/qa-analytics/manual-qa/)。
- **Figma**：工具栏上一个 Design / Dev Mode 开关，Shift+D 切换 `[文档]` [Guide to Dev Mode](https://help.figma.com/hc/en-us/articles/15023124644247-Guide-to-Dev-Mode)。
- **JetBrains**：Distraction-free、Zen、Presentation 这些视图模式从 View | Appearance 或 Quick Switch 进 `[文档]` [IDE viewing modes](https://www.jetbrains.com/help/idea/ide-viewing-modes.html)；VS Code 的 Zen Mode 从 Customize Layout 或 Ctrl+K Z 进 `[文档]` [Custom Layout](https://code.visualstudio.com/docs/configure/custom-layout)。
- **NN/g 论模式**：用户没意识到当前处在哪个模式时，会发生「模式失误」；建议当前模式至少有两处可见标识（例如切换控件高亮，再加光标变化）；出错代价大的地方慎用模式 `[文档]` [Modes in User Interfaces](https://www.nngroup.com/articles/modes/)。

### 通用做法

**做法 7-1：控件形态按「模式个数 × 切换频率」选。**

| 模式个数与切换频率 | 控件 | 例子 |
|---|---|---|
| 两种，常切 | 开关 / 分段按钮 + 快捷键 | Figma 的 Design / Dev |
| 三到六种，常切，想一眼看到全部 | 一排页签 | Blender 的 workspace |
| 种类多，或偶尔切 | 下拉 | CVAT 的 Workspace |
| 「把界面收干净」一类的视图模式 | 菜单项 + 快捷键 | Zen、Distraction-free |

**两个层次分开**：
- 整页换一套布局（Blender 的 workspace，对应本页面「标注 / 扫描」两块）用页签，放在页面最外层、最上面；
- 同一套布局里换看法（CVAT 的 Standard / Review，对应本页面的 annotate / compare / app）用页签内部的分段按钮或下拉。

不要把两层做成同一种控件、并排放。

解决什么问题：用户一眼看出「我现在在哪一层的哪一种」，减少模式失误。

适用前提：模式的个数要稳定。如果以后会频繁加模式，页签会挤，届时再改下拉。

**做法 7-2：当前模式至少有两处可见标识。**
- 一处是切换控件自身的选中态；
- 另一处是内容里能看出来的差异，例如画布上的标题、左栏的内容不同。

本页面的用户色盲，选中态不能只靠换颜色；要靠底色深浅、边框或粗细。

---

## 8. 不该照搬的

前提：一个熟练用户、网页、宽屏、页头控件十来个。下面这些做法的初衷，是应付控件成百、用户各式各样、或者桌面程序有系统菜单栏，搬过来反而是负担。

1. **完整的菜单栏（File / Edit / View / Tools）。** 桌面程序用它兜几百条命令。十来个控件套上菜单栏，等于凭空给每个东西加一层。需要兜底时，一个「更多」按钮菜单就够。
2. **命令面板（VS Code 的 Ctrl+Shift+P）。** 它的价值在命令多到记不住。控件十来个时，它解决的问题不存在。
3. **可自定义的工具栏（thinkorswim My Tools、JetBrains 的 Customize Main Toolbar、thinkorswim 的 Style 菜单捷径）。** 用户各不相同，厂商才让每个人自己挑。只有一个用户时，直接把他常用的那几个放上去就行，「自定义」这个功能本身是多余的界面。要借鉴的是思路（常用项提拔到一步），不是这套机制。
4. **按事件组配置弹法的通知设置、Do Not Disturb（JetBrains、VS Code）。** 这是为几十个插件争抢注意力准备的。本页面的消息种类是固定的十来种，分流规则直接写死在设计里（第 4 节的 A/B/C/D），不需要给用户留配置。
5. **完整的通知中心。** 有「错过的消息去哪找」的需要（做法 4-3），但一个能看最近几条的弹层就够，不必做成可筛选、可分组的历史列表。
6. **多页签、几十项的设置对话框（TradingView 四五个页签）。** 显示项十来个时，一个不分页签、分几个小节的弹层就放得下。分页签只会让用户多猜一次东西在哪页。
7. **向导形态（带上一步 / 下一步、每步一段说明常显）。** 这是给不熟的人领路的（NN/g）。用户熟悉这四步，常驻一行短词步骤条即可，说明进面板（做法 5-1，与用户第 1 条一致）。
8. **保存 / 命名多套布局（Bloomberg Launchpad 的视图、Blender 新建和重命名 workspace）。** 这是给多任务、多屏、多用户的。本页面的两块（标注 / 扫描）是固定的，用固定页签即可。
9. **只有图标、不带文字的按钮条（VS Code Activity Bar、JetBrains 工具窗口条的图标）。** 图标是为了在很窄的边条里放很多入口，代价是要学。本页面面板少，而且用户的界面文字规范要求固定内容用简短的标识符文字（见 `~/.claude/rules/ui-text-style.md`）。用短文字标签更清楚，代价只是多几个字的宽度。
10. **靠红、黄、绿表达严重程度和状态。** 商业软件普遍这么做。对本页面用户不成立，见第 4 节的注意事项。
11. **自动几秒就消失的重要提示。** 商业软件常用它降低打扰，Material 自己也说网页上不要只靠它。用户可能正盯着 K 线没看到，所以带撤销、要确认的消息不能自动消失。
12. **悬停才出现的控件，要谨慎搬。** TradingView 的图例按钮悬停才出现，换来画布干净；用户熟练，这条可以用。但它会让「有这个功能」变得看不见。用户的原则是查看能力「可以不看、不该没有」，所以悬停才出现的只能是一步捷径；对话框或弹层里必须另有一个常显的完整入口，两处都有。

---

## 附：出处清单

- TradingView：[Supercharts 入门](https://www.tradingview.com/support/solutions/43000746464-getting-started-with-supercharts/)、[图例按钮](https://in.tradingview.com/support/solutions/43000539711)、[图例改版](https://www.tradingview.com/blog/en/the-new-chart-legend-redesign-14700)、[隐藏全部画线](https://www.tradingview.com/support/solutions/43000484608-how-to-show-hide-all-drawings-on-the-chart/)、[画图工具栏开关](https://www.tradingview.com/support/solutions/43000512928-how-can-i-enable-disable-the-drawings-toolbar/)、[Toolbars](https://www.tradingview.com/charting-library-docs/latest/ui_elements/Toolbars/)、[Dark theme](https://www.tradingview.com/support/solutions/43000478062-how-to-enable-disable-dark-theme/)
- thinkorswim：[Charts FAQ](https://toslc.thinkorswim.com/center/faq/Charts)、[General Settings](https://toslc.thinkorswim.com/center/howToTos/thinkManual/charts/Chart-Style-Settings/general)、[Customizing Style Menu](https://toslc.thinkorswim.com/center/howToTos/thinkManual/charts/Chart-Style-Settings/customizingstyle)、[My Tools](https://toslc.thinkorswim.com/center/howToTos/thinkManual/charts/Useful-Tools/My-Tools)、[Setup](https://toslc.thinkorswim.com/center/howToTos/thinkManual/Getting-Started/thinkorswim-Setup)
- MetaTrader 5：[Chart Settings](https://www.metatrader5.com/en/terminal/help/charts_advanced/charts_settings)、[Chart Management](https://www.metatrader5.com/en/terminal/help/charts_advanced/charts_manage)、[Hot Keys](https://www.metatrader5.com/en/terminal/help/start_advanced/hotkeys)
- Bloomberg：[Concealing complexity](https://www.bloomberg.com/company/stories/how-bloomberg-terminal-ux-designers-conceal-complexity/)、[Color accessibility](https://www.bloomberg.com/company/stories/designing-the-terminal-for-color-accessibility/)、[Launchpad 指南](https://my.lerner.udel.edu/wp-content/uploads/BB-Getting-Started-in-Launchpad.pdf)
- CVAT：[Settings](https://docs.cvat.ai/docs/annotation/annotation-editor/settings/)、[Objects sidebar](https://docs.cvat.ai/docs/annotation/annotation-editor/objects-sidebar/)、[Workspace](https://docs.cvat.ai/docs/annotation/annotation-editor/main-screen/)、[Navbar](https://docs.cvat.ai/docs/annotation/annotation-editor/navbar/)、[Manual QA](https://docs.cvat.ai/docs/qa-analytics/manual-qa/)
- Label Studio：[Hotkeys and settings](https://labelstud.io/guide/hotkeys)、[Labeling](https://labelstud.io/guide/labeling)
- Prodigy：[Web Application](https://prodi.gy/docs/api-web-app)
- VS Code：[User interface](https://code.visualstudio.com/docs/editing/getting-started/userinterface)、[Custom Layout](https://code.visualstudio.com/docs/configure/custom-layout)、[Notifications UX](https://code.visualstudio.com/api/ux-guidelines/notifications)、[Status Bar UX](https://code.visualstudio.com/api/ux-guidelines/status-bar)、[Display Language](https://code.visualstudio.com/docs/configure/locales)、[1.69](https://code.visualstudio.com/updates/v1_69)、[1.43](https://code.visualstudio.com/updates/v1_43)
- JetBrains：[Tool windows](https://www.jetbrains.com/help/idea/tool-windows.html)、[New UI](https://www.jetbrains.com/help/idea/new-ui.html)、[Notifications（IDE）](https://www.jetbrains.com/help/idea/notifications.html)、[Notification types](https://plugins.jetbrains.com/docs/intellij/notification-types.html)、[Banner](https://plugins.jetbrains.com/docs/intellij/banner.html)、[UI themes](https://www.jetbrains.com/help/idea/user-interface-themes.html)、[Viewing modes](https://www.jetbrains.com/help/idea/ide-viewing-modes.html)
- Figma：[Hide or minimize the UI](https://help.figma.com/hc/en-us/articles/41414918021271-Hide-or-minimize-the-UI)、[Actions menu](https://help.figma.com/hc/en-us/articles/23570416033943-Use-the-actions-menu-in-Figma-Design)、[Dev Mode](https://help.figma.com/hc/en-us/articles/15023124644247-Guide-to-Dev-Mode)、[Nudge](https://help.figma.com/hc/en-us/articles/4404575206295-Set-small-and-big-nudge-values)
- Blender：[Workspaces](https://docs.blender.org/manual/en/latest/interface/window_system/workspaces.html)
- 规范：[NN/g Progressive Disclosure](https://www.nngroup.com/articles/progressive-disclosure/)、[NN/g Modal & Nonmodal](https://www.nngroup.com/articles/modal-nonmodal-dialog/)、[NN/g Indicators/Notifications](https://www.nngroup.com/articles/indicators-validations-notifications/)、[NN/g Modes](https://www.nngroup.com/articles/modes/)、[NN/g Wizards](https://www.nngroup.com/articles/wizards/)、[Material Snackbar](https://m3.material.io/components/snackbar/guidelines)、[Apple Popovers](https://developer.apple.com/design/human-interface-guidelines/popovers)、[Apple Sheets](https://developer.apple.com/design/human-interface-guidelines/sheets)、[Atlassian Modal](https://atlassian.design/components/modal-dialog/usage)、[Atlassian Flag](https://atlassian.design/components/flag/usage)、[Atlassian Progress tracker](https://atlassian.design/components/progress-tracker/examples)、[Gmail Undo send](https://support.google.com/mail/answer/2819488)
