# 票 07 测试记录

## 环境

- worktree `impl/07-panel-draft-safe`；`configs/path2_web.yaml` 端口临时改为后端 8087、前端 5187（`git update-index --skip-worktree`，不提交，合回前改回）。
  5187 上的 vite 每次都核过是从本 worktree 起的（`/proc/<pid>/cwd` = 本 worktree 的 `path2_web_ui`）。8087 上没有起后端；8001 / 5171（用户开着的标注工具）没碰。
- `.venv`：完整 `uv sync` 要下载 torch 与十几个 CUDA 包（约 3 GB），第一次下了一小时失败。path2、path2_web、path2_apps 都不 import torch，
  所以改用 `uv sync --no-install-package torch --no-install-package triton --no-install-package cuda-bindings --no-install-package cuda-pathfinder`
  加 15 个 `nvidia-*-cu12`，跑 e2e 时设 `UV_NO_SYNC=1`（免得 `uv run` 再去补装）。后端导入的是本 worktree 的代码（`path2_web.app.__file__` 核过）。
- e2e 一律 `--workers=4`；标注写在每组测试自己起的临时后端、临时标注目录（`e2e/annotationBackend.py`）。

## 前端单测（vitest）

- 改代码前基线（`c471f05`）：137 个文件、1847 例全过。
- 合入调度分支后（`af3133a`）：140 个文件、1889 例全过（新增：焦点守卫、Esc 逐层退、滚动条判定、点一下才关 / 拖开不关、拖完还焦点、`data-feedback-keep` 例外）。

## e2e：基线与改后

| 跑法 | 代码 | 结果 |
| --- | --- | --- |
| 基线：全量 | 基础代码 `c471f05` 的 `path2_web_ui/src`、`tests`、`e2e`，外加本票新 spec 的早期版本 | 35 过、53 败、18 没跑（1.7 小时） |
| 改后：全量减 6 个文件 | `af3133a`（本票 + 合入的调度分支） | 39 过、23 败、14 没跑 |
| 改后：那 6 个文件，`--timeout=60000` | 同上 | 27 例都在 beforeEach 等真后端里的扫描行，同基线 |

- **没有新增失败**：改后失败的 23 例全在基线失败名单里；基线通过的 35 例改后全部通过。改后多过的 4 例：本票新 spec 3 例、调度分支带进来的 `annotate-feature-definition` 1 例。
- 基线的 53 例失败里，3 例是本票新 spec（基础代码上本该不过，见下节），其余 50 例和本票无关：要真后端里某个扫描文件的行（`tr:has-text("2026-06-30 17:52:56")` 等，27 例各卡满 10 分钟）、要真后端的 scan 档 / 扫描对话框 / 截图基线等；测试后端上本来就过不了。
- 改后那 6 个文件（`kline-ctrl-wheel-right-anchor`、`shift-pair-feedback`、`subchart-band-zoom`、`subchart-blankclick-yaxis`、`subchart-scroll-drag`、`subchart-tooltip-crosshair`）
  在基线上全部是卡满 10 分钟的那 27 例；改后用 60 秒超时重跑，26 份错误现场都停在同一处（等那几个真扫描文件的行），最后几例被外层计时停掉，没有跑出不同的失败。

## 新 spec `e2e/feedback-panel-keep.spec.ts`

- 改后单跑 3 例全过（`c7166d2`）。截图 `panel-after-pan.png`：平移后面板还开着、竖带跟着、note 里是「写了半句接着写」。
- 在基础代码上跑同一份 spec（核它真抓得住）：
  - 平移那一例：主图拖动后面板就没了（`fbPanel` 为 null）；
  - 焦点守卫那一例：焦点在面板的 node 按钮上按 Delete 删掉了选着的框；
  - 改栏宽那一例：焦点在 node 按钮上按 Shift+L 收起了左栏。
  - 另用一次性探针（没入库）在基础代码上逐键看焦点在 node 按钮上时：Delete 删框、空格点亮 node 按钮、Shift+B 点亮 box 工具、PageDown 换股（AAPL → MSFT）。
- 副图滚动在无头浏览器里没有能按的滚动条（滚动条浮在内容上，`offsetWidth - clientWidth` 为 0），e2e 只测「拖低分界线、改滚动位置」；按在滚动条上不算点面板外由单测管。

## Shift+L / Shift+R 核一次

- 焦点在 body（面板不抢焦点，打开后的常态）：左栏、右栏照常收起与打开，面板一直开着、整块在视口里、跟着竖带重新落位（不压竖带），草稿原样。
- 焦点在 note 里：打出大写 L、R，不收栏。焦点在面板的按钮上：什么都不做（被焦点守卫挡下）。
- 没出事，不用另加守卫。
