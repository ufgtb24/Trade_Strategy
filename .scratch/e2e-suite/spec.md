# 页面测试（e2e）不碰用户的工具、进 test-suite、按实测提速

Status: ready-for-agent（方向由用户 2026-12-11 在调度会话 trade-strategy-5f 的对话里定下，见「目的」；用户不读规格和票的全文，写完直接用）

本文件中所有项目内路径均相对 repo root。

## 目的

用户嫌实施票的测试阶段慢。现在每张票通常跑三四轮页面测试（`path2_web_ui/e2e/` 下的 Playwright 测试）：开工前在旧代码上留底、做完后、审查修改后，有时再补一轮；跑哪些由执行者手挑，一律 `--workers=1`（单进程）。上一批一轮 56 例约 4.5 分钟。

用户 2026-12-11 定的方向：

1. 给 e2e 单开一份 test-suite 清单（`~/.claude/skills/test-suite`，`run_suite.py` 与 `select_tests.py` 都支持 `--manifest`），**不并进合回前的全量**（全量约 45 秒）。票内按改动自动挑相关 e2e，合回前在合进调度分支最新代码之后再跑一次挑出的；用已知失败登记代替开工前留底那一轮；**不设整批收尾的全跑**，要全跑时手动一条命令。要真扫描结果的 spec 单独标出、不自动跑。
   - 同日后来改定的两处：原定「整批票结束时由调度会话把 e2e 全跑一遍」，用户认为一批只改一个文件也要全跑一遍是小题大做，改成合回前跑挑出的。票 02 量出全跑约 3 分钟后，写规格的会话建议并进合回前的全量（每次合回都全测，不用担心挑漏）；用户认为页面测试是时间上奢侈的测试，选分开。代价：挑漏的没有自动兜底。
2. 前端端口每次运行自动选空闲的，不再复用别人的前端；用系统 Chrome 的配置进库。
3. 提速先实测时间花在哪（起后端、长场景、文件内串行等），再定怎么优化；目标数字不让用户定，待实测。

本规格把 1、2 落成四张票，3 的优化等实测数字出来再写票：

| 票 | 做什么 | 前置 |
| --- | --- | --- |
| 01 | 隔离：e2e 不再碰用户开着的前端和后端，系统 Chrome 配置进库 | 无 |
| 02 | 清点：在隔离好的环境里全跑一遍，记下每条的结果、用时和时间花在哪 | 01 |
| 03 | e2e 清单：单开的 test-suite 清单、按改动挑、已知失败登记，执行者说明改成照清单跑 | 02 |
| 04 | 默认不跑的 10 个文件改成自带小扫描，进默认跑和清单 | 03 |
| 05 | 修掉 annotate-rally-random 的两例旧失败（读 git status 超出缓冲区；切回 scan 档时扫描列表的滚动位置往回缩），删掉票 03 的临时登记 | 03 |
| 06 | 副图族底线的悬停摘要按屏幕位置翻转，图靠下时不再超出屏幕底边；页面测试加一例（问题 Q02，用户 2026-12-11 选 A） | 04 |
| 07 | 页面测试的后端盯梢收窄到接口层：引擎、app（`mapping.yaml` 除外）、其余配置与 Python 依赖交给 pytest | 04 |
| （不写） | 提速：票 02 出数后判定不值得单开，见「四」 | 02 |

## 现状（2026-12-11 查到的）

### 规模

`npx playwright test --list` 报 56 个 spec 文件、229 例（`.scratch/feature-edit-complete` 票 02 合回后）。其中 22 个文件内部串行（`test.describe.configure({ mode: 'serial' })`）。Playwright 默认按文件多进程并行，但执行者一直用 `--workers=1`。

### 端口与后端

