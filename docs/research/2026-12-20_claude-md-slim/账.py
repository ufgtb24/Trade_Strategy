"""项目 CLAUDE.md 瘦身的片段账:按行号(基准提交 49a121a3)换文字,算省字,吐出改后全文。"""
import re
from pathlib import Path
R = Path(__file__).resolve().parents[3]; L = (R/'CLAUDE.md').read_text(encoding='utf8').split('\n')
n = lambda s: len(re.sub(r'\s', '', s))
E = []  # (起, 止, 换成, 哪一块)
def e(a, b, new, tag): E.append((a, b, new, tag))
e(3,3,"> **项目主线 = path2**（独立多级事件表达框架）。`BreakoutStrategy/` 是其前身突破选股流水线，日常不动；代码地图见 `.claude/breakout_strategy_map.md`（按需加载）。","开头与代码地图重复")
e(46,48,"> path2 把「股票走势」建模为多级不可变事件 + DAG 约束求解。\n> 主链路：`参数 + K 线 → build_pattern → analyze（跑 detector 产流 → 求解约束图 → 物化 hit）→ AnalysisResult → web 投影与渲染`","开头与代码地图重复")
e(21,27,"""- **当我说「白话解释 / 通俗解释」**：不打比方，用语言把机制本身讲清楚。动笔前先 grep 词表，别靠记忆。一个词能不能用，看它从哪来，不猜我懂不懂：
  - **词表定过的词** → 优先用，并带上 `path2/GLOSSARY.md:行号`，不换成自造的说法。我几周不用就忘，出处要点一下就能跳。
  - **某个 skill 的内部词** → 不出现；在 skill 之外讲它的结果时，沿用它输出里的说法。
  - **项目外的统计、文献概念** → 不出现名字，只讲它在这件事里起什么作用（说法照 `write-user-doc` 的「统计概念的说法」表）。只有这类允许打比方；我说「我是小白」时，放宽的也只是这类。
  - 没定义过的行话、函数名、行号、内部字段名一律不出现，也不换成临时造的词。""","白话解释")
