# 票 18 的测试运行记录

- 代码版本：`59767fe`（审查修正之后的最后一版）。调度分支 `annotation-path2` 从本票起点 `61a7e41` 之后没有前进，合进来是空的（Already up to date）。
- 之后又改了三处：
  - 本文件；
  - 说明书「升级次序」一段（都在 `.scratch` 下）；
  - 测试文件 `annotate.feature-rename.spec.ts` 加了一条：别的特征定义里退掉的那一处不算改名的 `unmarked`。
- 那个测试文件照规则只重跑它自己，16 条全过（`5cb2282` 之后的提交）。

## 环境

- worktree 的 `.venv`：在线 `uv sync` 时镜像源返回 403，改用 `uv sync --offline` 从本机缓存装齐。没有动代理。
- 前端依赖：`npm ci --prefer-offline`。
- e2e 临时配置 `playwright.tmp18.config.ts`（不入库，合回前删）：
  - 用系统 Chrome，前端端口 5318，不复用开着的前端；
  - 后端由 `annotateHelpers.startBackend` 起在空闲端口和临时标注目录上；
  - 页面发往 `apiBase` 的请求全部由 `routeTo` 转给临时后端；
  - 没连平常开着的 8001、5171，也没写用户的 `annotations/`。
- e2e 里会话那一头的辅助脚本 `e2e/featureDigestOf.py` 只认临时标注目录：给的目录是配置里的真标注目录或在它下面时，直接拒绝。

## 类型检查与构建

- `npx vue-tsc --noEmit`：没有输出，即通过；实现后、审查修正后各跑一次。
- `npm run build`（含类型检查），在 `59767fe` 上：`✓ built in 5.79s`，只有原有的分块体积提醒。

## 前端单测（vitest）

- 新文件：
  - `annotate.text-mentions.spec.ts`（11 条）：
    - 站上新平台的定义两处稳定；
    - 自己的名字不认（含同名两条、自动匹配关着、最长名字）；
    - 逐处退出：第一处、第二处，一字不差的几行记 `line_nth`，占两格的字，点普通字不改；
    - 对不上的项留着、改名后退出的字照样能恢复；
    - 框的 note。
  - `components.box-note-marks.spec.ts`（2 条）：
    - 「放量不够」画线、点了不写；
    - 没对上不出这一行，改 note 后跟着出。
- 改了的文件：`components.definition-field.spec.ts` 加 3 条：
  - 画线、自己的名字不画；
  - 点一处退出、只多 `definition_exits`，点退出恢复、不带键；
  - 改定义的格里不画线，改完退出照旧带着。
- 相关测试（`select_tests.py --run`，挑中整个 vitest）：全过。
- 审查修正后，相关的 7 个文件（含 `tip-text.coverage`、`annotate.exits`、`annotate.atom-peek`、`components.atom-peek`）226 条全过。

## e2e（临时后端加临时标注目录，`--workers=1`）

- 新的 `feature-definition-mentions.spec.ts`，4 条串行，全过：
  1. 定义里两处稳定画线，自己的名字不画；会话摘要稳定 2 处，派发不成组；
  2. 点第一处退出：存下的定义逐字不变、只多 `definition_exits`、后端没拒，刷新后照旧，会话摘要 1 处；点它恢复后不带键，回到 2 处；
  3. 改定义的格里不画线；
  4. 框的 note「放量不够」画线、点了不新增批次；会话摘要放量一组列出框的 note、三种次数都是 0。
- 截图出自这一组：`definition-exit.png`、`box-note-marks.png`。
- 实现后整组跑了相关的 11 个文件 38 条，全过：
  - `feature-definition-mentions`、`annotate-feature-definition`、`annotate-boxes`、`feedback-atom-peek`、`feedback-exit-one-place`、`feature-page-tidy`、`feature-rename`、`feature-merge`、`annotate-samples`、`tip-lang`、`feature-peek`。
- 审查修正后又跑了碰到改动的 4 个文件，18 条全过：
  - `feature-definition-mentions`、`feedback-exit-one-place`、`feedback-atom-peek`、`annotate-boxes`。
- 没跑的两处，同票 10、11、14～17，都不经过本票改的代码：
  - `columns.spec.ts` 里直接请求平常后端 8001 的那一条；
  - `shift-pair-feedback.spec.ts`（写死端口 5171）。

## FU-V5 特征定义那一项（页面复核）

- 输入：真标注目录拷到会话暂存区，325 个批次文件，内容指纹 `da7ce99382c052112e8c420503da47c3b46ad62c3169020c70c601bd2a5df1db`。指纹取法：按文件名排序后逐个 `sha256sum`，再对这份清单整体 `sha256sum`。
  - 拷贝里去掉了 Syncthing 的 `.stfolder` 目录，它不是批次文件。
  - 拷贝用完已删。
- 真标注只读（`read_annotations`）重数：现有 7 个特征，还没补建（用户还没在新版里保存过）。所以照票 10 的做法，先在拷贝上走一次页面保存，补建了 9 条只有名字的特征。
- 页面一半（`fu_v5_page_count.spec.ts`）：从 `features` 页每个特征定义的只读显示里读画线的各处，结果在 `fu_v5_page.json`。
- 会话一半（`fu_v5_backend_places.py`）：用 `by_feature` 的特征定义各处，比对结果在 `fu_v5_compare.json`。
- 结论：两边都是 9 处（稳定 2、放量 4、持续阴跌 2、回吐比例太大 1），逐处相同（主人、行、位置、字、特征）。和票 10 完成记录里 FU-V5 的那一项一致。

## 全量（`run_suite.py run`，在 `59767fe` 上）

- 2609 条全跑完：`final: known=5 ok=210`。
- 只剩登记过的已知失败：`test_throwback_v2` 的真数据一条、`test_throwback_v4` 四条、`test_self_contained`、`test_bb_v1` 的真数据一条、`test_serialize_tbseg`。
- 共用例句表两边（pytest `test_annotation_mentions.py`、vitest `annotate.mention-examples.spec.ts`）都在全量里通过。本票没改认法和它的输入。

## 研究目录自查

- 改动文件里 grep `docs/research`，只命中两份审查报告里「grep `docs/research` 为空」这句核对说明本身；代码、测试、文档里没有。