- `path2_web_ui/e2e/ports.ts` 读 `configs/path2_web.yaml` 的 `frontend_port`、`backend_port`（现为 5171、8001），这就是用户平时开着的标注工具的端口。导出的 `apiBase` 既交给前端开发服务（`VITE_API_BASE`），也被测试代码直接 `fetch`。
- `path2_web_ui/playwright.config.ts` 的 `webServer` 在 `frontendPort` 上起 `npm run dev`，并且 `reuseExistingServer: true`：用户的工具开着、或另一个 worktree 先占了这个端口时，测试会直接用那个前端，跑的是别人的代码。
- 用了 `e2e/annotateHelpers.ts` 的 `startBackend` + `routeTo` 的 spec 是安全的：每组测试起一个临时后端（`e2e/annotationBackend.py`，标注目录在系统临时目录、机器名 `e2e`、扫描输出也在临时目录、配置只在内存里覆盖不落盘），随机空闲端口（`freePort`），页面发往 `apiBase` 的请求经 `page.route` 转给它，转之前核对机器名。
- **不安全的有 16 个文件，外加 `columns.spec.ts` 的一例**：它们不经 `routeTo`，页面请求和测试里的 `fetch` 直接打到 `apiBase`（用户的后端；三个文件的注释里还写着已过时的 `localhost:8000`）。其中不少会写：建扫描、删扫描、改配置。逐个分类见下。
- 后端的跨域设置是 `allow_origins=["*"]`（`path2_web/app.py`），前端换随机端口不受影响。
- 后端有写仓库内文件的接口：保存具名参数文件写到 `path2_apps/<app>/` 下（`path2_web/api.py` 的 params 文件接口）。临时后端也会照写，所以「跑完不留痕」要用 `git status` 核对。

#### 不经 routeTo 的 spec

（2026-12-11 只读代码分类，没有运行；带「推断」的是从代码推出、没实测的。）

**A. 自带扫描（3 个文件）**：各自现扫一个带时间戳名字的小扫描（`e2e/smallScan.ts`：`new_step`、RGTI 与 CRNC 两只、2024-01-01～2025-06-30），用完删掉。对任何读训练段副本的后端都能跑。
`fold-rows`、`hit-event-disambig`、`sidebar-chart-focus`。

**C. 拿扫描历史的第一条、种子扫描小（3 个文件，加 `columns.spec.ts` 第 428 行那一例）**：历史为空时经接口扫一次 `bo_only`、`^AA`（几十只股票），不空就直接开第一条；`miss-detection-walkthrough` 不扫，自己生成一份夹具扫描。
`annotate-open-by-symbol`、`annotate-rally-random`、`miss-detection-walkthrough`。
- 主目录 `outputs/path2_web/scans/` 现有的 3 份扫描都没有 `data_until` 字段，打开会被数据墙拒绝（推断）；历史又不空，所以不会现扫——在用户的后端上这几个多半跑不通（`columns.spec.ts` 那一例在票 `.scratch/feature-edit-complete` 02 的执行中报连不上，见它的完成记录）。
- `miss-detection-walkthrough` 的准备步骤（`e2e/fixtures/build_miss_detection_fixture.py`）直接往仓库的 `outputs/path2_web/scans/` 写一份 `29991231T235959.json`、不删；它在历史里会排第一，挡住别的「拿第一条」的 spec（推断）。
- `annotate-rally-random` 先要整池算一遍大涨段（新起的后端首次约半分钟）；第 3 例核对整个仓库的 `git status --ignored` 没变，和同时在写 `outputs/` 的 spec 会互相干扰。

**D. 拿扫描历史的第一条、种子是整池扫描（4 个文件）**：历史为空时在界面上打开扫描对话框、全选 pattern、点「开始扫描」，扫描范围取配置的默认值，即训练段副本全部 5768 只股票、全部 pattern。
`dev-ui-replication`、`flow`、`symbol-search`、`scan-dialog`。
- 在自己的临时后端上历史永远是空的，所以每次都要整池扫一遍，很重。
- `scan-dialog` 本身测的就是扫描对话框：五例里四例各发起整池扫描；第 3 例删最新的两份扫描、第 4 例删打开的那份。打在用户的后端上就是删用户的扫描。
- `flow`、`scan-dialog` 找的下拉文字「底部反转突破爆发」在前端源码里已经没有，`flow` 期望的 5 个 node 也与现状不符（推断：它们已过时）。
- 用户原来点名不自动跑的三个里，`dev-ui-replication`、`scan-dialog` 在这一类（`subchart-band-zoom` 在 B 类）。

