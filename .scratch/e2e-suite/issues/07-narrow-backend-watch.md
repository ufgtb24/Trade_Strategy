# 页面测试的后端盯梢收窄到接口层

Status: ready-for-agent
Progress: done
Blocked by: 04
Claimed: 2026-12-11 parallel-tickets ticket-07 @ worktree impl/07-narrow-backend-watch

本文件中所有项目内路径均相对 repo root。

## Purpose

只改引擎或 app 的票不再被挑中全部 56 个页面测试（每次约 5 分钟）；改前端、接口层时照旧挑中相关的。

## Source

- spec `.scratch/e2e-suite/spec.md`：「三、e2e 清单」C2 末尾「票 03 合回后用户改定」那一条（范围、理由、代价）；「各票共用的执行边界」。
- 票 03 的完成记录「先看这条：挑相关的范围」：改后端、引擎、任何 app、配置或 Python 依赖都挑中全部的原因。
- test-suite skill：`~/.claude/skills/test-suite/SKILL.md` 的「慢清单」（「按测试查的行为写盯着的路径」「清单与代码同步」两条，2026-12-11 `~/.claude` 提交 dce5558）与「接入项目」（修改清单的流程、第 5 步验证）。
- 代码：`scripts/e2e_suite_manifest.py`（模块说明第 5 条与 `BACKEND`：点名了 `e2e/` 里 Python 脚本的单元整个盯 `path2_web`、`path2`、`path2_apps`、`configs`、`pyproject.toml`、`uv.lock`）；同步检查 `tests/test_e2e_suite_manifest.py`；清单 `.test-suite-e2e`；`CLAUDE.md`「开发环境」测试一条里「改后端、引擎、app、配置或 Python 依赖时会挑中全部」那句。

## Inherited Direction

- **照 test-suite「接入项目」修改清单的流程做，盯着的路径照它「慢清单」里「按测试查的行为写」那条原则推**（用户 2026-12-11 定）：本票是替 test-suite 在本项目里走一遍修改清单，原则在 test-suite，本项目的具体路径与推算脚本在项目里。
- **页面测试的后端只盯会直接影响界面行为的部分**（用户 2026-12-11 定，spec C2）：接口层 `path2_web/`、网页配置 `configs/path2_web.yaml`、各 app 的 `mapping.yaml`（接口层直接读）。引擎 `path2/`、app 的其余文件、其余配置、Python 依赖交给 pytest。防的是只改引擎或 app 的票白花 4.5 分钟；标准化之前这类改动本来就不跑页面测试，收窄后不比以前差。
- 这个范围是写规格时定的起点（待验证）：实现中发现别的引擎或 app 文件也被接口层直接读、改了会直接改变界面行为的（像 `mapping.yaml` 那样），照同样的理由加进来，在完成记录里列出；不要因此退回整目录盯。
- 共用执行边界全部。

## What to build

- `scripts/e2e_suite_manifest.py`：后端那一档改成上面的范围；模块说明第 5 条照改，写清理由（页面测试查的是界面怎么反应，不查扫描结果；引擎、app 改坏到后端起不来由 pytest 全量报）与代价（种子扫描用到的 app 改到种子没命中，要等碰界面的票或手动全跑才报）。
- 重跑脚本重写 `.test-suite-e2e`，同步检查照旧通过；照 test-suite「接入项目」第 5 步验证（`collect` 报 `match=true`）。
- `CLAUDE.md` 测试一条里「改后端、引擎、app、配置或 Python 依赖时会挑中全部」那句照新范围改，挑中全部的说法与用时按实测改写。

## Scope and exclusions

- 不改前端那几档的推法，不改清单的单元、参数与已知失败。
- 不改 test-suite skill（盯着的路径是项目自己的事）。

## Acceptance criteria

- 只改一个引擎文件（如 `path2/dag/_solve.py`）、只改一个 app 的非 `mapping.yaml` 文件（都在暂存改动上试，不提交）：`select_tests.py --manifest .test-suite-e2e` 一个页面测试单元也不挑。
- 只改 `path2_web/api.py`、只改 `path2_apps/new_step/mapping.yaml`、只改 `configs/path2_web.yaml`：照旧挑中点名了后端脚本的那些单元。
- 只改一个前端组件：挑中的与改动前相同。
- 上面每次试验的输入与 `changed= picked=` 输出写进完成记录。
- 同步检查通过；`.test-suite` 全量照实施票规则跑；页面测试按 `CLAUDE.md` 测试一条的规矩跑（本票不改页面测试与产品代码，合回前挑出的一批按改动挑，多半为空）。

## 完成记录

