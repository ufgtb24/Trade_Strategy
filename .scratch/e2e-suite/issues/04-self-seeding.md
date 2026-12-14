# 默认不跑的 10 个页面测试改成自带小扫描，进默认跑和清单

Status: ready-for-agent
Progress: done
Blocked by: 03
Claimed: 2026-12-11 parallel-tickets ticket-04 @ worktree impl/04-self-seeding

本文件中所有项目内路径均相对 repo root。

## Purpose

副图缩放、拖动、悬停十字线、K 线滚轮、按 Shift 配对反馈、扫描对话框这些图上和界面上的交互，重新有页面测试测着：改到相关代码时自动挑中。

## Source

- spec `.scratch/e2e-suite/spec.md`：「现状」里 B 类、D 类的分类；「一、隔离」I2、I3；「三、e2e 清单」C1、C2（清单与同步检查）；「五、B、D 类改成自带小扫描」F1～F4（用户 2026-12-11 的决定）；「各票共用的执行边界」。
- 票 01 的完成记录：标签 `@history-scan`、`@full-scan`，开关 `PATH2_E2E_ALL=1`，`useBackend` / `startBackend` 与 `Backend.base`、`Backend.outputs`；「只按代码核对、没实跑的」里关于 D 类与扫描进度流的那两条。
- 票 03 的完成记录：`.test-suite-e2e` 的单元写法、盯着的路径怎么得出、同步检查。
- 涉及的文件（都在 `path2_web_ui/e2e/`）：B 类 `kline-ctrl-wheel-right-anchor`、`shift-pair-feedback`、`subchart-band-zoom`、`subchart-scroll-drag`、`subchart-tooltip-crosshair`、`subchart-blankclick-yaxis`；D 类 `dev-ui-replication`、`flow`、`symbol-search`、`scan-dialog`（都是 `.spec.ts`）。

## Inherited Direction

- **改成自己先扫一两只股票再开图，改完进自动跑**（用户 2026-12-11 定，spec「五」）。这改了原来「要真扫描结果的单独标出、不自动跑」：原来的前提是手动还能跑，现在 B 类写死的扫描已不存在，D 类每次整池扫描。
- **种子扫描小**（F1）：不在界面上发起整池扫描。防的是每次几分钟的整池扫描，以及 app 被改后看不出是种子坏了还是界面坏了。
- **`scan-dialog` 仍在界面上测扫描对话框，只把范围填小**（F2）。
- **过时的断言按现状改，像真毛病的先问**（F3）。防的是为了让测试通过而把界面的毛病改成「期望」。
- **测试只打在自己的临时后端上**（spec I2）：不碰用户的前后端与 `configs/path2_web.yaml`。
- 共用执行边界全部。

## What to build

- 10 个文件各自在自己的临时后端上经接口现扫少数几只股票作种子（F1）；B 类找满足本文件需要的 `bottom_burst` 命中，种子没有命中时报清楚原因。
- `scan-dialog`：在对话框里填小范围发起扫描，取消、删扫描照旧在界面上做（F2）。
- 过时的断言照 F3 处理；文件头注释写清现在的前提（种子怎么来、测的是什么）。
- 以后要守的理由写进代码（本票做完后 spec 与票只是当时的记录，见 `docs/agents/issue-tracker.md`「Artifact boundaries」）：种子为什么只扫几只（整池扫描每次几分钟）、没命中为什么要报清楚（app 改了时分得清是种子坏了还是界面坏了）、`scan-dialog` 为什么在对话框里填股票代码。写在共用的种子辅助函数的说明里，各文件头注释指向它；没抽共用函数就写在各文件头注释里。
- 去掉 `@history-scan`、`@full-scan`；`.test-suite-e2e` 里这 10 个文件从不跑的注释挪成自动跑的单元（F4）：清单的生成部分由 `scripts/e2e_suite_manifest.py` 从代码推出，去掉标签后重跑它即可，不手挪；同步检查照旧通过。两个标签都不再用到时，连同 `ports.ts`、`playwright.config.ts`、`annotateHelpers.ts` 里关于它们的说明与 `PATH2_E2E_ALL`、生成脚本里管标签的部分（`SKIP_TAGS`、`skip_tag`、写「不跑」注释那段）和 `tests/test_e2e_suite_manifest.py` 的 `test_tagged_spec_becomes_skip_comment` 一起删掉；还有用到的就留着。
- `dev-ui-replication` 跑通后重拍它的截图基线（`e2e/dev-ui-replication.spec.ts-snapshots/`）。

