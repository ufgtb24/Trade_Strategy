# 票 29 测试记录

代码版本：开工基线 20c1a09（调度分支 annotation-path2 上本票认领那一提交；做完时调度分支没有前进，不用合）。本 worktree 自己的 `.venv`（`uv sync`）、前端 `npm ci`。

## e2e 的环境

- 端口：本 worktree 的 `configs/path2_web.yaml` 临时改成后端 8129、前端 5229（`git update-index --skip-worktree`，不提交）；用户开着的标注工具在 8001 / 5171，没碰。e2e 一律临时后端加临时标注目录（`e2e/annotateHelpers.ts` 的 `startBackend`），没写 `annotations/`。全量前端口改回 8001 / 5171、取消 skip-worktree。
- 浏览器：同票 26、28，用系统 Chrome：暂存目录里一份临时配置，照搬项目的 `playwright.config.ts`，只加 `use.channel: 'chrome'`、`outputDir` 放暂存目录、`reuseExistingServer: false`。
- 命令：`PT_TICKET=29 PATH2_E2E_PYTHON=<worktree>/.venv/bin/python npx playwright test -c <暂存目录>/pw-chrome.config.mts <spec…> --workers=1 --reporter=line`。

## 结果

| 命令 | 版本 | 结果 |
|---|---|---|
| `npx vue-tsc -b` | f664339 | 通过 |
| 前端单测整套 `VITE_API_BASE=http://127.0.0.1:9 npx vitest run` | 1a79f57 之后 | 先 1 败：`tests/components/FeedbackPanel.spec.ts` 的按钮清单没有 `to text`（有意的行为变化），补上后 165 个文件、2400 例全过（9cd3c35） |
| e2e feedback-atom-to-text（新） | 4152689 | 先因预置的盲看标记带了 reference 被后端拒收（盲看标记不能带），去掉后 3 过 |
| e2e 17 个 spec（票 26、28 那 16 个：annotate-compare、annotate-samples、feedback、feedback-atoms、feedback-cuts、feedback-deny-add、feedback-groups、feedback-hints、feedback-lines、feedback-panel-keep、feedback-stretch、feedback-verdicts、sample-note、shift-copy-dates、band-cuts、tip-lang；加本票新的 feedback-atom-to-text；按文件给，不带进 shift-pair-feedback） | 9cd3c35 | 65 过、1 败（7.3 分钟）。败的是 feedback-atoms 第 1 例：鼠标挪到原子左边 40px 处要求悬停为空，那里是「突破」，843d7c0 起画成特征名、悬停写它的定义。把 worktree 的 `path2_web_ui/src`、`tests`、`e2e` 换回基线 20c1a09 单跑这一例，同样失败、同一处——不是本票引入的 |
| e2e feedback-atoms（ff180bb：悬停挪到原子前紧挨的普通字「续」上） | ff180bb | 3 过 |
| 代码审查之后 e2e feedback-atom-to-text、feedback-atoms、sample-note | 6499cab | 14 过（1.6 分钟） |
| 代码审查之后前端单测整套 | 6499cab | 165 个文件、2400 例全过 |
| 全量 `run_suite.py run` | 6499cab（端口改回、干净） | `ok=206 known=5`，`new_fail=[]`，`complete=true`；只剩清单里登记过的已知失败 |
| `npm run build`（`vue-tsc -b && vite build`） | 6499cab | 通过 |
| 改动新加的行里 grep `docs/research` | 6499cab | 只有两份审查报告里「没有引用 docs/research」的陈述，代码、测试、注释、文档 0 处 |

## 改了的现有断言

- `path2_web_ui/tests/components/FeedbackPanel.spec.ts`：面板按钮清单多一个 `to text`（有意的行为变化）。
- `path2_web_ui/e2e/feedback-atoms.spec.ts`：第 1 例离开原子后的鼠标位置从左 40px 改到左 6px（落在普通字上）；基线上就失败，与本票无关，顺手修。

## 截图

- `atom-to-text-panel.png`：反馈面板，光标紧贴原子时 `to atom` 旁边的 `to text` 可点（e2e feedback-atom-to-text 第 1 例）。
- `atom-to-text-confirm.png`：侧栏 feedback 页，原子组组头下的确认行 `group 2 samples 1 other_patterns 1 blind_kept 1` 与 `confirm` / `cancel`（第 3 例）。
