# 票 23 测试记录

## 相关测试（删脚本与例外之后，代码审查之前）

- 工作区：分支 impl/23-standardize-run，基 fed6bec7，未提交改动 = 删 `standardize_feedback.py` 与它的测试、删四处临时例外文字、
  改例子文件说明一句、账本加一行。
- `python3 ~/.claude/skills/test-suite/scripts/select_tests.py --run`：38 个单元全过（final: ok=38，collected=2421、ran=1146，
  complete=true；记录 ~/.cache/test-suite/Trade_Strategy-00866f96f8a6/runs/20261201T032931-2337622.json）。
- `uv run pytest -q tests/path2_apps/new_step`：88 passed（账本加的那一行不影响 app 的测试）。
- `round_state.py --pattern new_step --rounds-dir <主目录>/outputs/annotation_rounds`：会话段问题 None、conditions 21 行；
  轮次目录下多出的 standardize 子目录不影响认 round 文件（round_files 仍只认 2026-11-16-1、-2、2026-11-19-1）。
