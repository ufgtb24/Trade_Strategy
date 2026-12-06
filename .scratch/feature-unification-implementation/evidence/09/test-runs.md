# 票 09 测试运行记录

本票改前端（path2_web_ui）与三份文档，后端一行没动。下面各次都在提交 `1852d8c`（审查后的修改）上跑，工作区只多一个不入库的临时 playwright 配置。

- **类型检查与构建**：`npx vue-tsc --noEmit` 无输出；`npm run build` 通过（只有 vite 的分块大小提示，和改前一样）。
- **前端单测**（`VITE_API_BASE=http://127.0.0.1:9 npx vitest run`，全部前端单测）：175 个文件、2547 条全过。新加的是 `tests/annotate.exits.spec.ts`（退出的数据层：位置换算、随字移动、恢复、旧形状 note_exits、盲看标记的存法、对照窗里的逐处退出）和 `tests/components.lines-editor-exits.spec.ts`（编辑器里 `to text` 按光标挨着的那一处切换、画法、撤销）。
- **相关测试**（`python3 ~/.claude/skills/test-suite/scripts/select_tests.py --run`，相对调度分支 annotation-path2）：改动 43 个文件，挑出 `cmd:vitest` 一项，ok；没有 unseen。记录 `~/.cache/test-suite/Trade_Strategy-00866f96f8a6/runs/20261206T162042-1347667.json`。
- **e2e**：本机没有 playwright 自带的 chromium，用一个只在本 worktree、不入库的临时配置 `path2_web_ui/playwright.tmp09.config.ts`（系统 Chrome、前端端口 5301、不复用用户开着的前端），后端照 `e2e/annotationBackend.py` 起临时后端加临时标注目录，不碰真标注。`npx playwright test -c playwright.tmp09.config.ts --workers=1` 跑 8 个文件：新加的 `feedback-exit-one-place.spec.ts`（6 条），以及相关的 `feedback-atom-to-text`、`feedback-atom-peek`、`feedback-atoms`、`feedback-lines`、`feedback-hints`、`sample-note`、`feedback-groups`，共 36 条全过（3.6 分钟）。其中 `feedback-atom-to-text` 的期望照本票改写过：`to text` 后原子那一处留下 `{exit, prior: 'atom'}`，不再变回普通的字。
- **研究目录自查**：改动文件里新增的行没有一处引用 `docs/research`；两份旧 spec（`.scratch/annotation-path2/spec.md`、`.scratch/feedback-atom-concept/spec.md`）里原有的引用不是本票加的，没动。
- **第 14 节重数**：`recount_section14.py` 在真标注的一份只读拷贝上（经 `read_annotations` 读）重跑两次，第二次在写问题文件之前，结果与 `recount-section14.txt` 逐字相同，和 spec 第 14 节的数一致。
- **全量**：合回前（用户回话、调度分支合进来之后）再跑，记在这里。
