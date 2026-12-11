# e2e 清单：单开的 test-suite 清单、按改动挑、已知失败登记

Status: ready-for-agent
Progress: in-progress
Claimed: 2026-12-11 parallel-tickets ticket-03 @ worktree impl/03-e2e-manifest
Blocked by: 02

本文件中所有项目内路径均相对 repo root。

## Purpose

执行者在票里用一条命令挑出并跑和改动相关的 e2e（开发中，以及合回前在合起来的代码上再跑一次），旧失败已登记、不用开工前留底；想全跑时也是一条命令。

## Source

- spec `.scratch/e2e-suite/spec.md`：「目的」方向 1；「现状」的「test-suite 能不能装 e2e」；「三、e2e 清单」C1～C4；「规格外的配套改动」；「各票共用的执行边界」。
- 票 02 的 `evidence/02/inventory.md`（单元粒度、初始参数、旧失败清单）。
- test-suite skill：`~/.claude/skills/test-suite/SKILL.md`（清单格式、已知失败、挑相关测试、慢清单、接入项目与项目说明模板；慢清单这几处是 2026-12-11 `~/.claude` 提交 d040253 加的）。

## Inherited Direction

- **单开清单，不并进合回前的全量**（用户 2026-12-11 定）。防的是把约 45 秒的全量拖长。
- **票内按改动自动挑，合回前再跑一次挑出的；不设整批收尾的全跑**（用户 2026-12-11 定，后来改定的过程见 spec「目的」方向 1）。没有收尾兜底，所以照实挑，不为省时间故意挑窄（C2）。不并进 `.test-suite`：用户认为页面测试是时间上奢侈的测试，选分开。
- **用已知失败登记代替开工前留底**（用户 2026-12-11 定）。只能按整个 spec 文件登记、又会盖住同文件其余用例的新失败时，先停下来问用户（C3）。
- **要真扫描结果的 spec 不自动跑**（用户 2026-12-11 定）：即 spec 分类里的 B、D 类。
- **照 test-suite「接入项目」的流程收尾，规矩只写进 `CLAUDE.md`**（用户 2026-12-11 定，spec C4）：页面测试和 pytest 的规则从同一个入口建。
- 共用执行边界全部。

## What to build

- `.test-suite-e2e`：单元按票 02 定的粒度；每个单元的命令用票 01 之后库里的配置跑；盯着的路径（C2）；初始的内存上限、时限、同时跑几个按票 02 的数字；B、D 类用注释列出并写明不跑的原因；票 02 判明的旧失败登记为已知失败（C3）。
- 同步检查（进 `.test-suite` 全量）：每个 `path2_web_ui/e2e/*.spec.ts` 在 `.test-suite-e2e` 里恰好出现一次（自动跑的单元或不跑的注释），清单里提到的路径都存在；盯着的路径由脚本推出时，检查比对脚本输出。
- 执行者说明（C4）：以票 02 的清点当盘点结果，照 test-suite「接入项目」第 3～5 步收尾；只改 `CLAUDE.md`「开发环境」测试一条，照 test-suite 项目说明模板的慢清单那一条写，再补开工前不留底、合回时代码又变了照全量的规矩重跑挑出的。不写 `docs/agents/implementation-tickets.md`。
- 按 test-suite「接入项目」第 5 步验证：`collect` 报 `match=true`；`run` 跑一遍，失败集合与票 02 的旧失败一致；重跑时旧失败只报 `known:`。

## Scope and exclusions

- 不做提速（后写的提速票）；清单参数取票 02 的实测值，不为提速改测试。
- 不改用户级 test-suite skill；要改才能做到的（如按用例登记已知失败），停下来问用户。
- 不改 `~/.claude/skills/parallel-tickets/`：它派出的执行者读项目扩展节，不需要改。
- 不改 `docs/agents/implementation-tickets.md`（共享模板正文与项目扩展节都不改）。

## Acceptance criteria

- `python3 ~/.claude/skills/test-suite/scripts/run_suite.py --manifest .test-suite-e2e collect` 报 `match=true`。
- `run_suite.py --manifest .test-suite-e2e run` 退出码为 0，或只有已登记的旧失败（报 `known:`）；用时与票 02 的多进程用时相比写进完成记录。
- 改一个只被少数 spec 用到的前端组件（在暂存的改动上试，不提交）：`select_tests.py --manifest .test-suite-e2e` 挑出的单元包含用到它的 spec、不是全部；改一个后端文件同样试一次。两次的输入与输出写进完成记录。
- 删掉清单里一个 spec 的那一行，或新加一个空的 spec 文件（都只在试验中，不提交）：同步检查失败；恢复后通过。
- `CLAUDE.md` 测试一条的改动与 test-suite 项目说明模板的慢清单那一条对得上，并写清：全部、挑相关、单个文件三种跑法；合回前与全量同一步跑挑出的；开工前不留底；想全跑时怎么跑。`docs/agents/implementation-tickets.md` 没有改动。
- 已知失败的每条登记写明原因，并与票 02 的旧失败清单逐条对上。

## Comments

- 2026-12-11 写票：人审来源——清单与说明是给执行者用的工具，跑得对不对由上面的命令判明，没有只有用户能判断的部分，不设人审闸。C3 的问用户是方向问题（要不要改用户级 skill），不是人审。
- 暂停 2026-12-11（parallel-tickets，等独占）：清单、同步检查、CLAUDE.md、审查修改都已做完并提交（worktree 分支 impl/03-e2e-manifest 尖 80a39e24，已合进调度分支 bbfe80f3 并跑过全量 known=5 ok=199）；只差验收要比用时的那一遍照清单全跑，它同时是合回前在合起来的代码上的页面测试，要整台机器空着（约 4～5 分钟，单独跑 feedback 约 100 s 后其余 7 路）；恢复：收到「机器已空出」后在 worktree 根目录 `PT_TICKET=03 python3 ~/.claude/skills/test-suite/scripts/run_suite.py --manifest .test-suite-e2e run > .scratch/e2e-suite/evidence/03/run2.log 2>&1`（前台等，每几分钟锁 check），再按用例核对失败集合、写完成记录、合回
- 暂停 2026-12-11（parallel-tickets，作业运行中）：计时那一遍照清单全跑 09:56 开跑，PID 1492170（PT_TICKET=03，自成会话），worktree /home/yu/PycharmProjects/Trade_Strategy-03-e2e-manifest，代码 80a39e24；日志 .scratch/e2e-suite/evidence/03/run2.log，开跑前机器状态 run2-state.txt；查看：`tail .scratch/e2e-suite/evidence/03/run2.log`、`kill -0 1492170`；停止：`kill -TERM 1492170`（跑器收到后清掉各单元的测试进程）；续跑：中断了就在机器空着时照上一条暂停标记里的命令重跑；预计 4～5 分钟
- 恢复 2026-12-11（parallel-tickets）：ticket-03 继续
