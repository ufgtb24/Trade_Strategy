# 票 04 证据索引

重放脚本：`.claude/skills/annotation-round/scripts/replay.py`（用法、步骤、比法、护栏写在它的说明里）。下表的跑都用
`7e04164d` 的重放脚本（之后只改了 `--brief` 末行的写法与说明里的耗时），在本票 worktree 里跑，源仓库是主目录；`*.brief.md` 是 `--brief --out` 的输出（差异只列
哪一轮、哪一步、哪一项和行数，路径写成占位符；差异内容里有用户原话，不进 git）。各次的 `--save` 原始输出在临时目录，
已删；末行「各步原始输出另存在 --save 给的目录」是跑的时候还印着临时路径、拷进来时换成了现在 `--brief` 的写法。

| 文件 | 是什么（对应验收） | 命令 |
|---|---|---|
| `self-check.brief.md` | 同一份代码当两份跑，旧 4 轮全部「一样」（验收 1）；共 155 秒（验收 4） | `replay.py new_step --a HEAD --b HEAD --brief --out …` |
| `sl-v7-preregistration.md` | SL-V7 跑之前写下的 5 处改坏与预计现处 | — |
| `slv7-patches/b1.patch`～`b5.patch` | 5 处改坏的补丁（B 侧代码 = `7e04164d` + 补丁） | — |
| `slv7-b1.brief.md`～`slv7-b5.brief.md` | 每处改坏单独一次重放（验收 2） | `replay.py new_step --a HEAD --b <一次性 clone，打了 bN.patch> --brief --out …` |
| `sl-v7-results.md` | SL-V7 判定：5 处全部报出，过 | — |
| `round-spec.brief.md` | 「按当时的代码」那条路实跑：在主目录的一次性 clone 上做源仓库（标注拷一份），给 12-11-1 的 round 文件补上 code_version（记 `7e04164d`），`--a round --b HEAD --pool`，处处一样 | `replay.py new_step --source <一次性源仓库> --a round --b HEAD --round 2026-12-11-1 --pool --brief --out …` |
| `pool.brief.md` | 抽看没标过的股票真抽一遍（这一版 app 在 11-19-1 的副本里还没抽过），两边一样，一边约 306 秒 | `replay.py new_step --a HEAD --b HEAD --round 2026-11-19-1 --pool --brief --out …` |
| `listings/` | 主目录真标注目录、轮次目录的文件清单（文件名、大小、修改时刻）与 `git status --porcelain`，在上面全部重放之前、之后各记一次（脚本之外另记，验收 3），前后逐字相同；另查了主目录 `datasets/`（各 checkout 软链到它）：`find datasets/ -newermt "2026-12-14 13:00"` 为空，重放期间没往里写东西 | `find -type f -printf '%P %s %T@'` 排序；`git status --porcelain` |
| `smoke-merged.brief.md`、`tests.md` | 调度分支合进来之后：单轮重放冒烟（处处一样）、全量与页面测试结果 | 见 `tests.md` |
| `review-standards.md`、`review-spec.md` | code-review 两份报告（审的是 `785e945a`） | — |
