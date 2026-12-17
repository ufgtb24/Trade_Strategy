# CLAUDE.md

> **项目主线 = path2**（独立多级事件表达框架）。`BreakoutStrategy/` 是其前身突破选股流水线，仅供开发 path2 时参考，基本不用。

## 工作原则

**第一性原理**——不限于编码：分析、设计、方案取舍、评审、写文档同样先回到问题本身推导，别靠惯例和类比堆结构。

**奥卡姆剃刀 / 反对过度设计**——砍的是**结论与产出物**的复杂度，不是思考过程的宽度：
- 分析阶段先宽后窄：假设、对照、反例先枚举全，收敛时才动剃刀。「最简单的解释」必须是搜完之后剩下的那个，不是没搜就先挑的那个。
- 仅在解释力 / 需求覆盖相同时才用它择优；覆盖不同就不归剃刀管，老实说清取舍代价。

## 简称约定
聊天中常用以下简称，遇到时按全称理解：
- bb → `path2_apps/bottom_burst/`（path2 应用层的主线走势 app）
- cc -> claude code
- bs -> BreakoutStrategy

## 用户指令映射

- **当我说「白话解释 / 通俗解释」**：默认不打比方，用语言化方式把机制本身讲清楚。**一个词该不该解释、能不能用，判据是「它从哪来」，不是「我懂不懂」**——后者只能猜，前者当场查得到。三类词三种待遇：
  - **`GLOSSARY.md` 定过的词 → 照用，并带上 `path2/GLOSSARY.md:行号`。** 这类词**不在回避之列，反而要优先用**——「复合事件」「事件流」「企稳段」这些词条本身就是白话，比自造的替代说法更准；换成自造词（「对象引用」「容器」「贴身份」）是在**制造**术语而不是消除术语，实测会直接让解释读不懂。**但出处不是可选项**：词表是 `/grill-with-docs` 当场谈定就写进去的，敲定那一刻我懂、几周不用就忘，之后天天用它的是你不是我。grep 词表时顺手把行号带回来，终端里我点一下就能跳。
  - **某个 skill 的内部词 → 留在 skill 里。** 开发完的 skill 是黑箱，运行时自己翻成业务话（见 `~/.claude/skills/CONVENTIONS.md`「运行时只对用户暴露业务层」）；在 skill 之外讲它的结果时，沿用它输出里的说法。
  - **项目外引进来的概念（统计方法、文献术语）→ 不出现它的名字，只讲它在这件事里起什么作用**；统计概念的具体说法照用户级 `write-user-doc` skill 的「统计概念的说法」表。这一类我是零基础、又没有出处可链，**只有这一类允许打比方**。
  - 没定义过的行话、函数名 / 行号 / 内部字段名一律不出现；回避它们的办法是换成上面三类里对应的说法，**不是换成自己临时造的词**。
  - **我说「完全不懂 / 我是小白」时**，放宽的是上一类的比喻尺度，不是把 `GLOSSARY.md` 的词也换成自造说法——我缺的是词条的即时回忆，不是理解力；按「小白」稀释密度，只会让我更难从文档里做决定。
  - **动笔讲机制前先 grep 一遍词表**（`path2/GLOSSARY.md` 共 55 个词头），别靠记忆——这条纪律没有自动触发机制（没有 rule 挂在 `path2/**` 上），全靠主动查。

## 上下文入口

全仓只有两份 AI 上下文文档，各管一件事：

