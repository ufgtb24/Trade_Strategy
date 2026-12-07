# 对照窗、`places`、`locate` 按特征

Status: ready-for-agent
Progress: in-progress
Claimed: 2026-12-07 parallel-tickets ticket-14 @ worktree impl/14-peek-places-locate-by-feature
Blocked by: 10, 12

## Purpose

想看「别处说到这个特征时是什么走势」时，系统按名字认上的那些处也翻得到，不只是亲手标过的。

## Source

- spec `.scratch/feature-unification/spec.md`：第 8 节「对照窗、`places`、`locate`」一条；D3；「上线时同步改 · 词表」里 `path2_web/GLOSSARY.md` 对照窗词条。
- 现状：对照窗、`places`、`locate` 都按原子的字找。

## Inherited Direction

- 共用执行边界全部（`../ticket-breakdown.md`「各票共用的执行边界」）。
- **翻的是引用这个特征的每一条记录**：主动引用和自动匹配都算，退出的不算；只列引用它的那句原话，图上只标这一处引用指的范围。
- **这个特征的框先不翻进对照窗**（D3）；之后要翻进来，对照窗词条得补一句。
- 对照窗是只读的：不离开当前的图、不动草稿（现有做法不变）；唯一的例外是盲看标记上的引用能在窗里逐处退出、再点恢复，原话不动（票 09 做的，Q02）。
- 认哪一处引用了谁只用票 01 的规则。

## What to build

- 对照窗的三个入口换成按特征：光标挨着一处引用时、提示列表里特征那一条、特征组组头。
- `places n` 数的是引用这个特征的处数；`locate` 找到侧栏里这个特征的那一组。
- 文字（随本票改）：`path2_web/GLOSSARY.md` 对照窗词条照定稿改；`.scratch/annotation-path2/spec.md` 6.13 作答面板里 `locate` 的句子；`.scratch/annotation-path2/manual.md` ⑤ 里对照窗、`locate` 的句子；`.scratch/feedback-atom-concept/spec.md` 第 1 节 `locate`、对照窗。

## Scope and exclusions

- 不改对照窗的窗口本身（拖动、调大小、缩放）。
- 侧栏分组在票 12，是本票的前置：特征组组头这个入口、`locate` 要找的只有自动匹配的特征那一组，都是它建出来的。

## Acceptance criteria

都在临时后端加临时标注目录上验：

- 一个特征有两处主动引用、两处自动匹配、一处退出：对照窗翻得到四处，退出的那处不在；`places` 是 4。
- 每一处只列引用它的那句原话，图上只标这一处的范围。
- 三个入口各一例打得开同一个特征的对照窗；光标挨着一处自动匹配上的字时也打得开。
- `locate` 把侧栏滚到这个特征的那一组并展开。
- 这个特征的框不出现在对照窗里。
- 词条与文档照定稿改了；新上的固定文字与悬停中英两版列进完成记录。
- 前端构建（`npm run build`，含类型检查）通过；相关单测、e2e 比基线没有新增失败；合回前全量只剩登记过的已知失败；改动文件里 grep `docs/research` 为空。
- 未安排人审：翻起来顺不顺手；原因：没有建在它上面的步骤，日常使用就看得出；新文字列进完成记录。

## Validation responsibility

- 无。

## Comments

- 人审行写自建议，用户 2026-12-06 批准拆分时认可。
- 2026-12-06 question-Q02：照 Q02 批准的修订措辞改写（继承方向「对照窗是只读的」一条加上盲看标记的例外）。