**B. 要历史扫描（6 个文件）**：写死了一份扫描的时间戳和股票 BTMWW、pattern `bottom_burst`。
`kline-ctrl-wheel-right-anchor`（`2026-06-30 17:52:56`）、`shift-pair-feedback`（`2026-07-11 15:39:23`）、`subchart-band-zoom`、`subchart-scroll-drag`、`subchart-tooltip-crosshair`（都是 `2026-06-30 17:52:56`）、`subchart-blankclick-yaxis`（`2026-06-29 10:02:19`，头注释要求单进程）。
- 这几份扫描文件在本机任何地方都已不存在，所以这 6 个文件（31 例）现在在哪里都跑不了，手动也不行。

**都会改用户的配置**：B 类和 D 类里在界面上切到 `bottom_burst` 或点「开始扫描」的，会经 `PUT /config` 改写 `configs/path2_web.yaml`（`last_selected_pattern`、扫描参数）。用户的后端会把它落盘；临时后端用 `config_override`，不落盘。

### 执行者现在的变通做法

- 每张票在自己的 worktree 里把 `configs/path2_web.yaml` 的端口临时改成别的（`git update-index --skip-worktree`，合回前改回）。
- 本机没有 Playwright 自带的 chromium（`~/.cache/ms-playwright` 里没有），有系统 Chrome（`/usr/bin/google-chrome`）。每张票各写一份不入库的临时配置，加 `use.channel: 'chrome'`、`reuseExistingServer: false`、`outputDir` 放暂存目录。`headless: true`，看不到窗口。
- 有一张票在假后端端口上手动起 `annotationBackend.py`，再用 `curl` 发一次小扫描当种子，让不经 `routeTo` 的 spec 也打在临时后端上。
- 不经 `routeTo`、又会写用户后端的例子，执行者用 `--grep-invert` 排掉不跑。

### test-suite 能不能装 e2e（2026-12-11 用暂存目录里的探针清单试过）

- 只有命令单元（`command`）、没有一个 Python 测试的清单可以用：`collect` 报 `match=true`，`run --only cmd:x` 正常跑、按退出码判。注意 `--manifest` 要写在子命令前面。
- `select_tests.py --manifest <清单>` 按命令单元盯着的路径挑：改动落在盯着的路径下就挑中那个单元。
- 命令单元整条命令算一个用例：已知失败只能按单元（一个 spec 文件）登记，登记了就盖住这个文件里所有用例的新失败。
- 现有清单 `.test-suite` 的 `wrap`（每个文件 4G、不许换页）、`timeout 20`（分钟）是按 pytest 文件定的，e2e 的值要按实测定。
- 截图基线：`e2e/dev-ui-replication.spec.ts-snapshots/` 下三张 `*-linux.png`，是在别的浏览器配置下拍的；换系统 Chrome、以及上一批把禁用按钮改成灰字白底之后，可能要重拍。

## 一、隔离（票 01）

**I1 前端自己起、端口自选。** 每次 `playwright test` 自选一个空闲端口起本 worktree 的前端开发服务，不复用任何已经开着的前端。端口在主进程里定一次，经环境变量传给各 worker（配置文件和 `ports.ts` 会在每个 worker 里重新求值，各自选会选出不同的端口）。
- 防的是：跑到别的 worktree 或用户工具里的代码上，测试结果不代表本票的代码。

