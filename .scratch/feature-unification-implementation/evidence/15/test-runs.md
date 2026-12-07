# 票 15 的测试运行记录

代码版本：审查修正后的 `1382cb2`（之后只加了 `.scratch` 下的本文件，和 `components.feedback-page-rename.spec.ts` 里一条单测：对照窗跟着改名、撤销换名，那一个文件重跑 8 条全过）。调度分支 `annotation-path2` 从本票起点 `b6d4bc3` 之后没有前进，合进来是空的。

## 环境

- worktree 的 `.venv`：在线 `uv sync` 时镜像源返回 403（取不到构建要的 hatchling），改用 `uv sync --offline` 从本机缓存装齐。没有动代理。
- 前端依赖：`npm ci --prefer-offline`。
- e2e 临时配置 `playwright.tmp15.config.ts`（不入库，合回前删）：系统 Chrome、端口 5315、不复用开着的前端；后端由 `annotateHelpers.startBackend` 起在临时标注目录上，`PATH2_E2E_PYTHON` 指向本 worktree 的 `.venv/bin/python`。页面发往 `apiBase` 的请求全部由 `routeTo` 转给临时后端；没连平常开着的 8001、5171。

## 类型检查与构建

- `npx vue-tsc -b`：没有输出，通过（审查修正前后各跑一次）。
- `npm run build`（含类型检查）：审查修正前 `✓ built in 5.78s`；审查修正后在 `4b0bb60` 上重跑 `✓ built in 5.73s`，都只有原有的分块体积提醒。

## 前端单测（vitest）

- 审查修正前全量 `VITE_API_BASE=http://127.0.0.1:9 npx vitest run`：183 个文件、2646 条全过。
- 审查修正后：`annotate.feature-rename`、`components.feedback-page-rename`、`components.features-delete`、`tip-text.coverage` 181 条全过；全量里的 vitest 一项也过（见下）。
- 本票新加的测试文件：`annotate.feature-rename.spec.ts`（报的数、改名一批、先标上、新名字、撤销、同名两条）；改的：`components.feedback-page-rename.spec.ts`（rename 能点、和特征页 ✎ 同一块同一批、name_taken、组没接上特征点不了）、`components.features-delete.spec.ts`（删后在本机改名换掉「最近一次」；名字被占的那一例改成另一台同步来的改名）、`annotate.atom-to-text.spec.ts`（去掉旧的改原子字的几条）、`annotate.exits.spec.ts`（去掉已删的 `bodyRenamed`）。

## e2e（临时后端加临时标注目录）

- 审查修正前，`--workers=1`，25 个文件 102 条全过（8.2 分钟）：新的 `feature-rename.spec.ts`（3），改了断言的 `feedback-featurize.spec.ts`、`feedback-atom-to-text.spec.ts`，以及票 14 那一组（`feature-peek`、`feedback-atom-peek`、`feedback-exit-one-place`、`feedback-feature-groups`、`feature-hints`、`feedback-hints`、`sample-note`、`annotate-boxes`、`annotate-samples`、`feature-page-tidy`、`feedback-atoms`、`feedback-groups`、`feedback`、`annotate-feature-definition`、`annotate-direct-links`、`band-cuts`、`feedback-cuts`、`feedback-deny-add`、`feedback-lines`、`feedback-panel-keep`、`feedback-stretch`、`tip-lang`）。
- 审查修正后：`feature-rename.spec.ts`、`feedback-atom-to-text.spec.ts` 7 条全过；`PATH2_E2E_SHOTS` 指到本目录，截图 `rename-confirm.png`、`rename-notice.png`、`rename-features-page.png` 是这一轮的。
- 审查修正后（`4b0bb60`，代码同 `1382cb2`）又把上面那 25 个文件整组重跑：机器上另有作业占着磁盘（IO 等待 17%～20%），每条比第一轮慢十倍以上，跑了 38 分钟、50 条全过时停掉（按记下的进程号停了 playwright 与它起的 vite），没有失败。跑完的文件：`annotate-boxes`、`annotate-direct-links`、`annotate-feature-definition`、`annotate-samples`、`band-cuts`、`feature-hints`、`feature-page-tidy`、`feature-peek`、`feature-rename`、`feedback-atom-peek`、`feedback-atom-to-text`、`feedback-atoms`、`feedback-cuts`，`feedback-deny-add` 跑到一半；没跑到的 11 个文件不碰审查修正改的那几处（改名的纯函数内部、撤销的一句悬停、会话侧求变化），它们在第一轮全过。
- 没跑的：`columns.spec.ts` 里直接请求平常后端 8001 的那一条、`shift-pair-feedback.spec.ts`（写死端口 5171），同票 10、11、14，都不经过本票改的代码。

## 后端

- 新加：`tests/path2_web/test_annotation_store_mentions.py::test_rename_batch_changes_name_and_marks_together_and_undo_restores`（改名一批与撤销那一批都放行、逐字恢复、名字历史记下旧名）、`tests/path2_web/test_annotation_changes.py::test_rename_with_marking_first_counts_the_marked_places`。
- 相关测试（`select_tests.py --run`，审查修正后）：36 个文件全过。它列在 `unseen` 的 `path2/GLOSSARY.md` 由 `tests/path2/test_self_contained.py` 读，单独跑：照旧只有登记过的已知失败那一条。

## 全量（合回前）

`PT_TICKET=15 python3 ~/.claude/skills/test-suite/scripts/run_suite.py run`（`1382cb2`）：2606 条收齐、跑完（`complete=true`），`final: known=5 ok=210`，只剩清单里登记过的已知失败（数据缺 pkl 三条、`throwback_v4` 四条、`test_self_contained` 一条），没有新登记。

## 研究目录自查

本票改动的代码、测试、词表、说明书与两份 spec 新增的行里没有 `docs/research`；`git diff b6d4bc3 HEAD | grep '^+' | grep docs/research` 命中的 2 行都在本目录两份审查报告里，说的是这项自查本身。改动文件里命中的其余字，是 `.scratch/annotation-path2/spec.md`、`.scratch/feedback-atom-concept/spec.md` 原有的研究出处。

## 真标注上的重数（只读，经 `read_annotations`，没有拷贝）

假定「稳定」已补建成特征（新版第一次保存后的样子），把它改名时确认里会是 `feedback 2 · samples 2 · blind_kept 0`、`unmarked 2 · fixed 2`（两处都在别的特征的定义里），没有 `mark_first`。会换的 4 处和 spec 第 13 节「会换 4 处主动引用」一致。
