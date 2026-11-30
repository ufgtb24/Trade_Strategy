# 票 15 测试记录

代码版本：开发到 65ac7b5d（审查修正），c836f959 只加证据与说明书文字，db29383f 合进调度分支 annotation-path2 到 87984cf8（票 21 合回，只动会话侧模块、annotation-round skill 与测试，不碰 `path2_web_ui/`）。worktree 自己的 `.venv`（`uv sync`）、前端 `npm ci`。e2e 跑前按调度要求把本 worktree 的 `configs/path2_web.yaml` 端口临时改成后端 8095、前端 5195（`git update-index --skip-worktree`，不提交），确认 5195 上的 vite 是从本 worktree 起的；基线与改后在同样设置下跑；跑全量之前已改回原值并取消 skip-worktree。

## 结果

| 命令 | 开工前基线（b7b625d） | 改后 |
|---|---|---|
| e2e 8 个现有 spec（`--workers=1`）：feedback-lines、feedback-panel-keep、feedback、feedback-verdicts、feedback-cuts、feedback-deny-add、shift-copy-dates、annotate-samples | 32 例：31 过、1 失败——`feedback.spec.ts:640`（第 905 行，拖竖带边时光标应为 `ew-resize`，实为 `crosshair`） | 65ac7b5d 上同 8 个 spec 加新的 `feedback-atoms.spec.ts` 共 35 例：34 过、1 失败——仍是 `feedback.spec.ts:640` 同一行。它在 e776539 上那一轮过了，属基线就有的偶发，与本票无关。没有新增失败 |
| 新 e2e `feedback-atoms.spec.ts` | — | 3 例全过（65ac7b5d；合回前只改了注释，在合进调度分支后的版本上重跑一次，见文末） |
| 其余 e2e spec | — | 没跑：`e2e/` 里驱动反馈面板原话的只有上面 6 个（按 `feedback-note`、`feedback-panel` 查）；`shift-pair-feedback`、`annotate-open-by-symbol`、`columns` 只提到反馈页签或别的入口，不碰编辑器 |
| `npx vue-tsc --noEmit` | — | 0 错误 |
| 全量（`run_suite.py run`，db29383f，端口已改回） | — | `final: known=3 ok=206`；2404 例全跑完（complete=true）。失败的只有清单里登记过的已知失败（throwback_v4 四例、test_self_contained、test_serialize_tbseg），vitest 整条通过 |
| 改动文件新加的行里 grep `docs/research` | — | 0 处（旧 spec 里原有的几行不是本票加的） |

中途一次：改 `FeedbackPanel.vue` 的 `dropped` 悬停文字时 e2e 正在跑，`feedback-lines.spec.ts` 那一轮按旧文字断言失败；跟着改了断言、单独重跑 3 例全过，之后整批重跑也过。

## 新 e2e `feedback-atoms.spec.ts`（临时后端 + 临时标注目录，只写临时目录）

1. 写一句，Shift+← 选中自己打的两个字，点 `to atom`：高亮层里出现原子；悬停在原子上，文本区的悬停换成原子的提示（D6），移开就没有；不挂行首按 Enter，存成 `lines: [{body: ['突破后持续', {atom: '阴跌'}, '了']}]`、不带 `nodes`、`issue`，`note` 是 `突破后持续阴跌了`；刷新后重开，字与原子原样。另一天先只写一句存成旧形状，再打开按 Alt+M 标一个原子，存成新形状、`note` 一字不差。截图 `feedback-atoms-panel.png`（e2e 产物，不入库）。
2. `ab[持续阴跌]cd`：光标在原子后 Backspace 整个删、光标落到原子起点；Ctrl+Z 回来、Ctrl+Y 再删、Ctrl+Shift+Z 到头不变、Ctrl+Z 回来；再 Backspace 整删后用 `document.execCommand('undo')` 让浏览器自己撤销，也换回原子——这证明整删之后浏览器的撤销记录还在（右键菜单的「撤销」不变灰靠它）、浏览器自己撤销时 `input` 里的兜底生效；这条路不发能截下的 `beforeinput`，真右键菜单多半走 `beforeinput` 那条（`onBeforeInput` 截下），自动测试点不到，没测；点进原子 20%、80% 处，光标吸到前、后边；从原子中间按住往右拖到行末，松手后选区是 [2, 8]；接着写一段很长的话让这一行在框里滚动，滚到底，高亮层与文本区去掉内边距后的折行宽、内容高、滚动位置都相等，原子还在。
3. CDP 模拟组字：`[阴跌][横盘]` 两个原子之间组字上屏「又」、最前面上屏「先」、最后上屏「了」，字都落在原子外、两个原子完整；组字中 keyCode 229 的 Enter 不存、Esc 不关面板；之后 Ctrl+Z 撤回上一次上屏的 `jia`；Esc 关面板、这一天没有记录。

