# CLAUDE.md

> **项目主线 = path2**（独立多级事件表达框架）。`BreakoutStrategy/` 是其前身突破选股流水线，日常不动；代码地图见 `.claude/breakout_strategy_map.md`（按需加载）。

## 工作原则

**第一性原理**——不限于编码：分析、设计、方案取舍、评审、写文档同样先回到问题本身推导，别靠惯例和类比堆结构。

**奥卡姆剃刀 / 反对过度设计**——砍的是**结论与产出物**的复杂度，不是思考过程的宽度：
- 分析阶段先宽后窄：假设、对照、反例先枚举全，收敛时才动剃刀。「最简单的解释」必须是搜完之后剩下的那个，不是没搜就先挑的那个。
- 仅在解释力 / 需求覆盖相同时才用它择优；覆盖不同就不归剃刀管，老实说清取舍代价。

## 简称约定
聊天中常用以下简称，遇到时按全称理解：
- bb → `path2_apps/bottom_burst/`（旧 app）
- cc -> claude code
- bs -> BreakoutStrategy

## 用户指令映射

- **当我说「白话解释 / 通俗解释」**：不打比方，用语言把机制本身讲清楚。动笔前先 grep 词表，别靠记忆。一个词能不能用，看它从哪来，不猜我懂不懂：
  - **词表定过的词** → 优先用，不换成自造的说法，并带上出处。我几周不用就忘，要点一下就能跳，所以每处都写全 `path2/GLOSSARY.md:行号`，不简写成 `:行号`。
  - **某个 skill 的内部词** → 不出现；在 skill 之外讲它的结果时，沿用它输出里的说法。
  - **项目外的统计、文献概念** → 不出现名字，只讲它在这件事里起什么作用（说法照 `write-user-doc` 的「统计概念的说法」表）。只有这类允许打比方；我说「我是小白」时，放宽的也只是这类。
  - 没定义过的行话、函数名、行号、内部字段名一律不出现，也不换成临时造的词。

## 上下文入口

- **查词**：根目录 `GLOSSARY-MAP.md` 指向 `path2/GLOSSARY.md`（框架与走势）和 `path2_web/GLOSSARY.md`（界面）；用 `grep -n '词'` 定位后只读那一段，别整读。`GLOSSARY-MAP.md` 和两份词表是我定的文件：实施票改了它们，照 parallel-tickets 执行约定在完成记录里写「未安排人审：」行。
- **起名、写词条、写界面固定文字或数据字段之前**：先读 `GLOSSARY-MAP.md`「命名规则」与「写词条」。
- **跑 `/grill-with-docs` 时**：开场整读两份词表；之后每轮回讲需求都用词表的词，并点出我的说法对应哪个规范词（「你说的『回踩里能买的那段』，词表里叫企稳段」）。
- **普通会话里碰到这三种情况，提示一句「要不要进词表」，别直接改文件**：我给东西起名或改名；我纠正你的用词；你要用一个词表里没有的词指代本项目特有的东西。通用编程概念不收。
- **代码地图**（下一节）是唯一的系统概览，由 `update-ai-context` skill 维护。

注：**文档只反映当前代码状态，不写开发历史、不写未实现的设计。当代码与文档冲突时一律以代码为准，永远不要根据文档修改代码。**

## 代码地图

> path2 把「股票走势」建模为多级不可变事件 + DAG 约束求解。
> 主链路：`参数 + K 线 → build_pattern → analyze（跑 detector 产流 → 求解约束图 → 物化 hit）→ AnalysisResult → web 投影与渲染`

### path2/ — 走势-无关的框架

一条分层红线贯穿全包：**框架不认识任何具体走势**，走势语义只出现在 `path2_apps/` 的声明里。

- `core.py` / `runner.py` / `config.py` — 协议地基：`Event`（ABC + frozen dataclass，容器字段一律 tuple）、`Detector`（Protocol）、`run()`。
  - 不变式：事件身份是 `node_id` + `instance_id` 双轴，由引擎物化时统一注入，detector 阶段恒为 None；任何地方都不得自行拼 `instance_id`。
