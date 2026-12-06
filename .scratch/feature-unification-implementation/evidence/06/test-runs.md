# 票 06 测试运行记录

## 环境

- worktree `impl/06-plan-and-checks-by-mention`，按 `.worktree-prep` 补齐（`datasets`、`annotations` 两个软链指向主目录）。
- `uv sync` 拉包时镜像回 403，改用 `uv sync --offline` 从本地缓存装好；之后 `uv run --offline …`。没有碰代理与节点。

## 相关测试（test-suite 的 `select_tests.py --run`）

| 提交 | 挑出的文件 | 结果 |
| --- | --- | --- |
| `0d16c30`（实现与测试） | 34 个（918 个测试） | 全过 |
| `34dc87f` 加上审查修改（未提交时跑，随后提交为 `d995ff2`） | 35 个（919 个测试，含前端 vitest 那一个单元：前端改了说明与测试标题） | 全过 |
| `4c4aa51`（报告里取编号的写法收紧之后；最终合回的代码） | 35 个（919 个测试，含前端 vitest） | 全过 |

`select_tests.py` 列为 unseen 的是 `references/checklist.md`、`references/between-rounds.md`（说明文字，测试不读）、
`scripts/check.py`（只改了说明）和 `scripts/write_definition.py`（`tests/path2_web/test_pattern_write.py` 按路径载入它，已在挑出的文件里）。

## 全量（test-suite 的 `run_suite.py run`，含前端 vitest 那一个单元）

| 提交 | 结果 |
| --- | --- |
| `d995ff2`（审查修完；调度分支 annotation-path2 没有新提交，不用再合） | complete，收 2604、跑 2604；ok 210 个单元，known 5 个文件（下列已登记的已知失败），没有未跑的，没有新登记的已知失败；vitest ok |
| `4c4aa51`（报告里取编号只收 ASCII 字母数字与 `/` `-` `_`，编号后紧跟汉字不再误拦；最终合回的代码，调度分支仍没有新提交） | complete，收 2604、跑 2604；ok 210 个单元，known 5 个文件，同上；vitest ok |

已知失败（都在清单 `.test-suite` 里登记过，与本票无关）：`tests/path2/atoms/test_throwback_v4.py` 4 条、
`tests/path2/atoms/test_throwback_v2.py::test_detect_structure_real_data`、`tests/path2/test_self_contained.py::test_no_breakoutstrategy_imports_in_path2`、
`tests/path2_apps/bb_v1/test_bb_v1.py::test_analyze_smoke_real_data`、`tests/path2_web/test_serialize_tbseg.py::test_serialize_tbseg_walked_from_container`。

## 真标注、真清单拷贝上的核数

`real_copy_check.py`（结果 `real_copy_result.txt`）在审查修改后重跑过一次：标注拷贝的输入身份 sha256 仍是
`5cf7a745…ad204`（325 个文件），全部判据通过；真标注目录跑前跑后都是 325 个文件，拷贝已删。
