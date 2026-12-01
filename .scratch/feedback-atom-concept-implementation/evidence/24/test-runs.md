# 票 24 测试记录

代码版本：开工基线 4831f328（调度分支 annotation-path2 上本票认领那一提交）。本 worktree 自己的 `.venv`（`uv sync`）、前端 `npm ci`。

e2e 端口：照调度要求把本 worktree 的 `configs/path2_web.yaml` 端口临时改成后端 8124、前端 5224（`git update-index --skip-worktree`，不提交）；开跑前 8124 / 5224 都空着，开跑后核过监听 5224 的 vite 进程工作目录是本 worktree 的 `path2_web_ui`。e2e 一律临时后端加临时标注目录，没碰 8001 / 5171，没写 `annotations/`，没用 playwright 碰用户开着的标注工具。全量前端口改回 8001 / 5171 并取消 skip-worktree。

基线怎么跑的：同票 14 的做法，在暂存目录另开一个只读的分离 worktree（`git worktree add --detach <暂存目录> 4831f328`，自己的 `.venv` 与 `npm ci`，`datasets` 软链到主目录，端口同样改成 8124 / 5224），在那里跑基线；开发在本 worktree 同时进行，互不热更新。跑完删掉这个 worktree。

## 结果

| 命令 | 开工前基线（4831f328，分离 worktree） | 改后 |
|---|---|---|
| e2e 15 个 spec（`--workers=1`）：annotate-compare、annotate-samples、feedback、feedback-atoms、feedback-cuts、feedback-deny-add、feedback-groups、feedback-hints、feedback-lines、feedback-panel-keep、feedback-stretch、feedback-verdicts、sample-note、shift-copy-dates、band-cuts | 57 例全过（7.6 分钟） | 6371b33c：加上新的第 5 例共 58 例，58 过（8.2 分钟）。d12207aa（审查修改后）：57 过、1 败——新的第 5 例「拖一段」那一步日期错位，见下。ae8aafbd（最后的版本）：见下一行 |
| 同上，ae8aafbd（第 5 例只「等主图停稳」） | — | 58 例全过（6.7 分钟）；但那一遍的截图里左栏还写着 `loading`，停稳挡不住晚到的那一下，没算数，改成先收起左栏 |
| 同上，最后的版本（6eab30cf：第 5 例先收起左栏，加真按 Esc 一步） | — | 57 过、1 败：失败的是现有的 `feedback.spec.ts:641`（「点 ▼ / 格 / 族 / 记号只选中……」，按像素算的竖带边上鼠标样式该是 `ew-resize`、得到 `crosshair`），本票的第 5 例过了；单独把 `feedback.spec.ts` 再跑 2 遍，10 例都过，见下「现有例子的同一个隐患」。截图 `band-cut-add.png` 是这一遍的（左栏已收起） |
| `band-cuts.spec.ts` 单独跑（5 例） | — | 6371b33c 上 1 遍、d12207aa 上 3 遍、6eab30cf 上 1 遍，都 5 过 |
| annotate-compare + annotate-samples + band-cuts（9 例，查第 5 例偶发错位用） | — | d12207aa（加了三处「不平移」断言）：3 遍里 1 遍第 5 例错位（图窗没动）；加临时调试埋点后 12 遍都过；ae8aafbd（等主图停稳）：5 遍都过；6eab30cf（先收起左栏）：5 遍都过 |
| 前端单测 `VITE_API_BASE=http://127.0.0.1:9 npx vitest run` | — | 经 `select_tests.py --run` 整套跑（见下一行） |
| 相关测试 `python3 ~/.claude/skills/test-suite/scripts/select_tests.py --run` | — | 6371b33c、d12207aa 各一次：挑中 `cmd:vitest`（整套前端单测），`unseen` 为 0，`final: ok=1` |
| `tests/stores.band-cut.spec.ts` | — | d12207aa：23 例全过（原 12 例 + 新 11 例） |
| `npx vue-tsc --noEmit` | — | 3260001c、d12207aa 上 0 错误 |
| 改动文件新加的行里 grep `docs/research` | — | `git diff 4831f328...HEAD -- . ':(exclude).scratch/feedback-atom-concept-implementation/evidence/24' \| grep '^+' \| grep -v '^+++' \| grep -c docs/research` 得 0；只在本目录的需求轴审查报告原文里作为话题出现；旧 spec 里原有的不是本票加的 |

改了一处现有断言（行为有意改变）：`tests/stores.band-cut.spec.ts` 第 1 例原来断言块上 `add: null`（band 上不给补认），改成给补认、还没点（`{ on: false, start: null, end: null, waiting: false }`）。

## 第 5 例的偶发错位