## Scope and exclusions

- 不改产品代码（`path2_web/`、`path2_web_ui/src/`）；像界面毛病的照 F3 提问，不在本票修。
- 不改这 10 个文件以外的 spec，除非抽出共用的种子扫描辅助函数（放 `e2e/` 下的辅助文件）。
- 不做提速；不改清单里别的单元的参数。

## Acceptance criteria

- 默认的 `npx playwright test --list` 列出这 10 个文件；不加任何开关。
- 这 10 个文件用 `--workers=1` 跑一遍、用清单的跑法（`run_suite.py --manifest .test-suite-e2e run --only <这 10 个单元>`）跑一遍：都通过，或个别用例已登记为已知失败（写明原因）、已写成问题；两遍的用时写进完成记录。
- 每个文件的种子扫描范围（哪个 pattern、几只股票、日期段）与单文件用时写进完成记录；没有一个文件在界面上发起整池扫描（按代码核对：扫描请求里都带股票代码筛选）。
- 跑完 `git status --porcelain` 与跑前一致，主目录 `annotations/`、`outputs/` 没有变化（照票 01 的核对办法）。
- 按 F3 改过的每条断言在完成记录里列出：原来期望什么、改成什么、依据（提交或代码说明）。
- `.test-suite-e2e` 的同步检查通过；全量照实施票规则跑。

## 完成记录

合回：c39133e2（`--no-ff` 合入 `impl/04-self-seeding`，分支尖 01e05648）。测过的代码是 773590af（已合进当时的调度分支 a2707b59）：全量 `final: known=5 ok=199`，没有新失败（`evidence/04/fullsuite.log`）；三遍页面测试见「验收逐条」。之后分支上只加了 `.scratch/` 下的证据，又合进调度分支一次（只有 `.scratch/` 的改动）：`git diff --quiet 773590af HEAD -- . ':!.scratch'` 成立。没改产品代码（`path2_web/`、`path2_web_ui/src/`、`path2_apps/` 无改动）。

### 做了什么

- **共用的种子扫描辅助 `path2_web_ui/e2e/smallScan.ts`**（原来只有 A 类的 new_step 小扫描，泛化成「种子」）：
  - `Seed`（pattern、股票、区间）与两份种子：`NEW_STEP_SEED`（new_step，RGTI、CRNC）、`BOTTOM_BURST_SEED`（bottom_burst，KULR、TGEN、TIL），区间都是 2024-01-01～2025-06-30；
  - `runSeedScan` 经接口 `POST /scan` 现扫，请求里一律带 `ticker_regex`（`seedTickerRegex`，只匹配种子那几只）；
  - `pickSeedSymbol` 按「至少几个 hit」在种子里挑股票，一只都没有就抛「种子扫描没有命中，要换股票」，写明每只的 hit 数、多半是 app 的认法改了、去哪换；
  - `useSeedScan`：整个文件共用一个临时后端加一份种子（beforeAll 里扫、挑）；`openSeedChart`：打开扫描、切 pattern、选股、等两张图画好；
  - 模块说明写了三条以后要守的理由：种子为什么只扫几只（整池扫描每次几分钟）、没命中为什么要报清楚（app 改了时分得清是种子坏了还是界面坏了）、`scan-dialog` 为什么在对话框里填股票代码；10 个文件的头注释都指向它。A 类原来的 `runSmallScan`、`openSmallScan`、`smallScanName` 照旧可用。
- **10 个文件各自的种子**（单文件用时是第②遍「照清单单独跑」的单元用时，含起前端、起后端、种子扫描；例数合计 46）：

