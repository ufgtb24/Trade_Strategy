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

## 合回前在最终提交上重跑（提交 2f19879；c934609 之后只改了测试记录、`path2_web/GLOSSARY.md` 引用词条半句和说明书一句）

| 跑了什么 | 结果 |
|---|---|
| 全量 `PT_TICKET=10 … run_suite.py run` | 收集 2604 条、全部跑完，210 个单元过，5 个单元是已登记的已知失败，没有新失败（`runs/20261206T224524-1942850.json`） |
| `npm run build` | 过（只有包体大小的老提示） |
| FU-V3 重跑（审查修正改了补建收集名字用的函数，所以在最终提交上再走一遍页面保存） | 真标注重新拷一份只读拷贝（325 个批次文件，内容指纹 `da7ce993…df1db`，与第一次相同）；结果 JSON 与 `fu_v3_result.json` 逐键相同：补建 9 条、名字与先后一样，其余逐字不变，再存不新增 |
| FU-V5 后端计数重跑（同一份拷贝两次保存之后） | 输出与 `fu_v5_backend.txt` 逐字相同；前端认引用的代码审查后没改，逐段复核不重跑 |
| 合回前只读重数 N（`read_annotations` 读真标注目录） | 特征 7 个、名字历史为空、被主动引用的说法 9 个共 36 处，第一次保存会补建 9 条，名字同上 |

两份拷贝与中间产物（含原话）都已从会话暂存区删掉。