- `dag/` — 唯一引擎：`nodes`（NodeSpec）/ `edges`（六类边）/ `where`（一元谓词与组合子）/ `spec`（声明容器 + 构造期校验）/ `_solve`（求解）/ `_reify`（物化）/ `result` / `diagnose`。
  - 分工红线：一元条件走 node 的 where，二元关系走边的 satisfies，两者正交、不得混写；跨节点约束绝不写进 where。
  - 不变式（INV-C）：求解期剪枝只能基于边 `feasible_window` 依赖的单调结构字段；`satisfies` 里读的非单调 / 身份属性一旦进剪枝就会漏命中。**改 C1 / `c1_off` / INV-C 相关代码前必须先跑 fuzz**（历史上两次真漏命中都是 fuzz 才抓到的）。
- `atoms/` — 走势-无关的 L1 detector：bo 检测（一趟同时产 bo 与 pk 两条流）、走势区段、平台、派发、回踩（多代实现共存）。
  - 不变式：K 线回看只能发生在 detector 内部——算好的字段挂到 event 上供 where 直读，where 拿不到 df。
- `calc/` — 纯数值函数（ATR / 均线 / 量比 / 几何 / 稳定性等），不碰 Event 与 Detector。
- `stdlib/` — 便利层：`BarwiseDetector`（逐 bar 扫描模板）+ `make_app`（app 入口三件套装配）。
- `eval.py` — 度量：前瞻收益 / 前瞻回撤（幅度）+ 首次穿越（方向）+ 随机日基线。
  - 不变式：幅度与方向两个指标正交互补。

### path2_apps/<走势>/ — 走势-特异的声明层

一个子包 = 一个 pattern 的完整声明（`dag_spec.py` 拓扑与 where + `params.py` / `params.yaml` 参数），与 `path2/` 顶层平级，不做求解。只为这一个走势服务的 detector 放自己包里（如 `new_step/plateau.py`），走势无关的才进 `path2/atoms/`。主线是 `new_step`，正照标注在做。`bottom_burst`、`bb_v1`、`bo_only` 不再维护，只留作测试、页面测试和截图工具的样例：它们的毛病不追，挡住标注时才提。

- 不变式（铁律）：每个 app 必须导出 `eval_meta()`，声明买点 node 与首部缓冲交易日数；缺了它，web 的 pattern 发现会直接跳过这个 app。

### path2_web/ + path2_web_ui/ — 调试可视化

FastAPI 后端（pattern 发现 / 扫描 / 序列化 / 诊断）+ Vue3 前端（K 线主图 + 事件副图 + 拓扑面板 + 诊断侧栏）。

- 边界红线：后端是**纯投影层**，只把 path2 的只读数据结构转成 JSON，不含走势语义、不做二次判定。标注、反馈状态、切法核对这几块只做存取，以及日期、K 线、名字的比对，只报事实；怎么比写在 `path2_web/annotation/` 各模块开头。找图（`finder.py`、`stock_pool.py`）只决定给用户看哪些图、不进任何成绩，同样不含走势语义。前端是**类型无关渲染器**，按 node 分轨、按 where 分列，不为任何具体事件类型写分支。

### 共享基础设施
- `configs/` — YAML 配置（`params/`、`scan_config.yaml`、`path2_web.yaml` 等）
- `datasets/` — 美股历史数据（Pickle），所有 worktree 共用主目录这一份（软链，不另建）。现在只有 `pkls_until_20251231/`（截到训练段末日的副本，网页读它）；完整行情 `pkls/` 没有，指向它的扫描、下载脚本与配置跑不了，读它的测试缺文件时跳过。
- `annotations/` — 用户的看图标注，git 忽略，pc 与 upc 用 Syncthing 同步，worktree 里是软链。不改、不删、不自己解析：读只经 `path2_web/annotation/store.py` 的 `read_annotations`（看某一批写之前、之后的值用同一模块的 `batch_changes`）；写只有 annotation-round 代写定义那一种，照它的红线 4。
- `scripts/path2/` — 核心入口：`run_path2_web.py` 起前后端、`path2_eval_scan.py` 评估、`scan-top-miss.py` 漏检扫描。

