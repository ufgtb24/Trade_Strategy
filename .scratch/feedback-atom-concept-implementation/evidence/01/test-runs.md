# 票 01 测试记录

代码：票分支 `impl/01-feature-definition-editable`。单测与两个定义相关的 e2e 在最终代码 `1acbf39` 上跑；成批的 e2e 在它之前的 `ecbc589`（最后一次合进调度分支）上跑，`ecbc589` 到 `1acbf39` 只改了定义格的重渲染比法、解析里小数开头的续行和 checklist 一句话。
运行环境：本 worktree 自己的 `.venv`（`uv sync --offline` 建）与 `path2_web_ui/node_modules`（`npm ci`）。

## 单测（`1acbf39` 上）

| 命令 | 结果 |
|---|---|
| `.venv/bin/python -m pytest -q -p no:cacheprovider tests/path2_web` | 1216 passed，2 skipped，1 failed |
| `cd path2_web_ui && npx vitest run` | 139 个文件、1867 个测试全过 |
| `cd path2_web_ui && npx vue-tsc --noEmit -p tsconfig.json` | 无报错 |

唯一的失败 `tests/path2_web/test_serialize_tbseg.py::test_serialize_tbseg_walked_from_container` 是 `FileNotFoundError: datasets/pkls/ACUT.pkl`：共用行情目录里没有这只股票的文件，和本票的改动无关（本票没动行情与序列化）。

本票新加或改的测试：`tests/path2_web/test_feature_definition.py`（解析与两版求差）、`tests/path2_web/test_annotation_changes.py`（全部特征的定义改动：释义改、条目加、条目删、单条原地改字、例图加各报一项，旧写法报改前改后，没改的不报）、`tests/path2_web/test_annotation_revision.py::test_round_digest_reports_feature_definition_changes`（摘要「上一轮以来的变化」写出特征名、改前改后全文、哪一段第几条）、`path2_web_ui/tests/components.definition-field.spec.ts`、`path2_web_ui/tests/components.delete-undo-hints.spec.ts`（新提示）。

现有标注的 golden 重放：`tests/path2_web/test_annotation_store.py`（含 `fixtures/annotation_store_v1` 逐条比对）在上面的全量里通过；本票没有改存储与重放代码。另用本票的解析函数只读地过了一遍真标注里现有 6 个特征的定义：全部认成旧写法（不是四段写法）、没有问题行。

## e2e

端口：本 worktree 的 `configs/path2_web.yaml` 临时改成后端 8081、前端 5181（`git update-index --skip-worktree`，不提交，合回前改回）。前端由 playwright 在本 worktree 的 `path2_web_ui` 里起（核对过 5181 进程的工作目录）。8081 上起的是 `path2_web_ui/e2e/annotationBackend.py` 加临时标注目录（不碰真标注）；各 spec 自己起的临时后端用 `PATH2_E2E_PYTHON` 指定解释器。一律 `--workers=4`。

- **基线**（票的起点 `f270da4` 的代码，全量 103 个）：54 过、40 不过、9 跳过。不过的 40 个全在 `dev-ui-replication`（3）、`flow`、`kline-ctrl-wheel-right-anchor`、`miss-detection-walkthrough`、`scan-dialog`、`shift-pair-feedback`、`subchart-*` 这几个文件里，都要扫描结果或真后端的数据，和标注无关。
- **改后**：只重跑基线里有通过的 19 个文件，加本票新加的 `e2e/annotate-feature-definition.spec.ts`。基线里没过的测试不可能是「新增失败」，所以不重跑。
  - 合并调度分支之前（`b2f87cd`）：55 过、1 跳过、3 不过（`dev-ui-replication` 那 3 个，基线就不过）。新 e2e 通过。
  - 合并之后（`ecbc589`）：54 过、1 跳过，不过的是 `dev-ui-replication` 那 3 个和 `annotate-rally-random.spec.ts:199`。
- `annotate-rally-random.spec.ts:199` 不是本票造成的：报错是 `spawnSync /bin/sh ENOBUFS`，出在测试用 `execSync('git status --porcelain --ignored --untracked-files=all')` 给仓库拍快照那一步。本 worktree 的 `.venv` 是跑基线之后才建好的，`git status` 的输出因此从约 0.58 MB 涨到约 3.5 MB，超过了 `execSync` 默认 1 MB 的缓冲。基线和合并前那一轮跑的时候 `.venv` 还是空的，所以都过了。
- 新 e2e（`annotate-feature-definition.spec.ts`）钉住三件事。
  - 新特征的定义格写之前就是新锁的提示，页面上所有悬停和占位文字里都没有 `fixed once written`。
  - 在 features 页点 ✎ 改：Enter 换行、不存；改成多行，离开就存；照原样多行显示（`innerText` 逐字相同）。
  - 刷新后照样，显示高度超过六行。
- 截图 `feature-definition-multiline.png` 是 `ecbc589` 那一轮在 features 页拍的，一个特征的块。
- 最终代码 `1acbf39` 上重跑 `e2e/annotate-boxes.spec.ts`、`e2e/annotate-feature-definition.spec.ts`（`--workers=2`，同样的临时端口）：5 个全过。
