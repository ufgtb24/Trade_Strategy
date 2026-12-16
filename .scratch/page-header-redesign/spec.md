# 页面布局重排：页头管流程和系统，图头管图；显示设置进弹层，提示进页头

Status: ready-for-agent（2026-12-16 用户在对话里逐条定下，研究方案的拍板题全按推荐；同日拆成实施票，见 `issues/`）

本文件中所有项目内路径均相对 repo root。

## 目的

用户要在页面上掌握一轮标注的全貌：一轮有哪几步、现在走到哪一步、这是第几轮、工具有没有在修、题在哪答。

现在的页面有三个毛病，做不到这一点：
- **一条控件里混着不相干的事。** K 线图上方的深色副图控件条一条管了五件事。
- **「图上画什么」散在三处，能用的看法互不重叠。**
  - peaks 在页头，只在 annotate、compare 下能用；
  - 显示档位在深色条里，只在 compare、app、scan 下有；
  - node 显隐只有拓扑面板能切，面板一关就够不到。
- **图上方的东西随状态伸缩，挤压 K 线图。** 提示条没有高度上限，拓扑面板整宽占掉 190～250px。在用户约 850 高的视口里，compare 最坏时 K 线上方被占约 432px，约为视口的一半。

用户还实际找不到答题的地方。他看着页头的 `next step 1/4 look you questions 54` 问「在哪答题？」：题数写在页头，答题处却在左栏第四个页签，两处之间没有任何指向。

这次重排的目标：
- 按「这个控件在回答用户哪个问题」把控件分到不同的区；
- 区分高频和低频，高频的一步点到，低频的走两级；
- 主图、副图里画的内容不变；
- 来不来提示、开不开拓扑面板，K 线图的高度都不变。

## 研究依据

`docs/research/2026-12-16_page-layout-redesign/` 是本规格的研究底稿。它是临时目录，实施完会删：实施产出（代码、测试、注释）不得引用、读取它，本规格可以引用它的章节。

- `final_report.md`：方案全文，第 2 稿，审阅员签字。本规格采纳它的全部方案，并带上用户对第 9 节两问和几处行为改变的拍板。
- `inventory.md`：页面上每个控件的盘点，含纵向空间账、用户视口的推算。
- `patterns.md`：商业软件的布局惯例。
- `review.md`：三轮审阅记录。
- `repro/mockup.html`：静态示意稿，七屏，按用户视口约 1640×850 画。实施时照它看样子，样子以本规格的文字为准。

## 现状（改之前）

- **页头**（`path2_web_ui/src/components/TopBar.vue`，一行），从左到右：
  - `symbol` 输入框；
  - `random`；
  - `mode`：annotate / compare / app │ scan，compare、app 下旁边写 app 名和运行状态；
  - `tool`：box / point，compare 下多一个 feedback；
  - `pattern` 选择器，只在 annotate、compare 下出现；
  - `ref peaks`；
  - `next` 一格，纯函数在 `path2_web_ui/src/annotate/progress.ts`，状态在 `stores/progress.ts`；
  - `tip en / zh`。
- **深色副图控件条**（`path2_web_ui/src/components/ChartArea.vue` 的 `.header-row`），只在 compare、app、scan 下出现：
  - 显示档位 in_hit / qualified / detected（`path2_web/GLOSSARY.md` 词条「显示档位 / level」）；
  - scan 专用：active pattern 下拉、`ParamsChip`；
  - 副图竖直缩放，由 `KlineChart.vue` 用 Teleport 传到 `#band-zoom-slot`；
  - `Topology` / `Sidebar` / `Slider` 开关；
  - scan 下还有休眠草稿条 `DormantDraftBanner`。
- **提示条**：`AnnotationNotices.vue`，在 annotate、compare 下位于图上方，共九种：
  - 标注读不到、数据指纹不符；
  - conflict、same_name、url；
  - save rejected；
  - deleted / rename / to text / to current / merge 后面跟 undo 的撤销那一行。
