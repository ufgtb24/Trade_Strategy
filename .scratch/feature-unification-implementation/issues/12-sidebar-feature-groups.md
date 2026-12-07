# 侧栏 `feedback` 页按特征分组

Status: ready-for-agent
Progress: in-progress
Claimed: 2026-12-06 parallel-tickets ticket-12 @ worktree impl/12-sidebar-feature-groups
Blocked by: 10

## Purpose

同一件事的各处反馈排在一起，不管这一处是用户亲手标的还是系统按名字认上的。

## Source

- spec `.scratch/feature-unification/spec.md`：第 8 节「侧栏 `feedback` 页按特征分组」「组头的 `rename` 与 `all to text`」；D1、D9、D30；第 14 节「侧栏 `feedback` 页换成按特征分组」一行；「上线时同步改 · 词表」里 `path2_web/GLOSSARY.md` issue 词条；`FU-V9`。
- 现状：侧栏按原子的字成组，只有主动引用进组；浏览器里按组键记着各组的收起状态。

## Inherited Direction

- 共用执行边界全部（`../ticket-breakdown.md`「各票共用的执行边界」）。
- **分组键是特征**；一行里没有引用时按这一行成组；一处的原话里引用了几个特征就同时算进几组，主动引用和自动匹配都算，退出的不算。
- **组头计数、颜色按处算、排序照现行规则**，不重新设计。
- **字面不同的特征仍分两组**，系统不代合；想并由用户用特征合并。
- D1、D30 是 `owned`：分组依据变了、各组收起状态不带过来，票 09 合回前已告诉用户；收起状态不迁移，从全部展开起。
- 认哪一处引用了谁只用票 01 的规则。

## What to build

- 侧栏 `feedback` 页的分组换成按特征：组头写特征名（用户内容，浅灰底），后面照旧是处数、在买数、没评数；组的种类 `feature` / `line`（D1）。
- 组里主动引用的处和自动匹配的处看得出区别。
- 只有自动匹配、没有主动引用的特征也成组；组头照样有 `all to text`，并在自动匹配关着时显示 `auto_match: false`（D9）。
- 浏览器里旧的收起状态不读，换成按特征后从全部展开起（D30）。
- 文字（随本票改）：`path2_web/GLOSSARY.md` issue 词条照定稿改；`.scratch/annotation-path2/spec.md` 6.13 侧栏 `feedback` 页；`.scratch/annotation-path2/manual.md` ⑤ 图上和侧栏；`.scratch/feedback-atom-concept/spec.md` 第 4 节「分组键只用原子」、第 7 节分组那几句、第 14 节加一行、Solution 与 User Stories 里说侧栏的各句、「上线时同步改」注明 issue 词条再由新 spec 换一次。

## Scope and exclusions

- 组头的 `rename` 改成特征改名在票 15；对照窗与 `locate` 在票 14。
- 不加「按 node 再分」之类的新分组键（那是 `FU-V9` 不过时问用户的事）。

## Acceptance criteria

都在临时后端加临时标注目录上验：

- 一处原话里引用了两个特征：同时出现在两组，两组的处数各加一。
- 自动匹配的处进组并和主动引用的处看得出区别；退出的一处不进组；没有引用的行按行成组。
- 只有自动匹配的特征成组（在现有标注的拷贝上，spec 量的是派发 7 处、底部平稳 1 处，先重数）。
- 对一个只有自动匹配的特征点组头的 `all to text`：组没了，组头或特征页显示 `auto_match: false`，重开后组回来。
- 浏览器里预置旧的收起状态：页面不报错，各组从展开起。
- 组头计数、颜色、排序和现行规则一致（现有测试改成按特征后照过）。
- 词条与文档照定稿改了；新上的固定文字与悬停中英两版列进完成记录。
- 前端构建（`npm run build`，含类型检查）通过；相关单测、e2e 比基线没有新增失败；合回前全量只剩登记过的已知失败；改动文件里 grep `docs/research` 为空。
- 未安排人审：分组后顺不顺手、两种处在你眼里分不分得开；原因：反馈本身不变，界面不对只改界面；截图与新文字列进完成记录。

## Validation responsibility

- `FU-V9`：本票是家；由上线后第一个「同一特征的引用落在不同 node 或时段上」的组出现时验。

## Comments

- 人审行写自建议，用户 2026-12-06 批准拆分时认可。本票合回时不再停下告知（票 09 合回前已告知），完成记录里重说一遍分组依据变了、收起状态没带过来。