| 文件 | 种子扫描 | 挑股票 | 例数 | 单文件用时 |
| --- | --- | --- | --- | --- |
| kline-ctrl-wheel-right-anchor | bottom_burst，KULR/TGEN/TIL 三只，2024-01-01～2025-06-30，经接口 | 至少 1 个 hit（KULR） | 4 | 11.7 s |
| shift-pair-feedback | 同上 | 至少 1 个 hit（KULR）；场景 4 要 2 个副图记号，不足就报清楚 | 5 | 12.9 s |
| subchart-band-zoom | 同上 | 至少 1 个 hit（KULR） | 5 | 15.8 s |
| subchart-scroll-drag | 同上 | 至少 2 个 hit（KULR） | 9 | 20.7 s |
| subchart-tooltip-crosshair | 同上 | 至少 1 个 hit（KULR） | 6 | 13.9 s |
| subchart-blankclick-yaxis | 同上（三只都前低后高） | 至少 1 个 hit（KULR） | 2 | 9.7 s |
| dev-ui-replication | 同上，扫描名固定 `e2e_dev_ui_replication` | 固定 KULR（截图基线），不是它就报清楚要换股票、重拍基线 | 4 | 18.3 s |
| flow | 同上 | 至少 1 个 hit，点左栏第一只（KULR） | 4 | 12.4 s |
| symbol-search | new_step，RGTI、CRNC 两只，2024-01-01～2025-06-30，经接口 | 至少 1 个 hit | 2 | 7.2 s |
| scan-dialog | 在扫描对话框里发起：只选 new_step，ticker regex `^(RGTI\|CRNC)$`，区间 2024-01-01～2025-06-30，价格与成交量过滤清空；停止扫描那例填 `^AU`（训练段副本里 15 只） | — | 5 | 12.7 s |

  - 种子怎么挑的：拿 `path2_apps/bottom_burst/params.yaml` 在训练段副本全部股票上逐只试（一次性脚本，放暂存目录、不入库），取这个区间里至少 3 个 hit、全窗最高价是窗口头四分之一最高价 7 倍以上的；三只现在各 3 个 hit。先用 app 的默认参数挑过一次（KULR、BNC、NXL），扫描用的是 params.yaml，BNC、NXL 没命中，才换成现在这三只。
  - 按代码核对没有整池扫描：经接口的种子扫描只在 `runSeedScan` 一处发起，请求里恒带只匹配种子股票的 `ticker_regex`；界面上点「开始扫描」只在 `scan-dialog.spec.ts` 的 `startScanInDialog` 一处，点之前恒把 ticker regex 一栏填上（种子两只或 `^AU`）。
- **标签退役**：10 个文件去掉 `@history-scan`、`@full-scan`；`playwright.config.ts` 的 `grepInvert` 与说明、`PATH2_E2E_ALL`、`ports.ts` 与 `annotateHelpers.ts` 里关于两类默认不跑的说明、生成脚本里管标签的部分（`SKIP_PREFIX`、`SKIP_TAGS`、`skip_tag`、写「不跑」注释那段，以及同步检查里认「不跑」注释那一支）、`tests/test_e2e_suite_manifest.py` 的 `test_tagged_spec_becomes_skip_comment` 一起删了。重跑生成脚本后清单 56 个单元，10 个文件各一个，其余单元没动。
- **`dev-ui-replication` 截图基线**三张重拍（KULR 的图）。重拍后直接跑两遍、经 `runSpec.sh` 跑一遍，都过。

### 验收逐条

- **默认列表**：`npx playwright test --list` → 229 例、56 个文件，不加任何开关；10 个文件各自 `--list` 都列得出（例数见上表）。
- **两遍计时**（`evidence/04/acceptance/`，代码 773590af，2026-12-11 11:21 开跑，调度会话通知机器已空出；开跑时负载均值 2.9、正从刚跑完的全量往下降，CPU 压力 avg10 为 0，见 `state-before.txt`）：
  - ① 10 个文件 `--workers=1`：46 例全过，用时 89 s（Playwright 报 88.3 s；用例本身合计 68 s，其余是起后端与种子扫描）。`workers1.log`、`workers1.json`。
  - ② `run_suite.py --manifest .test-suite-e2e run --only` 这 10 个单元：`final: ok=10`，用时 34 s（单元用时合计 135 s，最长 subchart-scroll-drag 20.7 s）。`manifest-only10.log`。
  - 另：合回前按改动挑出的那一批（改了 `playwright.config.ts`、`ports.ts`，挑中全部 56 个单元）：`final: known=1 ok=55`，用时 301 s；`known` 是清单里登记的 `miss-detection-walkthrough`（共用数据缺 DGNX 行情）。`selected.log`。
