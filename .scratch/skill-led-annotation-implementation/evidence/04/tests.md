# 合回前的测试（调度分支合进本票分支之后，提交 `1a30f125`）

- 全量（`python3 ~/.claude/skills/test-suite/scripts/run_suite.py run`）：收集 2646 个，全部跑完；通过 204 个单元，
  已知失败 5 个单元（8 个用例，全是清单里登记过的：throwback_v4 四条、throwback_v2 与 bb_v1 缺 AA.pkl、
  serialize_tbseg 缺 ACUT.pkl、self_contained 查到 GLOSSARY 里的一句）。没有新失败，没有新登记。
- 页面测试（`select_tests.py --manifest .test-suite-e2e --run`）：改动 26 个文件，挑中 0 个；`replay.py` 与它的测试
  不在页面测试盯的路径里（列在 unseen，测试文件已在全量里跑）。
- 本票的单元测试 `tests/path2_web/test_annotation_replay.py`：21 个通过。
- 合进来的改动碰了 skill 的 `scripts/round_state.py` 与 `path2_web/annotation/round_checks.py`，所以在合并后的代码上
  另跑了一次单轮重放：`replay.py new_step --a HEAD --b HEAD --round 2026-12-11-1 --brief`，处处一样
  （`smoke-merged.brief.md`）。
