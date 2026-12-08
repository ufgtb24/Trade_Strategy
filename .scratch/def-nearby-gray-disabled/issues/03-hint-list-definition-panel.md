# 定义面板；「[」特征列表每条一行，定义显示在面板里

Status: ready-for-agent
Progress: done
Claimed: 2026-12-08 parallel-tickets ticket-03 @ worktree impl/03-hint-list-definition-panel
Blocked by: none

本文件中所有项目内路径均相对 repo root。

## Purpose

用户从列表里挑特征时，一屏看得到更多条，移到哪条就在旁边的面板里看得到它的完整定义，并且一眼知道这条是有定义可依、还是只能凭名字挑。这个面板同时是以后在原话里看、写、改定义的地方（票 01）。

## Source

- spec `.scratch/def-nearby-gray-disabled/spec.md`：「一、定义面板」全节（用户定下的 1～4，D1～D4）；「二、『[』特征列表：每条一行」全节（用户定下的 1～4，D5～D8）；「各票共用的执行边界」。
- 现状：见 spec「现状」最后一条。列表的候选、排序、筛选规则在 `path2_web_ui/src/annotate/hints.ts` 的模块说明（「打了触发字」一段）。

## Inherited Direction

- 共用执行边界全部。
- **定义面板是一个独立的面板：长了能滚、能拖着移动、没定义的写 `no def`。** 用户要它是因为定义可以很长（如「派发」），又不能挡住原话。列表和原话里的引用（票 01）用同一个，所以做成两处都能用的一块，不写死在列表里。
- **每条一行、定义在选中行右侧的面板里**，是用户逐字定的排版，不换成别的排法（就地展开、保留第二行等已被他的方案取代）。
- **列表里的线只回答有没有定义**：有定义实线，没定义不画。只改这个列表。别处的虚线不动，防的是：原话里没定义的特征不画线，就和普通的字分不开。
- **排序、筛选不变。** 「有定义的排前面」「连定义里的字一起筛」明确不做。
- 列表里的面板只读（D7）：写与改在票 01，从原话里的引用进。

## What to build

- 定义面板（D1～D3）：
  - 写特征名和定义全文，多行照原样；比面板高时在面板里滚动；没定义写 `no def`；
  - 按住页头拖动，整块留在窗口里；拖过之后留在放下的地方，内容照旧跟着换；关掉再开回到默认位置；
  - 不抢输入焦点；
  - 留出票 01 要用的口子：面板显示哪个特征、能不能写，由用它的一方给。本票只做只读的用法。
- 「[」或「【」打开的那一列，每条特征一行：种类、名字、处数（处数那个能点开对照窗的小按钮照旧）。去掉第二行（定义头一句与 `no def`）。
- 名字下的线：有定义的实线，没定义的不画线。
- 列表上的用法：面板跟着选中的那一行（D5），默认出现在它右侧，放不下时到左侧（D6）；鼠标从那一行移进面板时面板不关；接着打字照旧筛列表；列表关了面板也关。
- 范围照 D8：只有触发字打开的这一列。
- 浏览器自带的悬停提示不动（D4）。
- 文字（随本票改）：
  - `.scratch/feature-unification/spec.md` 第 7 节里说触发字列表每条怎么显示的句子；
  - `.scratch/annotation-path2/spec.md` 6.13「提示列表的其余规矩」一条；
  - `.scratch/annotation-path2/manual.md` 步骤 ⑤「提示」一条；
  - `path2_web_ui/src/annotate/hints.ts` 与原话编辑器组件模块说明里说这一列显示的句子。

## Scope and exclusions

- 不改候选怎么取、怎么排、怎么筛，不改挑一条之后插进原话的东西。
- 不改边打字边出的提示、挂着 node 时的提示、给框起名时的提示，不改「看得见已有的」那几条。
- 不改原话、定义的只读显示、对照窗、框的 note 里的实线与虚线。
- 面板里不做任何写操作；原话工具行的 `def` 入口不在本票（都在票 01）。

## Acceptance criteria

都在临时后端加临时标注目录上验（预置：一个定义有多行且长过面板的特征、一个定义只有一句的特征、一个没定义的特征）：

- 打「[」：每条特征只占一行；有定义的名字下是实线，没定义的没有线。
- ↑↓ 移到有定义的那条：右侧面板显示它的定义全文；长的那条在面板里能滚到最后一行。
- 移到没定义的那条：面板里是 `no def`。
- 鼠标悬停另一条：面板换成那一条的；鼠标移进面板滚动时面板不关。
- 按住面板页头把它拖到一边：面板留在放下的地方，整块在窗口里；再 ↑↓ 换一条，面板不跳回去，内容换成新的那条。
- 面板开着时继续打字：列表照名字筛，输入焦点没离开原话；筛到零条时面板不留。
- 把反馈面板拖到窗口右边缘再打「[」：面板出现在列表左侧，整块在窗口里。
- 挑一条（Enter 或点）：插进原话的东西和本票之前一样，面板随列表一起关。
- 边打字边出的提示外观与本票之前一致（对比截图）。
- 原话里一个没定义的特征仍画虚线。
- 排序、筛选与本票之前一致：给出本票前后同一份预置数据下列表次序相同的证据。
- 完成记录写明面板留给票 01 的口子是什么（怎么告诉它显示哪个特征、能不能写）。
- 截图（有定义、长定义滚动、没定义、弹到左侧、拖开之后各一张）进 `.scratch/def-nearby-gray-disabled/evidence/03/`；新上的固定文字与悬停中英两版列进完成记录。
- 前端构建（`npm run build`，含类型检查）通过；相关单测、e2e 比基线没有新增失败；合回前全量只剩登记过的已知失败；改动文件里 grep `docs/research` 为空。
- 未安排人审：面板的大小与位置顺不顺眼、跟着鼠标走会不会晃眼、拖起来顺不顺手；原因：票 01 只经面板这个组件用它，样子不对改组件即可，不用返工；日常使用就看得出。

## Comments

- 2026-12-08 发布。人审规划照 `docs/agents/review-planning.md` 写：没有 build-on point，不设人审闸；发布时已在对话里告知用户。
- 2026-12-08 同日改写（未开工）：用户定「定义显示在独立、可拖动的面板里，原话里的引用也用它」。面板从「列表旁的一块」改成两处共用、能拖动的一块，票 01 以本票为前置。
- 暂停 2026-12-08（parallel-tickets，等用户）：Q01。代码、单测、e2e、独立审查与修正、截图都已提交在 `impl/03-hint-list-definition-panel`（0edfb34，worktree `Trade_Strategy-03-hint-list-definition-panel`）；调度分支没前进，已合过（Already up to date）。全量只差 `tests/news_sentiment/test_filter.py`、`test_time_decay.py` 两个文件：要从 HuggingFace 下模型，网络下不动，见 [Q01](../questions/Q01-news-model-download.md)。恢复：用户答 Q01 后说「继续 03」；选 A 就按合回流程合回、在完成记录里列这两个文件没跑；选 B 先补跑这两个文件（`run_suite.py run --only tests/news_sentiment/test_filter.py tests/news_sentiment/test_time_decay.py`），过了再合回。
- 恢复 2026-12-08（parallel-tickets）：ticket-03 继续

## 完成记录

2026-12-08 ticket-03。分支 `impl/03-hint-list-definition-panel` 最后一次代码提交 `0edfb34`，合进调度分支后的票分支尖 `d541525`，合回提交 `294eb23`（`--no-ff`）。

### 做成了什么

- **定义面板**（`path2_web_ui/src/components/DefinitionPanel.vue`，几何在 `definitionPanel.ts`）：
  - 页头写特征名，正文写定义全文，多行照原样。写到别的特征的名字照 `selection` 页那一格的只读画法画线：有定义的实线、没定义的虚线；退出的字划掉。只看不点。
  - 没定义写 `no def`。正文比面板高时在面板里滚，滚到头不带着外面滚。
  - 默认贴在锚的右边、上沿对齐；右边放不下到左边。
  - 按住页头拖动，整块留在窗口里（和反馈面板同一条 `clampToViewport`）。拖过之后留在放下的地方，只换内容；面板卸载后再开回到默认位置。
  - 整块按下不取得焦点，没有 tabindex。层级 10000005：压过作答面板与图上的悬停提示，在对照窗之下。
- **「[」/「【」那一列**（`LinesEditor.vue`）：
  - 每条一行：种类、名字、处数。名字放不下截断。第二行（头一句、`no def`）去掉了。
  - 名字下有定义的实线，没定义的不画线；只改这一列。挂着 node、边打字时的提示照旧是实线、虚线两种，原话里的画线没动。
  - 面板只在这一列、能挑的特征上出；看得见已有的不出。面板随列表收起而关：挑了、Esc、筛到零条、焦点离开都算。
- **排序、筛选、挑一条插进去的东西都没改**：`hints.ts` 没动；浏览器自带的悬停提示（D4）没动。

### 给票 01 的口子

- **显示哪个特征**：由使用方经 props 给，面板不读列表、不读 store。
  - `name`：特征名；
  - `feature`：它的特征记录，同名几条取写了定义的那条；还没有特征记录的说法给 `null`；
  - `features`：全部特征，用来认定义里写到的别的特征名；
  - `anchor`：默认贴着的那一块，视口坐标 `{left, right, top}`；
  - `tid`：testid 前缀。
- **开关**：使用方用 `v-if` 决定。卸载就忘掉拖过的位置，再开回到默认位置。现在面板显示哪条，只由触发字列表的状态决定（`LinesEditor.vue` 的 `panelItem`、`panelAnchor`）。
- **能不能写：现在没有这个开关。** 票面写的是「能不能写由用它的一方给」。审查前加过一个 `writable` prop，但没有任何代码读它；它的说明还得写未实现的写法，违反「文档只写现状」。所以审查后拿掉了。票 01 加写的样子时：
  - 加一个由使用方给的开关；
  - 根元素整块 `@mousedown.prevent`，可写的格要放开，否则点不进去；
  - 面板上现在没有关闭按钮。

### agent 默认的取值（detail）

- D1～D4、D6～D8 照默认。
- D5 定为：「选中」是最后一次 ↑↓ 移到的那条，或之后鼠标真移到的那一行。
  - 鼠标那一路不改 ↑↓ 移到的那条，Enter 挑的照旧是它。点一行照旧是挑那一行。
  - 面板显示的不是 ↑↓ 那条时，那一行描一圈黑虚线（同悬停）。
  - 坐标没变的 mousemove 不算，免得 ↑↓ 滚动列表时，停着不动的鼠标底下换了一行、把面板抢走。
- D6 补一条：两边都放不下时放在空得多的那一边，再整块钳进窗口。
- 面板在换了一条、任何地方滚动（列表、作答面板、侧栏）、窗口缩放后重新贴上锚。
- 尺寸：宽 320px、正文最高 260px、和锚隔 4px。已由票面「未安排人审」那一行覆盖（大小与位置顺不顺眼）。

### 新上的固定文字与悬停（中英两版）

- 页头悬停：`the 定义 of this 特征, in full. Drag here to move the panel; it stays where you drop it until it closes` / 「这个特征的定义全文。按住这里拖动面板；放下后留在那里，直到面板关掉」。
- `no def`（列表里原有的字，搬进面板）的悬停：`this 特征 has no 定义 yet` / 「这个特征还没写定义」（照 `features` 页同一句英文的译法）。
- 列表行上的悬停没改。

### 改了的文档句子

- 改了：
  - `.scratch/annotation-path2/spec.md` 6.13「提示列表的其余规矩」里的触发字一段；
  - `.scratch/annotation-path2/manual.md` 步骤 ⑤「提示」里的触发字一段；
  - `path2_web_ui/src/components/LinesEditor.vue` 模块说明的触发字一条，以及 testid 清单（行上 `data-panel`、面板 `<tid>-def`）。
- 票外另改：`.scratch/feedback-atom-concept/spec.md` 第 1 节触发字一条。它也写着「名字下面一行是定义的头一句」，会变假。
- 找过、没找到要改的句子，未改：
  - `.scratch/feature-unification/spec.md` 第 7 节没有讲每条怎么显示的句子；
  - `path2_web_ui/src/annotate/hints.ts` 模块说明只讲候选、排、筛；
  - 两份 `GLOSSARY.md` 里没有同样的描述。
- 词表：「定义面板」不在两份 `GLOSSARY.md` 里。它是用户起的名字，界面上没有这几个字。要不要进词表，由用户定；本票没改词表。

### 验收与测试

- **前端构建**：`npm run build`（含 `vue-tsc -b`）在最终代码上通过。
- **单测**：
  - 新增 `tests/components.definition-panel.spec.ts`：7 例，覆盖几何与面板显示。
  - `tests/components.lines-editor-hints.spec.ts` 加了「定义面板」一组 4 例，并改了触发字一例的期望（一行、线型）。
  - 前端单测全过：`run_suite.py run --only cmd:vitest`，在合进调度分支后的票分支上跑。
- **e2e**：新增 `e2e/definition-panel.spec.ts`，4 例。
  - 内容：前后对照；每条一行与线型；跟着 ↑↓ 与鼠标；长定义滚轮滚到最后一行、拖滚动条也能滚、焦点不离开原话；拖开留着只换内容、拖出窗口仍整块在窗口里；接着打字照筛、筛到零条不留；Enter 与点一下挑的都对、面板随列表关；原话里没定义的照旧虚线；作答面板拖到右边缘时面板到左侧；右栏样本里面板翻到左侧、压得过图。
  - 连同相关的 13 个文件（`feature-hints`、`feedback-hints`、`feedback-groups`、`feedback-atom-to-text`、`feedback-atom-peek`、`feature-peek`、`feature-page-tidy`、`sample-note`、`feedback-atoms`、`feedback-lines`、`annotate-feature-definition`、`feature-definition-mentions`、`feedback-exit-one-place`），在 `0edfb34` 上 56 例全过。
  - 开工前在 `86ecf16` 上跑了其中 8 个文件 34 例，全过；本票没有新增失败。
  - 环境：本机没有 playwright 自带的 chromium，用系统 Chrome，配一份不入库的临时配置。e2e 的前后端端口临时改成 5281 / 8091，跑完已还原。全程是临时后端加临时标注目录，没碰真标注。
- **排序、筛选前后一致**：同一份预置在 `86ecf16`（`before/`）和改后（`after/`）各跑一遍。`order-trigger.json` 内容相同；边打字的提示截图 `typed-hints.png`、挂着 node 的提示截图 `node-hints.png` 逐字节相同。
  - 注：before 是藏着滚动条时取的，after 是显示滚动条时取的；两行的列表没有滚动条，图一样。
- **全量**：在 `dcccc11` 上跑（之后的改动只有 e2e 文件、证据和 `.scratch`）。
  - 207 个文件通过；5 个文件只剩登记过的已知失败（8 例，都是清单里原有的）；没有新失败。
  - **没跑：`tests/news_sentiment/test_filter.py`、`tests/news_sentiment/test_time_decay.py` 共 29 例。** 这两个文件要从 HuggingFace 下模型，这台机器的 `/tmp/fastembed_cache` 没了，下载站 `us.aws.cdn.hf.co` 连不上。`test_filter` 卡 848 秒后被停掉，`test_time_decay` 没轮到。
  - 用户在 Q01 选 A：照常合回，记为没跑。等网络能连上或模型缓存恢复后补跑：`run_suite.py run --only tests/news_sentiment/test_filter.py tests/news_sentiment/test_time_decay.py`。
  - 本票没改任何 Python。
- **`docs/research`**：改动文件里有命中，都不是本票新加的引用。新增行里只有一处，是 `evidence/03/review-standards.md` 里审查报告引述「搜 `docs/research`」这件事；两份规格里的命中都是原有的行。

### 独立审查

两份报告：`evidence/03/review-standards.md`、`evidence/03/review-spec.md`。

修了的（`45f58ff`）：
- 面板说明去掉还没做的用法，拿掉 `writable`；
- e2e 说明不写「本票前后」；
- `no def` 悬停照 `features` 页的译法；
- 面板相关的名字改成 panel 开头（避免和「有没有定义」的 def 混），行上改用 `data-panel`；
- 面板显示的那行描虚线；
- 任何地方滚动、窗口缩放后重新贴上锚。
- 另按审查后的复核补了 e2e「点不是 ↑↓ 那条的行」（`0edfb34`）。

没改的坏味道与理由：
- **拖动代码和反馈面板、cut 面板各有一份**：改那两处的拖动不在本票范围。
- **定义正文的画法与 `DefinitionField.vue` 相近**：那边的画线字能点、会写，这边只读；票 01 加写法时再看要不要合成一个。
- **「同名几条取写了定义的那条」和 `hints.ts` 各写一行**：只有一行，而且为了让「排序、筛选没变」的证据干净，`hints.ts` 没碰。
- **`LinesEditor.vue` 变长**：面板跟随的状态就是提示列表的状态。
- **鼠标坐标用字串比**：够用。

### 动了的共享机制，与未开始票的核对

- 动了的：`LinesEditor.vue` 触发字一列的渲染；它在 window 上挂了 `mousemove`、`scroll`（捕获阶段）与 `resize` 监听；新组件 `DefinitionPanel.vue`。
- 核对了票 01、02，没有条文因此变假，未改。
  - 票 01 接面板时照上面「给票 01 的口子」。
  - 票 02 改的 `+line` 等按钮本票没碰。

### 证据与留下的东西

- 证据在 `.scratch/def-nearby-gray-disabled/evidence/03/`：
  - `before/`、`after/` 的对照；
  - 截图 `panel-no-def.png`、`panel-def.png`、`panel-long-scrolled.png`、`panel-dragged.png`、`panel-left.png`、`panel-sample-left.png`；
  - 两份审查报告。
- 写到共用位置的：
  - `/tmp/fastembed_cache`：这次全量建出的半截模型缓存，照用户答复不动；
  - `~/.cache/test-suite/` 下的跑测记录。
- worktree 里被忽略的只有可再生的构建产物与缓存（`dist/`、`node_modules/`、`.venv/`、`test-results/`、`__pycache__` 等），不留。
