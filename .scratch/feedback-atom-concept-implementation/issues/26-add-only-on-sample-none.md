# 补认只留在正样本的 none 块上

Status: ready-for-agent
Progress: done
Claimed: 2026-12-05 parallel-tickets ticket-26 @ worktree impl/26-add-only-on-sample-none
Blocked by: none

## Purpose

`add` 按钮只在它说得出一句有用的话的地方出现，而且只有一种意思（没买到的这个地方，这个 node 该有一个事件），用户不用再猜它在反馈上是什么意思，会话也不用猜一份补认说的是哪一种。

## Source

- spec `.scratch/feedback-atom-concept/spec.md` 第 2 节「几种 node」「认可、否认、补认」、用户故事 13（2026-12-05 随本票发布改成新文字）。
- 用户 2026-12-05 在调度会话里定：
  - 一个 hit 里每个 node 只有一个事件，「还该有另一次」说的那一次不属于这个 hit，这层意思删掉；
  - 对现有 hit 的反馈不需要 `add`；「这里不能有 X」和别的现象一样，用原话加现象时段说，不构成保留 `add` 的理由；
  - `add` 只出现在正样本行首的 `none` 块上。

## Inherited Direction

- 共用执行边界全部（`ticket-breakdown.md`「各票共用的执行边界」）。
- **只改页面给不给这个按钮，存储格式不变**：带 `add` 的切法记录照旧是合法的记录，后端照旧收、会话摘要照旧列。防的是：为了一个按钮的去留改存储规则，旧形状的规则被收紧（spec 第 0 节红线）。
- **已经存着的补认不能变成看不见、删不掉的记录**：一块上已有补认时，不论在哪个面板、块上现在有没有事件，`add` 照样显示、能点掉、能重拖日期。防的是：正样本上补认过的 node 后来被 app 认出来了，块上有了事件，那份补认就再也拿不掉。
- **悬停说明中英两版都改**（顶栏 `tip: en | zh`）；术语照词表第一名称，两版相同。

## What to build

页面（`path2_web_ui/`）：

- 行首块上给不给 `add`，改成：装编辑器的是正样本 note，而且这一块没有见到的段（块上写 `none`）；或者这一块已经存着一份补认。买点 node 照旧不给。
- 反馈面板、盲看作答面板、从副图 band 上起的切法记录面板：没存着补认的块上不再有 `add`（`none` 块也没有，只剩名字和 `dates`）。
- `add` 的悬停只说「这里该有一个」，去掉「one more」那半句；band 面板「至少动一头」那条提示不再提 `add`。

文字与会话侧：

- `path2_web/GLOSSARY.md`「agree、deny、add」词条：去掉「也用来说『还该有另一次』」，写明补认只在正样本行首的 `none` 块上说。
- `.claude/skills/annotation-round/references/line-heads.md` 第 7 节「补认」：去掉「同一处已有这个 node 的事件、又补认一块的，读成『这里还该有另一次』」；补一句：补认只来自正样本，说的是没买到的地方这个 node 该在这几天。
- `path2_web/annotation/match.py` 模块说明里「后者说还该有另一次」改成「后者说这里该有一个」。
- 旧 spec `.scratch/annotation-path2/spec.md`「否认、补认」那一条和「从 band 上起切法记录」那一条：照新规则改写，新文字列进完成记录。

## Scope and exclusions

- 不改存储格式、后端校验、每版核对（`cut_check.py`）、会话摘要与 `@covers` 的 `add:` 写法、K1 检查。
- 不动拨日期、`agree`、`deny`、`dates`、`to stretch`、现象时段。
- 不删、不改任何已有的切法记录。真标注里现在一份切法记录都没有（2026-12-05 调度会话经 `read_annotations` 查过：19 只股票，0 份），不需要迁移。
- 不动 `docs/research/` 与已关闭的票里的历史文字。

## Acceptance criteria

都在临时后端加临时标注目录上验：

- 反馈面板、盲看作答面板、band 起的切法记录面板：有事件的块和 `none` 块上都没有 `add`（单测加 e2e 各有一例）。
- 正样本 note 行首：`none` 块有 `add`，点了等拖、拖完日期写在后面、再点点掉，和现在一样；有见到的段的块没有 `add`；买点 node 没有。
- 已存着补认的块：直接往临时标注目录写一份带 `add` 的切法记录，分别造「反馈上」「正样本上、块现在有事件」两种，面板上 `add` 亮着、日期在、点得掉，点掉后存回去那份记录没了。
- 原来覆盖反馈上、band 上补认的测试（`tests/stores.feedback-deny-add.spec.ts`、`e2e/feedback-deny-add.spec.ts`、`tests/stores.band-cut.spec.ts`、`e2e/band-cuts.spec.ts` 里补认那一半）改成上面三条；否认那一半断言不变、照旧过。
- `git grep -n -E '还该有另一次|one more' -- path2_web path2_web_ui/src .claude/skills/annotation-round` 为空。
- 后端测试不改断言全过（存储格式没变的证据）。
- 前端构建（`npm run build`，含类型检查）通过；前端单测全过；e2e 比基线没有新增失败；全量 `run_suite.py run` 只剩登记过的已知失败。
- 改动文件里 grep `docs/research` 为空。

