# 票 18 测试记录

代码版本：开工基线 46a057fd（调度分支 annotation-path2 上本票认领那一提交）；审查处理在 8094948e；合回前按另一轮核对又改了一处共用逻辑（5b5508b4：切法记录按哪个 app 认，宿主说挂不了时走宿主给的；样本换了 pattern 按存下的重开），这是最后一处源码改动。worktree 自己的 `.venv`（`uv sync`）、前端 `npm ci`。e2e 跑前按调度要求把本 worktree 的 `configs/path2_web.yaml` 端口临时改成后端 8098、前端 5198（`git update-index --skip-worktree`，不提交），基线与改后在同样设置下跑；开跑前 8098 / 5198 都空着，开跑后核过监听 5198 的进程工作目录是本 worktree 的 `path2_web_ui`；全量前改回 8001 / 5171 并取消 skip-worktree。e2e 一律临时后端加临时标注目录，没碰 `annotations/`，没用 playwright 碰用户开着的标注工具。跑 e2e 期间没改源码。

## 结果

| 命令 | 开工前基线（46a057fd） | 改后 |
|---|---|---|
| e2e 11 个现有 spec（`--workers=1`）：feedback、feedback-verdicts、feedback-hints、feedback-lines、feedback-atoms、feedback-panel-keep、feedback-cuts、feedback-deny-add、shift-copy-dates、annotate-samples、feedback-groups | 42 例：41 过、1 失败——`feedback.spec.ts:641`（拖竖带边时光标应为 `ew-resize`，实为 `crosshair`，断言行 906；票 15～17 记过的偶发） | 见下两行 |
| e2e `columns.spec.ts`（样本 note 半截字收栏后还在那一例用到 `sample-note`） | 7 例：6 过、1 失败——`columns.spec.ts:428`（scan 档扫描列表要真后端 8098 上的扫描列表，`ECONNREFUSED ::1:8098`，环境性） | 见下两行 |
| e2e 上面 12 个 spec 加新的 `sample-note.spec.ts` | — | ca9e8d8d：53 例 52 过，只有 `columns.spec.ts:428` 同一处环境性失败（这一遍 `feedback.spec.ts:641` 过了）。审查处理后 8094948e：54 例（`sample-note.spec.ts` 多了一例 add）52 过，失败的是 `columns.spec.ts:428`（同上）与 `feedback.spec.ts:641`（同上那处光标，断言行 906 一字不差）。没有新增失败 |
| 新 e2e `sample-note.spec.ts`（审查后 5 例） | — | 0bf8c528 起每一遍全过；8094948e 单独跑一遍、随上面那批再跑一遍，都是 5 例全过 |
| 5b5508b4 上（改了共用的 `stores/lineDraft.ts`）重跑 e2e：feedback-cuts、feedback-deny-add、sample-note、feedback-panel-keep、feedback-hints | — | 23 例全过 |
| 5b5508b4 上前端单测 | — | 155 个文件 2142 例全过（`tests/stores.sample-note.spec.ts` 11 例：多了「别的 pattern 的样本按它自己 pattern 的 app 认切法记录」「拨了没存、样本换了 pattern 按存下的重开」两例） |
| `npx vue-tsc --noEmit` | — | 0 错误（每一步提交前都跑过，最后在 8094948e） |
| 相关测试 `python3 ~/.claude/skills/test-suite/scripts/select_tests.py --run` | — | 挑中 `cmd:vitest`（整套前端单测）与 `tests/path2_web/test_annotation_blind_editor.py`，`unseen: path2_web/GLOSSARY.md`（没有测试读它）。ca9e8d8d、6779cd65 上各跑一次：`final: ok=2`。前端单测 155 个文件 2140 例全过；加 D15 那一例后 `tests/stores.sample-note.spec.ts` 10 例全过 |
| 全量 `python3 ~/.claude/skills/test-suite/scripts/run_suite.py run`（端口已改回） | — | 43d06f85 与 5b5508b4 上各跑一次（调度分支自 46a057fd 起没前进，合进来是 already up to date）：都是 `final: known=3 ok=207`，2405 例全跑完（complete=true）。失败的只有清单里登记过的已知失败（throwback_v4 四例、test_self_contained、test_serialize_tbseg） |
| 改动文件新加的行里 grep `docs/research` | — | 0 处（旧 spec 里原有的几处不是本票加的） |

## 因行为有意改变而改的现有断言