- **拓扑面板**：`TopologyControl`，在图上方整宽一条。
- **主图左上**：app、scan 下浮着一个中文「框选」按钮（`KlineChart.vue` 的 brush）。
- **主图顶部**：正中是股票代码加复制按钮。
- **左栏**：标注三档下是找图清单（rally / random / charts / questions），scan 下是扫描面板。
- **右栏**：annotate、compare 下是标注侧栏，用栏边箭头或 `Shift+R` 收起；app、scan 下是诊断侧栏，用深色条的 `Sidebar` 开关。
- **scan 在内部**是 `mode = 'app'` 加 `appSource = 'scan'`，进出由 `stores/view.ts` 的 `enterScan` / `leaveScan` 管。
- **后端** `GET /progress`（`path2_web/api.py`）给每个 pattern `{step, round, last, waiting, problems, problems_bi}`。四步的判法在 `path2_web/annotation/round_step.py`。

## 用户定下的（2026-12-16）

### 1. 页面分区

**页头**在页面最上面，整宽，管流程和系统，从左到右：
- 块页签 `annotation` `scan`；
- pattern 下拉加流程导航（只在标注块）；扫描块里这里是 `active` 下拉加 `ParamsChip`；
- 通知区；
- 撤销那一行；
- `tip en zh`。

**图头**紧贴图上方，只横跨图那一列，管这张图怎么看，从左到右：
- 股票代码加复制按钮；
- `mode` annotate / compare / app，扫描块里没有；
- `tool`；
- app 名和运行状态，只在 compare、app 下；
- `display` 按钮，按钮上常显显示设置的摘要。

**其余各区**：
- 左栏：顶上一行 `symbol` 输入框加 `random`，下面是四个页签。
- 右栏：标注侧栏或诊断侧栏，内容不变。
- 主图、显示栏、副图：内容不变。
- 浮层：显示设置、流程面板、通知的下拉、拓扑浮窗、原有的对照窗和作答面板。

**分条的判据**：页头上的东西不是用来控制图怎么看、怎么画的，换股票、换看法都不影响它们；图头上的东西都作用在图这一列上。
- 通知区里的 `undo` 会把框放回图上，但那是撤销一次标注，不是在调图怎么显示，所以留在页头。
- pattern 下拉会换掉 compare、app 下图上叠的 app 输出，但它首先是整个标注块的范围，流程和图都在它之下，所以放在页头最前。

**为什么这样分**：混在一行时，用户分不清一个按钮是在改流程还是在改图。看盘软件也把「整个程序」和「这张图怎么显示」分成两个入口。

### 2. 块：标注、扫描两个页签

- scan 不再是 mode 的一档，改为页头最左的块页签。扫描专用的东西只出现在扫描块。
- 两层用两种控件，不把「换整页」和「换看法」当成一回事：
  - 块页签的样子：没选上的灰字，选上的黑字加下划线；
  - 看法 annotate / compare / app 留在标注块里，是图头上的分段按钮：黑字带框，按下的加黑框和底部粗线。
- 切到扫描块：
  - 页头的流程导航换成 `active` 下拉和 `ParamsChip`；
  - 左栏换成扫描面板；
  - 图头没有 `mode`，`tool` 只有 `brush`；
  - 右栏是诊断侧栏。
- 切回标注块：回到进扫描前的那种看法，股票怎么带沿用 `enterScan` / `leaveScan`。
- 块页签的名字定为 `annotation`、`scan`。
  - 备选 `rounds` 不用。`annotation` 是名词，指一块地方；看法里的 `annotate` 是动词，指一个动作。这正合 `GLOSSARY-MAP.md`「命名规则」第 1 条的词性分工。
- 已排除：
  - 把 compare、app 拆成更细的页签：比对买点时要来回切很多次；
  - Office 式功能区加收起：控件只有十来个；常用的换看法、box / point 收起后要先点开；功能区展开时又压掉 K 线图；
  - 页头能收起：用户明说不做。

### 3. 左栏顶行：symbol 与 random

- 输入框和 `random` 放在左栏页签上面，单占一行，四个页签共用。
- 理由：
  - 左栏是找图清单，输代码、随机抽都是在找图；
  - random 抽到的图本来就记进左栏 random 页；
  - 现在看的是哪只股票，挪到图头最左显示。
- 代价（用户接受）：左栏收起时，要先展开才能输代码、抽图。
- 有状态时，左栏顶行下面多占一行写它，不浮在页签上：
  - 状态有 `not_found`，以及 random 的 `loading` / `load_failed` / `empty`；
  - 改输入、下一次点 random、或抽完就消失；
  - 理由：左栏最窄 220px 时，浮起的状态会盖住最右的 `questions` 页签，而它正是答题入口。

### 4. 流程导航与流程面板

**流程导航**放在页头、紧跟块页签，只在标注块出现，一行写全：

