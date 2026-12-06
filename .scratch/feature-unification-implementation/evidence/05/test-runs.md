# 票 05 测试运行记录

## 环境

- worktree `impl/05-used-features-and-changes`，按 `.worktree-prep` 补齐（`datasets`、`annotations` 两个软链指向主目录）。
- `uv sync` 在这台机器上拉 `hatchling` 时镜像（pypi.tuna.tsinghua.edu.cn）回 403，改用 `uv sync --offline` 从本地缓存装好；之后
  `uv run --offline …`。没有碰代理与节点。

## 相关测试（test-suite 的 `select_tests.py --run`）

| 提交 | 挑出的文件 | 结果 |
| --- | --- | --- |
| `3643a6e`（实现与测试、真标注核数之后） | 31 个（834 个测试） | 全过 |
| `cd05527`（照独立审查修完） | 31 个（836 个测试） | 全过 |
| `8458eeb`（合进票 07 之后） | 31 个（846 个测试） | 全过 |

`select_tests.py` 列为 unseen 的是 `SKILL.md`、`references/checklist.md`、`references/market-behavior.md`（说明文字，测试不读）
和 `scripts/feature_check.py`（`tests/path2_web/test_feature_checks.py` 按路径载入它，已在挑出的文件里）。

## 全量（test-suite 的 `run_suite.py run`，含前端 vitest 那一个单元）

| 提交 | 结果 |
| --- | --- |
| `c4c2fce`（第一次合进调度分支） | complete，收 2576、跑 2576；ok 209 个单元，known 5 个文件（下列已登记的已知失败），没有未跑的，没有新登记的已知失败；vitest ok |
| `8458eeb`（改名之后再退出那一处的修正、6.13 文字，加上合进票 07；最终合回的代码） | complete，收 2586、跑 2586；ok 209 个单元，known 5 个文件，同上；vitest ok |

已知失败（都在清单 `.test-suite` 里登记过，与本票无关）：`tests/path2/atoms/test_throwback_v4.py` 4 条、
`tests/path2/atoms/test_throwback_v2.py::test_detect_structure_real_data`、`tests/path2/test_self_contained.py::test_no_breakoutstrategy_imports_in_path2`、
`tests/path2_apps/bb_v1/test_bb_v1.py::test_analyze_smoke_real_data`、`tests/path2_web/test_serialize_tbseg.py::test_serialize_tbseg_walked_from_container`。

## 真标注拷贝核数

`real_copy_result.txt` 由 `real_copy_check.py` 在 `8458eeb` 的代码上跑出（输入身份 `5cf7a745…`，325 个批次文件；在 `3643a6e`、
`cd05527` 上跑出的结果逐字相同）。拷贝放在会话暂存区，跑完删掉；真标注目录跑前跑后都是 325 个文件。