- **某个词在本项目里到底指什么** → 根目录 `GLOSSARY-MAP.md`，它指向 `path2/GLOSSARY.md`（框架与走势词汇）和 `path2_web/GLOSSARY.md`（界面词汇）。**查词用 `grep -n '词' path2/GLOSSARY.md` 定位后只读那一段，别整读。** 由 `/grill-with-docs` 维护。
  - **词表是我定的文件**：`GLOSSARY-MAP.md` 和两份 `GLOSSARY.md` 与 CLAUDE.md、`.claude/rules/` 同等，实施票改了它们，照 parallel-tickets 执行约定在完成记录里写「未安排人审：」行。
  - **起名时**：给新东西起名、写词条、写界面固定文字或数据字段之前，先读 `GLOSSARY-MAP.md`「命名规则」。
  - **写词条时**（`/grill-with-docs` 一谈定术语就当场写入，不攒着）：词头**多写**——同一概念的各种正当说法（标识符、中文名、口头简称）全列上、`/` 分隔，**第一个是规范词，输出一律只用第一个**；其余只为抬高查词命中率而存在，**不规范用户怎么说**。
  - **`_Avoid_` 只放不正当的说法**：自造词（where 别叫「定语」）、已退役的名字（`event_id` / `class_id`）、会误读的（FP 别读成 false positive）。它们 grep 一样命中同一词条，所以命中率不受损；正当的同义说法一律进词头，不进 `_Avoid_`。**两个集合不相交**——同一个词不能既在词头又被 `_Avoid_`，这是词条的自检式。写法统一为「被避免的词打头，理由跟后面」。
  - **只收会出现在用户与 cc 讨论里的领域概念**：只在某个功能内部用的机制名、字段名、内部标识符（如预置流、引用槽、端点选择器、node_id）写在代码 docstring 里，不进词表——词表里的词会被当成正当用语用在给用户的解释里，内部词进了词表就会漏到对话里。功能废弃时，它专用的词条随代码一起删。
  - **并列概念用顿号**：`点事件、span 事件`、`确认型、回顾型`、`detected、qualified、in_hit` 是一个词条里讲一组不同的东西，「取第一个」不适用。
- **跑 `/grill-with-docs` 时**：开场**整读**两份 `GLOSSARY.md`（唯一整读的场景，日常查词仍只读一段）；之后每轮回讲需求都用词表的词，并把用户的说法与规范词的对应显式点出来（「你说的『回踩里能买的那段』，词表里叫企稳段」）。异词同义 `domain-modeling` 没有任何条款管，只能靠回讲时暴露给用户纠。
- **普通会话里（没跑 `/grill-with-docs`）碰到这三个信号，提示一句「要不要进词表」，别直接改文件**：① 用户给某个东西起名或改名（「以后叫它 X」「不叫 A，叫 B」）；② 用户纠正我的用词——那就是术语敲定的现场；③ 我要用一个词表里没有的词去指代本项目特有的东西（这是输出侧自查的另一半：检查不通过时，除了「我该改用规范词」，另一种可能就是词表缺了这个概念）。别拿「这算不算术语」当触发条件——那要先判断、判错就静默失效。通用编程概念不收，哪怕项目里用得多。
- **代码在哪、各层为什么这么分** → 本文件下面的「代码地图」节，它是唯一的系统概览。由 `update-ai-context` skill 维护。

（`.claude/docs/` 已整体删除：术语归 `GLOSSARY.md`，模块架构意图并入本文件代码地图，机制细节归代码 docstring。）

需要生成面向人类阅读的研究报告 / 代码解释 / 临时计划时，运行 `write-user-doc` skill。

注：**文档只反映当前代码状态，不写开发历史、不写未实现的设计。当代码与文档冲突时一律以代码为准，永远不要根据文档修改代码。**

## 代码地图

> **主线是 path2**——独立的多级事件表达框架：把「股票走势」建模为多级不可变事件 + DAG 约束求解。
> 主链路：`参数 + K 线 → build_pattern → analyze（跑 detector 产流 → 求解约束图 → 物化 hit）→ AnalysisResult → web 投影与渲染`
> `BreakoutStrategy/` 是它的前身突破选股流水线，日常不动；代码地图见 `.claude/breakout_strategy_map.md`（按需加载）。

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
  - 不变式：幅度与方向两个指标正交互补，任何「好 / 坏」判断必须带基线对照。

### path2_apps/<走势>/ — 走势-特异的声明层

一个子包 = 一个 pattern 的完整声明（`dag_spec.py` 拓扑与 where + `params.py` / `params.yaml` 参数），与 `path2/` 顶层平级。不实现 detector、不做求解。现役 app：`bottom_burst`（主线）、`bb_v1`（另一代回踩实现）、`bo_only`（参照系）；其余子包是历史版本或实验残留。

- 不变式（铁律）：每个 app 必须导出 `eval_meta()`，声明买点 node 与首部缓冲交易日数；缺了它，web 的 pattern 发现会直接跳过这个 app。