```
[new_step ▾]  round 5  [look you] → ask skill → answer you [questions 9] → revise skill ↻  fixing 1  to_merge 1  ▾
```

- **pattern 下拉**在最前，前面不写 `pattern` 键名。
  - 下拉里是用户起的名字，自然字体加浅灰底；名字长时截短，完整的在悬停里。
  - 悬停写明它管三样：新放的 sample 归它、流程导航说它、compare / app 用它的 app。
  - 三种看法下都能切。现在 app 下它不出现；改了以后页头在三种看法下一样（用户已认可）。
  - 在 app 下切到一个没有 app 的 pattern，就回到 annotate，沿用 `stores/appLink.ts` 现有的规矩。
- **`round N`**：第几轮。旧流程走完的轮一起数；停在 look 时写即将开的那一轮（new_step 现在是 round 5）。
- **四步横排**：
  - 每步写该谁（you / skill）；第 2 步在等用户对工具修改回话时，ask 写 you，同现在；
  - 当前一步加黑框和底部粗线，同按下的按钮，不靠颜色；
  - 四个步名 look / ask / answer / revise 不改（用户 2026-12-15 定，要改得先开问题问他）。
- **`questions N` 按钮**：answer 那步的题数，口径同现在的 `questions N`，即这个 pattern 还没答的题。
  - 点它切到左栏 questions 页；左栏收着时先展开。
  - 按钮上的字和左栏页签同名，点完那个页签也亮起来，下次不点也知道题在哪。
  - 在哪一步都显示、都能点。
  - 不自动切页签：到了 answer 那步就自动翻页，会打断正在 rally 里翻图的人。
- **`fixing N`、`to_merge N`**：跟在 ↻ 后面，为 0 的不显示。
- **末尾 `▾`**：表示点导航的其余地方能打开流程面板。
- **取不到进度时**：四步的位置写 `load_failed`，悬停写窗口重新拿到焦点时再取，同现在。

**另一个 pattern 有轮在走时**：流程导航只说下拉里那个 pattern。别的 pattern 有轮在走（不在第 1 步）时，通知区出一块 `other <名字> <步名> ▾`，名字是浅灰底；下拉里写「切到它才看得到它的全貌」。
- 点它不切 pattern：切 pattern 会改新放的 sample 归谁。
- 放进通知区，流程导航的长度就固定。这改变了现在 `progress.ts` 的 `shownPattern` 那种「改显示别的 pattern」的做法（用户已认可）。

**流程面板**从导航往下展开，非模态，点外面或 `Esc` 关，分三节：
- **`steps`**：四步各一行：步名、该谁、做什么、做完怎么告诉会话。
  - 文字来自现在悬停里的 `STEP_TIP`、`WAITING_TIP`；
  - answer 那行同样有 `questions` 跳转按钮；
  - 末尾是另外几种做法，即现在的 `OTHER_WAYS`。
  - 每步的悬停只留一句。完整说明从悬停挪进面板，要点一下（用户已认可）。
- **`numbers`**：这一轮摆了几道题、答了几道、还剩几道、改了几处，以及两轮之间摆的题另起一行（见「数据」）。
- **`fixes`**：`fixing N`、`to_merge N` 两个数，悬停写这两个词的意思。

### 5. 显示设置：图头右端 `display` 打开的弹出层

**弹层按维度分三节**，一节一个维度：

| 节 | 管什么 | 里面有 |
|---|---|---|
| `layers` | 图上画什么 | `ref`（peaks 勾选，旁边写 `Shift+K`）、`level`（显示档位三选一）、`nodes`（每个 node 一个勾选） |
| `size` | 副图每条 band 画多高 | `band_zoom`（`−` 读数 `+` `↺`，旁边写副图上 `Shift+滚轮` 同） |
| `panels` | 摆哪些面板 | `topology`（拓扑浮窗）、`slider`（K 线下方的缩放滑块） |

**做成不挡图的弹出层，不做屏幕正中的对话框**：
- 改了要当场在副图上看效果，正中的对话框正好盖住图；
- 带遮罩的对话框会盖住或关掉作答面板；
- 里面没有要填的字，改了立刻生效，不需要确定 / 取消；
- 点外面、按 `Esc`、再点一下 `display`，都关上。

**按钮上常显摘要**，依次是：
- `peaks`，开着时写，它的 `loading` / `load_failed` / `empty` 跟在后面；
- 当前显示档位；
- `nodes k/n`，藏了 node 时写。

