# 票 04 证据索引

重放脚本：`.claude/skills/annotation-round/scripts/replay.py`（用法、步骤、比法、护栏写在它的说明里）。

| 文件 | 是什么 | 命令（在本票 worktree 里跑） |
|---|---|---|
| `self-check.brief.md` | 同一份代码当两份跑，旧 4 轮全部「一样」（验收 1）；耗时（验收 4） | `python3 .claude/skills/annotation-round/scripts/replay.py new_step --a HEAD --b HEAD --out <全文> --save <目录>`（重放脚本 `61ac4753`；HEAD 在源仓库解析为 `1410e985`） |
| `sl-v7-preregistration.md` | SL-V7 跑之前写下的 5 处改坏与预计现处 | — |
| `slv7-b1.brief.md`～`slv7-b5.brief.md` | 每处改坏单独一次重放（验收 2） | `replay.py new_step --a <本票 worktree> --b <一次性 clone，检出 slv7-bN> --out … --save …`（重放脚本 `5a246f67`） |
| `slv7-all.brief.md` | 5 处合在一起的一次重放 | 同上，B 检出 `slv7-broken`（重放脚本 `6af3f2c4`） |
| `sl-v7-results.md` | SL-V7 判定：5 处全部报出，过 | — |
| `guards.txt` | 跑前跑后真标注目录、轮次目录的清单与主目录 git status（脚本之外另记，验收 3） | 见文件末尾 |

`*.brief.md` 是重放报告去掉差异内容后的样子（只留哪一轮、哪一步、哪一项和行数）：差异内容里有用户的原话，不进
git。这几次跑的时候重放脚本还没有 `--brief`，是从 `--out` 的全文去掉代码块得来的，和现在加 `--brief` 跑的输出
同一个形状。全文与各步原始输出在临时目录，已删。
