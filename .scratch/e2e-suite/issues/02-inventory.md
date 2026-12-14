# 清点：全跑一遍 e2e，记下结果、用时和时间花在哪

Status: ready-for-agent
Progress: done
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

## 完成记录

合回：38da265a（`--no-ff` 合入 `impl/02-inventory`，分支尖 303d5437）。全量跑在 6139b4e6（本票分支合进调度分支 c42a0c17 之后），`final: known=5 ok=198`，没有新失败（`evidence/02/fullsuite.log`）；之后只改了 `.scratch/` 下的证据。本票没改代码：改动全在 `.scratch/e2e-suite/evidence/02/` 下，没碰 `path2_web_ui/`、`path2_web/`、`.test-suite`，没登记已知失败。

### 做了什么

- 计时作业在机器空着时跑（2026-12-11 07:13–07:37，提交 a16657e9，e2e 与产品代码同 215a09af）：
  - 启动开销单测；
  - 单进程一遍；
  - 默认 14 个 worker 两遍；
  - 7 个 worker 一遍。
  - 每遍套一个 systemd scope，scope 外每秒采样内存（PSS）与 CPU；自写的 reporter 记每例和 hook/fixture 的时间。
- 单进程那遍的失败，在票 01 之前的 326ab558 上照老办法复现（单进程、自选临时端口、系统 Chrome、旧 C 类 spec 对着自起的临时后端）。
- 两例失败的原因用临时诊断 spec 查明，spec 跑完已删，存档在 `scripts/diag-rally.spec.ts`。
- 产出：
  - `evidence/02/inventory.md`：主交付，开头先用白话说做了什么、说明什么、不说明什么；
  - `analysis.md`：由 `scripts/analyze.py` 从 `raw/` 生成；
  - `raw/`：每遍原始数据，各份数据所跑的代码与脚本版本见 `raw/VERSIONS.md`；
  - `scripts/`：测量、复现与分析脚本。

### 结果要点（详见 inventory.md）

- **用时**：单进程 766 s；14 个 worker 211 s 与 206 s；7 个 worker 212 s。
  - 多进程三遍都由最晚开跑的最长文件 `feedback.spec.ts` 收尾，所以 7 路与 14 路一样快。这是排序造成的，不是并行度本身的性质。
  - 单进程时间 83% 在用例本身，16% 在 beforeAll（其中 `annotate-rally-random` 一个文件占 28 s）。
  - 起后端（0.44 s）、起前端（0.21 s）、首次加载（0.65 s）都不到 1 s。
- **失败判明**：
  - 旧的 3 条：
    - `annotate-rally-random.spec.ts:202`：git status 输出 3.7 MB，超过 execSync 的缓冲区，报 ENOBUFS；
    - 同文件 `:265`：虚拟滚动按 26 px 一行估、实际 27 px，切回 scan 档时滚动位置被截短 4 px，期望 217、实得 213；
    - `miss-detection-walkthrough.spec.ts:164`：共用数据缺 `datasets/pkls/DGNX.pkl`，文件的准备步骤失败，连带 4 例没跑到。
  - 时好时坏 2 条：
    - `feedback.spec.ts:487`：只在一遍 14 worker 里失败；
    - `annotate-rally-random.spec.ts:163`：冒烟时 2 worker 下失败一次，是测试读图的竞态。
  - 条件跳过 1 条：`sidebar-chart-focus.spec.ts:92`，每遍都跳过，默认跑法下从没真跑过。
  - 票 01 带来的：无。
- **清单参数**：每个 spec 文件一个单元，`mem 4G`，`timeout 5`（分钟），`jobs 7`，`weight 2`。这四个是 cc 按本票数字定的初值，待验证：由票 03 第一次照清单 `run_suite.py run` 跑出的记录核对（run_suite 之后也按实测历史自己装箱）。
- **spec C3 的情形已出现**：`annotate-rally-random.spec.ts` 5 例里 2 例是旧失败，另 1 例时好时坏，按整个文件登记会盖住其余 2 例。由票 03 照 C3 停下问用户。
- **给票 03 验收的提醒**：票 03 要求「失败集合与票 02 的旧失败一致」，并行跑时可能多出上面两条时好时坏的（`feedback.spec.ts:487`、rally 的 `:163`）。
- **提速候选**：见 inventory 4.3。每条都写了单进程与并行下各省多少，以及依据。

### 给后面的环境事实