摘要放不下时，从后往前截成省略号，完整的进悬停；**`peaks` 永远不截**。理由：peaks 默认关、换股票自动关，是为了防参照层常开，把眼睛往算出来的东西上带；它开着时，外面必须一眼看得出。

**peaks 另给快捷键 `Shift+K`**：
- 理由：它是唯一每看一张图都要重新开的显示开关。进了弹层就每张图多点一下，而 annotate 下弹层里又只有它一行能点。
- 只在 annotate、compare 下起作用；焦点在输入框里时不抢字。
- peaks 的规矩不变：默认关、换股票自动关、离开 annotate / compare 自动关、不记在浏览器里。

**node 显隐**：
- 弹层里放一份完整的勾选，拓扑浮窗里点节点照旧能切，两处改的是同一个开关。
- 理由：拓扑面板改成浮窗、默认关着；弹层里不放一份，node 显隐这种查看能力就被藏起来了。

**各看法下弹层都是同一个样子**，用不上的行变灰，悬停写原因：
- annotate 下只有 peaks 能点；
- compare、app、scan 下，peaks 以外各行都能点；
- peaks 只在 annotate、compare 下能点，照现在的规矩。

**显示档位留在弹层里，要点两下**。用户判断显示控制是低频的。若用起来发现常在一张图上来回切，再提到图头或加快捷键（用户 2026-12-16：按用起来的感觉定）。

### 6. tip en / zh：单独放在页头最右端，一下点到

- 它管整页的悬停语言，标注、扫描两块都用得到，作用范围是整个程序，所以放在最外层的页头。
- 不和面板开关放一起：面板开关管的是图这一列周围摆什么，和语言是两回事。上一版规格把它们放进同一个菜单，只因为都不常点，这就是用户指出的混乱。
- 不收进两级：切语言多半是正在读某条悬停、看不懂，临时切一下。

### 7. 提示条：搬进页头的通知区

提示条整条从图上方搬进页头的通知区，按「要不要用户动手」分四类：

| 类 | 有哪些 | 怎么放 |
|---|---|---|
| 被拒（最急） | `save rejected` | 小块加粗框 `save rejected N ▾`，一出来自动展开原因的下拉；点外面收回成小块，小块留到点 `ok` |
| 一直成立的状态 | 标注读不到、数据指纹不符 | 小块，不带 `ok`；悬停写原因；条件消失自己走 |
| 看一眼点掉的清单 | `conflict`、`same_name`、`url` | 小块只写种类和条数，如 `same_name 2 ▾`；点开是下拉，明细和 `ok` 在里面 |
| 撤销那一行 | deleted / rename / to text / to current / merge 后面跟 `undo` `ok` | 摊开一行，固定在通知区最右、tip 左边；不自动消失；留到撤、点 `ok`、做下一次同类动作或刷新，同现在 |

**撤销那一行永远不收进下拉，也不做成几秒就消失的浮出提示。** 它是这几种操作唯一的撤销入口，又没有时限：自动消失等于删掉一种能力；收进下拉，撤一次就要多点一下，而且位置会随别的通知变。

**`save rejected` 自动展开时**：
- 不抢键盘焦点，用户可能正在 note 或作答面板里打字；
- 正在拖框、拖反馈的竖带时不弹，等松手再展开；
- 点外面收回成小块时，这一下点击照常落到下面，不被吃掉。

**紧急程度不靠颜色**（用户色盲，红黄分不清）：
- 被拒：加粗边框，而且会自己展开；
- 其余小块：普通黑边框；
- 撤销那一行：不带框，前面一道竖线和小块隔开。

**几处照旧**：
- toast（复制成功这类 3.5 秒自动消失的一句）照旧浮在底部正中；
- 跟某个控件有关的小状态照旧挂在那个控件旁边：random 正在取、symbol 的 `not_found`、app 的 `loading`、peaks 的 `loading`。

**休眠草稿条**（扫描块）：缩成通知区的 `dormant_drafts N ▾`，下拉里逐个 `restore` / `discard`。原来黄底中文的样子不合界面规则，一并改掉。

**在哪几块显示**：
- 标注的通知在标注块三种看法下都显示。现在 app 下不显示，这是一处改变（用户已认可）。
- 扫描块只显示扫描的通知；切回标注块，没点掉的还在。

