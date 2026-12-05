# 补认只留在正样本的 none 块上

Status: ready-for-agent
Progress: in-progress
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

## Comments

- 2026-12-05 调度会话：用户 2026-12-05 说「开票」。人审：不设闸。未安排人审：`add` 悬停的新文字读起来顺不顺（没有 build-on point；照共用执行边界第 7 条，新文字列进完成记录给用户过目）。`Blocked by: none`，没有上游票要回头核。不是任何票的前置。
- 2026-12-05 调度会话：提交 d6fc8dc 之后悬停说明都写成中英两版（`bi(英文, 中文)`），本票改到的悬停两版都要改。