**I2 测试默认碰不到用户的后端。** e2e 不再读 `configs/path2_web.yaml` 的端口。前端的 `VITE_API_BASE` 默认指向一个没有服务的地址（同前端单测的 `http://127.0.0.1:9`），没被转走的请求直接失败，而不是落到谁的后端上。要后端的 spec 一律自己起临时后端（`startBackend` + `routeTo`，各文件各起一个，互不共享状态），测试代码里直接发给后端的请求也发给它。
- 防的是：e2e 在用户真在用的后端上建扫描、删扫描、写标注、改配置。原来只有用 `routeTo` 的 spec 有保护，上面 A～D 四类没有。
- 各文件各起一个而不是整次运行共用一个：C 类「拿第一条」、`miss-detection-walkthrough` 往历史里塞夹具、`annotate-rally-random` 核对仓库状态，共用一个后端就会互相干扰。这是写规格时选的起点，执行中有更好的做法可以换，在完成记录里写明换了什么、为什么。
- A、C、D 三类都改成在自己的临时后端上跑（历史是空的，它们会自己现扫；`miss-detection-walkthrough` 的夹具写进它那个临时后端的扫描目录），这样手动跑它们也碰不到用户的后端。改完仍不过的（例如 D 类里已过时的）不在本节修。

**I3 B 类与 D 类单独标出、默认不跑。** 用 Playwright 的标签（或等价办法）标出来，默认的 `playwright test` 不跑它们，显式打开才跑。B 类写死的扫描文件已经不存在；D 类每次要整池扫描。票 01 先打标签；之后由票 04 改成自带小扫描、去掉标签（见「五」）。
- 防的是：自动跑必然失败或白占几分钟整池扫描，或者为了让它们过去又连回用户的后端。用户原来定的是「要真扫描结果的 spec 单独标出、不自动跑」，点名的三个都在 B、D 两类里。
- 默认跑的就是：原来就用 `routeTo` 的、A 类、C 类（含 `columns.spec.ts` 那一例）。

**I4 系统 Chrome 配置进库。** `playwright.config.ts` 用 `channel: 'chrome'`，不再要各票写临时配置。

**I5 同时跑互不干扰。** 两个 worktree 同时跑、同一 worktree 里两条 `playwright test` 同时跑，输出目录（`outputDir`、报告）各用各的，不互相清掉。

**I6 跑完不留痕。** 跑完后 `git status` 与跑之前一样（含 `path2_apps/` 和 `configs/`），`annotations/` 和用户的 `outputs/` 没有被读写之外的改动，临时目录删掉。

验收里要能看出 I1、I2：例如核对前端进程的工作目录是本 worktree；在一个把 `configs/path2_web.yaml` 端口指向记录用桩的环境里跑，桩收到的请求数为 0。

## 二、清点（票 02）

在票 01 之后的代码上，把默认会跑的 spec（不含 B、D 类）全跑一遍，留下以后提速和登记已知失败要用的数字：

- 每例的结果与用时（Playwright 的 JSON 报告），每个文件的用时。
- 至少两种跑法：单进程（与过去的用时可比），和 Playwright 默认的多进程；多进程至少跑两遍，找出时好时坏的。
- 时间花在哪：起临时后端、前端开发服务冷启动与首次加载、最长的用例、文件内串行把整个文件拖成一条线的程度；每个 worker 的内存峰值（Chrome 加临时后端）。
- 没过的逐条判明：旧的（以后登记已知失败）还是票 01 带来的（票 01 的毛病，另开票或问题去修）。新旧按单进程那一遍判：过去一直单进程跑，只在多进程下失败的不算旧的，单独列出，留给清单定同时跑几个和提速票。票 01 不改产品代码，只看失败是不是它改测试框架或改那个 spec 带来的；旧失败各写一句原因（夹具过期、真毛病、时好时坏）。
- 结论里给出：e2e 清单用什么粒度（每个 spec 文件一个单元，还是更粗），初始的内存上限、时限、同时跑几个；以及提速票的候选，每条带预计省多少。

本票不修测试、不改产品代码。

## 三、e2e 清单（票 03）

**C1 单开清单。** 仓库根目录新建 `.test-suite-e2e`，照 test-suite 的清单格式；不并进 `.test-suite`。
- 跑全部：`python3 ~/.claude/skills/test-suite/scripts/run_suite.py --manifest .test-suite-e2e run`；
- 挑相关：`python3 ~/.claude/skills/test-suite/scripts/select_tests.py --manifest .test-suite-e2e [--run]`。
- 默认不跑的 B、D 类不进自动跑的单元，在清单里用注释列出、写明为什么不跑（票 04 改完后由它挪进自动跑的单元）。