**为什么放页头**：
- 页头管系统的事；用户的宽度下页头右边本来就空着一大段。
- 另开底部状态栏要永久占约 24px，平时多半空着。
- 浮在图上会常盖住一角，而能浮的角已经被 toast、作答面板、对照窗占着。

### 8. 深色副图控件条整条去掉

里面每样的新家：

| 东西 | 新家 |
|---|---|
| 显示档位 | 显示设置 `layers` · `level` |
| 副图缩放 | 显示设置 `size` · `band_zoom` |
| `Topology` | 显示设置 `panels` · `topology`，打开的是浮窗 |
| `Slider` | 显示设置 `panels` · `slider` |
| `Sidebar` | 右栏栏边小箭头加 `Shift+R`，和标注侧栏同一套；`Shift+R` 在 app、scan 下也起作用（用户已认可） |
| active pattern 下拉、`ParamsChip` | 扫描块页头 |
| 休眠草稿条 | 扫描块通知区（第 7 条） |

### 9. 拓扑面板改成浮窗（用户 2026-12-16 选浮窗）

- 拓扑面板从图上方整宽的一条，改成像对照窗那样的浮窗：可拖动，位置记在浏览器里，窗上有 `×` 关闭。
- 理由：一张只有 220～510px 宽的结构图，却占掉整宽一条 190～250px 高，是 850 高视口的四分之一。
- 代价（用户接受）：开着时盖住图的一块。bottom_burst 那张约 510×190，约占主图五分之一。
- 浮窗里：
  - 点节点切 node 显隐，不关作答面板（用户已认可）；
  - 双击节点拉诊断、点边标签，照现在的规矩。
- 不进 `Esc` 一层层往外退的那条链：它是特意开着参照的。

### 10. 图头上的其余几样

- **股票代码加复制按钮**：从主图顶部正中挪到图头最左。
- **`tool` 只列当前看法用得上的按钮**，不放一排灰按钮：
  - annotate：`box` `point`；
  - compare：`box` `point` `feedback`；
  - app、scan：`brush`，取代原来浮在主图左上的中文「框选」按钮，规矩照旧：点亮后常亮，直到再点、`Shift+,` 或换股票才熄。`brush` 的悬停写明这一点，因为 box 们是点亮一次只用一次。
- **app 名和运行状态**：只在 compare、app 下显示，在 `display` 左边。
- **图头上会变灰的只剩 `compare`、`app` 两个按钮**：当前 pattern 没有 app 时变灰，现在就是这样。

### 11. 用户起的名字的底色加深一档

- 页头、图头改成白底；名字的浅灰底 `--chip-bg` 从 `#f4f4f5` 加深一档，约 `#e4e4e7`（用户 2026-12-16 认可方向）。
- 理由：原来浅灰页头上的浅灰底几乎看不出，新方案又把 pattern 名、特征名搬进了页头。
- `--chip-bg` 改的是全局，别处同值的地方要逐处核对跟不跟着变。例如副图特征轨标题里的特征名：`render/annotateLanes.ts` 的模块说明写明它和 `--chip-bg` 同值。

### 12. 不改的

- 主图、显示栏、副图里画的内容；
- 四个步名，以及每一步的判法（`round_step.py`）；
- peaks 的规矩（第 5 条）；
- 撤销那一行的保留规矩；
- annotation-round 的流程本身；
- 扫描的功能本身。

## 数据

### 后端 `GET /progress` 加的字段（接口契约，前后端照此并行）

**每个 pattern** 在现有字段之外再给：

- `ordinal`（int）：导航上显示的「第几轮」。
  - 有开着的轮：这一轮的 round 文件在这个 pattern 全部 round 文件里按先后排第几，从 1 数；
  - 没有开着的轮（第 1 步，或第 2 步还没定格）：round 文件个数 + 1；
  - round 文件照 `round_step.round_paths` 认，旧流程走完的（带 `.report.md`）也算。
- `numbers_round`（str | null）：面板里的数说的是哪一轮。有开着的轮就是它；没有就是最后一个 round 文件；一个都没有为 null。
- `numbers_ordinal`（int | null）：`numbers_round` 是第几轮，数法同 `ordinal`。
- `changed`（int | null）：`numbers_round` 那一轮「改了几处」。
  - 就是交还那几句里说的那个数：`path2_web/annotation/version_diff.py` ①，用户的反馈这一版状态变了的几条；
  - 还没交还的轮、旧流程的轮都没存这个数，为 null；已经交还、但交还时没存这个数的轮也为 null：新 pattern 的第一轮（定格时还没有 app，没有上一版可比）、提前结束的轮、用还不存这个数的代码交还的轮（比如在还没更新代码的那台机器上）。

