# 票 15 测试证据

## 全量（run_suite.py run）

所跑提交：`2d4cc887`（调度分支 annotation-path2 到 `8956e902` 已合进来，含票 12），工作区里只有本目录的证据未提交。
这是合回前最后一次改代码之后的重跑；之前在 `dbe3f41f` 上跑过一次，结果相同（known=5、ok=209）。

```
wall_sec=50.8  file_sec_sum=293.2  collected=2785  ran=2785  complete=true
final: known=5  ok=209
known: tests/path2/atoms/test_throwback_v2.py::test_detect_structure_real_data  fail  共用数据里没有 datasets/pkls/AA.pkl（2026-12-05 票 26 全量时主目录 datasets/ 下已没有 pkls/，与票 26 无关）
known: tests/path2/atoms/test_throwback_v4.py::TestGates::test_no_gate_on_normal_exits  fail  算法输出与期望对不上（期望 rise，实际 timeout）
known: tests/path2/atoms/test_throwback_v4.py::TestGlobalBreak::test_ratchet_chain_then_break  fail  算法输出与期望对不上（期望 break，实际 budget）
known: tests/path2/atoms/test_throwback_v4.py::TestStable::test_new_high_arm_exit  fail  算法输出与期望对不上（期望 rise，实际 timeout）
known: tests/path2/atoms/test_throwback_v4.py::TestStable::test_weak_exit_reentry  fail  算法输出与期望对不上（期望 rise，实际 timeout）
known: tests/path2/test_self_contained.py::test_no_breakoutstrategy_imports_in_path2  fail  path2/GLOSSARY.md 的 _Avoid_ 里有一句提到 BreakoutStrategy（2026-09-06 c73c080 起）；这条测试 grep 整个 path2/，连 Markdown 也查
known: tests/path2_apps/bb_v1/test_bb_v1.py::test_analyze_smoke_real_data  fail  共用数据里没有 datasets/pkls/AA.pkl（同上）
known: tests/path2_web/test_serialize_tbseg.py::test_serialize_tbseg_walked_from_container  fail  共用数据里没有 datasets/pkls/ACUT.pkl
```

5 个单元（8 条用例）的 known 都是清单里登记过的旧失败（共用数据里没有 `datasets/pkls/`、throwback_v4 算法输出、GLOSSARY 提到 BreakoutStrategy），与本票无关。

## 页面测试挑选（select_tests.py --manifest .test-suite-e2e --run，同一提交；改到 path2_web/ 挑中全部 59 个单元）

```
base=8956e902c0be  from=main-worktree:annotation-path2
changed=27  picked=59  unseen=20
wall_sec=388.4  file_sec_sum=1736.4  collected=0  ran=0  complete=true
final: known=1  ok=58
known: cmd:e2e-miss-detection-walkthrough  fail  文件的准备步骤失败，5 例都没过：夹具脚本 e2e/fixtures/build_miss_detection_fixture.py 读 datasets/pkls/DGNX.pkl，共用数据里没有 datasets/pkls/（与 .test-suite 里三条「共用数据里没有 datasets/pkls/」同因）
```

known 一条是清单里登记过的（夹具读 `datasets/pkls/DGNX.pkl`，共用数据里没有）。`dbe3f41f` 上跑过一次，结果相同（known=1、ok=58）。

## 开发中与审查修完的相关测试

- `uv run pytest tests/path2_web -k "annotation or feature or draft or question or ledger or round or revision or backlog"`：`2d4cc887` 上 1403 passed。
- `tests/path2_web/test_annotation_backlog.py`：31 passed（本票新写；§4.2 拦 / 放例子、只做一件事的一轮、计数与待办记成毛病、「没改好」只数写下之后的轮、换图核同一件事、起草题、挪出去的轮次写法、两个命令的打印）。
- 前端：`VITE_API_BASE=http://127.0.0.1:9 npx vitest run tests/annotate.hints.spec.ts` 52 passed（审查前）；合进票 12 之后 `npx vue-tsc -b` 无报错；全量里的前端单元同样通过。