- **跑完不留痕**（同一脚本在三遍前后各存一份，比对结果在 `snapshot-compare.txt`，原始清单太大或含用户文件名，只留哈希）：worktree 的 `git status --porcelain` 前后一致；`--ignored --untracked-files=all` 去掉本次测试结果目录后一致；主目录 `annotations/`、`outputs/` 逐个文件的路径、大小、修改时间与两个目录本身的修改时间一致（718 行）。`/tmp` 顶层多了一个 `com.google.Chrome.chrome_chrome_url_fetcher_.xOvS95`（11:27:38，第③遍期间）；当天 `/tmp` 里已有 30 多个同名目录、最早 03:52，不能确定是本次运行留下的，没删。没连用户开着的标注工具。
- **清单同步检查**：`tests/test_e2e_suite_manifest.py` 5 例过（全量里也过）。
- **按 F3 改的断言**：见下一节，每条带依据。

### 按 F3 改过的断言与测试手段（原来期望什么 → 改成什么 → 依据）

1. flow、scan-dialog：「下拉框里有『底部反转突破爆发』」→ flow 改查图上方 pattern 下拉框（`select[data-role="active-pattern"]`）选着 bottom_burst；scan-dialog 去掉这一条（对话框的 pattern 列表出现、点中 new_step 那一行兜着）。依据：ce28f801（2026-07-03 多 pattern）去掉了 app 的显示名，下拉框列的是 pattern_id（`ChartArea.vue`）。
2. flow：「拓扑 5 个 node（down、side、bo、burst、tb）；漏斗 5 行，4 行带 ▸、1 行『原始检测』」→ 从种子扫描里 app 的拓扑（后端照声明序列化的 pattern_spec）推出：每个 node 一个拓扑节点、一行漏斗，有边的带 ▸，孤立的是「原始检测」。现在 bottom_burst 是 bo、pk、burst、tb、tb_seg 五个 node、一条边 burst → tb，即 5 行、2 行带 ▸、3 行「原始检测」。依据：`path2_apps/bottom_burst/dag_spec.py` 的声明（053b2800 起）；down、side 是 94e21934 那一版的 node。第 1 例「关 bo 再开」改成关、开第一个 node。
3. flow：先点开拓扑面板和诊断侧栏。依据：`src/stores/panels.ts` 说明「默认全隐」（ce28f801）。
4. flow：「候选表标题含『候选』」→ 去掉。依据：6ccfb15f（2026-07-19）候选表改成就地展开在漏斗行下方，没有标题了（`DetailSidebar.vue`）。
5. scan-dialog 第 1 例：表头「Time」→「Name」。依据：9f265a5c（2026-08-03）扫描起了名，首列是名字、扫描时刻写在名字下面。
6. scan-dialog：查有没有历史用 `/scans/bottom_burst` → `/scans/`。依据：ce28f801 起扫描历史是平的，`/scans/` 列全部、`/scans/{name}` 是按名字打开一份（原来的写法每次都当没有历史、多扫一遍）。
7. scan-dialog 第 5 例：`.done` 含「扫描已取消|done」→ 只认「扫描已取消」。这一条不是过时，是收紧：容许 done 时，取消坏了也能过。现在扫 15 只，实测不点停止整遍约 0.9 s、停止按钮 60 ms 就出现；7 份同时跑（`--repeat-each=7 --workers=7`）全部取消成功。
8. scan-dialog：发起扫描从「全选 pattern」改成只选 new_step。原因见「顺手发现」第 1 条：全选时每只股票都记成错误，扫描结果为空，和本文件测的东西无关。
9. shift-pair：点副图 `points` 系列的记号 → 点副图 `intervals` 系列的记号（burst、tb 等区间 event）。依据：bottom_burst 的 bo 画在主图价格区（`dag_spec.py` 的 `render_grid="price"`，053b2800），副图没有点状记号；主图上的 Shift+按下归 shiftCopy（`KlineChart.vue` 的说明）。记号坐标从「zebra 装饰反查 band」改成取 ECharts 画出来的那个元素的范围（同 `feedback.spec.ts` 的 `itemBoxes`）：副图记号的 band 下标在 `value[3]`、y 由 band 几何派生，原来的反查已对不上。
10. shift-pair、dev-ui：身份字段 `event_id`、`class_id` → `instance_id`、`node_id`（含 shift-pair 场景 5 注入的累积器条目、shift-veil 的判据改看 `member_ids` / `instance_id`）。依据：`src/types.ts` 的 `EventDict`、`KlineChart.ts` 里 `handleShiftClick` 的说明（实例化契约）。
11. shift-pair 场景 4：副图记号不足 2 个时从「跳过」改成报清楚要换种子股票（F1）。
12. subchart-tooltip-crosshair：showTip 打到副图第 0 个系列 → 按名字找 `intervals`；第 2 例的缩放窗 40%～60% → 以第 0 个记号为中心、宽 20%。依据：aa145397（2026-11-06）副图第 0 个系列成了族底线；原缩放窗是对着旧夹具 BTMWW 的记号位置写的。打到族底线时摘要框会出屏，另写成问题 Q02，用户已选另开票修（票 06），没有改断言去掩盖。
13. dev-ui-replication 第 4 例：悬停点从「价格点数据坐标 convertToPixel」改成画出来的价格点记号的中心。原来的点落在 K 线上，弹的是 K 线提示，截图测不到用例名说的「记号提示优先」；改后基线里是 bo 记号的提示框。旧基线（94e21934）里没有任何提示框。