`/progress` 不列的 pattern（轮次目录里没有它的目录）一轮都没走过，前端按 `ordinal = 1`、`numbers_round = null` 显示。

**顶层**再给（毛病记录各 pattern 共用一份，所以不放在 pattern 下）：

- `fixes`：`{fixing: int, to_merge: int}`，数法和开轮时给用户看的那段说明（`path2_web/annotation/tool_fixes.py` 的 `brief`）用同一套认法。
  - `to_merge`：下一次开轮时会列进说明、等用户回「好」才合的修好的条数，即 `brief` 里当作 fixed 列出来的那些。
  - `fixing`：还在修的条数，即 `brief` 里「上次记的 N 条还在修」的 N。包括：
    - `tool_bugs.open_entries` 里这一次开轮说明没单说的：recorded，以及只修不了过一次的 unfixable（这一次说明里单说「没修好（下次再试）」的不算，他回过话之后才算）； [Q01](questions/Q01-fixing-count-said-unfixable.md)
    - 本机正在跑的修的运行起跑之后才改成 fixed、还没比过批次清单的那几条（`path2_web/annotation/fix_run.py` 的 `running_since`）。
  - asked、declined、unfounded、连着两次修不了的 unfixable，都不计入。
  - **认法只写一处**：把 `brief` 里决定「这一条这次列不列成待合、算不算还在修」的判断，抽成一个不写任何东西、不取远端的函数，`brief` 和 `/progress` 共用。
    - 理由同 `round_step.py` 的「认法只写一处」：两处各认各的，一处改了另一处没跟上，页头和开轮说明就会说两样。
  - `/progress` 不 `fetch`、不存说明记录、不记等回话；修的分支只看本地已有的引用。
  - 读不出的毛病记录不计数，原因进顶层 `fixes_problems` 与 `fixes_problems_bi`，写法同 `/questions` 的 `problems_bi`。

这些都是只读投影，不含走势语义（CLAUDE.md 代码地图「边界红线」）。

### 「改了几处」怎么存下来

交还时由会话侧把这个数存进这一轮的记录：在 `.claude/skills/annotation-round/scripts/check.py` 存交还记录那一步，或它调用的代码里。后端只读。

存在哪、什么格式由实施者定，但要守住三条（理由都在 `round_step.py` 模块说明里）：
- 轮次目录那一层不用 `.json` 结尾，也不放进日期打头的子目录；
- 重放（`.claude/skills/annotation-round/scripts/replay.py`）拷一轮的文件时把它带上；
- 还没更新代码的那台机器读到它不报错，因为两台机器的代码版本可能不一致。

### 面板里的题数（前端算）

- 摆了几道：`stores/questions.ts` 的 `all` 里，`round` 等于 `numbers_round` 的题；
- 答了几道：其中已作答的，判法同 `openQuestions`，含在对话里答的；
- 还剩几道：两者之差；
- 两轮之间摆的题不带 `round`，不算进哪一轮，另起一行写摆了几道、还剩几道，免得面板里的数和 `questions N` 对不上。
- `changed` 为 null 时写 `null`，悬停说明为什么没有，按面板说的是开着的这一轮还是已经交还的上一轮分开写：开着的这一轮写「这一轮还没交还」；已经交还的上一轮写「这一轮交还时没存这个数」，并列出会这样的几种：旧流程的轮、新 pattern 的第一轮（定格时还没有 app，没有上一版可比）、提前结束的轮、用还不存这个数的代码交还的轮（比如在还没更新代码的那台机器上）。
- 没有开着的轮时，面板显示上一轮（`numbers_round`）的数，并写明是第几轮。
- 2026-12-16 的真数据：new_step 共 58 道题，45 道带 `round = 2026-12-11-1`（逐天题），13 道不带。停在 look 时，面板显示第 4 轮的 45 道，加两轮之间那一行的 13 道。

## 约束