## 开发环境
- 包管理：`uv`（`uv add` / `uv run` / `uv sync`）
- 测试：Python 用 pytest（`tests/`），前端单元测试用 vitest、类型检查用 vue-tsc（都在 `path2_web_ui/`）。
  - **全量**：`python3 ~/.claude/skills/test-suite/scripts/run_suite.py run`（约 1.5 分钟，类型检查也在里面）；没装这个 skill 就照 `.test-suite` 里的 `serial-command` 跑。
  - **单个文件**：在仓库根目录 `uv run pytest <文件>`。前端在 `path2_web_ui/` 里 `VITE_API_BASE=http://127.0.0.1:9 npx vitest run <文件>`：请求打到空端口，碰不到本机开着的后端（它有写标注、删扫描的接口）。
  - **页面测试**（`path2_web_ui/e2e/`）：单开在 `.test-suite-e2e`，不进全量。写或跑之前先读 `~/.claude/skills/test-suite/references/页面测试.md`。开发中只跑自己在改的：`sh path2_web_ui/e2e/runSpec.sh <文件名>`；合回前跑哪几份自己挑：`python3 ~/.claude/skills/test-suite/scripts/run_suite.py --manifest .test-suite-e2e run --only cmd:e2e-<文件名去掉 .spec.ts> …`（只改引擎 `path2/`、app 的声明与参数、Python 依赖的不用跑；全跑约 10 分钟）。没装这个 skill 就照 `.test-suite-e2e` 里的 `serial-command` 跑。通过的结果目录会自动删，截图要当验收证据时，跑之前加 `PATH2_E2E_KEEP=1`。
- **看页面**：`sh path2_web_ui/e2e/look/look.sh [步骤...]`（步骤写法见它开头）起一套隔离的前后端、拍整页图，不碰我开着的页面和真标注。想看页面就用它（能停上去看悬停，能用真标注的拷贝），不手写临时测试。改了页面的，合回前整页看一次，看到测试目标以外的问题，影响后续票的按实施票规则写问题，不影响的写进完成记录；字或布局变了的，把截图交给 `first-reader` 读（只给图和「用户什么时候看到」），读错的改掉。图不提交，当验收证据的存进 `evidence/<NN>/`。

## 在 git worktree 里开发

普通对话改代码或标注工具，先从工作分支开一个 worktree（`git worktree add .claude/worktrees/<名字> -b <名字>`），不在主目录里改：我开着的页面、标注对话用的脚本都是主目录那一份，一存就生效。按合并算，合一次开一个：还没合回去的几轮修改、有关联的几件都在同一个里，不相干的另开；合回后连分支删掉，下一件重新开。只问答、只改几行文档的不用开；标注的一轮、调参照各自的说明，在主目录做。

开 worktree 后，先在 worktree 根目录运行 `bash ~/.claude/skills/worktree-prep/scripts/worktree_prep.sh`，按清单 `.worktree-prep` 补齐被忽略的资源。

- **共用数据**：`datasets/` 所有 worktree 读写同一份。`scripts/data/data_download.py` 更新行情会原地改写 pkl（`clear=True` 时整目录删掉重下），`scripts/data/preprocess.py` 会写 `datasets/process_pkls/`；跑这两个时，别在任何 worktree 同时跑扫描、评估或调参。要在固定数据上做的实验，先把数据复制一份快照再跑。`outputs/` 不共用，各 worktree 的扫描结果留在自己目录里。
- **运行环境**：各 worktree 在自己根目录运行 `uv sync` 建 `.venv`，不借主目录的：那里装的是主目录的代码，在 worktree 里跑子目录下的脚本会悄悄导入它。
- **改标注工具**（标注的规则、脚本、页面）：先看有没有开着的轮（`uv run python .claude/skills/annotation-round/scripts/round_step.py open`），有的话，动到页面（`path2_web_ui/`）以外的等交还再合，只动页面的随时能合，正在走的那一轮照常走。改页面之前，先在 `.claude/skills/annotation-round/` 里搜一遍要改的东西：规则只是提到它的字，一起改；流程靠它走的（叫用户去哪点、什么时候看得到什么），先告诉用户会牵动哪一步，等他定了再动手。两种都算动到规则。用户只说得出标注哪里不顺、说不出要改什么的，照 `.claude/skills/annotation-fix/SKILL.md` 第 2 节自己找原因，讲给他听再改。合之前派一个没参与的 `general-purpose` 代理审：只给它用户的原话、改动和你挑了哪几份页面测试，看改的是不是那件事、有没有多改、挑的页面测试有没有明显漏的，再照那份说明第 4 节第 2 条多试三样；指出的都补完再测、再合。他明确说以后标注的工具毛病都收在这个对话的，跑 `uv run python .claude/skills/annotation-fix/scripts/window.py here --agreed "<他的原话>"`。