### 顺手发现

1. **`path2_apps/try_conplex_where` 在每只股票上都抛异常**（`AttributeError: 'BOEvent' object has no attribute 'members'`）。扫描是按股票跑全部选中的 pattern，任何一个 pattern 抛异常整只股票就记成错误、不进结果，所以在扫描对话框里「全选」时扫出来是空的（实测 RGTI、CRNC 两只：errors 2、hit_stocks 0）。CLAUDE.md 把这类子包算作历史版本或实验残留；本票不改 app，只让 scan-dialog 不全选。删不删它、修不修由用户定，没写成问题（不挡任何票）。
2. 族底线摘要出屏：问题 Q02，用户已选另开票修，即票 06。

### 审查

code-review 两份报告：`evidence/04/code-review-standards.md`、`code-review-spec.md`。

- 照改的：
  - Spec：scan-dialog 停止那例从 `^A`（五百多只）收到 `^AU`（15 只），共用说明照改；dev-ui 固定基线那只股票，挑中的不是它就报清楚要重拍基线；flow 补查 pattern 下拉框；symbol-search 的种子查命中；shift-pair 场景 4 记号不足报清楚。
  - Standards：几个文件重复的「扫种子、挑股票」收成 `useSeedScan`（返回扫好的种子对象，去掉 seed、扫描名、股票三样一起传）；dev-ui 的 `ensureScanLoaded`、shift-pair 的 `setupChart`、scan-dialog 的 `gotoApp` 这几个只转一手的函数去掉；flow 的期望 node 从拓扑推出（不再手抄声明）；tooltip 的三处 showTip 收成一个函数；shift-pair 的系列名改成常量、`eid` 改 `iid`；注释里的开发历史口吻、过时说明（「reload 一次」、BTMWW、「第 0 系列」）改成现状；`BOTTOM_BURST_SEED` 说明补上「换掉 KULR 要重拍 dev-ui 基线」。
