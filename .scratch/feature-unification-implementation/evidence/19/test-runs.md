# 票 19 测试运行记录

## 环境

- worktree 的 `.venv`：在线 `uv sync` 时镜像源返回 403，改用 `uv sync --offline` 从本机缓存装齐。没有动代理。
- 前端依赖：`npm ci`。
- e2e 临时配置 `path2_web_ui/playwright.tmp19.config.ts`（不入库，合回前删）：系统 Chrome、前端端口 5319、不复用开着的前端；后端由 `annotateHelpers.startBackend` 起在空闲端口和临时标注目录上。没连平常开着的 8001、5171，也没写用户的 `annotations/`。

## 开发中（分支 `impl/19-wrap-up-atom-retired`）

- 改悬停之后（提交 `672b5d3`）：
  - vitest `tests/components/FeedbackPanel.spec.ts`、`tests/tip-text.coverage.spec.ts` 与样本面板的 3 个文件：5 个文件 242 条全过；
  - pytest `test_annotation_store.py`、`test_annotation_store_mentions.py`、`test_annotation_api.py`：247 条全过。
- 文档改完之后：
  - `npm run build`（含类型检查）通过；
  - e2e `feedback-lines.spec.ts`（改了期望的那一条在里面）：3 条全过；
  - `select_tests.py --run`（test-suite 挑的相关测试）：ran=1290，全过（`final: ok=42`）。
