# e2e 清单：单开的 test-suite 清单、按改动挑、已知失败登记

Status: ready-for-agent
Progress: done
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

## 完成记录

合回：51c4a8e3（`--no-ff` 合入 `impl/03-e2e-manifest`，分支尖 9e4f59fa）。测过的代码是 80a39e24（已合进调度分支）：全量 `final: known=5 ok=199`，没有新失败（`evidence/03/fullsuite.log`）；页面测试照清单全跑一遍 `final: known=2 ok=44`（`evidence/03/run2.log`）。之后只改了 CLAUDE.md 的一处用时（根目录 Markdown，测试不读）和 `.scratch/`。

### 先看这条：挑相关的范围（给用户的一句话）

照 C2「照实挑」，盯着的路径往宽里推，后果是：改后端（`path2_web/`）、引擎（`path2/`）、任何一个 app（`path2_apps/`，含调参数）、`configs/` 或 Python 依赖，都会挑中全部 46 个页面测试，一遍约 4.5 分钟，一张票里开发中、审阅修完、合回前各跑一遍。原因：每个页面测试都起临时后端，后端启动就载入引擎和全部 app，扫描也跑它们。只改前端里带条件才显示的面板、弹窗，才挑得少（试验里打开扫描历史的弹窗挑中 18 个）。

### 盘点结论（照 test-suite「接入项目」，以票 02 的清点当盘点）

默认会跑的页面测试 46 个文件、183 例，单进程一遍 12.8 分钟，多进程约 3.5 分钟；旧失败 3 例（其中 2 例在同一个文件，用户 Q01 选了修掉、先整文件登记），另 2 例只在多进程下时好时坏。放进合回前的全量会把约 45 秒拖到几分钟，用户定单开慢清单。

### 做了什么

- **清单 `.test-suite-e2e`**（手写部分）：
  - 没有 Python 测试（`start path2_web_ui/e2e`、`pattern test_*.py`，collect 为 0）；`serial-command` 是单进程跑全部的 playwright 命令；
  - `env PATH2_E2E_PYTHON={root}/.venv/bin/python`：临时后端不经 `uv run`（uv 会去核对依赖，本次开 worktree 时 `uv sync` 就遇到过镜像 403）；
  - `unread docs`、`unread *.md`（同 `.test-suite`），加 `unread path2/*.md`、`unread path2_web/*.md`（后端目录里的两份词表，页面测试不执行）；
  - `wrap`、`budget-slice` 同 `.test-suite`；`mem 4G`、`jobs 7`、`timeout 5`；
  - `serial cmd:e2e-feedback`（见下「参数核对」）；
  - 已知失败两条（见下）；
  - 头注释写明：生成部分别手改，同步检查报不同步就重跑脚本；合并分支时生成部分冲突不手解，任取一边后重跑脚本。
- **生成部分**由 `scripts/e2e_suite_manifest.py` 从代码推出（规则在它的模块说明里）：每个 `e2e/*.spec.ts` 一个单元，B、D 类（打了 `@history-scan` / `@full-scan` 的 10 个）写成 `# 不跑 …：<标签>，<原因>` 注释。一行示例（路径从略）：
  `command e2e-feedback path2_web_ui/e2e/feedback.spec.ts,configs,path2,path2_apps,path2_web,…,path2_web_ui/src/components/KlineChart.vue,… sh path2_web_ui/e2e/runSpec.sh feedback.spec.ts`，下一行 `weight cmd:e2e-feedback 2`。
  盯着的路径怎么推：spec 与它的 e2e 辅助文件找元素用到的 testid、选择器里的 class 与 data-* 属性、按钮名与文字、`window.__e2e*` 钩子，对上前端文件当起点；起点往下顺着 import 全取；起点的各级父组件连同它们模板里不带 v-if 一类条件、一定渲染的子组件（逐层）也算；哪个 spec 都推不到的组件每个单元都盯；点名了 e2e 目录里 Python 脚本的（都起临时后端）盯后端、引擎、全部 app、`configs`、`pyproject.toml`、`uv.lock`；外加 spec 点名的夹具与脚本、跑法与前端公共配置。被 git 忽略的路径（共用数据的软链）不算，清单不随机器变。
