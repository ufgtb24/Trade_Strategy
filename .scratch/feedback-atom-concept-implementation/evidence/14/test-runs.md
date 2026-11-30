# 票 14 测试记录

代码版本：开工基线 c5f9b023（调度分支 annotation-path2 上本票认领那一提交）；开发到 d8ee061d 时跑了第一遍改后 e2e，审查之后的修改在 19b0d3ca（最后一处源码改动）。worktree 自己的 `.venv`（`uv sync`）、前端 `npm ci`。

e2e 端口：照调度要求把本 worktree 的 `configs/path2_web.yaml` 端口临时改成后端 8094、前端 5194（`git update-index --skip-worktree`，不提交）；开跑前 8094 / 5194 都空着，开跑后核过监听 5194 的 vite 进程工作目录是本 worktree 的 `path2_web_ui`。e2e 一律临时后端加临时标注目录，没碰 8001 / 5171，没写 `annotations/`，没用 playwright 碰用户开着的标注工具。全量前端口改回 8001 / 5171 并取消 skip-worktree。

基线怎么跑的：第一次在本 worktree 里跑基线时，dev 服务器会把开发中改的源码热更新进去，基线被污染了，中途停掉作废。改为在暂存目录另开一个只读的分离 worktree（`git worktree add --detach <暂存目录> c5f9b023`，自己的 `.venv` 与 `npm ci`，`datasets` 软链到主目录，端口同样改成 8094 / 5194），从那里跑基线；跑完后删掉这个 worktree。

## 结果

| 命令 | 开工前基线（c5f9b023，分离 worktree） | 改后 |
|---|---|---|
| e2e 14 个现有 spec（`--workers=1`）：annotate-compare、annotate-samples、feedback、feedback-atoms、feedback-cuts、feedback-deny-add、feedback-groups、feedback-hints、feedback-lines、feedback-panel-keep、feedback-stretch、feedback-verdicts、sample-note、shift-copy-dates | 跑到的 50 例全过（`feedback-panel-keep.spec.ts` 的 184 / 312 / 406 三例排在 subchart 之后，没跑到就停了，见下） | d8ee061d：加上新的 `band-cuts.spec.ts` 共 57 例，57 过。19b0d3ca（审查后）：见下一行 |
| 同上，审查修改之后（19b0d3ca） | — | 57 例全过（8.0 分钟）；两张截图换成这一遍的 |
| 同上，合回前的修改之后（c60dd2c1：heldCuts、显示栏悬停） | — | 57 例全过（8.1 分钟）；端口同样临时改成 8094 / 5194，核过 5194 上的 vite 是本 worktree 起的，跑完改回 |
| `subchart-band-zoom` / `subchart-blankclick-yaxis` / `subchart-scroll-drag` | 没跑成：这三个要外部起的真后端（配置端口上）与一份历史扫描文件，第 1 例就卡住等后端，停掉 | 没跑（同基线；前几张票也没跑这三个）。它们走 app / scan 档，本票的端头命中只在 compare 下生效 |
| 新 e2e `band-cuts.spec.ts`（4 例） | — | 写定后第一遍全过（单独跑一遍，再随上面那批跑一遍） |
| 前端单测 `VITE_API_BASE=http://127.0.0.1:9 npx vitest run` | 没有干净基线：开工后第一次整跑在 5f07dc83（已含本票 WIP 源码、还没加测试文件）上，157 个文件 2167 例全过 | c60dd2c1（最后一处源码改动）：160 个文件 2194 例全过 |
| `npx vue-tsc --noEmit` | — | 0 错误（每一步提交前都跑过，最后在 c60dd2c1） |
| 相关测试 `python3 ~/.claude/skills/test-suite/scripts/select_tests.py --run` | — | d8ee061d 之前一次、19b0d3ca 一次、c60dd2c1 一次：挑中 `cmd:vitest`（整套前端单测），`unseen` 为 0，`final: ok=1` |
| 改动文件新加的行里 grep `docs/research` | — | c60dd2c1：`git diff annotation-path2...HEAD -- . ':(exclude).scratch/feedback-atom-concept-implementation/evidence/14' \| grep '^+' \| grep -v '^+++' \| grep -c docs/research` 得 0（29 个改动文件）；旧 spec 里原有的 12 处不是本票加的；本目录两份审查报告的原文里作为话题出现 |

没有因行为有意改变而改的现有断言。

## 新测试