## Validation responsibility

- 无。

## 完成记录

- **合回**：`impl/26-add-only-on-sample-none` 用 `--no-ff` 合进 `annotation-path2`，合并提交 a4741b1。测过的版本 c2ac64a（全量在这一版上跑过；合回时 `git diff --quiet c2ac64a HEAD -- . ':!.scratch' ':!docs' ':(exclude,glob)*.md'` 成立）。拿合回锁时调度分支停在 d438d68，是本票分支的祖先。
- **做了什么**：
  - 页面：行首块上给不给 `add` 由共用的行首逻辑一处判（`path2_web_ui/src/stores/lineDraft.ts` 的 `showsAdd`）：买点 node 一律不给；装编辑器的一方说「这一处的 none 块能新补」（宿主选项 `addOnNone`，只有样本 note 给，而且只在样本是 `pos` 时为真）且块没有见到的段；或者这一块已经对着一份补认（已有的，或草稿里的、含点掉了的——存之前还能点回来）。点 `add`、点补认的日期在不给 `add` 的块上什么都不做。反馈面板、band 上起的 `cut` 面板、盲看宿主都不给 `addOnNone`，所以没存着补认的块（有事件的、`none` 的）上都没有 `add`；已经存着补认的块不论在哪个面板、块上有没有事件，照样亮着、日期在、能点掉、能重拖。存储、后端校验、每版核对、会话摘要都没动。
  - 文字：`add` 悬停去掉「one more」半句；`none` 块的悬停只在块上有 `add` 时写怎么补认；band 面板 `need` 里 `end` 的悬停不再提 `add`。词表 `path2_web/GLOSSARY.md`「agree、deny、add」词条、`.claude/skills/annotation-round/references/line-heads.md` 第 7 节「补认」照票面改；`path2_web/annotation/match.py`、`heads.py`（两处）、前端各模块说明里「还该有另一次 / 还该有一个」改成「这里该有一个」。旧 spec 与说明书照新规则改写（新文字见下）。
- **验收项**：
  - 「反馈面板、盲看作答面板、band 起的切法记录面板：有事件的块和 `none` 块上都没有 `add`（单测加 e2e 各有一例）」：反馈——单测 `tests/stores.feedback-deny-add.spec.ts`「没存着补认」一例、`tests/components/FeedbackPanel.spec.ts` 两例，e2e `feedback-deny-add` 第 2 例（有事件的块）、第 6 例（`none` 块）；band——单测 `tests/stores.band-cut.spec.ts` 第 1 例与「没存着补认」一例，e2e `band-cuts` 第 3 例（band 上的块都有事件，没有 `none` 块这一种）；盲看——单测 `tests/components.lines-editor-blind.spec.ts` 新一例（有事件的块、`none` 块各一）。盲看作答界面还没造，没有 e2e 可做。
  - 「正样本 note 行首：`none` 块有 `add`，点了等拖、拖完日期写在后面、再点点掉；有见到的段的块没有；买点 node 没有」：单测 `tests/stores.sample-note.spec.ts`「补认:只在正样本的 none 块上新补」一组（另有负样本的 `none` 块没有一例），e2e `sample-note` 第 5 例（截图 `evidence/26/sample-note-add.png`）。
  - 「已存着补认的块：反馈上、正样本上块现在有事件两种，`add` 亮着、日期在、点得掉，点掉后存回去那份记录没了」：e2e 往临时标注目录经批次接口写一份带 `add` 的切法记录——反馈上 `feedback-deny-add` 第 3 例（截图 `evidence/26/feedback-stored-add-panel.png`），正样本上块有事件 `sample-note` 第 6 例，band 上 `band-cuts` 第 5 例（截图 `evidence/26/band-cut-add.png`）；单测各宿主也各有。
  - 「原来覆盖反馈上、band 上补认的测试改成上面三条；否认那一半断言不变」：四个文件的补认部分改写，否认那一半只把 `none` 块那例里 `add` 的期望从 `{ on: false }` 改成 `null`，其余否认断言没动、照旧过。逐条见 `evidence/26/test-runs.md`。
  - 「grep `还该有另一次|one more` 为空」：空。
  - 「后端测试不改断言全过」：后端只改了说明文字、没改测试，全量里后端全过（只剩登记过的已知失败）。
  - 「前端构建通过；前端单测全过；e2e 比基线没有新增失败；全量只剩登记过的已知失败」：`npm run build` 通过、`vue-tsc -b` 0 错误；前端单测 164 个文件 2365 例全过；e2e 16 个 spec 61 例全过（全过所以没另跑基线）；全量 c2ac64a 上 `final: known=5 ok=206`，2444 例全跑完。
  - 「改动文件里 grep `docs/research` 为空」：新加的行里 0 处。