## 编码规范
- 语言：注释/文档中文
- Docstrings：`__init__.py` 含模块概述；类/函数说明用途、参数、算法逻辑
- 术语：输出一律用 `GLOSSARY.md` 的规范词（词头里 `/` 分隔的取第一个；顿号并列的是一组不同概念，各用各的），别漂到它 `_Avoid_` 掉的同义词。最常漂的：where 别叫「定语」、首次穿越别写成 FP（会被读成 false positive）、身份别用已退役的 `event_id` / `span_id` / `class_id` / `source_tag`
- 入口脚本：不使用 argparse，参数声明在 `main()` 起始位置。**仅适用于人类手动运行的脚本**（如 `scripts/` 下的入口）——目的是免去每次手敲参数；skill 内由 cc 自己调起运行的脚本不受此限，该用 argparse 传参就用
- 读文件省上下文：先 grep/glob 定位，再 Read 用 `offset`/`limit` 只读相关段；勿整文件读取、勿重读已在上下文的文件
- 评估纪律：策略评估核心指标 = median(forward_return) + 首次穿越率（win_rate 废弃：基率复读无增量）；任何「好/坏」判断必须带基线对照（随机日基线 / 池子基线率），孤立数字不下结论。
- 改了 `docs/` 的，收尾时在改动文件里 grep `docs/research`，结果必须为空（全量只查代码、测试、脚本、配置与 `.claude/`）。
- 做研究开工前先读 `.claude/rules/feature-candidates-capture.md`：顺手发现、也过了及格线的东西要登记到 `docs/feature_candidates.md`。

## Agent Team

当用户说「agent team」「团队」「teammates」时，spawn 任何 teammate 之前**必须**先调 `agent-team` skill——teammate 通信要求、原问题持久化、文档归档、完成汇报的约定全在里面。

## 交付

- **后台会话为本任务自己开了 worktree 的**（`claude agents`、`/bg`、`claude --bg` 起的）：做完提交、推送该分支到 `origin`、报分支名就停。没开 worktree 的不走这条。
- **实施票**（`.scratch/<effort>-implementation/issues/` 下的）：审查通过后由执行者用 `--no-ff` 合回调度分支（主目录当前检出的工作分支）并写完成记录，照 `docs/agents/implementation-tickets.md`「Execution in linked worktrees」和 parallel-tickets 的 `references/ticket-agent.md`。后台会话做实施票也照这条，不走上一条。
- **其余对话**（不是上面两种，也不在维修窗口里）往工作分支合并或直接提交，先排维修窗口测试的队：工作分支一动，它们正测着的那遍就作废、要重跑。在主目录用 Bash 的 `run_in_background` 跑 `mkdir -p .git/annotation-fix && flock .git/annotation-fix/land.lock git merge --no-ff <分支> -m "<说明>"`（直接提交的把 `git merge …` 换成 `git commit …`）：没人在测就当场合，有人在测就等它结束自动合，跟用户说一声在等。合出冲突的马上 `git merge --abort`，在分支里并进工作分支、解开、测过再合。
- **都不开 PR**（`gh`、API、`curl` 都不行）。后台会话推上去的分支、调度分支合进 `master`，都由我手动合。

## 修改 CLAUDE.md 时的动态化建议

我要求往 CLAUDE.md 增改内容时，先说一句放常驻还是按需、为什么，再动手；判据见 `~/.claude/skills/CONVENTIONS.md` 第三节。

## 写计划

写计划文件、决定拆不拆计划之前，先读 `docs/agents/plans.md`（计划必须自包含，默认不拆）。

## Agent skills

### Issue tracker

本地 Markdown：规格与票以文件形式放在 `.scratch/` 下，不用 GitHub Issues。使用 wayfinder、to-spec、to-tickets、implement（含各自适配版）或任何其他读写本地票的流程之前，必须先读 `docs/agents/issue-tracker.md`，并按其入口读取对应专项规范。

### Triage labels

沿用五个默认角色名，本地票里记在 `Status:` 行。See `docs/agents/triage-labels.md`.

### Domain docs

词表在哪见根目录 `GLOSSARY-MAP.md`，怎么用见 `docs/agents/domain.md`。