- `tests/stores.annotation.spec.ts`「样本页:改 judgment、note、pattern」：样本页的 note 不再是失焦即存的一格，`setSampleNote` 换成 `saveSampleNote`（整个换掉 note 与 lines，切法记录同一批写），这一例的调用跟着换成 `saveSampleNote(id, { note: '放量不够' })`，断言不变。

## 新测试

- `e2e/sample-note.spec.ts`（临时后端加临时标注目录，new_step + 手写 mapping，CRNC；日子由后端那一头 `e2e/headShapesOf.py` 现挑一族阶跃相同的两个 hit，A、B 是它们的买点日；预置两条共享 `i-e2e-80` 的反馈当整行挑来的源头）：
  1. A 的反馈里 step 终点拨两根存下；B 放正样本，样本页没有带 `stretch` 字样的控件，node 按钮是拓扑里的全部 node；挂 step，块显示的就是那一份（终点 `moved`）；写字、标原子「放量阶跃」、起点拨一根；焦点在行首日期上按 Delete、PageDown，股票和选中的样本都没变；Enter 存、没开反馈面板。刷新后：样本一行 `[{atom:放量阶跃}, '，起点早一天']`、行首 step 的见到的段是 B 那个 hit 的、没有 `issue` / `stretch`，`note` 等于派生的；切法记录只有一份、编号不变、起点 s0-1 终点 e0+2；重开 A 的反馈，块上两头都是 `moved`。截图 `sample-note-panel.png`；
  2. 另起一行打「阶跃太」，提示列表里整行那一条悬停写 `line: the whole line, copied here …`，点它挑来，Enter 直接存（没有 `feedback-share`）；行末再打一个字、照样直接存。刷新后那一行是 `{body: [源头的原话, '了'], from: f-e2e-961 或 962}`，不带 `issue`；`note` 是两行连起来；两条源头反馈的行原样；
  3. 另起一行打字弹出提示，Esc 收起提示、字还在、页脚写 `unsaved`；再按 Esc 丢掉没存的改动（新起的那一行没了，回到存下的两行），焦点回到 `BODY`，样本还选着；
  4. 切到 annotate：node 按钮只有行首挂着的 step；行首起点照样显示拨过的那天、`tabindex` 为 -1（拨不动）；行末加字 Enter 存，刷新后第一行只有字变了，行首与切法记录逐键不变；
  5. 光标在原话里点 step 块上的 `add`（等你拖一段），在主图上拖拨过那一段之后的两根 K 线，`add` 后面写出这两天、不再等；焦点还回原话；Enter 存成 `{seen: [], start, end, add: true, ref: 块的 ref}` 的补认，原来那份拨过的不动，样本记录不变。
- `tests/components.lines-editor-blind.spec.ts` + `tests/path2_web/test_annotation_blind_editor.py`，共用例子 `tests/path2_web/fixtures/blind_lines_editor_v1.json`：前端在 jsdom 里搭最小的盲看宿主（编辑器 + `stores/lineDraft.ts`，这一处是盲看那一天），挂 step、打字、Alt+M 标原子，写出的盲看记录和例子的 `create` 逐键相同（连键的先后），再打一个字写出的和 `change` 相同；后端把 `create` 写进临时标注目录通过、重放原样、没有 violations，再把 `change`（base 取存下的修改记录）写上去整批被拒，原因恰好一条 `blind_immutable`，一个文件都不多写。
- `tests/stores.sample-note.spec.ts`（10 例）：选中哪个样本对着哪个、换了选中丢掉没存的；只有字存成 `note`、改成空白去掉、没改不写；标原子存成 `lines`、全删掉什么都不存；整行挑来只记 `from`；compare 下挂 step（块按样本日那一天取），挂了行首没写字存不了（`note`），样本与切法记录同一批写，存后重开、块显示存下的那份；反馈里拨过的那一份样本上挂同一 node 显示的就是它、再拨编号不变；拨过样本日照样拨得动、存得下（D15）；annotate 下挂不上拨不动、存下的行首照样显示（切法记录按样本 pattern 的 app 认）、只改字照样存且不写切法记录；样本不在当前 pattern 下挂不上；补认等你拖一段时 Esc 先退出等待、再按返回 false。
- `tests/annotate.draft-lines.spec.ts` 新加 3 例：`optionalNoteContent` 什么都没有时不存、只有字存 `note`、挂行首 / 标原子 / 整行挑来存 `lines`（挑来的只记出处）。
