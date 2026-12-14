# 合回前的全量与页面测试挑选

所跑提交：`771b2a03`（调度分支 annotation-path2 已合进来，到 `e6edd6f1`，含票 08），工作区干净。
页面测试挑选逼出一处改动（下面「pattern-definition-mentions」），只改了测试文件，照规矩只重跑改到的测试文件和导入它们的测试文件。

## 全量（run_suite.py run，`771b2a03`）

```
final: known=5  ok=208
known: tests/path2/atoms/test_throwback_v2.py::test_detect_structure_real_data  fail  共用数据里没有 datasets/pkls/AA.pkl（2026-12-05 票 26 全量时主目录 datasets/ 下已没有 pkls/，与票 26 无关）
known: tests/path2/atoms/test_throwback_v4.py::TestGates::test_no_gate_on_normal_exits  fail  算法输出与期望对不上（期望 rise，实际 timeout）
known: tests/path2/atoms/test_throwback_v4.py::TestGlobalBreak::test_ratchet_chain_then_break  fail  算法输出与期望对不上（期望 break，实际 budget）
known: tests/path2/atoms/test_throwback_v4.py::TestStable::test_new_high_arm_exit  fail  算法输出与期望对不上（期望 rise，实际 timeout）
known: tests/path2/atoms/test_throwback_v4.py::TestStable::test_weak_exit_reentry  fail  算法输出与期望对不上（期望 rise，实际 timeout）
known: tests/path2/test_self_contained.py::test_no_breakoutstrategy_imports_in_path2  fail  path2/GLOSSARY.md 的 _Avoid_ 里有一句提到 BreakoutStrategy（2026-09-06 c73c080 起）；这条测试 grep 整个 path2/，连 Markdown 也查
known: tests/path2_apps/bb_v1/test_bb_v1.py::test_analyze_smoke_real_data  fail  共用数据里没有 datasets/pkls/AA.pkl（同上）
known: tests/path2_web/test_serialize_tbseg.py::test_serialize_tbseg_walked_from_container  fail  共用数据里没有 datasets/pkls/ACUT.pkl
```

## 页面测试挑选（select_tests.py --manifest .test-suite-e2e --run，`771b2a03`；改到 path2_web/ 挑中全部 59 个单元）

```
wall_sec=420.6  file_sec_sum=1735.9  collected=0  ran=0  complete=true
final: conflict?=2  fail=1  known=1  ok=55
fail: cmd:e2e-pattern-definition-mentions
known: cmd:e2e-miss-detection-walkthrough  fail  文件的准备步骤失败，5 例都没过：夹具脚本 e2e/fixtures/build_miss_detection_fixture.py 读 datasets/pkls/DGNX.pkl，共用数据里没有 datasets/pkls/（与 .test-suite 里三条「共用数据里没有 datasets/pkls/」同因）
conflict?: cmd:e2e-feature-merge
conflict?: cmd:e2e-feature-hints
```

- `e2e-pattern-definition-mentions` 第 7 例是本票逼出的：它经 `e2e/patternDefinitionOf.py rewrite` 调写 pattern 定义的脚本
  直接 `--write`，本票起写只认他点了「好」的起草题。改法：那个 e2e 辅助脚本先照起草题的流程搭好（临时目录里造一份他把新定义
  逐行说过的对话记录、摆起草题、替他点「好」，用 `tests/path2_web/draft_helpers.py`，按路径载入，因为环境里另有叫 `tests`
  的包），再带 `--question` 写；`draft_helpers.answer` 的回答记录编号改用配置里的机器名（e2e 后端的机器名是 `e2e`）。
  只改了这两个测试文件，重跑：`pattern-definition-mentions.spec.ts` 单跑 7 例全过；导入 `draft_helpers.py` 的
  `test_annotation_draft.py`、`test_feature_write.py`、`test_pattern_write.py` 49 例全过。
- `e2e-feature-merge`、`e2e-feature-hints` 并行时没过、挑选脚本自己单独重跑都通过（`conflict?`）：没过的原因一个是
  5 秒内没等到元素、一个是请求转发时 `socket hang up`，都是并行负载下的时序；单跑通过说明页面行为没变。没给共用清单加
  `exclusive` / `serial`（不对症）。
- `e2e-questions-draft`（本票新加）在这一遍里通过。

已知失败都是清单里登记过的（共用数据里没有 datasets/pkls/ 等），与本票无关；没有新登记的已知失败，没有没跑的。

## 之后的改动

`a2f18069` 又改了 `references/between-rounds.md` 一处说法（起草题只认页面上点的 approve；几处一起写的说法写准）并加了一条测试（账本读到起草题作答），照规矩重跑全量：`final: known=5  ok=208`（已知失败同上）。页面测试不读 skill 文字、这一提交没动页面与后端，页面挑选没重跑。

## 开发中与审查修完的相关测试（select_tests.py --run）

审查修完（`e4224e0b` 之前的工作区）：挑中 46 个单元全过（含 vitest）；`vue-tsc --noEmit` 干净。
