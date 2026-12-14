# 票 19 测试运行记录

## 环境

- worktree 的 `.venv`：在线 `uv sync` 时镜像源返回 403，改用 `uv sync --offline` 从本机缓存装齐。没有动代理。
- 前端依赖：`npm ci`。
- e2e 用一份临时 playwright 配置（不入库，合回前已删）：系统 Chrome、前端端口 5319、不复用开着的前端；后端由 `annotateHelpers.startBackend` 起在空闲端口和临时标注目录上。没连平常开着的 8001、5171，也没写用户的 `annotations/`。

## 开发中（分支 `impl/19-wrap-up-atom-retired`）

- 提交 `672b5d38`（改了悬停与拒收理由之后），工作区干净：
  - vitest `tests/components/FeedbackPanel.spec.ts`、`tests/tip-text.coverage.spec.ts` 与样本面板的 3 个文件：5 个文件 242 条全过；
  - pytest `test_annotation_store.py`、`test_annotation_store_mentions.py`、`test_annotation_api.py`：247 条全过。
- 提交 `c761aa1d`（三份文档改完）加上当时还没提交的说明书一句（`792bdfb` 提交的那句，只动 `.scratch` 下的 Markdown）：
  - `npm run build`（含类型检查）通过；
  - e2e `feedback-lines.spec.ts`（改了期望的那一条在里面）：3 条全过；
  - `select_tests.py --run`（test-suite 挑的相关测试）：ran=1290，全过（`final: ok=42`）。
- 之后到合回前，代码与测试没有再改，只改了 `.scratch` 下的文档与证据。

## 审查修正后

- 提交 `a6923615`（审查修正之后；调度分支 `annotation-path2` 没有新提交，合进来是 Already up to date），工作区只有 `sweep-result.txt` 待重写：
  - `sweep.py` 与 `glossary_refs.py` 重跑，结果即本目录的 `sweep-result.txt`、`glossary-refs-after.txt`；
  - 全量（`run_suite.py run`）：collected=2609、ran=2609、complete=true，`final: known=5 ok=210`，只剩清单里登记过的已知失败（`test_throwback_v2`、`test_throwback_v4` 四条、`test_self_contained`、`test_bb_v1` 的真数据冒烟、`test_serialize_tbseg`），没有未跑的，没有新登记的。
