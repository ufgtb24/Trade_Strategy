# 票 25 测试与验收记录

代码版本：impl/25-drop-set-definition 尖 `ca294e7e`（含审查修复），基于 annotation-path2 `90850853`；跑全量前已合进调度分支（已是最新，无新提交）。工作区干净，`configs/path2_web.yaml` 已改回原端口、取消 skip-worktree。

| 验收项 | 命令 | 结果 |
| --- | --- | --- |
| 没人再引用 | `git grep setDefinition -- ':!.scratch' ':!docs/research'` | 空（退出码 1） |
| 前端构建含类型检查 | `cd path2_web_ui && npm run build`（`vue-tsc -b && vite build`） | 通过（`01f6980c` 上跑；审查修复只改两处文件头注释） |
| 前端单测 | `cd path2_web_ui && VITE_API_BASE=http://127.0.0.1:9 npx --no-install vitest run` | 160 个文件、2204 例全过（`01f6980c`），含 `tests/components.definition-field.spec.ts` |
| 改定义的 e2e | 端口临时改 8125 / 5225（skip-worktree），`cd path2_web_ui && npx playwright test e2e/annotate-feature-definition.spec.ts`；后端由 `e2e/annotateHelpers.ts` 的 `startBackend` 起在临时标注目录上 | 1 例通过（`ca294e7e`），无新增失败 |
| 研究目录不被引用 | 改动文件里 grep `docs/research` | 空 |
| 全量 | `python3 ~/.claude/skills/test-suite/scripts/run_suite.py run`（`ca294e7e`） | collected=2421、ran=2421、complete=true；只有清单里已登记的 6 例已知失败（test_throwback_v4 四例、test_self_contained 一例、test_serialize_tbseg 一例），无新增失败；vitest 整条 ok。记录：`~/.cache/test-suite/Trade_Strategy-00866f96f8a6/runs/20261202T042112-299346.json` |