- 没改的坏味道：
  - 「取 ECharts 元素范围算中心」在 shift-pair（副图）、dev-ui（主图）、`feedback.spec.ts` 各一份：都是十来行在浏览器里执行的代码，图不同；`feedback.spec.ts` 不在本票范围。
  - band-zoom 与 blankclick 的 `setupChart` 相同：5 行，各自要先清 band-zoom 的本地存储，抽出来只省 5 行。
  - smallScan / seed 两套叫法并存（`smallScanName`、`openSmallScan`、`runSmallScan`）：A 类三个文件在用，改名要动本票范围外的 spec。
  - dev-ui 注释里指向 `chart-helpers.spec.ts` 行号的几处：原有的，不是本票引入。

### 改了的共用机制与核对后续票

- `smallScan.ts` 的接口：新增 `Seed`、两份种子常量、`runSeedScan`、`seedHits`、`pickSeedSymbol`、`useSeedScan`、`openSeedChart`；`runSmallScan` 等照旧。
- 标签 `@history-scan`、`@full-scan` 与开关 `PATH2_E2E_ALL` 已退役；生成脚本不再认标签，清单里每个 spec 都是单元（56 个）。
- 票 06（未开始）：它要在 `subchart-tooltip-crosshair.spec.ts` 加一例，条文「票 04 已改成自带种子扫描」成立；新例可用文件里的 `seed`、`openSeedChart`。没改。
- 票 07（未开始）：Purpose 里「全部 46 个页面测试（每次约 4.5 分钟）」本票后不成立，改成「全部 56 个页面测试（每次约 5 分钟）」（本票第③遍实测 301 s）；其余条文成立。

### 未安排人审

无。种子挑得对不对、断言改得对不对都由测试与上面的依据判明。

## Comments

- 2026-12-11 写票：用户在对话里答「好」，同意另开这张票（spec「五」）。人审来源——本票没有只有用户能判断的部分：断言改得对不对按 F3 有依据才改、没依据的写成问题问用户，不设人审闸。前置票 03：清单由票 03 先建，本票再把这 10 个文件挪进去，避免两张票同时改清单。
- 2026-12-11 票 03 合回（51c4a8e3）后照它的做法改了「What to build」里挪单元与标签退役那一条：清单生成部分由脚本推出，标签退役时生成脚本与同步检查里管标签的部分一起删。
- 暂停 2026-12-11（parallel-tickets，等独占）：10 个文件改成自带种子扫描、去掉两个标签、清单重新生成（56 个单元）、独立审查已照改，已把调度分支合进来（3f209a8f，分支尖 773590af）并跑过全量 known=5 ok=199；只差要整台机器空着的三遍页面测试，共约 10 分钟：① 这 10 个文件单进程跑一遍计时（约 3 分钟）；② 照清单 `run_suite.py --manifest .test-suite-e2e run --only` 这 10 个单元计时（约 1 分钟）；③ 合回前按改动挑出的那一批（改了 playwright.config.ts、ports.ts，挑中全部 56 个单元，约 5 分钟）；连同跑前跑后的 git status 与主目录 annotations/、outputs/ 核对；恢复：收到「机器已空出」后在 worktree /home/yu/PycharmProjects/Trade_Strategy-04-self-seeding 依次带 PT_TICKET=04 放后台跑这三遍，核对后写完成记录、合回
- 暂停 2026-12-11（parallel-tickets，作业运行中）：计时验收 11:21 开跑，PID 1760564（PT_TICKET=04，setsid 自成会话），worktree /home/yu/PycharmProjects/Trade_Strategy-04-self-seeding，代码 416aca5b 之前的分支尖 773590af；脚本 `.scratch/e2e-suite/evidence/04/acceptance/run.sh` 依次跑 ① 10 个文件单进程、② 照清单 --only 这 10 个单元、③ 按改动挑出的全部 56 个单元，前后各存一份 git status 与主目录 annotations/、outputs/ 清单；日志都在同一目录（workers1.log、manifest-only10.log、selected.log），跑完写 finished；查看：`ls .scratch/e2e-suite/evidence/04/acceptance/`、`kill -0 1760564`；停止：`kill -TERM -1760564`（整组）；续跑：中断了就在机器空着时在 worktree 根目录重跑 `PT_TICKET=04 sh .scratch/e2e-suite/evidence/04/acceptance/run.sh`；预计约 10 分钟
- 恢复 2026-12-11（parallel-tickets）：ticket-04 继续