e(31,38,"""- **查词**：根目录 `GLOSSARY-MAP.md` 指向 `path2/GLOSSARY.md`（框架与走势）和 `path2_web/GLOSSARY.md`（界面）；用 `grep -n '词'` 定位后只读那一段，别整读。词表是我定的文件：实施票改了它们，照 parallel-tickets 执行约定在完成记录里写「未安排人审：」行。
- **起名、写词条、写界面固定文字或数据字段之前**：先读 `GLOSSARY-MAP.md`「命名规则」与「写词条」。
- **跑 `/grill-with-docs` 时**：开场整读两份词表；之后每轮回讲需求都用词表的词，并点出我的说法对应哪个规范词（「你说的『回踩里能买的那段』，词表里叫企稳段」）。
- **普通会话里碰到这三种情况，提示一句「要不要进词表」，别直接改文件**：我给东西起名或改名；我纠正你的用词；你要用一个词表里没有的词指代本项目特有的东西。通用编程概念不收。
- **代码地图**（下一节）是唯一的系统概览，由 `update-ai-context` skill 维护。""","词表怎么用")
e(40,41,None,"write-user-doc 那句（它自己的描述已写）")
e(68,68,"一个子包 = 一个 pattern 的完整声明（`dag_spec.py` 拓扑与 where + `params.py` / `params.yaml` 参数），与 `path2/` 顶层平级，不做求解。只为这一个走势服务的 detector 放自己包里（如 `new_step/plateau.py`），走势无关的才进 `path2/atoms/`。现役 app：`bottom_burst`（主线）、`new_step`（照标注在做）、`bb_v1`（另一代回踩实现）、`bo_only`（参照系）。","说错的：app 一节")
e(76,76,"- 边界红线：后端是**纯投影层**，只把 path2 的只读数据结构转成 JSON，不含走势语义、不做二次判定。标注、反馈状态、切法核对、找图这几块只做存取，以及日期、K 线、名字的比对，只报事实；怎么比写在 `path2_web/annotation/` 各模块开头。前端是**类型无关渲染器**，按 node 分轨、按 where 分列，不为任何具体事件类型写分支。","后端边界的细则")
e(80,82,"""- `datasets/` — 美股历史数据（Pickle），所有 worktree 共用主目录这一份（软链，不另建）。现在只有 `pkls_until_20251231/`（截到训练段末日的副本，网页读它）；完整行情 `pkls/` 没有，指向它的扫描、下载脚本与配置跑不了，读它的测试缺文件时跳过。
- `annotations/` — 用户的看图标注，git 忽略，pc 与 upc 用 Syncthing 同步，worktree 里是软链。不改、不删、不自己解析：读只经 `path2_web/annotation/store.py` 的 `read_annotations`；写只有 annotation-round 代写定义那一种，照它的红线 4。
- `scripts/path2/` — 核心入口：`run_path2_web.py` 起前后端、`path2_eval_scan.py` 评估、`scan-top-miss.py` 漏检扫描。""","数据与标注目录")
e(86,92,"""- 测试：Python 用 pytest（`tests/`），前端单元测试用 vitest、类型检查用 vue-tsc（都在 `path2_web_ui/`）。
  - **全量**：`python3 ~/.claude/skills/test-suite/scripts/run_suite.py run`（约 1 分钟，类型检查也在里面）；没装这个 skill 就照 `.test-suite` 里的 `serial-command` 跑。
  - **单个文件**：在仓库根目录 `uv run pytest <文件>`。前端在 `path2_web_ui/` 里 `VITE_API_BASE=http://127.0.0.1:9 npx vitest run <文件>`：请求打到空端口，碰不到本机开着的后端（它有写标注、删扫描的接口）。
  - **页面测试**（`path2_web_ui/e2e/`）：单开在 `.test-suite-e2e`，不进全量。写或跑之前先读 `~/.claude/skills/test-suite/references/页面测试.md`。开发中只跑自己在改的：`sh path2_web_ui/e2e/runSpec.sh <文件名>`；合回前跑一次按改动挑出的：`python3 ~/.claude/skills/test-suite/scripts/select_tests.py --manifest .test-suite-e2e --run`（改 `path2_web/` 或前端公共文件会挑中全部，5～10 分钟）。通过的结果目录会自动删，截图要当验收证据时，跑之前加 `PATH2_E2E_KEEP=1`。
- **看页面**：`sh path2_web_ui/e2e/look/look.sh [步骤...]`（步骤写法见它开头）起一套隔离的前后端、拍整页图，不碰我开着的页面和真标注。想看页面就用它，不手写临时测试。改了页面的，合回前整页看一次，测试目标以外的问题也记下；字或布局变了的，把截图交给 `first-reader` 读（只给图和「用户什么时候看到」），读错的改掉。图不提交，当验收证据的存进 `evidence/<NN>/`。""","测试与看页面")
e(99,99,"- **运行环境**：各 worktree 在自己根目录运行 `uv sync` 建 `.venv`，不借主目录的：那里装的是主目录的代码，在 worktree 里跑子目录下的脚本会悄悄导入它。","worktree 两条")
e(101,101,None,"worktree 两条")
e(115,118,None,"研究副产品登记（并进编码规范一句）")
e(109,109,L[108]+"\n- 做研究开工前先读 `.claude/rules/feature-candidates-capture.md`：顺手发现、也过了及格线的东西要登记到 `docs/feature_candidates.md`。","研究副产品登记（并进编码规范一句）")
e(119,125,"""## 交付

- **后台会话为本任务自己开了 worktree 的**（`claude agents`、`/bg`、`claude --bg` 起的）：做完提交、推送该分支到 `origin`、报分支名就停。没开 worktree 的不走这条。
- **实施票**（`.scratch/<effort>-implementation/issues/` 下的）：审查通过后由执行者用 `--no-ff` 合回调度分支（主目录当前检出的工作分支）并写完成记录，照 `docs/agents/implementation-tickets.md`「Execution in linked worktrees」和 parallel-tickets 的 `references/ticket-agent.md`。
- **都不开 PR**（`gh`、API、`curl` 都不行）。后台会话推上去的分支、调度分支合进 `master`，都由我手动合。""","后台 agent 交付")
e(131,141,"""## 写计划

写计划文件、决定拆不拆计划之前，先读 `docs/agents/plans.md`（计划必须自包含，默认不拆）。""","写计划（挪走）")
e(155,155,"词表在哪见根目录 `GLOSSARY-MAP.md`，怎么用见 `docs/agents/domain.md`。","Domain docs")
out, i, tags = [], 1, {}
for a,b,new,tag in sorted(E): 
    assert a >= i, (a,b); out += L[i-1:a-1]; old='\n'.join(L[a-1:b]); 
    if new is not None: out += new.split('\n')
    d = tags.setdefault(tag,[0,0]); d[0]+=n(old); d[1]+=n(new or ''); i=b+1
out += L[i-1:]
txt='\n'.join(out); (Path(__file__).parent/'改后.md').write_text(txt,encoding='utf8')
for t,(o,w) in sorted(tags.items(), key=lambda x:x[1][1]-x[1][0]): print(f"{o:5d} → {w:5d}  省 {o-w:5d}  {t}")
print('合计', n('\n'.join(L)), '→', n(txt))