合回：a4e0a4fd（`--no-ff` 合入 `impl/07-narrow-backend-watch`，分支尖 7729a4b5）。测过的代码是 f45899fbc4c112da72c0c5c95641b8562c082332（票 06 合回后又把调度分支 51e1e921 合进来，重跑生成脚本无变化）：全量 `wall_sec=40.8 collected=2524 ran=2524 complete=true`，`final: known=5 ok=199`，没有新失败；页面测试照 `CLAUDE.md` 按改动挑：`changed=12 picked=0`（改动只在生成脚本、同步检查、清单、`CLAUDE.md` 与证据里，没有单元盯它们），一个也不用跑。第一次合进 15aad9ae 后（ee8c3910）也跑过一遍，结果相同。两次都在 `evidence/07/fullsuite-summary.txt`。之后分支上只加了 `.scratch/` 下的证据：`git diff --quiet f45899fb HEAD -- . ':!.scratch'` 成立。没改产品代码与页面测试。

### 做了什么

- `scripts/e2e_suite_manifest.py`：`BACKEND` 从整目录盯 `path2_web`、`path2`、`path2_apps`、`configs`、`pyproject.toml`、`uv.lock` 改成只盯 `path2_web`、`configs/path2_web.yaml`、`path2_apps/*/mapping.yaml`。模块说明第 5 条照改，写了理由（页面测试查界面怎么反应、不查扫描结果；引擎、app 改坏到后端起不来由 pytest 全量报）与代价（种子扫描用到的 app 改到种子没命中，要等以后改到这些路径或前端、或手动全跑才报，报错写明是种子没命中）；开头「推不准往宽里算」补一句后端例外见第 5 条。`check()` 认通配：带 `*` 的至少对上一个文件，别的照存在与否。
- 重跑脚本重写 `.test-suite-e2e`：56 个单元的名字、顺序、命令一字未变，每个单元盯着的路径只少了上面 5 项、多了 `configs/path2_web.yaml` 与 `path2_apps/*/mapping.yaml`（逐行比对新旧生成部分核过）；前端那几档没动。
- 清单手写部分：`unread path2/*.md` 删掉（它是因为页面测试整个盯引擎目录才加的，收窄后没有单元盯 `path2/`），注释改成只说接口层目录里的词表。
- `tests/test_e2e_suite_manifest.py`：夹具把通配落成一个 app，另放引擎、app 参数与 dag_spec、名称表、依赖文件；按 test-suite 挑单元的口径（git glob）断言：接口层、网页配置、各 app 的 `mapping.yaml`（含没在夹具里的新 app）挑中起后端的单元、不挑没起后端的；引擎、app 其余文件、其余配置、依赖哪个单元都不挑；新加一例「通配至少对上一个才算存在」。变异核对：把 `path2` 加回 `BACKEND`，断言报 `path2/dag/_solve.py`。
- `CLAUDE.md` 测试一条：「改后端、引擎、app、配置或 Python 依赖时会挑中全部，一遍约 4.5 分钟」改成「改接口层 `path2_web/`、网页配置、app 的 `mapping.yaml`，或前端入口、公共配置、共用的 e2e 辅助文件时会挑中全部，一遍约 5 分钟……只改引擎、app 的其余文件、其余配置或 Python 依赖不挑页面测试，交给全量」；开头全跑用时「约 4～5 分钟」改「约 5 分钟」。用时取票 04 合回前挑中全部 56 个单元的实测 301 s（命令没变，本票不重跑）；「前端入口、公共配置、共用的 e2e 辅助文件挑中全部」用 `--files` 试过 `App.vue`、`main.ts`、`package.json`、`annotateHelpers.ts`，各 `picked=56`。

### 验收逐条

挑选试验（`evidence/07/trials.sh`）：每个文件末尾加一行注释并暂存、不提交，`select_tests.py --manifest .test-suite-e2e --base HEAD`（只算这一处暂存改动），再还原。改前在 3019bd4d（`evidence/07/before.txt`），改后在 a8520ad9（`after.txt`）。

| 只改的文件 | 改前 | 改后 |
|---|---|---|
| `path2/dag/_solve.py`（引擎） | `changed=1 picked=56 unseen=1` | `changed=1 picked=0 unseen=1`（退出码 4） |
| `path2_apps/new_step/params.yaml`（app 非 mapping） | `changed=1 picked=56 unseen=0` | `changed=1 picked=0 unseen=1`（退出码 4） |
| `path2_web/api.py` | `changed=1 picked=56 unseen=1` | `changed=1 picked=56 unseen=1`，名单与改前相同 |
| `path2_apps/new_step/mapping.yaml` | `changed=1 picked=56 unseen=0` | `changed=1 picked=56 unseen=0`，名单与改前相同 |
| `configs/path2_web.yaml` | `changed=1 picked=56 unseen=0` | `changed=1 picked=56 unseen=0`，名单与改前相同 |
| `path2_web_ui/src/components/ScanResultDialog.vue`（前端组件） | `changed=1 picked=28 unseen=0` | `changed=1 picked=28 unseen=0`，名单逐行相同 |

