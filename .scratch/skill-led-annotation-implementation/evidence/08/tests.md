# 合回前的全量与页面测试挑选

所跑提交：`5fdef029`（调度分支 annotation-path2 已合进来，到 `c95a09f1`），工作区干净。`57336ecb` 上跑过一遍同样结果（全量 known=5 ok=207，页面 known=1 ok=57）；之后只改了 skill 文字与 ledger.py 一句拒写提示、一段 docstring，两边都重跑了，下面是这一遍。

## 全量（run_suite.py run）

```
final: known=5  ok=207
known: tests/path2/atoms/test_throwback_v2.py::test_detect_structure_real_data  fail  共用数据里没有 datasets/pkls/AA.pkl（2026-12-05 票 26 全量时主目录 datasets/ 下已没有 pkls/，与票 26 无关）
known: tests/path2/atoms/test_throwback_v4.py::TestGates::test_no_gate_on_normal_exits  fail  算法输出与期望对不上（期望 rise，实际 timeout）
known: tests/path2/atoms/test_throwback_v4.py::TestGlobalBreak::test_ratchet_chain_then_break  fail  算法输出与期望对不上（期望 break，实际 budget）
known: tests/path2/atoms/test_throwback_v4.py::TestStable::test_new_high_arm_exit  fail  算法输出与期望对不上（期望 rise，实际 timeout）
known: tests/path2/atoms/test_throwback_v4.py::TestStable::test_weak_exit_reentry  fail  算法输出与期望对不上（期望 rise，实际 timeout）
known: tests/path2/test_self_contained.py::test_no_breakoutstrategy_imports_in_path2  fail  path2/GLOSSARY.md 的 _Avoid_ 里有一句提到 BreakoutStrategy（2026-09-06 c73c080 起）；这条测试 grep 整个 path2/，连 Markdown 也查
known: tests/path2_apps/bb_v1/test_bb_v1.py::test_analyze_smoke_real_data  fail  共用数据里没有 datasets/pkls/AA.pkl（同上）
known: tests/path2_web/test_serialize_tbseg.py::test_serialize_tbseg_walked_from_container  fail  共用数据里没有 datasets/pkls/ACUT.pkl
```

## 页面测试挑选（select_tests.py --manifest .test-suite-e2e --run；改到 path2_web/ 挑中全部）

```
wall_sec=431.0  file_sec_sum=1741.6  collected=0  ran=0  complete=true
final: conflict?=1  known=1  ok=56
known: cmd:e2e-miss-detection-walkthrough  fail  文件的准备步骤失败，5 例都没过：夹具脚本 e2e/fixtures/build_miss_detection_fixture.py 读 datasets/pkls/DGNX.pkl，共用数据里没有 datasets/pkls/（与 .test-suite 里三条「共用数据里没有 datasets/pkls/」同因）
```

页面测试里 `e2e-annotate-rally-random` 并行时没过、单独重跑通过（`conflict?`，退出码 0）：没过的那例是「random 抽图的图窗不超过 250 根」，实际 322 根；这个文件只管找图的 random 抽图与左栏，不碰账本、反馈状态和 `/mappings`，`57336ecb` 那一遍它通过。看着是随机抽到的图窗与并行负载有关，不是和哪个文件相撞，所以没照 test-suite 给它加 `exclusive` / `serial`（那是改共用清单，也不对症），记在完成记录里。

两边的已知失败都是清单里登记过的（共用数据里没有 datasets/pkls/ 等），与本票无关；没有新登记的已知失败。