### path2_web/ + path2_web_ui/ — 调试可视化

FastAPI 后端（pattern 发现 / 扫描 / 序列化 / 诊断）+ Vue3 前端（K 线主图 + 事件副图 + 拓扑面板 + 诊断侧栏）。

- 边界红线：后端是**纯投影层**，只把 path2 的只读数据结构转成 JSON，不含走势语义、不做二次判定（标注读写只做存储与因果校验；反馈状态只做 app 买点日与日期范围的比对，以及基准 node 的 event 与反馈存下的起止（并上用户对基准 node 的切法记录）有没有共用 K 线（基准 node 由 app 的 `mapping.yaml` 声明，后端不认它是哪种走势），再减去用户的逐天判断（会话账本里的和用户在页面上点的改判取时间晚的），以及用户的正样本日（含用户在对话里说、会话记成样本的）；会话判的逐天单列，不改状态；切法记录的每版核对只比日期、K 线根数和 node 名，只报事实、不判对上没有；找图的股票池、大涨段清单、random 只决定给用户看哪些图、不进任何成绩，同样不含走势语义）；前端是**类型无关渲染器**，按 node 分轨、按 where 分列，不为任何具体事件类型写分支。

### 共享基础设施
- `configs/` — YAML 配置（`params/`、`scan_config.yaml`、`path2_web.yaml` 等）
- `datasets/` — 美股历史数据（Pickle）。所有 worktree 共用主目录这一份：worktree 里的 `datasets` 是准备时建的、指向主目录的软链（见「在 git worktree 里开发」），不要在 worktree 里另建。现在里面只有 `pkls_until_20251231/`：截到训练段末日的副本，网页只读它（`configs/path2_web.yaml` 的 `view_dataset_dir`）。完整行情 `pkls/` 现在没有，指向它的仍有：`configs/path2_web.yaml` 的 `dataset_dir`（网页不读它）、BreakoutStrategy 用的 `configs/scan_config.yaml`、`user_scan_config.yaml`、`ui_config.yaml`，调参 skill tune-gates-v3 自带的默认 `data_dir`，以及 `scripts/` 下的下载（`scripts/data/data_download.py` 下载到这里）、做副本与多数扫描脚本；读它的测试缺文件时跳过。
- `annotations/` — 用户的看图标注文件（配置键 `annotation_dir`）。git 忽略，pc 与 upc 用 Syncthing 同步；worktree 里同样是指向主目录的软链，唯一例外是修标注工具的运行（`annotation-fix`）起的 worktree：那里是起运行时拷的副本。不要改、删里面已有的文件；会话只读不写（例外只有写定义：用户在页面上对起草题点了「好」之后，经 annotation-round 的 `write_definition.py` 写 pattern 定义、经 `write_feature_definition.py` 写特征定义或新建一个用户说过名字的特征，开着的轮里也可以写，这一批带会话代写的标记），读只经 `path2_web/annotation/store.py` 的 `read_annotations`（把各批次文件重放出当前状态；要看某一批写之前、之后的值用同一模块的 `batch_changes`），不自己解析文件。
- `scripts/path2/` — path2 核心入口脚本（`run_path2_web.py` 前后端启动、`path2_eval_scan.py` 评估、`scan-top-miss.py` 漏检扫描；无 argparse。诊断环境探测脚本 `path2_diag_env.py` 随 diagnose-event skill 走、不在本目录）