- [x] 只改引擎文件、只改 app 的非 `mapping.yaml` 文件：一个页面测试单元也不挑（上表前两行）。
- [x] 只改 `path2_web/api.py`、`mapping.yaml`、`configs/path2_web.yaml`：照旧挑中点名了后端脚本的单元（56 个单元都经辅助文件起临时后端、都盯着 `path2_web`，故全部，名单与改前相同）。
- [x] 只改一个前端组件：挑中的与改动前相同。
- [x] 同步检查通过（`tests/test_e2e_suite_manifest.py` 6 例）；test-suite「接入项目」第 5 步 `collect`：`files=0 sum=0 whole=0 match=true`（`evidence/07/collect.txt`）。
- [x] `.test-suite` 全量：见开头。页面测试按改动挑出 0 个。

### 范围：接口层还直接读的、判了不盯的

票里说范围是起点、发现别的被接口层直接读、改了直接改变界面行为的照理由加进来。查了 `path2_web/` 读引擎、app、配置的地方，没有要加的：

- app 目录下的参数 yaml（`api.py` 列出、读写）、app 的 `dag_spec.py` 与 `eval_meta`（`discovery.py` 载入）、app 版本指纹（`app_version.py` 算 app 的 `.py`）：改它们变的是参数取值、扫描结果、版本号，以及 node 名（界面按 node 分轨，改名会改界面）；都属于用户已定不盯的「app 的其余文件」，盯上就与验收第一条相撞。页面测试里没有断言参数文件名或取值（`smallScan.ts` 只在注释里提到 `bottom_burst/params.yaml`）。代价同 spec 写的「种子没命中」一类：种子 app 的参数改到没命中、node 改名，要等以后改到盯着的路径或前端、或手动全跑才报。
- `configs/security_names.csv`、`configs/data_errors.yaml`（`finder.py` 读）：只决定找图清单里有哪些股票，不决定界面怎么反应，同「种子没命中」一类代价，归 spec 的「其余配置」。

### 审查

code-review 两份报告：`evidence/07/review-standards.md`、`review-spec.md`。

- 照改的：`check()` 原先对所有路径用 `glob.glob`，路径里有 `[` 时会和挑单元的口径不一致，改成只对带 `*` 的用通配；模块说明第 5 条的「下一张」（票的行话）与「对照」（词表里另有所指）改成白话；模块说明开头补后端例外；同步检查原先只断言盯着的路径里不出现整目录名、`UNWATCHED` 放了没用上，改成按挑单元的口径断言上面那几组文件挑不挑；证据说明写全提交号与 test-suite 脚本版本（`~/.claude` dce5558872b9c730289fb280ff80ea00148a682e）。
- 没改的：
  - `mapping.yaml` 用通配 `path2_apps/*/mapping.yaml`，而 test-suite「清单格式」只写了 `unread` 可用通配（`command` 盯着的路径同样经 `glob_re` 匹配，只是没写进文档）：不改成按现有文件逐个列，因为 mapping 由 annotation-round 的会话随时为新 app 新建，逐个列的话每多一个就让全量里的同步检查变红、新建那次改动也挑不中。通配能挑中，证据只有本票的挑选试验（同步检查里的断言用的是照抄的口径，证明不了 test-suite 的行为）。局限：test-suite 以后若把 `command` 盯着的路径改成按字面匹配，同步检查照样通过，改 `mapping.yaml` 却会悄悄挑不中。
  - 「后端盯哪些」写在常量、模块说明、`CLAUDE.md`、测试、清单注释几处：`CLAUDE.md` 那句是票要求照新范围改的、执行者开工前要知道（「只改引擎不挑页面测试」能免得把退出码 4 当成要补测试）；测试里的字面量是有意钉住期望值，不跟着常量走。
  - 删 `unread path2/*.md`（需求审查记为票外的顺手清理，这是我的取舍）：收窄后没有单元盯 `path2/`，这行不再起任何作用；删掉后改 `path2/*.md` 照样一个不挑。

### 写到共用位置的东西

只有 test-suite 的跑器历史与记录（`~/.cache/test-suite/`，仓库外）；没碰 `datasets/`、`annotations/`，没起后端或浏览器。worktree 的 `uv sync` 遇到镜像 403（建本项目的可编辑安装要取 hatchling），改用 `uv sync --offline` 从本机缓存建成。

### 改了的共用机制与核对后续票

- 页面测试清单里起后端的单元盯着的后端范围（`BACKEND`）收窄；`check()` 认通配。合并分支时清单生成部分冲突，照旧任取一边后重跑脚本。
- 未开始的票：无（票 06 已先合回，它没动清单生成部分；合进来后重跑生成脚本无变化）。

### 未安排人审

无。挑不挑由上面的试验判明；判了不盯的几类都落在 spec 已写明的「app 的其余文件」「其余配置」里。

## Comments

- 2026-12-11 写票：用户在与写规格的会话的对话里同意（「好」）。人审来源——挑不挑由上面的试验判明，没有只有用户能判断的部分，不设人审闸。前置票 04：它也在重写清单。
- 2026-12-11 票 04 合回（c39133e2）后改了 Purpose 里的页面测试个数与用时：票 04 把默认不跑的 10 个文件挪进清单，现为 56 个、挑中全部约 5 分钟（票 04 实测 301 s）。