**C2 按改动挑。** 每个单元写明它盯着的路径（前端源码、后端 `path2_web/`、`e2e/` 里它用的辅助文件）。按测试查的行为挑（照 test-suite「慢清单」那一条）：spec 检查的界面行为依赖的代码都盯上，没有整批收尾的全跑兜底，不为省时间故意挑窄；只在启动时顺带载入、由主全量测着的代码不盯。盯着的路径不靠人记：有一条进全量（`.test-suite`）的检查保证清单与代码同步——每个 spec 文件恰好在清单里出现一次（自动跑的单元或不跑的注释）、清单里提到的路径都存在；路径怎么得出（由脚本从代码推出，还是手写）执行者定，选脚本推出时检查就比对脚本输出。
- 票 03 合回后用户改定（2026-12-11）：后端只盯会直接影响界面行为的部分，即接口层 `path2_web/`、网页配置 `configs/path2_web.yaml`、各 app 的 `mapping.yaml`（接口层直接读）；引擎 `path2/`、app 的其余文件、其余配置与 Python 依赖不盯，交给 pytest（票 07）。理由：页面测试查的是界面怎么反应，不查扫描结果对不对；引擎、app 改坏到后端起不来，pytest 全量多半先报；标准化之前这类改动本来就不跑页面测试，收窄后不比以前差。代价：种子扫描用到的 app（`new_step`、`bo_only`、`bottom_burst`）改到种子没了命中，要等下一张碰界面的票或手动全跑才报，报错会写明是种子的事。

**C3 已知失败代替留底。** 票 02 判明的旧失败照 test-suite 的「已知失败」登记进 `.test-suite-e2e`。登记粒度由票 02 的结论定：如果只能按整个 spec 文件登记、而某个文件里只有少数几例旧失败，登记会盖住这个文件其余用例的新失败——这种情况要先停下来问用户（要按用例登记得改用户级的 test-suite skill，不在本仓库）。票 02 判明这种情况只出在 `annotate-rally-random.spec.ts` 一个文件；用户 2026-12-11 选了修掉（票 05，问题 `.scratch/e2e-suite/questions/Q01-rally-partial-known.md`）。票 03 先按整个文件登记，原因写明由票 05 删掉。

**C4 执行者照清单跑，规矩只写进 `CLAUDE.md`，照 test-suite 的接入流程写。** 用户 2026-12-11 定：页面测试和 pytest 的规则从同一个入口建，用户调 test-suite 就能完成全部设置。test-suite skill 已补「慢清单」一节、「接入项目」里判断慢测试单开的一步和项目说明模板里慢清单那一条（`~/.claude` 提交 d040253）。
- 票 03 以票 02 的清点当盘点结果，照 test-suite「接入项目」第 3～5 步收尾：起草清单与项目说明的改动、写入、验证。
- 只改 `CLAUDE.md`「开发环境」的测试一条：照模板加慢清单那一条（全跑手动；单个文件的跑法），再补本项目的事实：开工前不留底（旧失败已登记）、合回时代码又变了照全量的规矩重跑挑出的。
- 票 03 合回后用户改定（2026-12-11）：照实挑的结果是改后端、引擎、app、配置或依赖就挑中全部 46 个（约 4.5 分钟），开发中、审阅修完、合回前各跑一遍就是三遍。改成开发中、审阅修完只跑自己正在写或改的那几个，挑出的那一批只在合回前跑一次；`CLAUDE.md` 与 test-suite 慢清单的模板一起改了。
- 不写进 `docs/agents/implementation-tickets.md` 的项目扩展节：官方 `implement` 的会话会加载 `CLAUDE.md`，parallel-tickets 派出的执行者开工先读它，票务约定合回那一步本来就写着照项目的测试清单与项目说明跑，所以 parallel-tickets 与票务约定都不用改。