## 开发环境
- 包管理：`uv`（`uv add` / `uv run` / `uv sync`）
- 测试：Python 用 pytest（`tests/`），前端单元测试用 vitest（`path2_web_ui/`），前端类型检查用 vue-tsc（`path2_web_ui/` 的 `tsconfig.json`，不含 `e2e/`）。
  - **全量**：照清单 `.test-suite` 跑，类型检查也在里面。装了 test-suite skill 时运行 `python3 ~/.claude/skills/test-suite/scripts/run_suite.py run`（约 1 分钟），否则照清单里的 `serial-command` 跑。只跑类型检查：`run_suite.py run --only cmd:vue-tsc`（约 7 秒）。
  - **单个文件**：在仓库根目录 `uv run pytest <文件>`；别不带路径直接跑 `pytest`，那会多收 `BreakoutStrategy/` 下的测试。前端在 `path2_web_ui/` 里 `VITE_API_BASE=http://127.0.0.1:9 npx vitest run <文件>`：请求打到空端口，碰不到本机开着的后端（它有写标注、删扫描的接口）。
  - **页面测试**（`path2_web_ui/e2e/` 下的 Playwright spec，每个文件一个单元）：单开在清单 `.test-suite-e2e`，不进全量（全跑约 5 分钟）。写或跑页面测试之前读 `~/.claude/skills/test-suite/references/页面测试.md`（页面测试怎么写、慢清单的规矩）。开发中、审阅修完只跑自己正在写或改的那几个（单个文件的跑法见本条末尾）；按改动挑出的那一批只在合回前跑一次（先把目标分支合进来，与全量同一步）：`python3 ~/.claude/skills/test-suite/scripts/select_tests.py --manifest .test-suite-e2e --run`（它报退出码 3 或 4 是常态，跑挑中的就行）。改接口层 `path2_web/`、网页配置 `configs/path2_web.yaml`、app 的 `mapping.yaml`，或前端入口、公共配置、共用的 e2e 辅助文件时会挑中全部，一遍约 5 分钟，所以每张票只跑这一次；只改引擎、app 的其余文件、其余配置或 Python 依赖不挑页面测试，交给全量。开工前不留底：旧失败已登记在清单里，报 `known:` 的不是这次改动的。全跑是手动的：`python3 ~/.claude/skills/test-suite/scripts/run_suite.py --manifest .test-suite-e2e run`。没装 test-suite skill 时照该清单的 `serial-command` 跑。单个测试文件：`sh path2_web_ui/e2e/runSpec.sh <文件名>`，或 `run_suite.py --manifest .test-suite-e2e run --only cmd:e2e-<文件名去掉 .spec.ts>`。
    - 每次运行的结果目录 `path2_web_ui/test-results/<运行编号>/`：全部通过就自动删掉，有失败的留着排查，留着的 3 天后下次运行时删。要把截图存成验收证据时，跑之前加 `PATH2_E2E_KEEP=1`，通过也不删。
    - 清单的单元与盯着的路径由 `scripts/e2e_suite_manifest.py` 从代码推出；全量里的同步检查报清单不同步时，运行它重写清单再提交；合并分支时清单的生成部分冲突，不手解，任取一边后重跑它。
- **看页面**（截图工具，不是测试，不进任何清单）：`sh path2_web_ui/e2e/look/look.sh [步骤...]` 在本 worktree 起一套隔离的前后端（不碰用户开着的标注工具和真标注），照步骤打开页面、拍整页图并打印图的路径，再读图看。步骤写法见 `look.sh` 开头，如 `symbol:AAPL`、`seed:bottom_burst`（现扫几只种子股票、打开有命中的一只）、`click:<选择器>`、`shot:<路径>`；一次约 5～10 秒。开发中想看页面时用它，不为看一眼手写临时测试文件。改了页面的票，收尾前（合回前）整页看一次；看到测试目标以外的问题，影响后续票的按实施票规则写问题，不影响的写进完成记录。图默认存在 `path2_web_ui/test-results/look/`，不提交；要当验收证据的另存进 `evidence/<NN>/`。

## 在 git worktree 里开发

开 worktree 后，先在 worktree 根目录运行 `bash ~/.claude/skills/worktree-prep/scripts/worktree_prep.sh`，按清单 `.worktree-prep` 补齐被忽略的资源。