- **单元跑法 `path2_web_ui/e2e/runSpec.sh`**：前端依赖没装时在 `flock` 锁住 `path2_web_ui` 目录的情况下 `npm ci` 一次，再 `playwright test e2e/<文件> --workers=1`。
- **同步检查 `tests/test_e2e_suite_manifest.py`**（进 `.test-suite` 全量）：本仓库清单与脚本推出的一致、每个 spec 恰好出现一次、提到的路径与单元都存在；另有 5 条在临时目录里搭最小前端核对检查本身与推路径的规则。
- **CLAUDE.md「开发环境」测试一条**加一条「页面测试」，照 test-suite 项目说明模板的慢清单那一条写，补开工前不留底、合回时代码又变了照全量的规矩重跑挑出的、单个文件两种跑法、清单由脚本生成与冲突怎么解。diff：

```
+  - **页面测试**（`path2_web_ui/e2e/` 下的 Playwright spec，每个文件一个单元）：单开在清单 `.test-suite-e2e`，不进全量（全跑约 4～5 分钟）。开发中、审阅修完、合回前（先把目标分支合进来，与全量同一步）跑按改动挑出的：`python3 ~/.claude/skills/test-suite/scripts/select_tests.py --manifest .test-suite-e2e --run`；合回时代码又变了，照全量的规矩重跑挑出的。开工前不留底：旧失败已登记在清单里，报 `known:` 的不是这次改动的。全跑是手动的：`python3 ~/.claude/skills/test-suite/scripts/run_suite.py --manifest .test-suite-e2e run`。没装 test-suite skill 时照该清单的 `serial-command` 跑。单个测试文件：`sh path2_web_ui/e2e/runSpec.sh <文件名>`，或 `run_suite.py --manifest .test-suite-e2e run --only cmd:e2e-<文件名去掉 .spec.ts>`。
+    - 清单的单元与盯着的路径由 `scripts/e2e_suite_manifest.py` 从代码推出；全量里的同步检查报清单不同步时，运行它重写清单再提交；合并分支时清单的生成部分冲突，不手解，任取一边后重跑它。
```

- `docs/agents/implementation-tickets.md` 没有改动（中途按旧 C4 写过项目扩展节，C4 改了之后改回）。

### 验收逐条

- **collect**：`run_suite.py --manifest .test-suite-e2e collect` 报 `files=0 sum=0 whole=0 match=true`。命令单元不计例数，这条对得上不说明什么；实际对账：46 个单元各自 `playwright test e2e/<文件> --list` 都只列出自己那个文件，例数合计 183，等于默认的 `--list` 总数。
- **照清单全跑**（`evidence/03/run2.log`，80a39e24，2026-12-11 09:56 开跑，调度会话通知机器已空出；开跑前 CPU 空闲 70%、另 28% 在等 IO，见 `run2-state.txt`）：退出码 0，`final: known=2 ok=44`，用时 275 s。
  - 对比票 02：单进程 766 s，一条 playwright 多进程 206～212 s。照清单慢约 65 s：feedback 单独先跑 106 s（serial），其余 45 个单元 7 路跑 169 s；每个单元各起一份前端开发服务与主进程，单元用时合计 1272 s。
  - 第一遍（`run1.log`，还没有历史、还没设 serial）365 s：按文件名排、feedback 第 145 s 才开跑，且它并行时失败一例、单独重跑 104 s 通过（`conflict?`）。
- **旧失败按用例逐条对上票 02 二.1**（从 run2 各单元日志抄）：`annotate-rally-random` 恰好 :202（ENOBUFS）与 :265（期望 217 实得 213）失败，:126、:163、:238 通过；`miss-detection-walkthrough` 是 :164 失败（`FileNotFoundError …/datasets/pkls/DGNX.pkl`），:205、:225、:245、:274 没跑到。两遍都没有别的失败。
- **挑相关**（在暂存的改动上试，`select_tests.py --manifest .test-suite-e2e --base HEAD`，试完撤掉）：
  - 前端：`path2_web_ui/src/components/ScanResultDialog.vue`（扫描面板里点「打开历史」才弹出的扫描历史）→ 挑中 18 个，退出码 0。用到它（选择器 `.file-list` 选扫描文件）的 9 个都在里面：直接用的 annotate-open-by-symbol、annotate-rally-random、columns、miss-detection-walkthrough、scan-tier、shift-copy-dates，经 `e2e/smallScan.ts` 用的 fold-rows、hit-event-disambig、sidebar-chart-focus；另 9 个是按按钮名、文字往宽里对上的。`evidence/03/select-frontend.txt`。
  - 后端：`path2_web/api.py` → 挑中全部 46 个，退出码 3（`unseen: path2_web/api.py`：这份清单没有 Python 测试，改 Python 文件必然列为 unseen）。`evidence/03/select-backend.txt`。
  - 另试：`path2_apps/new_step/params.yaml` → 46 个；`path2/GLOSSARY.md` → 0 个、退出码 4。`evidence/03/select-app-param.txt`。