d12207aa 那一遍 e2e 全组里，新的第 5 例在「点补认的日期重新等、拖一段」那一步，补认的日期比按像素算的早了几根（期望 `12-26→12-30`，得到 `12-13→12-26`）。加三处「不平移」断言后再跑，复现一次（得到 `12-24→12-26`），而图窗（dataZoom）前后没变，说明不是拖动平移了图，是按像素算的位置和松手时主图的位置对不上。调试埋点记下几遍里主图在页面上的左边有时是 345、有时是 230（宽 1885 / 2000）：左栏的宽度随它异步加载的内容变化，晚到的那一下会把主图挤动 100 多像素，落在算完位置和松手之间就错位。先试的是按像素点、拖 K 线之前等主图的左边、宽度和图窗停稳（相隔 300 毫秒读两次一样），5 遍都过，但那一遍的截图里左栏还在 `loading`：停稳只说明 300 毫秒里没动，挡不住晚到的那一下。最后改成第 5 例一开始就收起左栏（Shift+L），主图的位置不再跟着左栏变；停稳那一步留着（收起后主图变宽）。界面本身没改：人点、拖时看的是眼前的图，不受这个影响。

### 现有例子的同一个隐患

最后那一遍全组里失败的 `feedback.spec.ts:641` 是现有的例子：它先按像素算好竖带左边的位置，隔几步再把鼠标移过去看鼠标样式，左栏在中间加载完就对不上。票 11 的测试记录里也记过这一例偶发挂过一次、重跑就过。本票没改它涉及的代码路径（等你拖一段时 `cut` 面板才接主图手势，这一例没开 `cut` 面板），单独再跑 2 遍都过。`feedback-deny-add`、`feedback-stretch` 等按像素拖主图的现有例子有同一个隐患，本票没动它们。

## 新测试

- `e2e/band-cuts.spec.ts` 第 5 例（临时后端加临时标注目录，new_step + 手写 mapping，CRNC；接着前 4 例存下的状态）：选中另一族的 old_plat 事件开 `cut` 面板，块的 `ref` 是那一族的基准 event 起止；点 `add`：按钮在等（`data-waiting`）、显示栏 Esc 一格写 `Esc: stop waiting for a drag on the chart`、`feedback` 按钮悬停写 Esc 要按两下；在主图上点一根 = 一天（面板不关、选中不变、图窗不动）；点补认的日期重新等、拖一段（日期换成这一段，图窗不动、没有关旧开新），横杠另画一条带 `add`；写一句、Enter 存：多一份 `seen` 为空、带 `add`、起止、`ref` 照块、带那句话的切法记录，反馈条数不变；关掉重开同一次形状，块上显示这份补认、那句话预填、没有 `unsaved`；在那一族买点日的作答面板里挂 old_plat，显示的也是这一份（`data-on`、日期）。截图 `band-cut-add.png`。
- `tests/stores.band-cut.spec.ts` 新 11 例（「补认（同反馈行首）」一组）：点 `add` 记下不带日期的补认并等拖、Esc 只退出等待（补认留着、面板没关）、只补认也能存（`seen` 为空、`ref` 照块、带那句话）；等的时候拖一段给日期、横杠另画一条带 `add`、再点 `add` 点掉后 `need` 写 `end`；关面板不再等、重开回到没等；拨过又补认存出两份、都带那句话；已有的那份补认打开就显示在块上、点掉存只删它（拨过的那份不动）；只有补认、点掉存就删掉；两份 note 不同时预填拨过的那份、打开不算改动、只改那句话只重写原来就是预填那句的那份；两份都没写过话时只写那句话两份都带上；只有补认时预填补认的；band 上补的在反馈行首挂同一 node、`ref` 相交时显示的就是这一份；显示栏等拖时两处悬停、退出后回到关面板。

## 审查之后

审查报告与处理：`review-standards.md`、`review-spec.md`。

## 全量（合回前）

调度分支此时只多了本票的恢复标记（946f9754，只改票文件），合进本票分支（157bdac7，没有冲突）。端口已改回 8001 / 5171、取消 skip-worktree。

- `python3 ~/.claude/skills/test-suite/scripts/run_suite.py run`（157bdac7）：`final: known=3 ok=208`，2482 例全跑完（`complete=true`）。失败的只有清单里登记过的已知失败（throwback_v4 四例、test_self_contained、test_serialize_tbseg）。
- 之后第 5 例改成先收起左栏（6eab30cf，只改 e2e 文件），在最后的版本上再跑一遍（c76d7cd1，只比 6eab30cf 多了本目录的证据）：`final: known=3 ok=208`，2482 例全跑完（`complete=true`），失败的只有清单里的已知失败。