- **共用数据**：`datasets/` 所有 worktree 读写同一份。`scripts/data/data_download.py` 更新行情会原地改写 pkl（`clear=True` 时整目录删掉重下），`scripts/data/preprocess.py` 会写 `datasets/process_pkls/`；跑这两个时，别在任何 worktree 同时跑扫描、评估或调参。要在固定数据上做的实验，先把数据复制一份快照再跑。`outputs/` 不共用，各 worktree 的扫描结果留在自己目录里。
- **运行环境**：各 worktree 在自己根目录运行 `uv sync` 建 `.venv`。不要借用主目录的 `.venv`：本项目在里面是指向主目录的可编辑安装，worktree 里跑子目录下的脚本会悄悄导入主目录的代码。前端 `node_modules` 由 `scripts/path2/run_path2_web.py` 首次启动时自动 `npm ci`。
- **修工具的 worktree**：`annotation-fix` 起的修的运行自己建 worktree，`annotations/` 拷一份副本（不软链，见它的 skill），行情照旧软链。
- **删除 worktree**：`git worktree remove --force <目录>`，或先 `rm datasets annotations` 只删链接；对软链不要用带末尾斜杠的 `rm -rf`。

## 编码规范
- 语言：注释/文档中文
- Docstrings：`__init__.py` 含模块概述；类/函数说明用途、参数、算法逻辑
- 术语：输出里提到领域概念时，用 `GLOSSARY.md` 里定下的那个词，别漂到它 `_Avoid_` 掉的同义词（尤其 where 别叫「定语」、首次穿越别写成 FP（会被读成 false positive）、身份别用已退役的 `event_id` / `span_id` / `class_id` / `source_tag`）
- 入口脚本：不使用 argparse，参数声明在 `main()` 起始位置。**仅适用于人类手动运行的脚本**（如 `scripts/` 下的入口）——目的是免去每次手敲参数；skill 内由 cc 自己调起运行的脚本不受此限，该用 argparse 传参就用
- 读文件省上下文：先 grep/glob 定位，再 Read 用 `offset`/`limit` 只读相关段；勿整文件读取、勿重读已在上下文的文件
- 评估纪律：策略评估核心指标 = median(forward_return) + 首次穿越率（win_rate 废弃：基率复读无增量）；任何「好/坏」判断必须带基线对照（随机日基线 / 池子基线率），孤立数字不下结论。

## Agent Team

当用户说「agent team」「团队」「teammates」时，spawn 任何 teammate 之前**必须**先调 `agent-team` skill——teammate 通信要求、原问题持久化、文档归档、完成汇报的约定全在里面。

## 研究副产品登记

研究中顺手发现的、不属于本轮主假设但也过了及格线的东西（变量 / 方向反了的闸 / 错的基线）必须登记到 `docs/feature_candidates.md`。**做研究时开工前先读** `.claude/rules/feature-candidates-capture.md`（及格线怎么定、每条必带哪些字段）。派研究型 subagent / teammate 时，把这句原样写进它的 prompt：

> 开工前先读 `.claude/rules/feature-candidates-capture.md`，研究中顺手发现、也过了及格线的副产品按它登记到 `docs/feature_candidates.md`。

## 后台 agent

> 后台 agent = Claude Code 的 background session：由 supervisor 托管、不绑终端的独立完整会话，经 agent view（`claude agents`）、`/bg`、`claude --bg` 或 `←` 创建。与 agent team、subagent 是不同机制。

**后台 agent 交付约定**：**前提——仅当后台 agent 为本任务创建了独立 worktree 时才按此交付**；未创建 worktree（如纯研究/只读任务、或直接在当前 worktree 内工作）则不走此流程。适用时，完成任务后统一如此交付——① 在该 worktree 分支 `commit`；② `push` 该分支到 `origin`；③ 停下并只报告分支名，任务到此为止。**禁止开 PR**：不得用任何方式（`gh` / GitHub API / `curl` 等）创建 PR，合并一律由我手动完成。派后台 agent 时把本约定原样写进其 prompt（后台 agent 在隔离上下文运行、未必读得到本文件）。

**修标注工具的运行例外**：`annotation-fix` 起的修的运行把修的分支推到 `origin`、不开 PR，之后不由我手动合：下一轮开头 annotation-round 把改动说给我，我回「好」后由会话合进工作分支（单条可以不要、生效后能单条撤回）。禁止开 PR 照旧。

**实施票走自己的合并规则**：执行 `.scratch/<effort>-implementation/issues/` 下的实施票时（`/parallel-tickets` 派出的执行者、手动执行的会话都算），交付照 `docs/agents/implementation-tickets.md`「Execution in linked worktrees」和 parallel-tickets 的 `references/ticket-agent.md`：审查通过后由执行者用 `--no-ff` 把票分支合回调度分支（主目录当前检出的工作分支，如 `annotation-path2`）并写完成记录，这一步取代「后台 agent 交付约定」的「推送分支、报分支名、等我合并」。调度分支合进 `master` 仍由我手动完成；禁止开 PR 同样适用。


