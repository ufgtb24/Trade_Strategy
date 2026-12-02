# 票 23 各份输出是哪份代码、哪条命令跑出来的

都在 worktree `impl/23-standardize-run` 根目录、2026-12-01 跑；标注目录是指向主目录 `annotations/` 的软链。
写入之前标注到 pc 第 321 批、没有冲突和没同步的（`read_annotations` 当场核）。

| 输出 | 命令 | 代码 |
|---|---|---|
| 开工时「不在一轮中间」 | `uv run python .claude/skills/annotation-round/scripts/round_state.py --pattern new_step --rounds-dir <主目录>/outputs/annotation_rounds`（出表之前跑）：三轮 2026-11-16-1、-2、2026-11-19-1 都有处理清单和报告；结论「新开一轮」，即上一轮已走完、新一轮还没定格。标注 18 条反馈、16 张样本，冲突 0、越界 0，20 条要换的记录全是旧写法（没有 lines） | fed6bec7 |
| `charts/*.png`（几行的反馈对着图核挂 node） | `uv run python .claude/skills/annotation-round/scripts/cutoff_chart.py <股票> <当天> --out <png> --span <起> <止> "<段>(app)"…`：CPOP 2024-04-10、GOVX 2022-09-12、JZ 2023-03-08、CYPH 2025-10-28、YYAI 2025-08-29（f-pc-112）与 2025-09-22（f-pc-113），段取 `look.py new_step <股票> <反馈起止> --no-bars` 列出的当前版各段 | fed6bec7，app 版本指纹 5b25f7264e95fc23 |
| `table-2026-12-01.{json,md}`（主目录 `outputs/annotation_rounds/new_step/standardize/2026-12-01.{json,md}` 的副本） | `uv run python scripts/gen_table.py <主目录>/outputs/annotation_rounds/new_step/standardize scripts/answers.json 2026-12-01` | fed6bec7 的工作区（生成器内部调 `standardize_feedback.py` 的 `build` 取块、`store._value_problems` 校验） |
| `table-sha256.txt` | `sha256sum` 两份表 | — |
| `write-output.txt` | `uv run python .claude/skills/annotation-round/scripts/standardize_feedback.py <主目录>/outputs/annotation_rounds/new_step/standardize/2026-12-01.json --write` | fed6bec7：脚本 blob `d401e31d`，`store.py` blob `9254a7b3`；app new_step（`dag_spec.py` blob `52ad9623`、`params.yaml` blob `a5c9a939`，版本指纹 5b25f7264e95fc23） |
| `post-write-check.txt`、`batch-changes.json` | `uv run python scripts/mg1_check.py pc-20261201T080615.692Z-322 table-2026-12-01.json batch-changes.json` | fed6bec7（`store.batch_changes`、`read_annotations`） |
| `ledger-output.txt` | `uv run python .claude/skills/annotation-round/scripts/ledger.py new_step standardize --batch pc-20261201T080615.692Z-322 --table outputs/annotation_rounds/new_step/standardize/2026-12-01.json --answers "…"`（回答全文见账本那一行） | fed6bec7（`ledger.py` blob `fcde2876`） |
| `one-item-check.txt` | `uv run python scripts/one_item_check.py <主目录>/outputs/annotation_rounds/new_step/2026-11-19-1.json` | fed6bec7 + 工作区里刚写的账本那一行（`standardized.py` blob `08859428`） |
| `test-runs.md` | 见文件 | 见文件 |

`scripts/` 里的几个脚本是这次一次性写的（sha256 见下）；`gen_table.py` 从当前目录加载 `standardize_feedback.py`，
脚本删了以后它只能在 fed6bec7 上重跑。

```
0e40e6d9b5c3647312d634f182396d4bf30f453a8aa56dce9eae9cf242126c97  scripts/answers.json
05cc33595d96f785749786623ad31d5e64aa605376311a45a7dee9bb3857be68  scripts/gen_table.py
8fe3c15ed347ae974de3ec2969efc76c3f35ef35c8f3eb8d47c82a4a4802eb2c  scripts/mg1_check.py
b10bc44c6c693ce5f6729e979211897fed0cd66dae944dc5a683309620feb44f  scripts/one_item_check.py
```