- **同步检查**（`evidence/03/sync-check-trials.txt`）：删掉 `e2e-fold-rows` 那一行 → 失败（不同步、fold-rows 出现 0 次、weight 指向不存在的单元）；恢复后通过。新加空文件 `zz-empty.spec.ts` → 失败（不同步、出现 0 次）；删掉后通过。
- **已知失败**两条，原因与票 02 二.1 逐条对上：`cmd:e2e-annotate-rally-random`（临时登记，原因写明由票 05 修掉两例后删掉，以及会盖住同文件另外 3 例）；`cmd:e2e-miss-detection-walkthrough`（共用数据缺 `datasets/pkls/DGNX.pkl`，文件准备步骤失败）。时好时坏的两例不登记（Q01 写明）。
- **CLAUDE.md** 与模板慢清单那一条对得上，并写了全部、挑相关、单个文件三种跑法、合回前与全量同一步跑挑出的、开工前不留底、想全跑怎么跑；`implementation-tickets.md` 无改动。

### 票 02 给的待验证参数，按两遍实测核对

- 每个 spec 文件一个单元：照用。
- `mem 4G`：单元内存峰值最高 1.7G（feedback），有历史后跑器按峰值×1.5 装箱（约 1.5～2.6G）；不改。
- `timeout 5`（分钟）：最长单元 106 s（单独跑）；不改。
- `jobs 7`：run2 里 feedback 之后一直开满 7 路（日志里 `running=7` 出现 38 次），没有因 CPU 或内存装不下而少开；不改。
- `weight 2`：各单元实测平均核数中位 2.1；不改（有历史后跑器按实测装箱）。
- **新加 `serial cmd:e2e-feedback`**（原清单初值没有）：feedback.spec.ts 有几例读悬停提示、鼠标样式时不等页面跟上，别的单元同时跑、CPU 忙时会失败（票 02 的 14 路里 :487；本票 run1 里约 6 路时 :641，读到的鼠标样式还是 crosshair），单进程从没失败过。照 test-suite「找不出和谁撞就加 serial」。换来：结果稳定、汇总里不再冒 `conflict?`；花掉：全跑每遍多约 85 s（推算：它先单独跑 106 s；不 serial 时按单元用时合计除以 7 路，下限约 180～190 s），挑中它的挑选同样多这些。修掉那几例的等待就可以去掉 serial，不在本票范围。

### 审查

code-review 两份报告：`evidence/03/code-review-standards.md`、`code-review-spec.md`。

- 照改的：
  - Spec：盯路径原先只算起点组件的父组件本身，一定渲染的兄弟组件（如左栏 `ColumnEdge.vue`）被挑窄——改成父组件连同模板里不带条件的子组件逐层都算；模板认不清（标签没成对闭合）时把它 import 的子组件全算上；`<style src>` 引的样式表（`annotationPanel.css`）没人盯——算进 import；前端挑选试验改用真只被少数 spec 用到的组件重做；CLAUDE.md 删掉自己加的退出码 3、4 那条（会误导跳过页面测试）；「约 3～4 分钟」按实测改；feedback 的 `conflict?` 照 skill 加 serial。
  - Standards：补齐函数说明；去掉在前端里一处都对不上的两种写法（setAttribute、classList）和没人用的默认参数；spec 一侧找元素的五样收成 `Refs`，查文件统一走 `Frontend.matching`；每个 spec 的推导只算一遍；`_kept` 等改名；「档位」改成顶栏 mode 的档（词表里档位是显示深度）。
- 没改的坏味道：测试里的 `_units()` 与 `check()` 各解析一遍 `command` 行——一边是测试读清单、一边是检查本身，合并要给生产代码加只为测试用的接口；`runSpec.sh` 与 `serial-command` 各有一段「没装依赖先装」——一个是并行单元、要加锁，一个是单进程手动跑法，不值得抽共用。
- 审查后另照建议补验：新 worktree 冷启动（删掉 `node_modules` 后 8 个单元同时开跑，`npm ci` 只在一个单元里跑了一次，8 个全过，`evidence/03/cold-start.log`）。

### 环境事实（给后面的票）

