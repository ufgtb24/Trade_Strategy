# 票 16 的测试运行记录

代码版本：`ea6c4e0`（审查修正在 `c2d1487`；`ea6c4e0` 只补了两条单测和两处注释：亲手标哪儿都没写着的旧名照样另起；之后只改了 `.scratch` 下的本文件）。调度分支 `annotation-path2` 从本票起点 `70e8138` 之后没有前进，合进来是空的。

## 环境

- worktree 的 `.venv`：在线 `uv sync` 时镜像源返回 403（取不到构建要的 hatchling），改用 `uv sync --offline` 从本机缓存装齐。没有动代理。
- 前端依赖：`npm ci --prefer-offline`。
- e2e 临时配置 `playwright.tmp16.config.ts`（不入库，合回前删）：系统 Chrome、端口 5316、不复用开着的前端；后端由 `annotateHelpers.startBackend` 起在临时标注目录上，`PATH2_E2E_PYTHON` 指向本 worktree 的 `.venv/bin/python`。页面发往 `apiBase` 的请求全部由 `routeTo` 转给临时后端；没连平常开着的 8001、5171。

## 类型检查与构建

- `npx vue-tsc --noEmit`：没有输出，通过（审查修正前后各跑一次）。
- `npm run build`（含类型检查）：审查修正前 `✓ built in 5.76s`，审查修正后 `✓ built in 5.74s`，`ea6c4e0` 上 `✓ built in 5.80s`，都只有原有的分块体积提醒。

## 前端单测（vitest）

- `ea6c4e0` 上全量 `VITE_API_BASE=http://127.0.0.1:9 npx vitest run`：185 个文件、2687 条全过（审查修正前 2682 条、修正后 2685 条，都全过）。
- 本票新加的测试文件：`annotate.feature-merge.spec.ts`（两边处数、pattern 定义单数、一批的形状、拆回、读结果里的合并带原话）、`components.lines-editor-former.spec.ts`（旧名标示、二选一 use / new、草稿里没记着另起时照旧名标、说不准是谁的旧名与只被已删特征叫过的名字照标并另起（有没有别处写着都一样）、reused_name 告知）。
- 改的：`stores.annotation.spec.ts`（合并进最近一次、撤销、另起的特征在样本与反馈保存时同一批建、说不准的旧名与已删的名字各只建一条）、`components.features-mentions.spec.ts`（merge 不再置灰、预览处数、只在盲看标记里的、pattern 定义里有主动引用时点不了且不写一批、改名的 reused_name、to current）、`components.feedback-page-rename.spec.ts`（改成已有名字走合并预览、Enter 不并、合并后提示条与撤销）、`annotate.feedback-groups.spec.ts`、`annotate.hints.spec.ts`、`annotate.feature-rename.spec.ts`、`annotate.model.spec.ts`（随 former 字段、formerPlaces、currentName、mergeRecords 挪家）。

## e2e（临时后端加临时标注目录）

