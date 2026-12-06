# 票 04 测试运行记录

- 相关测试（开发中、审查修完后各一次）：`python3 ~/.claude/skills/test-suite/scripts/select_tests.py --run`，在 worktree 根目录。审查修完后那一次：picked 30 个文件、ran=863，`final: ok=32`，无失败。`unseen` 的三个是 skill 的 Markdown（SKILL.md、references/market-behavior.md、references/reading-feedback.md），tests/ 里没有读它们的测试（grep 过）。
- 两个直接改到的测试文件：`uv run pytest tests/path2_web/test_feature_checks.py tests/path2_web/test_annotation_revision.py` → 119 passed。
- 全量第一次（合进 annotation-path2 之后，被测提交 47b7d52011a9d4adfb6c14e8787648b2855acc5b，工作区干净）：`PT_TICKET=04 python3 ~/.claude/skills/test-suite/scripts/run_suite.py run` → collected=2561、ran=2561、complete=true、`final: known=5 ok=209`。失败只有清单里登记过的已知失败（throwback_v2 / bb_v1 / serialize_tbseg 缺共用行情 pkl；throwback_v4 四例算法期望；test_self_contained 词表 _Avoid_ 一句），没有未跑的测试，没有新登记的已知失败。运行记录 `~/.cache/test-suite/Trade_Strategy-00866f96f8a6/runs/20261206T115418-1026012.json`。
- 真标注拷贝核数：`uv run python .scratch/feature-unification-implementation/evidence/04/real_copy_check.py <真标注目录> <临时目录>`，结果见同目录 `real_copy_result.txt`（输入身份 sha256 5cf7a745…，325 个批次文件），判据全过，退出码 0。真标注目录在跑之前、之后都是 325 个文件，没有写入。
- 全量第二次（之后改了生产代码：只给起点的「不算」例图取不出交易日时列成核不了；又合进了只动 `.scratch/` 的 annotation-path2。被测提交 f24283277831d669d470814bf42ddbe2403919d2，工作区干净）：同一条命令 → collected=2561、ran=2561、complete=true、`final: known=5 ok=209`，失败只有上面那些已登记的；运行记录 `~/.cache/test-suite/Trade_Strategy-00866f96f8a6/runs/20261206T120031-1040099.json`。
- 真标注拷贝核数在 f24283277831d669d470814bf42ddbe2403919d2 上重跑一次，`real_copy_result.txt` 与前一次逐字相同，判据全过。