## 单测（vitest）

- `tests/annotate.atom-text.spec.ts`：原话 ↔ 存储格式往返（含生僻字、emoji）、去掉标记后等于这一行的字；碰到原子的改动整个删（从末尾删一个字、中间插字、选区盖住半个）、整个落在删掉的段里随字没了、紧前紧后打字不碰它、两个原子中间打字；普通字紧跟同样字的原子时往回删、Ctrl+Backspace、Delete、选中原子再删各认对一次；吸附（点进去、方向键、鼠标拖、Shift+方向键缩回）；标原子（去首尾空白、只有空白、碰到原子不标）；粘贴带换行分原子。
- `tests/annotate.edit-history.spec.ts`：撤销只换回原话、行首照现在的；整删的原子撤销后回来、重做又删；另起一行、并回上一行撤得回；另起一行后在新行挂了 node 再撤销，字不重复；点 node 按钮另起的一行撤销时留下；连着打字并成一步；撤销后再改丢掉重做；最多留 200 步；编辑器之外只改行首、多一行空行认得出，别的清空重来。
- `tests/annotate.draft-lines.spec.ts` 新加「原子」一组：已存的原子打开成区间；只标原子不改字也算改了原话（存成带原子的 body、不再带共享标识）；原话连同原子没改原样存回、共享标识留着；另起一行、并回上一行、粘贴拆行时原子跟着走；标了原子就存成新形状（D11）。
- `tests/components.lines-editor-atoms.spec.ts`（jsdom 里接一个最小宿主）：Alt+M 与 `to atom` 标原子、按钮灰不灰；Backspace / Delete 整删、Ctrl+Z / Ctrl+Y；直接改值碰坏原子整个删；撤销不动宿主后来挂上的行首；Shift+Enter 后撤销并回一行；点进原子吸到边上；组字中的按键编辑器不接。
- `tests/components/FeedbackPanel.spec.ts`：面板里的按钮多一个 `to atom`；`issue leaving` 的悬停文字改成「挂了行首或标了原子」。

## 截图 `feedback-atoms-zoom.png`

面板在 3 倍像素下的特写（32efe2c～755ccf5 之间的代码，原子的画法此后没改）：两行原话，第一行三个原子（含两个挨着的「持续阴跌」「缩量横盘」），第二行三个原子，其中一个跨折行。用一个照 `feedback-atoms.spec.ts` 开头步骤临时写的 spec 截的（临时后端加临时标注目录），截完删掉、不入库。看灰底与字对齐、相邻两个原子靠左边的深色竖条分开。

## 合进调度分支之后

db29383f 之后只改了 `feedback-atoms.spec.ts` 的注释（把「右键菜单走的就是它」写准）和本目录的证据文字。照规矩只重跑改到的测试文件：同样把端口临时改成 8095 / 5195 跑 `feedback-atoms.spec.ts`，3 例全过；随后端口改回原值、取消 skip-worktree。全量在 db29383f 上跑过，此后没有改生产代码。