- **e2e 换了浏览器**：本机 `~/.cache/ms-playwright` 里已经没有 playwright 1.60.0 自带的 chromium（以前各票的 e2e 用它），没有下载，改用系统 Chrome（暂存目录里一份临时配置，只加 `channel: 'chrome'`，用完即丢）。端口临时改 8126 / 5226、已改回；只用临时后端加临时标注目录，没碰 8001 / 5171、没写 `annotations/`，没有留下的进程。
- **新登记的已知失败**：全量第一遍多了两条：`tests/path2/atoms/test_throwback_v2.py::test_detect_structure_real_data`、`tests/path2_apps/bb_v1/test_bb_v1.py::test_analyze_smoke_real_data`，都是读 `datasets/pkls/AA.pkl` 时文件不存在——主目录 `datasets/` 下现在只有 `pkls_until_20251231/`，没有 `pkls/`。这两个测试和它们用到的 `path2/`、`path2_apps/` 代码在本票前后一字未改（`git diff bc64df4 HEAD -- path2 path2_apps tests/path2 tests/path2_apps` 为空），已按 test-suite「已知失败」登记进 `.test-suite`。同一遍里 `tests/news_sentiment/test_filter.py` 跑了 12 分钟（它的模型缓存不在、重下了一遍），第二遍 54 秒跑完。
- **审查**：两份报告在 `evidence/26/review-standards.md`、`evidence/26/review-spec.md`。改了：`heads.py` 还留一句旧意思；买点 node 的判断并进 `showsAdd`；宿主选项改名 `addOnNone`、`blockTitle` 参数改名 `withAdd`；编辑器里 `add` 显示条件收成一处；删一句重复注释。没改：`line-heads.md` 第 7 节照票面逐字改，不另加「旧记录怎么读」（真标注里一份切法记录都没有）；`blockTitle` 末尾的布尔参数只一处调用。
- **审查提出、交调度会话的两件事**：
  - **Q04**（`questions/Q04-refless-add-shared-across-samples.md`，drafting）：同一只股票上两个没买到的正样本，同一个 node 的 `none` 块都取不到 ref 时，第二个会认到第一个的那份补认（实测确认），用户补不出自己那份。认法（D18，与后端会话摘要共用）票面写明不改，本票验收照现行 spec 都过，不等它。
  - 主 spec 还有两处旧文字跟新规则对不上，票面只让改旧 spec，留给调度会话照用户的话改：第 2 节「这一处当前版已不买时」的「③ 空白，自己设日期」，和用户故事 24 的「空白自己设」——反馈上的空白块现在没有 `add`，自己设不了日期（正样本上能）。
- **改了的共享机制**：`LineDraftHost` 多一个可选的 `addOnNone`；`HeadView.add` 为 null 的情形变多（没存着补认、宿主又不能新补的块）；`blockTitle` 多一个参数 `withAdd`。核对过还没开始的票 27（现象时段单独一行、去掉 `to stretch`）：它写明不改 `add`，条文没有因本票变假，不用改。
- **新上的固定文字**（D5，给你过目）：
  - `add` 的悬停：`add: one <node> should be here.` / `add：这里该有一个 <node>。`，后面照旧接「Click again to take it back / 再点一次撤回」或怎么拖日期的那句。
  - `none` 块、块上没有 `add` 时的悬停：`<node>: no 事件 of it here in the current app` / `<node>：当前 app 在这里没有它的事件`（有 `add` 时照旧多「要说这里该有一个，点 add，再在主图上拖一段」那半句）。
  - band 面板 `need` 里 `end` 的悬停：`move or agree at least one end of the dates first (click a date, then wheel or ↑ / ↓; Space agrees), or deny the 事件` / `先拨动或 agree 日期的至少一头（点一下日期，再滚轮或 ↑ / ↓；按 Space 就是 agree），或者 deny 这个事件`。
