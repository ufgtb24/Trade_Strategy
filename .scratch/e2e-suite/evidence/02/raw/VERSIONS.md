# raw/ 下每份数据是在哪版代码、哪版脚本上跑出来的

本票分支上，e2e 与产品代码自始至终和调度分支上票 01 的合回 215a09af 相同：`git diff 215a09af <下列任一提交> -- . ':!.scratch'` 为空。下面只说各份数据所用的本票脚本是哪一版。

| 数据 | 跑时的提交（HEAD） | 本票脚本的版本 | 出处 |
|---|---|---|---|
| `startup.json`、`S/`、`M1/`、`M2/`、`W7/`、`machine.txt`、`timed_all.log` | a16657e9 | 就是 a16657e9 里提交的那版，跑时 `scripts/` 没有未提交改动 | 各 `state.txt` 的 `commit` 行；`machine.txt` 首行 |
| `smoke-2workers/` | b06ca865（认领提交） | `timing-reporter.cjs` 与 a16657e9 里的同一版（之后没改过）；`run_pass.sh` 是早一版：它找 scope 的 cgroup 路径写错了，所以这一遍没有 `samples.jsonl`，只用它的每例结果与错误 | `state.txt` 的 `commit` 行。`git-status` 那一行数到 1 处，就是还没提交的 `.scratch/e2e-suite/evidence/02/` 目录本身（那一版状态检查还没排除 `.scratch`） |
| `old-326ab558/` | 6311ff65 | `repro_old.sh` 就是 6311ff65 里提交的那版：`state.txt` 的 `script-blob` 行是它的 blob，跑时 `scripts/` 没有未提交改动 | `state.txt` |
| `diag/scroll.log`、`diag/random-in-annotate.log`、`diag/random-first-from-scan.log` | 362d8284 | 诊断 spec 当时以 `path2_web_ui/e2e/zz-pt02-debug.spec.ts` 的名字临时放在 e2e 目录里，不入库，跑完已删；存档的最终版是 `scripts/diag-rally.spec.ts`。三份日志各在一次单独的 `-g` 运行里跑出，当时的 spec 与最终版有两处出入（见下） | 本文件 |
| `diag/git-status-size.txt` | d75d652a | 命令写在文件里 | 文件首行 |

诊断 spec 三次运行与存档版的出入：

- **`scroll.log`**（`-g scroll`）：当时 beforeAll 只现扫小扫描，没有先请求 `/rally` 预热；random 测试里 `toBeEnabled` 用的是默认 5 s 时限。这两处都不在 scroll 这例的路径上。
- **`random-in-annotate.log`**（`-g random`）：与存档版相同，只是 `random-first` 那例还没加。
- **`random-first-from-scan.log`**（`-g random-first`）：与存档版相同。