- **高度只看宽度，不看状态**：页头、图头是一行还是两行，只看它们各自有多宽。不看当前是哪种看法、来了几条通知、开没开 peaks。理由：用着用着 K 线不会跳。
  - **页头**宽度不够时依次压：
    1. 通知区的小块（被拒、状态、清单、`other`）合成一个 `notices N ▾`，下拉里全列；被拒那块在里面时，合成的这块照样自己展开；
    2. 撤销那一行截短说明，先截名字，最后连种类词也收进悬停；`undo` `ok` 永远露在外面，位置不变；
    3. pattern 名本来就有最长宽度，超出截短。

    再放不下时，页头整条改两行，第二行放通知区和 tip。
  - **图头**按 compare（三种看法里最长的）算宽度，三种看法在同一宽度下压法一样。依次压：
    1. `display` 摘要里的 nodes、显示档位截成省略号，peaks 不截；
    2. app 名收进 `compare` / `app` 按钮的悬停，`loading` 留着；
    3. `mode`、`tool` 两个键名收进悬停。

    再放不下时，三种看法一起改两行。
- **纵向的底线**：页头 + 图头 + annotate 下主图顶上留白 ≤ 71px，这样 annotate 下 K 线不比现在矮。
  - compare、app、scan 下，主图顶上留白保持 40px，不缩。理由：bo、pk 的记号和编号画在最高那根 K 线上方，最高要伸出 K 线区上沿约 20px（`render/chart.ts` 的 `PEAK_ID_STACK_PT`、`BO_STACK_PT`、`PRICE_PAD_RATIO`），缩了就切掉主图内容。
  - annotate 下主图里，最高那根 K 线上方什么都不画，留白只需给价格轴最上面的刻度字。
- **不打断作答面板**（作答面板、cut 面板点外面就关、草稿不存；带 `data-feedback-keep` 的地方不算外面）：

  | 点击处 | 关不关面板 | 理由 |
  |---|---|---|
  | `tip` | 不关（同现在） | 切语言正是为了看面板的悬停 |
  | `display` 按钮、显示设置弹层和里面每个开关（含副图缩放） | 不关 | 只改图怎么画，不换上下文 |
  | 流程导航中打开流程面板的部分、流程面板 | 不关 | 只是看说明 |
  | 通知区的小块、它们的下拉、下拉里的 `ok` | 不关 | 只是看、点掉 |
  | 撤销那一行的 `undo` `ok` | 照现在：to text / rename / to current 的不关；deleted、merge 的关 | 搬家不改它们的规矩 |
  | 拓扑浮窗：拖动、`×`、点节点切显隐 | 不关 | 只是看结构、切显示 |
  | 拓扑浮窗：双击节点拉诊断、点边标签 | 照现在 | 不改诊断的规矩 |
  | 块页签、`mode`、pattern 下拉、`symbol`、`random` | 关（同现在） | 换上下文 |
  | `questions N` 跳转按钮 | 关（同现在点左栏页签） | 跳过去是要去答题，会换图 |

- **`Esc`**：现在是一下退一层（右键菜单 → 面板 → 亮着的工具 → Shift 配对 → 选中往外退 → 全清）。三种新弹层（显示设置、流程面板、通知下拉）排在最前：
  - 同一时刻只开一个弹层，开一个就关掉另一个；
  - 有弹层开着时，一下 `Esc` 只关这个弹层，不往下走。
- **界面文字**照 `~/.claude/rules/ui-text-style.md`：
  - 固定文字是等宽的标识符风格，一律黑色；
  - 用户起的名字用自然字体加浅灰底；
  - 灰字只给没选上的页签和点不了的控件，悬停写原因。
- **配色**照 `~/.claude/rules/color-vision.md`：当前一步、轻重缓急靠边框粗细、下划线、深浅区分，不靠色相。
- **悬停说明写中英两版**，照 `.claude/rules/ui-tip-bilingual.md`；后端新加的说明句子另给 `_bi` 字段。
- **后端是纯投影层**：`/progress` 只读毛病记录、round 文件、git 提交说明，不改任何东西。
- **合回时机**：改到 annotation-round 会话侧代码的票，只在没有开着的轮时合回调度分支。会话侧代码包括 `.claude/skills/annotation-round/` 下的脚本，以及它们调用的 `path2_web/annotation/tool_fixes.py`、`round_step.py` 等。
  - 理由：annotation-round 的红线「开着的轮里不换规矩」，一轮进行中换了交还、计数的代码，这一轮前后就不是同一套规矩。
  - 合回前跑 `uv run python .claude/skills/annotation-round/scripts/round_state.py` 看有没有开着的轮；有就停在合回之前，等交还。
  - 只改页面前端的票不受这条限制。
