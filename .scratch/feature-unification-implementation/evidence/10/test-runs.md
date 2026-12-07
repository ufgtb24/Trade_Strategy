# 票 10 测试运行记录

前端命令都在 `path2_web_ui/` 里跑；vitest 带 `VITE_API_BASE=http://127.0.0.1:9`。e2e 一律用临时后端加临时标注目录（`e2e/` 的 startBackend），前端起在没人用的 5301 端口（不入库的临时 playwright 配置，收尾已删），不连平常开着的标注工具。

## 审查前（提交 9dcab8d）

| 跑了什么 | 结果 |
|---|---|
| `npx vue-tsc --noEmit` | 无报错 |
| 全量 vitest | 179 个文件、2574 条全过 |
| `npm run build` | 过（只有包体大小的老提示） |
| `select_tests.py --run`（挑相关） | vitest 过；`tests/path2/test_self_contained.py` 1 败 1 过，败的是已登记的已知失败 `test_no_breakoutstrategy_imports_in_path2` |
| 全部用 startBackend 的标注 e2e（27 个文件） | 102 过、1 败。败的是 `columns.spec.ts:428`：它直接 `request.get` 到 `http://localhost:8001/scans/`（用户平常的后端，没开），与本票无关；为不碰用户的工具，不对着它跑 |
| FU-V3（现有标注的只读拷贝，走真页面保存） | 过，见 `fu_v3_result.json`、`fu_v3_page_save.spec.ts` |
| FU-V5（同一份拷贝） | 过，见 `fu_v5_backend.txt`、`fu_v5_frontend.txt`、`fu_v5_count.py`、`fu_v5_cross_check.ts` |

## 审查后修正

| 跑了什么 | 结果 |
|---|---|
| `npx vue-tsc --noEmit` | 无报错 |
| 全量 vitest | 179 个文件、2574 条全过 |
| e2e：`feedback-featurize`、`feedback-stretch`、`feedback-atom-to-text`、`feedback-atoms`（`--workers=1`） | 16 条全过 |

## 截图

- `same-name-notice.png`：升级同名提示（`same_name ×1`、特征名、`places n`、`ok`）。
- `all-to-text-confirm.png`：侧栏 `all to text` 的确认行，多出 `auto_match → false`。
- `feature-auto-match-off.png`：`features` 页上一个关着自动匹配的特征，`auto_match: false` 按钮。

## 合回前全量（提交 c934609；调度分支 annotation-path2 没有新提交，不用并进来）

`PT_TICKET=10 python3 ~/.claude/skills/test-suite/scripts/run_suite.py run`：收集 2604 条、全部跑完（complete=true），210 个单元过，5 个单元是已登记的已知失败（缺共用行情 pkl 的三条、throwback_v4 的四条、`test_no_breakoutstrategy_imports_in_path2`），没有新失败。记录在 `~/.cache/test-suite/Trade_Strategy-00866f96f8a6/runs/20261206T223651-1927952.json`。