- 未安排人审：`add` 悬停的新文字读起来顺不顺（见上一条；没有建在它上面的东西）。
- **旧 spec `.scratch/annotation-path2/spec.md` 改后的新文字**（6.13 行首一节；照「上线时同步改」给你看一眼）：
  - 「node 按钮」那条的退路 ③：「③ 空白（同 `none`；正样本上这里能补认，在图上拖一段设日期，见下「否认、补认」）。」
  - 「否认、补认」那条的 `add`：「`add`：补认，只有「这里该有一个」一种意思，只在正样本行首的 `none` 块（样本日这一处没有这个 node 的事件，含退到空白的）上有：没买到的这个地方，这个 node 该在这几天（2026-12-05 改，原子反馈 spec 第 2 节「认可、否认、补认」：原先反馈、盲看作答、band 上也能点，也用来说「还该有另一次」；一个 hit 里每个 node 只有一个事件，另一次不属于这个 hit，改用拨日期、现象时段或原话说）。反馈、盲看作答、从 band 上起的切法记录面板上，没存着补认的块（有事件的、`none` 的都算）不给 `add`；一块已经对着一份存着的补认时，不论在哪个面板、块上现在有没有事件，`add` 照样亮着、日期照写，能点掉、能点日期重拖——防的是：正样本上补认过的 node 后来被 app 认出来，块上有了事件，那份补认就再也拿不掉。点了记下一份不带日期的补认，……（中间照旧）……再点 `add` 就点掉，点掉了存之前还能再点回来。`none` 块的悬停只在块上有 `add` 时写怎么补认。」同一条末尾「随反馈同一批写」改成「随它所在的那条记录（反馈、样本）同一批写」。
  - 「从 band 上起切法记录」那条：「这里不新补认（2026-12-05 改，原子反馈 spec 第 2 节「认可、否认、补认」：补认只在正样本行首的 `none` 块上补；2026-11-30 曾照原子反馈实施问题 Q03 在这里补上过）：块上没存着补认时没有 `add`；这次形状上已经存着一份补认时 `add` 亮着、日期照写——再点 `add` 就点掉（点掉了存之前还能再点回来），点日期重新等你在主图上拖一段（点一根 = 一天）：……（等拖的规矩照旧）……按 Esc 只退出等待，补认留着，面板不关。」`need` 写 `end` 那句改成「（没拨、没认可、没否认，也没对着一份补认）……（只对着一份补认也算说了话；`end` 的悬停只提拨、认可、`deny`）」；那句话两份都带改成「拨过、又对着一份补认时两份都带」。
  - 6.13「检查」的界面（e2e）一条末尾补：「补认只在正样本行首的 `none` 块上新补（反馈面板、从 band 上起的切法记录面板里有事件的块和 `none` 块都没有 `add`，盲看作答的编辑器宿主同样没有；正样本上 `none` 块点 `add` 拖一段存成补认、再点点掉存后没了；买点 node、有见到的段的块没有），已存着的补认（反馈上、正样本上块现在有事件、band 上）`add` 亮着、日期在、能重拖、点掉存后那份记录没了；」
  - 6.13「说明书」一条末尾补：「补认（`add`）只在正样本行首的 `none` 块上点（没买到的这个地方，这个 node 该在这几天），反馈、band 上只显示已存着的那份，能点掉、能重拖日期，想说「还该有另一次」改用拨日期、现象时段或原话。」
- **说明书 `.scratch/annotation-path2/manual.md`**（6.13「说明书」）：术语表那行、`selection` 页 `note` 一条、⑤「反馈」里 `add` 一条、band 上起切法记录一条、退路一条照新规则改写（`add` 只在正样本 `none` 块上、已存的照样显示能收回能重拖、band 上不新补、`need end` 的说法）。
- **验证契约**：`AF-V8`（band 上与行首显示同一份补认）参与：e2e `band-cuts` 第 5 例、单测，家在 08，不收口，状态保持未验证。
- **产物**：截图与报告都在 `evidence/26/`（已提交）；worktree 里被忽略的只有 `.venv`、`node_modules`、`dist`，删 worktree 时随之删掉。

## Comments

- 2026-12-05 调度会话：用户 2026-12-05 说「开票」。人审：不设闸。未安排人审：`add` 悬停的新文字读起来顺不顺（没有 build-on point；照共用执行边界第 7 条，新文字列进完成记录给用户过目）。`Blocked by: none`，没有上游票要回头核。不是任何票的前置。
- 2026-12-05 调度会话：提交 d6fc8dc 之后悬停说明都写成中英两版（`bi(英文, 中文)`），本票改到的悬停两版都要改。
