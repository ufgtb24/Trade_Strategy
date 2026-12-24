# 挑出的页面测试整机一次只跑一遍，后来的自动排队

Status: ready-for-agent
Progress: done
Claimed: 2026-12-23 parallel-tickets ticket-01 @ worktree impl/01-page-test-queue
Blocked by: none

本文件中的项目内路径均相对 repo root；`~/.claude/` 下的是用户级配置，是另一个 git 仓库，各项目共用。

## Purpose

维修窗口和做票的执行者同时要跑页面测试时，自动一前一后，不会挤在一起变慢、出假失败；谁也不用记得先问一声。

## Source

- [spec](../spec.md) 第 8 节第 6、7 条；D8；「验证契约」V12；「Testing Decisions」里关于 `~/.claude/skills/test-suite` 的一条。
- 现有代码：`~/.claude/skills/test-suite/scripts/select_tests.py` 的 `main`（`--run` 那一支把挑中的交给 `run_suite.main`，走 `--only`）；`run_suite.py` 的 `Lock`（全量的整机锁，带 `--only` 的不拿）。

## Inherited Direction

- **锁加在三边都走的那条命令本身**，不在各自的说明里写一句「先看有没有别人在跑」。防的是漏读说明的那一边照样撞上。
- **只有「用单开的慢清单（`.test-suite-*`）跑挑出的那一遍」拿锁**。补跑几份（`run_suite.py … run --only`）、开发中只跑自己那一份、用普通清单 `.test-suite` 挑着跑的都不等：它们短，排队反而拖慢开发。
- **不加清单指令**：没更新代码的那台机器读到不认识的指令会报错停下。
- **持有者一结束锁就放开**，出错、被杀都算；不能留下要人去清的锁。
- 影响所有用慢清单的项目，不只本项目（D8 写明的后果，已接受）。

## What to build

- `select_tests.py --run` 用的是慢清单、又真挑中了东西时，跑之前拿一把整机锁；拿不到就打印在等，等到了再跑。
- 这把锁和全量那把是两把：全量在跑时，挑出的页面测试不因此多等。
- `select_tests.py`、`run_suite.py` 开头的说明，和 test-suite 说明里讲「慢清单什么时候跑」的那一处，各写上会自动排队。

## Scope and exclusions

- 代码在 `~/.claude` 仓库，本仓库里只有票和证据。在 `~/.claude` 的一份链接 worktree 里改和测，合回它当前检出的分支：直接在 `~/.claude` 里改，一存就对所有项目生效。合回以后不推送。
- 不改全量的排队，不改挑测试的规则，不改本项目的 `.test-suite-e2e`。
- 改 test-suite 的说明文字之前，先读 `~/.claude/skills/CONVENTIONS.md`。

## Acceptance criteria

- [x] V12（本票负责关掉）：`test_run_suite.py` 里用两个真进程测——两边同时用慢清单跑挑出的那一遍，第二个打印在等，第一个结束后才开始跑它的测试。
- [x] 占着锁的进程被 SIGKILL，另一个拿得到；它起的测试子进程还活着时也一样（子进程没有继承这把锁）。
- [x] 不等的三种各一例：`run_suite.py --manifest .test-suite-x run --only …`、用普通清单的 `select_tests.py --run`、慢清单只挑不跑（不带 `--run`）。一个也没挑中时不拿锁。
- [x] 全量占着它自己那把锁时，用慢清单挑出的那一遍不等。
- [x] `test_run_suite.py` 原有测试全过。
- [x] 在本项目根目录用 `--manifest .test-suite-e2e --files <一份页面测试>` 真跑一次，行为与原来一致（退出码、运行记录照旧写）。
- [x] 完成记录写明 `~/.claude` 里的提交号。

## Comments

- 2026-12-23 写票：没有只有用户能判断的部分，不设人审。改动不在本项目，合回不受「开着轮时不合」限制，可以先做。

## Completion

用慢清单（`.test-suite-<名>`）挑出测试并跑的那条命令（`select_tests.py --manifest <慢清单> --run`），整台机器同一时间只跑一遍：后来的打印 `wait   slow_lock=held  别处正在跑……` 等着，前一遍结束（出错、被杀都算）就自己开始。

- **提交**（都在 `~/.claude` 仓库，没有推送）：`d265557` 实现与测试，`ff88ca5` 照审查改，合并提交 `4352c8de4ddfbbf44d18d63deca51b90384e71d6`（合进 `main`）。本仓库没有代码改动。
- **锁**：`$XDG_RUNTIME_DIR/test-suite-slow.lock`（没有这个变量时在 `~/.cache/test-suite/` 下），所有项目、所有慢清单共用一把，和全量的 `test-suite.lock` 是两把。写在 `select_tests.py` 开头，连同拿锁次序（调用方的排队 → 这把 → 跑完才要的锁），04 可以直接引用。

验收：

- V12（本票关掉）：`test_run_suite.py` 的 `SlowQueueTest`，两个真进程，第二个先打印在等，日志次序是「一开始、一结束、二开始、二结束」。去掉拿锁那一句，这条和「占着的被杀」那条都失败。
- 占着的被 SIGKILL：另一个拿到锁跑完，被杀的那个起的测试还活着。
- 不等的：`run_suite.py --manifest .test-suite-x run --only`、普通清单（点名和不点名各一）、只挑不跑、一个也没挑中，都在锁被占着时跑完；全量占着它那把锁时，挑出的那一遍也不等。
- `test_run_suite.py` 全部 50 条过，没有跳过的。跑完之后只删了测试辅助函数一个没用到的参数，重跑了 `SlowQueueTest`。
- 本项目根目录真跑 `--manifest .test-suite-e2e --files path2_web_ui/e2e/tip-lang.spec.ts --run`：改之前、改之后各一遍，都挑中同样 2 份、退出码 0、照旧写运行记录（`~/.cache/test-suite/` 里 `20261223T230352-1585025`、`20261223T231241-1598310`）。
- 合回后跑了本项目里用到真 test-suite 的 `test_the_real_suite_leaves_what_merge_reads`，过。本项目代码没动，没跑它的全量。
- 代码审查：`.scratch/annotation-support/evidence/01/review.md`。

要知道的：

- 手动全跑慢清单（`run_suite.py --manifest <慢清单> run`）排的是全量那把锁，仍可能和挑出的那一遍撞上；票面定的就是只有挑出的那一遍拿这把锁。
- 只在这台机器上生效；另一台要等 `~/.claude` 推送、拉取之后。
