# 清点：全跑一遍 e2e，记下结果、用时和时间花在哪

Status: ready-for-agent
Progress: in-progress
Claimed: 2026-12-11 parallel-tickets ticket-02 @ worktree impl/02-inventory
Blocked by: 01

本文件中所有项目内路径均相对 repo root。

## Purpose

给 e2e 清单（票 03）和后写的提速票一份实测的底：哪些例子本来就不过、每例多久、时间花在哪，免得凭估计定清单参数和优化方向。

## Source

- spec `.scratch/e2e-suite/spec.md`：「目的」方向 3；「现状」的「规模」「test-suite 能不能装 e2e」；「二、清点」全节；「四、提速」的候选；「各票共用的执行边界」。
- 票 01 的完成记录（隔离后的跑法、标签名）。

## Inherited Direction

- **提速先实测时间花在哪，再定怎么优化；目标数字不让用户定**（用户 2026-12-11 定）。
- **用已知失败登记代替开工前留底**（用户 2026-12-11 定）：本票判明的旧失败就是要登记的那批，所以每条都要在票 01 之前的提交上核对过。
- 共用执行边界全部；尤其测时间时机器上不能有别的全量或 e2e 在跑，跑前查一遍、在记录里写明。

## What to build

不改代码，只产出证据 `.scratch/e2e-suite/evidence/02/`：

- 原始数据：每遍运行的 Playwright JSON 报告（或从中抽出的每例结果与秒数），运行时的机器负载与内存采样。
- `inventory.md`（中文）：
  - 跑了什么：哪个提交、哪些 spec（默认会跑的全部）、几种跑法（单进程一遍；默认多进程至少两遍）、各自总用时；
  - 时间花在哪：起临时后端、前端开发服务冷启动与首次加载、最长的若干用例、文件内串行的文件、多进程时实际用上了几个核、每个 worker 的内存峰值；
  - 没过的逐条：用例、是旧的还是票 01 带来的、一句原因、是否时好时坏；新旧按单进程那一遍判（过去一直单进程跑），只在多进程下失败的不算旧的，单独列出，留给票 03 定同时跑几个和提速票；票 01 带来的失败单列，退给票 01 的执行路径处理（新开票或问题，不在本票修）；
  - 结论：e2e 清单的单元粒度、初始内存上限、时限、同时跑几个；登记已知失败按整个 spec 文件够不够（有没有「一个文件里只有少数几例旧失败」的情况）；提速票的候选，每条带预计省多少、依据哪组数字。

## Scope and exclusions

- 不修测试、不改产品代码、不登记已知失败（票 03 做）、不做任何提速。
- B、D 类（默认不跑的）不跑。
- 怎么判旧失败：票 01 不改产品代码，所以只看失败是不是票 01 改测试框架或改那个 spec 带来的。票 01 没碰的 spec 文件，单进程下的失败就是旧的；能在票 01 之前的提交上照老办法（单进程、临时端口、不连用户的后端）复现的，复现一次确认。票 01 改过的 spec，按失败原因判断（如找的界面文字在源码里已没有），写明依据。

## Acceptance criteria

- `evidence/02/inventory.md` 含上面列的各项，每个数字都能在同目录的原始数据里找到出处。
- 默认会跑的每个用例都有结果；没有结果的（被跳过、没跑到）逐条说明。
- 每条失败都标了「旧的 / 票 01 带来的 / 时好时坏」，并写了判断依据（复现所用的提交，或失败原因）。
- 测时间那几遍运行时，机器上没有别的全量或 e2e 在跑（记录里有查的命令与结果）。

## Comments

- 2026-12-11 写票：人审来源——本票产出的是数字与判明的失败，下游（票 03、04）机器照用，没有只有用户能判断的部分，不设人审闸。结论里如果出现要用户定方向的事（例如要改用户级 test-suite skill 才能按用例登记），由票 03 照 spec C3 问。
- 暂停 2026-12-11（parallel-tickets，等独占）：计时装置已备好并冒烟（worktree 分支 impl/02-inventory 提交 a16657e9，脚本在 evidence/02/scripts/）；计时作业依次跑启动开销单测、单进程一遍、默认 14 个 worker 两遍、7 个 worker 一遍，预计共 20～40 分钟（待实测），默认两遍各占十几个核；恢复：收到「机器已空出」后在 worktree 根目录 `PT_TICKET=02 setsid nohup bash .scratch/e2e-suite/evidence/02/scripts/timed_all.sh > .scratch/e2e-suite/evidence/02/raw/timed_all.log 2>&1 &`，写「作业运行中」标记
- 暂停 2026-12-11（parallel-tickets，作业运行中）：计时作业 07:13 开跑，PID 1298369（自成进程组与会话，PT_TICKET=02），worktree /home/yu/PycharmProjects/Trade_Strategy-02-inventory；日志 .scratch/e2e-suite/evidence/02/raw/timed_all.log，各遍原始数据在 raw/<startup|S|M1|M2|W7>/；查看：`tail .scratch/e2e-suite/evidence/02/raw/timed_all.log`、`kill -0 1298369`；停止：`kill -TERM -- -1298369`（各遍的 playwright 在各自的 systemd scope pt02-<遍名>-<秒> 里，必要时 `systemctl --user stop pt02-*.scope`）；续跑：中断的那一遍及之后的遍单独用 scripts/run_pass.sh 重跑（参数见 timed_all.sh），机器须空着
- 恢复 2026-12-11（parallel-tickets）：ticket-02 继续