- `e2e/band-cuts.spec.ts`（临时后端加临时标注目录，new_step + 手写 mapping，CRNC；日子由 `e2e/headShapesOf.py` 从后端现取：一族至少 3 个 hit、阶跃相同、新平台终点各不相同，另一族阶跃和它不相交）：
  1. 作答面板挂 step、new_plat：两条黑色实线横杠在各自 band 上、都能拖；拨 step 终点后那一头加粗；按住 step 起点的端头往左拖两根，块上起点跟着变、加粗，面板开着、原话还在；在终点端头上按下不拖就松手，面板不关、日期不变、选中不变；存下的切法记录两头都是拨过的。截图 `band-cut-bars.png`；
  2. 面板关着：存下的那一份在 step 的 band 上画成虚线、端头加粗、拖不动；重开那条反馈，它画成实线、不重复；Esc 关了又是虚线；
  3. 副图 band 上选中另一族的 step 事件，Enter 打开 `cut` 面板（作答面板没开）：块是它；按住横杠终点的端头往右拖一根、写一句、Enter 存：多一份切法记录，带 `ref`（这里有基准 node 的事件）与那句话，反馈条数不变；之后在那一族的买点日作答面板里挂 step，块上终点显示的是这一份（拨过），切法记录还是两份。截图 `band-cut-panel.png`；
  4. 开口端：band 上对第一族一个新平台事件拨终点存下；整族作答面板里挂 new_plat，块上终点是同一天、拨过，起点和 band 上起的一样。
  - 事件是经页面的 e2e 钩子选中的（`view.focusMark`，点 band 上的格调的就是它），不是真去点那一格。
- `tests/annotate.cut-bars.spec.ts`（8 例）：草稿各行的块 → 横杠（没动的取见到的段、开口取外包络，说过的加粗，点事件一个日子，否认带 `deny`，补认的日期另画一条带 `add`，没有事件的不画，`dates` 收起的照画，当前行拨得动的能拖，一模一样的只画一条）；存下的 → 虚线（held 里的不画，不带日期的补认不画）；排到 band 上（落不到 band、图外、起止颠倒的丢掉，交叠错行）；中线与两头的位置；按住哪个端头（范围、拖不动的不算、点事件按哪头照实记）；拖到哪根 K 线。
- `tests/annotate.head-cuts.spec.ts` 加 2 例：拨到某天（拨到 app 那天等于没动、不是交易日取后面第一根、拦法同拨、点事件两头一起）。
- `tests/annotate.event-place.spec.ts`（5 例）：选中的事件当作这一处——node 取 hit 里绑它的键、refs 取共用 K 线的基准 node 事件；只留含它的那一组（一个 hit 里几个 bo 时只取选中的那个）；见到的段只从绑着它的 hit 取；hit 不绑时退到候选；都不绑时组是它自己、ref 有或没有；从单股预览结果走一遍。
- `tests/stores.band-cut.spec.ts`（10 例）：选中事件才开、块按它取；买点 node 的不开、不在 compare 不开；按键把选中挪离就关；拨一头写一句存出不挂反馈的切法记录（只有一批、只有 annotated_cut）；hit 不绑的事件 ref 有或没有；那句话只一行、空着不带 note、否认；已有那份的那句话预填、只改那句话也存、清空去掉 note；两头回到没动删掉；反馈面板里挂同一 node 显示的就是这一份、开了反馈面板 band 上起的关掉；横杠、拨到某天、和另一份相交存不了。

## 审查之后

审查报告与处理：`review-standards.md`、`review-spec.md`。改了的见完成记录。

## 全量（合回前）

调度分支此时已前进到 3ba4034b（票 22 合回），合进本票分支（dbc8fba4，没有冲突；22 只动了会话侧 Python、annotation-round 脚本与 references、项目 CLAUDE.md，前端没碰）。端口已改回 8001 / 5171、取消 skip-worktree。

- `python3 ~/.claude/skills/test-suite/scripts/run_suite.py run`（dbc8fba4）：`final: known=3 ok=208`，2482 例全跑完（`complete=true`）。失败的只有清单里登记过的已知失败（throwback_v4 四例、test_self_contained、test_serialize_tbseg）。

## 合回前的修改（c60dd2c1）与重跑

advisor 合回前核出两处：草稿里拨过、又把那个 node 从行首拿掉的切法记录被当成「正在编辑」（图上实线、虚线都不画），改成只算存时会改到的；显示栏 `feedback` 按钮与 Esc 一格的悬停不认 `cut` 面板，补上。各加一例单测（`tests/stores.band-cut.spec.ts`，前一例去掉修改时确实失败）。之后：

- 前端单测 160 个文件 2194 例全过；`vue-tsc` 0 错误；`select_tests.py --run` 挑中 `cmd:vitest`，`final: ok=1`。
- e2e 同上 57 例全过。
- `python3 ~/.claude/skills/test-suite/scripts/run_suite.py run`（c60dd2c1，工作区只多了证据与旧 spec 的文字改动）：`known=3 ok=208`，2482 例全跑完（`complete=true`），`new_fail` 为空。
- 之后 `锁 jobs 14` 为空，8094 / 5194 空着。