## 创作 skill

写或改 skill（含本仓库 `.claude/skills/` 下的项目 skill）之前，先读 `~/.claude/skills/CONVENTIONS.md`「写 skill 的通用规矩」：description 的触发词只取我会自然说出口的词、功能扩展后回头改 description；运行时只对我暴露业务层。

## 修改 CLAUDE.md 时的动态化建议

用户要求往 CLAUDE.md 增改内容时，先按三问给出常驻/按需的建议再动手：**读者是谁**（后台 session 只读 CLAUDE.md、没人替它调 skill）、**场景开始的信号是什么**（文件路径→rules `paths:`／用户口径词→skill／事件→hook／都没有→常驻）、**到位时机来不来得及**（rules 在 Read、Write、Edit 或命令行读单个文件时注入；新建文件要写完才到）。只有**长且少用**的内容值得迁；省 token 多半≈0（按提示缓存推断，文档没写），真收益是到位时机与按 agent 数倍乘。判据与实测边界见 `~/.claude/skills/env-note-keeper/notes/claude-md-dynamic-loading.md`。

## 计划必须自包含

计划文件**必须自包含**——一个没有本次对话上下文的全新 session 光读这个文件就能实施完。

三条可自查的硬要求：

- **不出现指代对话的词**——「刚才说的」「上面那个方案」「按我们讨论的」一律就地展开成正文。
- **需求、约束、已排除的方案连同理由都写进正文**，不靠「用户在对话里说过」。别写「去看某某文件就知道了」，要么把关键事实抄进来，要么给出能 grep 的定位。
- **项目内路径一律相对 repo root**（如 `path2/dag/_solve.py`），禁止硬编码 `/home/yu/PycharmProjects/Trade_Strategy-*/...`——绝对路径会指向源 worktree 造成跨 worktree 污染。计划顶部显式写一句「本 plan 中所有项目内路径均相对 repo root」。**例外**：与 worktree 无关的系统路径（`~/.claude/...`、`/tmp/claude-*/scratchpad`、外部工具、系统级配置）保持绝对反而更清晰。

**研究成果：plan 可以用，实施产出不能沾。** `docs/research/` 是临时目录：实施完成前一直保留，实施完成后随时可能被删。所以两边待遇不同：

- **plan 里可以直接引用研究成果**，按「文件名 + 章节标题」指向即可——这就算上面第二条说的「能 grep 的定位」，不必把内容抄进正文。
- **实施产出只承载结论本身，与研究目录彻底脱钩**：按 plan 写出的代码、测试、注释 / docstring、skill 与文档，一律不 import、执行、读取或引用 `docs/research/`，也不写研究内部的实验编号和出处标注。算法照 plan 写明的公式从头实现，golden 数字直接写进测试，需要对照研究数据的一次性核对脚本放 scratchpad、不入库。收尾自查：全量里的 `tests/test_no_research_refs.py` 扫代码、测试、脚本、配置与 `.claude/`，出现研究目录的路径就失败；`docs/` 下新写的文档不在它范围里，仍在改动文件里 grep `docs/research`，结果必须为空。

## Agent skills

### Issue tracker

本地 Markdown：规格与票以文件形式放在 `.scratch/` 下，不用 GitHub Issues。使用 wayfinder、to-spec、to-tickets、implement（含各自适配版）或任何其他读写本地票的流程之前，必须先读 `docs/agents/issue-tracker.md`，并按其入口读取对应专项规范。

### Triage labels

沿用五个默认角色名，本地票里记在 `Status:` 行。See `docs/agents/triage-labels.md`.

### Domain docs

multi-context：根目录 `GLOSSARY-MAP.md` → `path2/GLOSSARY.md` + `path2_web/GLOSSARY.md`；`docs/adr/` 由 `/grill-with-docs` 懒创建，尚不存在时静默跳过。See `docs/agents/domain.md`.