- 单元超时被跑器杀掉（实测 `--timeout 0.3`）：不留进程，Chrome 主进程也一起没了；留下本次运行的 `/tmp/path2-e2e-<运行编号>/`（约 60 KB）和一个 `/tmp/playwright_chromiumdev_profile-*`（约 1.6 MB）。本票试验留下的这两个已按字面路径删掉。
- 新 worktree 里 `uv sync` 遇到清华镜像 403，`uv sync --offline` 用缓存装好；清单因此让临时后端直接用 `.venv/bin/python`。
- run2 开跑时 `/proc/pressure/io` 显示约 93% 的 IO 压力、`vmstat` 有约 10 个阻塞任务，但磁盘没有读写、CPU 空闲约 72%；这是开跑前就有的（5 分钟均值 88%），本票没查来源。
- 本票写过的共用位置：`~/.cache/test-suite/`（历史与运行记录，e2e 单元以 `cmd:e2e-*` 记在同一份历史里）；`/tmp` 下的临时目录都已删。没写主目录的 `annotations/`、`outputs/`，没连用户开着的标注工具。

### 未安排人审

- 未安排人审：C2「被哪些 spec 用到」的口径由本票定——父组件里带 v-if 一类条件的子组件（各档专用的面板、弹窗），只算在找元素时对得上它（或它往下）的 spec 上，不算在只是渲染了它父组件的 spec 上。理由：全算就每个单元都盯全部前端，挑相关退化成全跑；spec 只在它操作和断言的地方会失败。代价：改这类组件时，只经界面流程间接弹出、spec 又不碰它的那些用例不会被挑中。

- 未安排人审：后端一侧盯的范围比 C2 原文宽——C2 列的是后端 `path2_web/`，本票还盯了引擎 `path2/`、全部 app `path2_apps/`、`configs/`、`pyproject.toml`、`uv.lock`。依据是临时后端启动就载入引擎与全部 app（实测载入 path2 32 个、path2_apps 18 个模块），扫描也跑它们，照实就该算上。代价：每张改引擎或 app（含调参数）的票，开发中、审阅修完、合回前各要跑一遍全部 46 个页面测试（每遍约 4.5 分钟）。值不值只有用户能判断；要收窄，可以只让做扫描的 spec 盯引擎与 app。

### 改了的共享机制与核对后续票

- 新增：`.test-suite-e2e`、`scripts/e2e_suite_manifest.py`、`path2_web_ui/e2e/runSpec.sh`、`tests/test_e2e_suite_manifest.py`（进全量）；CLAUDE.md 测试一条。
- 票 04（未开始）：「What to build」里「挪成自动跑的单元」「两个标签都不再用到时……一起删掉」两处按本票的做法改了条文：挪成单元就是去掉标签后重跑 `python3 scripts/e2e_suite_manifest.py`；标签退役时一起删的地方补上生成脚本里的 `SKIP_TAGS`、`skip_tag`、「不跑」注释那段和同步检查里的 `test_tagged_spec_becomes_skip_comment`。
- 票 05（未开始）：条文仍成立，没改。它改 `SidebarResultList.vue` 后，同步检查不受影响（组件里 testid、class 有变才要重跑脚本）。

## Comments

- 2026-12-11 写票：人审来源——清单与说明是给执行者用的工具，跑得对不对由上面的命令判明，没有只有用户能判断的部分，不设人审闸。C3 的问用户是方向问题（要不要改用户级 skill），不是人审。
- 暂停 2026-12-11（parallel-tickets，等独占）：清单、同步检查、CLAUDE.md、审查修改都已做完并提交（worktree 分支 impl/03-e2e-manifest 尖 80a39e24，已合进调度分支 bbfe80f3 并跑过全量 known=5 ok=199）；只差验收要比用时的那一遍照清单全跑，它同时是合回前在合起来的代码上的页面测试，要整台机器空着（约 4～5 分钟，单独跑 feedback 约 100 s 后其余 7 路）；恢复：收到「机器已空出」后在 worktree 根目录 `PT_TICKET=03 python3 ~/.claude/skills/test-suite/scripts/run_suite.py --manifest .test-suite-e2e run > .scratch/e2e-suite/evidence/03/run2.log 2>&1`（前台等，每几分钟锁 check），再按用例核对失败集合、写完成记录、合回
- 暂停 2026-12-11（parallel-tickets，作业运行中）：计时那一遍照清单全跑 09:56 开跑，PID 1492170（PT_TICKET=03，自成会话），worktree /home/yu/PycharmProjects/Trade_Strategy-03-e2e-manifest，代码 80a39e24；日志 .scratch/e2e-suite/evidence/03/run2.log，开跑前机器状态 run2-state.txt；查看：`tail .scratch/e2e-suite/evidence/03/run2.log`、`kill -0 1492170`；停止：`kill -TERM 1492170`（跑器收到后清掉各单元的测试进程）；续跑：中断了就在机器空着时照上一条暂停标记里的命令重跑；预计 4～5 分钟
- 恢复 2026-12-11（parallel-tickets）：ticket-03 继续
