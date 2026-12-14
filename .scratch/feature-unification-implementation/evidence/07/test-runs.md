# 票 07 测试运行记录

## 相关测试（开发中、审查修完后）

`python3 ~/.claude/skills/test-suite/scripts/select_tests.py --run`（在 worktree 根）：挑出 32 个文件、跑 873 条，`final: ok=32`。
挑不到（unseen）的改动是 skill 的三份文档和两个脚本；两个脚本分别由 `tests/path2_web/test_annotation_ledger.py`（`ledger.py`）
和 `tests/path2_web/test_feature_write.py`（`write_feature_definition.py`）加载，都在挑出的 32 个里；没有测试读 skill 文档。

单独跑：`uv run pytest tests/path2_web/test_feature_write.py tests/path2_web/test_annotation_ledger.py
tests/path2_web/test_annotation_round_checks.py tests/path2_web/test_annotation_mentions.py -q`：441 passed。

R19 的三个用例依赖 `mentions.renamed_back`：临时把它改成返回空表，三个用例全部失败（证明它们测的是这条放宽），改回后通过。

## 全量（合回前）

- 第一次：提交 `11381fb9f46847d2dc930106db99b8bb611e7c12`，`known=5 ok=209`。之后按审查又改了说法（含 `revision.py` 的文档字符串），所以重跑。
- 最终测过的提交：`c7c1bc04f2e276c1a31834f00e8cd585bc27927f`（调度分支 `annotation-path2` 停在 `8470742`，已含在内，合进来时 Already up to date）。
- 命令：`PT_TICKET=07 python3 ~/.claude/skills/test-suite/scripts/run_suite.py run`
- 结果：`collected=2571 ran=2571 complete=true`，`final: known=5 ok=209`；只剩清单里登记过的已知失败（throwback_v2 / v4、bb_v1 冒烟、serialize_tbseg、self_contained，原因都是共用数据缺 pkl 或早已登记的算法期望），没有新登记、没有未跑的测试。
- 运行记录（照输出末尾的 `record:` 行）：`~/.cache/test-suite/Trade_Strategy-00866f96f8a6/runs/20261206T125632-1114824.json`。

## 改动文件里的研究目录

`git diff 847074274add...HEAD` 新增的行里 `docs/research` 出现 0 次（`.scratch/feedback-atom-concept/spec.md` 原有 2 处，不是本票加的）。