- **查看能力只挪不删**：显示档位、node 显隐、拓扑面板、诊断侧栏、副图缩放、滑块，改后都还在，只换了位置和控件。

## 会话取的默认（实施后请用户过目）

| 编号 | 默认 | 类 | 待验证由谁定 |
|---|---|---|---|
| D1 | 页头、图头各约 28px，annotate 下主图顶上留白约 8px；页头约 1350px 以下折两行，图那一列约 690px 以下折两行。数字来自示意稿在无头浏览器、替代字体下的渲染。实施者在最大化的浏览器里截图量，把实际数写进完成记录；必须守住「≤ 71」那条底线 | detail | 检查（截图实测） |
| D2 | 显示档位放在弹层里，按钮上常显当前档。用户用起来常切的话，再提到图头或加快捷键 | detail | 只有用户（使用中） |
| D3 | 点 `questions N` 后，左栏滚到第一道没答的题 | detail | 用户使用 |
| D4 | 拓扑浮窗的默认位置、大小，照对照窗的做法；位置记在浏览器里 | detail | 用户使用 |
| D5 | 从扫描点回 `annotation`，回到进扫描前的那种看法 | detail | 用户使用 |
| D6 | 挪了位置的控件，`data-testid` 不变，少动页面测试 | detail | 检查 |
| D7 | 名字底色约 `#e4e4e7`，实施后截图给用户看一眼 | owned | 只有用户 |
| D8 | 新起的界面名字，照 `GLOSSARY-MAP.md`「命名规则」取，都不进词表；实施后列给用户过目，改名就改；进不进词表由用户定，实施者不改词表。名字有：<br>· 块页签：`annotation`、`scan`<br>· 流程导航：`round`、`fixing`、`to_merge`<br>· 流程面板：`steps`、`numbers`、`fixes`，以及 `asked`、`answered`、`open`、`changed`、`between`<br>· 显示设置：`display`、`layers`、`size`、`panels`，以及 `ref`、`level`、`nodes`、`band_zoom`、`topology`、`slider`<br>· 图头：`brush`<br>· 扫描块页头：`active`<br>· 通知区：`other`、`notices`、`dormant_drafts`、`restore`、`discard`<br>`questions` 不是新名字：故意和左栏页签同名 | owned | 只有用户 |

## 验收

- **后端 pytest**：
  - `GET /progress` 的 `ordinal`：开着的轮、第 1 步、第 2 步没定格、旧流程的轮；
  - `numbers_round`、`changed`：交还前、交还后、旧流程的轮；
  - `fixes`：recorded、只修不了一次的 unfixable、连着两次修不了的 unfixable、fixed 已生效与没生效、修的运行在跑时它之后才 fixed 的、asked、declined；
  - `brief` 与 `/progress` 对同一份毛病记录数出的待合、在修一致；
  - 读不出的毛病记录。
- **「改了几处」**：交还后存下；重放的副本里带着它；模拟还没更新代码的读法，读轮次目录不报错。
- **前端单元测试**：
  - 流程导航的推导：第几轮、当前一步、未答数、修工具的两个数、`other` 通知；
  - 面板的数；
  - 显示设置摘要的截法：peaks 永远不截；
  - 通知分类与合并：撤销那一行永不进合并块；
  - 中英两版各断言一次。
- `path2_web_ui/tests/tip-text.coverage.spec.ts` 通过。
- **页面测试**：
  - 两块切换：扫描块不见流程导航、`mode`、symbol；回到标注块落回原来的看法；
  - symbol、random 在左栏能用，状态不盖页签；
  - 深色条不再出现，显示档位、副图缩放、拓扑浮窗、滑块、诊断侧栏的开关在新位置都能用；
  - `Shift+K` 开关 peaks；
  - 来了 same_name、conflict、save rejected、撤销那一行，K 线的高度不变；
  - `questions N` 切到左栏 questions 页；
  - 开着作答面板时，切 tip、开显示设置、开流程面板，面板不关；
  - 有弹层开着时 `Esc` 只关弹层。
- **全量测试**照 `.test-suite` 跑；页面测试照 CLAUDE.md「页面测试」的规矩，合回前跑按改动挑出的那一批。
- **完成记录**：写上 D1 的实测数，列出 D7、D8 请用户过目。
- **收尾自查**：在改动的文件里 grep `docs/research`，结果必须为空。
