# 票 08 测试运行记录

本票只改 skill 规则文字、两份 spec 文字、`.claude/skills/annotation-round/scripts/look.py` 的说明文字和证据脚本；会话侧代码一行没动。

- **相关测试**（`select_tests.py --run --base annotation-path2`）：挑出 0 个，6 个改动文件列在 unseen（skill 的 Markdown 与 look.py）。另补跑读到 skill 脚本的四个测试文件：`tests/path2_web/test_annotation_look_generic.py`、`test_annotation_look_where.py`、`test_annotation_round_checks.py`、`test_annotation_ledger.py`，392 passed（提交 f213f8c 上）。审查之后的修改只在 Markdown 和证据脚本里，没有再跑这四个。
- **全量**（合回前，调度分支 annotation-path2 已合进来、无新提交；在 `b147f58` 上，工作区干净）：`python3 ~/.claude/skills/test-suite/scripts/run_suite.py run`，collected=2604、ran=2604、complete=true，final: known=5 个文件、ok=210 个文件；失败的只有清单里登记过的已知失败（throwback_v2 / v4、test_self_contained、bb_v1、serialize_tbseg 共 8 条）。没有未跑的，没有新登记的已知失败。运行记录 `~/.cache/test-suite/Trade_Strategy-00866f96f8a6/runs/20261206T150512-1247664.json`。
- **试读判分**：`trial_score.py` 在 b147f58 上重跑，退出码 0（见 trial_result.md）。
- **全量第二次**（审查后的追加修改只在 skill 的 Markdown 里，但 `.claude/skills/` 不在项目声明的测试不读路径里，照规则重跑）：在 `c3055df` 上，工作区干净，collected=2604、ran=2604、complete=true，final: known=5 个文件、ok=210 个文件，失败的同上只有登记过的已知失败；没有未跑的，没有新登记的。运行记录 `/home/yu/.cache/test-suite/Trade_Strategy-00866f96f8a6/runs/20261206T151141-1261490.json`。
