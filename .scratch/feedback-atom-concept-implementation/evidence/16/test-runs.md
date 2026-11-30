# 票 16 测试记录

代码版本：开工基线 07ba93f7（调度分支 annotation-path2 上本票认领那一提交）；改后测到 96169b95（审查修正之后又补了两处，最后一处生产代码改动；67c1e515 上的那一遍也留在下面）。worktree 自己的 `.venv`（`uv sync`）、前端 `npm ci`。e2e 跑前按调度要求把本 worktree 的 `configs/path2_web.yaml` 端口临时改成后端 8096、前端 5196（`git update-index --skip-worktree`，不提交），基线与改后在同样设置下跑；5196 上的 vite 由本 worktree 的 playwright 起（开跑前 8096 / 5196 都空着）；全量前改回 8001 / 5171 并取消 skip-worktree。e2e 一律临时后端加临时标注目录，没碰 `annotations/`。

## 结果

| 命令 | 开工前基线（07ba93f7） | 改后 |
|---|---|---|
| e2e 9 个现有 spec（`--workers=1`）：feedback-lines、feedback-panel-keep、feedback、feedback-verdicts、feedback-cuts、feedback-deny-add、shift-copy-dates、annotate-samples、feedback-atoms | 35 例：33 过、2 失败——`feedback.spec.ts:640`（拖竖带边时光标应为 `ew-resize`，实为 `crosshair`；票 15 记过的偶发）与 `feedback.spec.ts:1516`（旧形状 issue 复用：挑完按 Enter 面板没关）。1516 单独重跑一次又在后面另一处失败（面板中途被关），两次失败点不同，属偶发 | 96169b95 上同 9 个 spec 加新的 `feedback-hints.spec.ts` 共 39 例：**39 过**（分两批跑：feedback-hints、feedback-lines、feedback-panel-keep、feedback-atoms 13 例；其余 6 个 spec 26 例）。67c1e515 上同样 39 例也全过。没有新增失败 |
| 新 e2e `feedback-hints.spec.ts` | — | 4 例全过（e5e07e22 上第一次整跑即过；67c1e515、96169b95 上随上面那批各再过一次） |
| `npx vue-tsc --noEmit` | — | 0 错误 |
| vitest（全部） | — | 152 个文件全过（67c1e515 上 2115 例；96169b95 多 2 例，随全量跑） |
| 全量 `run_suite.py run`（端口已改回） | — | 96169b95：`final: known=3 ok=206`，2404 例全跑完（complete=true），已知失败同下。67c1e515：`final: known=3 ok=206`；2404 例全跑完（complete=true）。失败的只有清单里登记过的已知失败（throwback_v4 四例、test_self_contained、test_serialize_tbseg），vitest 整条通过 |
| 改动文件新加的行里 grep `docs/research` | — | 只出现在本目录两份审查报告转述「grep 为空」的句子里；代码、测试、文档没有引用 |

审查之后的补丁（96169b95）：面板关旧开新（编辑器不卸载）时，上一处被 Esc 收起过的记号漏到新的一处，新的一处挂上 node 后列表不弹——`historyKey` 变时一并收起列表、清掉记号；名字就是正在打的那一段的特征不列（挑了字不变，白吃一下 Enter）。各补一例单测（`components.lines-editor-hints.spec.ts`「换了一份草稿」、`annotate.hints.spec.ts`「名字就是正在打的那一段的特征不列」）；e2e 第 4 例加一步 CDP 模拟组字（同 `feedback-atoms.spec.ts` 的做法）：组字中不弹、上屏后按上屏的字筛。跑 e2e 时没动源码。

中途两次（不计入结果）：16906465 上那批 e2e 跑的时候改了源码（加 `copyOnly`），vite 热更新把 `feedback-cuts.spec.ts:300` 那一例的页面打断（`chartMain().getOption()` 读不到 `xAxis`），同一批 `feedback.spec.ts:640` 偶发；改完不再动代码、在 67c1e515 上整批重跑，39 例全过。

## 新 e2e `feedback-hints.spec.ts`

预置经后端保存接口写（和页面同一个校验）：AAPL 上 901～906、908 几条一行一行写的反馈（原子「放量突破」4 处、「缩量横盘」2 处挂 step，「量能不足」挂 plateau；904 一行带着 AAPL 的日期、还没共享过；905、906 共享 `i-e2e-50`，行首一个 step 一个 plateau），CRNC 第四个买点日上 907（带 `i-e2e-60`，只有这一处）。断言都在刷新后对后端重放出的标注做，并核 `saveError` 为空。