- **Chrome 主进程不受单元 scope 管。** 系统 Chrome 启动后，会把浏览器主进程挪进它自己建的 systemd scope（`app-com.google.Chrome-<进程号>.scope`）。所以：
  - test-suite 每个单元的 scope 管不到它，`memory.peak` 也不含它（每个约 0.06～0.16 GB）；
  - 单元超时被 `cgroup.kill` 后它会不会残留，没实测，留给票 03 核对。
- **大涨段清单的准备步骤在 14 个 worker 下要 32.6 s**，超过 `routeTo` 转发的默认 30 s 时限。现在走的是 300 s 时限的直接请求，没出事。
- **`/tmp` 下有 10 个 `playwright_chromiumdev_profile-*`**，时间都是 03:47，早于本票开工，不是本票留下的。没动，供调度会话参考（与票 01 的 I6 有关）。
- **本票写过的共用位置**：
  - `~/.cache/test-suite/`：合回前那次全量更新了 test-suite 的历史；
  - `/tmp`：跑时建过本票的临时目录，都已删。
  - 没写主目录的 `annotations/`、`outputs/`，没连用户开着的标注工具。

### 审查

code-review 两份报告：`evidence/02/code-review-standards.md`、`code-review-spec.md`。

- **照改的：**
  - `repro_old.sh` 的 rm 路径加 `${VAR:?}`；
  - 证据记下脚本版本：旧提交复现用提交后的脚本重跑，新增 `raw/VERSIONS.md`；
  - `analyze.py` 的 serial 一列改按计时所跑提交的 spec 读（不读工作区），补函数说明；执行记录改成具名元组，两种跳过统一标签；
  - `sample_procs.py` 补函数说明，行为不变；
  - inventory 改正 miss-detection 没跑到的原因（文件的准备步骤失败，不是 serial），14 路内存标成推算并给出两种估法，写明开跑前负载的出处，补齐「清单单元的粒度」「最长一例」两条提速候选的预计。
- **没改的坏味道：**
  - 脚本里的 `P`、`S` 等短名：一次性分析脚本，各只在一处定义；
  - `mem()` 返回元组：只在一处解包；
  - `state.txt` 列出桌面进程名：那是机器空着的核对依据，不含密钥。

### 核对后续票

- 合回时调度分支已加了票 04、改了 spec 的 I3、C1 与「五」：不改本票的条文。
- 本票没改共用机制。核对未开始的票 03、04，没有条文因本票变得不成立，没改。

## Comments

- 2026-12-11 写票：人审来源——本票产出的是数字与判明的失败，下游（票 03、04）机器照用，没有只有用户能判断的部分，不设人审闸。结论里如果出现要用户定方向的事（例如要改用户级 test-suite skill 才能按用例登记），由票 03 照 spec C3 问。
- 暂停 2026-12-11（parallel-tickets，等独占）：计时装置已备好并冒烟（worktree 分支 impl/02-inventory 提交 a16657e9，脚本在 evidence/02/scripts/）；计时作业依次跑启动开销单测、单进程一遍、默认 14 个 worker 两遍、7 个 worker 一遍，预计共 20～40 分钟（待实测），默认两遍各占十几个核；恢复：收到「机器已空出」后在 worktree 根目录 `PT_TICKET=02 setsid nohup bash .scratch/e2e-suite/evidence/02/scripts/timed_all.sh > .scratch/e2e-suite/evidence/02/raw/timed_all.log 2>&1 &`，写「作业运行中」标记
- 暂停 2026-12-11（parallel-tickets，作业运行中）：计时作业 07:13 开跑，PID 1298369（自成进程组与会话，PT_TICKET=02），worktree /home/yu/PycharmProjects/Trade_Strategy-02-inventory；日志 .scratch/e2e-suite/evidence/02/raw/timed_all.log，各遍原始数据在 raw/<startup|S|M1|M2|W7>/；查看：`tail .scratch/e2e-suite/evidence/02/raw/timed_all.log`、`kill -0 1298369`；停止：`kill -TERM -- -1298369`（各遍的 playwright 在各自的 systemd scope pt02-<遍名>-<秒> 里，必要时 `systemctl --user stop pt02-*.scope`）；续跑：中断的那一遍及之后的遍单独用 scripts/run_pass.sh 重跑（参数见 timed_all.sh），机器须空着
- 恢复 2026-12-11（parallel-tickets）：ticket-02 继续