- 新的 `feature-merge.spec.ts`（4 条）：改名成已有名字转合并预览、两边处数、Enter 不并、并后原话与名字历史与 merges、盲看标记里被并的名字不算进留下的、刷新后 unmerge 逐字恢复；写着旧名的反馈与样本不新建、标 former_name、虚线框、对照窗里盲看标记那一处标旧名、to current；说不准的旧名与只被已删特征叫过的名字没接上、不新建；样本 note 里亲手标旧名的二选一（use、new）与 reused_name 告知、new 存后多一个新特征且盲看标记改算它。截图 `merge-preview.png`、`merge-notice.png`、`old-name-sidebar.png`、`old-name-editor.png`、`old-name-peek.png`、`former-choice.png` 是审查修正后这一轮的。
- 「在新一条反馈里亲手标」这一步 e2e 走的是样本 note：临时后端上的 W底 没有 app，反馈面板在 annotate 下开不出来（要 compare 下图上有记号）。两处用的是同一个原话编辑器，保存带另起特征的那一段在 store 单测里两边各有一条（`saveSampleNote`、`saveFeedback`）。
- 审查修正前，`--workers=1`，26 个文件 106 条全过（8.3 分钟）：`feature-merge`、`feature-rename`（改了第 3 条）、`feedback-featurize`（改了第 4 条）和票 14、15 那一组（`annotate-boxes`、`annotate-direct-links`、`annotate-feature-definition`、`annotate-samples`、`band-cuts`、`feature-hints`、`feature-page-tidy`、`feature-peek`、`feedback-atom-peek`、`feedback-atom-to-text`、`feedback-atoms`、`feedback-cuts`、`feedback-deny-add`、`feedback-exit-one-place`、`feedback-feature-groups`、`feedback-hints`、`sample-note`、`feedback-groups`、`feedback`、`feedback-lines`、`feedback-panel-keep`、`feedback-stretch`、`tip-lang`）。
- 审查修正后（`c2d1487` 的代码）26 个文件分两次整组重跑，全过：碰到改动的 12 个文件 45 条（2.7 分钟：`feature-merge`、`feature-rename`、`feedback-featurize`、`sample-note`、`feature-hints`、`feature-peek`、`feedback-atom-peek`、`annotate-boxes`、`annotate-feature-definition`、`feedback-feature-groups`、`feedback-hints`、`tip-lang`）；其余 14 个文件 61 条（5.6 分钟：`annotate-direct-links`、`annotate-samples`、`band-cuts`、`feature-page-tidy`、`feedback-atom-to-text`、`feedback-atoms`、`feedback-cuts`、`feedback-deny-add`、`feedback-exit-one-place`、`feedback-groups`、`feedback`、`feedback-lines`、`feedback-panel-keep`、`feedback-stretch`）。`ea6c4e0` 只动了测试和注释，没再跑 e2e。
- 没跑的：`columns.spec.ts` 里直接请求平常后端 8001 的那一条、`shift-pair-feedback.spec.ts`（写死端口 5171），同票 10、11、14、15，都不经过本票改的代码。

## 后端

- 改的：`tests/path2_web/test_annotation_name_history.py`（只按引用认出的合并也列进 merges、带上原话改前改后；按框认出的合并同样带上；拆回后不再列）。
- 相关测试（`select_tests.py --run`，审查修正前）：42 个文件全过。审查修正把后端两处循环收成一处后，`test_annotation_name_history.py`、`test_annotation_store_mentions.py` 56 条全过，全量里也过（见下）。
- 会话侧求变化（`path2_web/annotation/changes.py`）没改：拿一批合并（删「连续阴线」、一条反馈 {连续阴线} 换成 {持续阴跌}）在 scratchpad 里试过，报成一项特征删除、一项定义拿掉、那一行原话 text / atom_removed / atom_added，同它模块说明「合并不在此列」那一句。

## 全量（合回前）

`PT_TICKET=16 python3 ~/.claude/skills/test-suite/scripts/run_suite.py run`：`c2d1487` 与 `ea6c4e0` 上各跑一次，都是 2607 条收齐、跑完（`complete=true`），`final: known=5 ok=210`，只剩清单里登记过的已知失败（数据缺 pkl 三条、`throwback_v4` 四条、`test_self_contained` 一条），没有新登记。

## 研究目录自查

本票改动的代码、测试、说明书与 spec 新增的行里没有 `docs/research`。改动文件里命中的，是 `.scratch/annotation-path2/spec.md` 原有的 12 处研究出处（本票前后都是 12 处）。

## 真标注上的重数（只读，经 `read_annotations`，没有拷贝）

眼下 7 个特征、0 次合并、没有改过名的特征（所以没有写着旧名的主动引用）、没有 pattern 定义带主动引用。本票的几样东西在真标注上暂时都不会出现；原话里还没有特征叫的主动引用（「持续阴跌」「稳定」等）是票 10 第一次保存时补建的那批，不归本票。