1. 点 step 按钮、话还空着：弹出 `[atom 放量突破 4, atom 缩量横盘 2]`（plateau 下的不列），悬停 `atom: one thing, put in as a whole` / `used at 4 places; latest AAPL 2024-03-18`；点第一条插成原子、股票不换、面板不关；打「，缩」列 `[feature 缩量 2, atom 缩量横盘 2]`、筛中的「缩」加粗，↓ 移到原子、Enter 插入，面板不关、这一天没有记录；打「，横」第一条是特征「横盘」，悬停写释义，点它只插入名字；打「，放」弹出后 Esc 收起、面板还开着，接着打「量」不再弹，Enter 存下：原话 `[{atom 放量突破}, '，', {atom 缩量横盘}, '，横盘，放量']`，行首 step，没有 issue、from。截图 `feedback-hints-list.png`。
2. 打「阶跃太短」弹出 904 那一行，悬停写 line 共享与 `used at 1 place; latest AAPL 2024-03-14`；Enter 挑来：字与原子换成那一行的，行首 step 的段是 CRNC 这一版来自 hit 的（不是 AAPL 存下的 03-01～03-05），话里 `03-01`、`03-05` 标出、行下 `dates from AAPL`（截图 `feedback-hints-dates.png`）；Enter 存：这一行与 904 那一行同一批带上同一个新值 `i-e2e-N`（不撞 50、60），904 的行首不动，这一行记 `from: f-e2e-904`；重开日期照样标着，把 `03-05` 改成 `01-17` 后只剩 `03-01` 标着；Enter 出 `shared by 2 places` 与 `all | only this`，点 only this：这一行不带 issue、from 留着，904 不动。
3. 打「又跌回」列 `[line 阶跃后放量突破又跌回 2]`，点它挑来、没改直接存：带 `i-e2e-50`、from 是 905；重开在行末打「一半」，Enter 出 `shared by 3 places`，点 all：这一处与 905、906 那一行一批改成 `['阶跃后', {atom 放量突破}, '又跌回一半']`，905 的 step、906 的 plateau 行首不动，906 的 note 照 lines 重算成 `别的话\n阶跃后放量突破又跌回一半`；再打开不改按 Enter：不问、照常关。
4. 907（`i-e2e-60` 只有这一处）：行末打「，」，CDP 组字「f」「fang」时不弹，上屏「放」后弹出（含原子「放量突破」），Esc 收起、面板还开着，再打「了」不弹，Enter 直接存：原话 `孤零零的一行，放了`，issue 留着。

## 单测（vitest）

- `tests/annotate.hints.spec.ts`（18 例）：候选——原子按字去重、一条记录用几次算一处、正样本与别的 pattern 也算、各处记着用到它的行挂的 node；特征按原话里写了名字算处；整行按共享认（带同一个 issue 的一条、挑来的那一处取最早写下的、字一样的只留处数多的、正样本盲看里的只复制、只有一个原子的行不列）。话还空着：同 pattern 的在前、按处数排、处数一样最近用过的在前（D1）、别的 pattern 同名 node 的排后、悬停附最近一处、最多 8 条。敲字：整行在前（最多 3 条）、原子和特征按档 → 处数 → 最近排、只留筛中的、筛中段的位置；同档同处数最近的在前（D1）；整行只在同一个 pattern 里共享、`copyOnly` 一律复制；筛不中为空、不接整行时不列、自己的行不列；英文不分大小写；名字就是正在打的那一段的特征不列。正在打的那一段的取法；日期的几种写法与「只标和挑来那一处写法一样的」；释义取定义的头一行。
- `tests/annotate.shared-lines.spec.ts`（13 例）：不共享的行只带 from；正样本、盲看挑来的只复制；挑来一行还没共享过的——没改取新值、同一批给那一行也带上，改了先问、all 那一行也改、only_this 只记 from，同一行挑进两行用同一个值，那一行后来有了 issue 就照它认，那一处已删就只有这一处；连着已有 issue 的——没改不问，改了问（处数连同这一处），all 各行一起改，only_this 不带 issue，只标原子也算改，只有这一处时改了不问、issue 留着，别的 pattern 的别处也算进处数；原来连着一个共享又挑来另一整行时改连挑来的、不问。
- `tests/stores.feedback-shared-lines.spec.ts`（8 例）：挑来一行——字与原子换成那一行的、行首照这一处现取（拓扑没有的不挂、已挂的留着）、现象时段不跟过来、存成新形状；还没共享过的存时取新值（避开行上已有的值）、同一批给挑来的那一行也带上、那一处的行首与现象时段不动；挑来的那一处在别的股票上时给出那只股票与原话；共享行没改不问、改了问（shared by 3）、all 各处一批改（只换那一行，note 重算、行首不动）、only this 只记 from；打开已存的共享行没改不问、改了问；撤销删除时写回的共享行照别处现在的原话（不被 `issue_diverged` 整批拒收）。
- `tests/components.lines-editor-hints.spec.ts`（11 例，jsdom 里接最小宿主）：话还空着时弹出、按处数排、悬停文字；没挂 node 不弹、焦点离开收起；↓ + Enter 插成原子、挑完收起、Ctrl+Z 撤回；敲字弹出、就地筛、加粗、点一条插成原子替换正在打的那一段、按下不夺焦点；特征只插名字、悬停写释义；整行交给宿主；筛不中、光标挪走收起，组字中不弹、上屏后再算；Esc 经宿主的逐层退收起、这一段打完前不再弹、打了标点再弹、收起就撤下那一层；换了一份草稿时上一份的「Esc 收起过」作废；宿主不接 Esc 时自己接；别的股票的日期标出与 `dates from`、改过的不再标、高亮层的字不变。
- `tests/annotate.draft-lines.spec.ts`、`tests/annotate.edit-history.spec.ts` 新加：挑来的行要存成新形状、不给安排时只记 from、给了照安排带、挑来的行不带那一处的现象时段、要存的各行去掉末尾空行；撤销一次整行挑选字换回去且不再连着挑来的那一条、重做又连上、只换了挑来的那一条也算一步。

## 截图

`feedback-hints-list.png`（e2e 第 1 例：挂上 step 后弹出的列表，面板连同浮在下面的列表一起截）、`feedback-hints-dates.png`（e2e 第 2 例：从 AAPL 挑来的一行，两个日期画波浪线，行下 `dates from AAPL 03-01 03-05`）。均为 67c1e515 上那批 e2e 截的（`scale: device`）。