## 四、提速（票 02 完成后再写票）

票 02 出数之后，由写本规格的会话照它的结论写提速票，编号取届时的下一个；目标数字不让用户定。已知的候选（都待实测）：多进程（过去一直单进程）、各 spec 共用临时后端而不是每组起一个、前端开发服务热身、清单单元的粒度、最长的用例、文件内串行。

**票 02 的结论（2026-12-11，`.scratch/e2e-suite/evidence/02/inventory.md` 第四节）：不另开提速票。** 全跑一遍单进程 12.8 分钟，多进程约 3.5 分钟；照清单按历史最长先跑、7 路，推算约 3 分钟。并行由清单的 `jobs` 直接得到，最长文件先跑由 run_suite 按历史自动排；其余候选每遍只省几秒（修 `annotate-rally-random` 的旧失败、起后端的等待间隔、最长的那一例），各文件共用临时后端要放弃票 01 的隔离，都不值得单开一张票。

## 五、B、D 类改成自带小扫描（票 04）

**用户的决定**（2026-12-11）：B、D 两类 10 个文件改成自己先扫一两只股票再开图，改完进自动跑。写规格的会话问的是「另开一张票把它们改成自己先扫一两只股票再开图，改完进自动跑；另两条路是删掉，或留着不跑」，用户答「好」。这改了方向 1 里「要真扫描结果的 spec 单独标出、不自动跑」：原来的前提是它们手动还能跑，现在 B 类写死的扫描已不存在、哪里都跑不了，D 类每次要整池扫描。

**F1 种子扫描小。** 每个文件在自己的临时后端上经接口现扫少数几只股票（几只到十几只），不在界面上发起整池扫描。B 类要的是 `bottom_burst` 的命中（原来写死 BTMWW 与某份扫描）：挑股票时以「这几只里有满足本文件需要的命中」为准，命中没有时测试报清楚「种子扫描没有命中，要换股票」，不要以别的莫名其妙的方式失败。
- 防的是：每次整池扫描几分钟；`bottom_burst` 以后被改、写死的那只股票没了命中时，看不出是测试的种子坏了还是界面坏了。

**F2 `scan-dialog` 仍测扫描对话框。** 它测的就是在界面上发起扫描、取消、删扫描，这些照旧在界面上做，只是在对话框里把范围填小（股票代码的筛选）。

**F3 过时的断言按现状改，像真毛病的先问。** `flow`、`scan-dialog` 找的「底部反转突破爆发」、`flow` 期望的 5 个 node 等，和现在的界面、app 对不上：如果是界面或 app 有意改过（能在提交历史或现有代码说明里找到依据），断言改成现状；找不到依据、看起来像界面坏了的，不改断言，写成问题问用户。

**F4 去掉标签、进清单。** 改完的文件去掉 `@history-scan`、`@full-scan`，进默认跑；在 `.test-suite-e2e` 里从不跑的注释挪成自动跑的单元（盯着的路径照票 03 的做法）。改不通的个别用例照 test-suite「已知失败」登记并写明原因，或照 F3 提问。`dev-ui-replication` 的截图基线在它跑通后重拍。

## 规格外的配套改动（不在本仓库）

- 需要按用例登记已知失败时（见 C3），改用户级 test-suite skill 同样在 `~/.claude` 仓库，先问用户。

## 各票共用的执行边界

- 不碰真标注目录 `annotations/`；页面上的写操作只在临时后端加临时标注目录上做。
- 不碰用户开着的标注工具（`configs/path2_web.yaml` 的端口上的前后端）：不连、不关、不重启。
- 代理红线：要换网络出口、切 Clash 节点、改代理配置时只能停下告诉用户。
- 关进程只按自己记下的进程号，不按名字关。
- 做完的 `.scratch` effort 只是当时的记录，不当规矩、不改（`docs/agents/issue-tracker.md`「Artifact boundaries」）。
- 重的 e2e 跑之前确认没有别的票在同一台机器上跑全量或 e2e（抢 CPU 会让用时数字失真，票 02 尤其要注意）。
