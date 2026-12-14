# 票 01 的测试运行

被测代码：分支 `impl/01-one-mention-rule` 提交 `ba32a07aab113d20b72f327cea05dfa07fb104ca`（审查修改之后，并已合进含票 02 的调度分支 annotation-path2 9d46d49；之后只改了证据脚本与本文件）。e2e 与前端例句表跑在合进票 02 之前的 26f18ae 上，合进来之后前端只改了注释（全量里的整套 vitest 与 `npm run build` 在 ba32a07 上重跑过）。

| 跑了什么 | 命令 | 结果 |
| --- | --- | --- |
| 共用例句表，后端 | `uv run pytest tests/path2_web/test_annotation_mentions.py` | 41 例逐处对上（连同覆盖类别、第 13 节 16 行的自检共 44 个测试） |
| 共用例句表，前端 | `VITE_API_BASE=http://127.0.0.1:9 npx vitest run tests/annotate.mention-examples.spec.ts`（path2_web_ui 里） | 41 例逐处对上（+1 例位置换算） |
| 相关测试（test-suite 挑选，32 个单元含整套 vitest） | `python3 ~/.claude/skills/test-suite/scripts/select_tests.py --run` | ok=32 |
| 前端构建（含类型检查） | `npm run build` | 退出码 0 |
| e2e（临时后端 + 临时标注目录；本机没有 playwright 自带的 chromium，用系统 Chrome、前端端口 5301 的临时配置，用完已删） | `npx playwright test -c <临时配置> e2e/feedback-hints.spec.ts e2e/feedback-atoms.spec.ts e2e/feedback-atom-to-text.spec.ts e2e/feedback-atom-peek.spec.ts e2e/sample-note.spec.ts e2e/feedback-lines.spec.ts e2e/annotate-feature-definition.spec.ts e2e/feedback-groups.spec.ts` | 32 passed。改动前第一次跑时 feedback-hints 的「提示」一例按旧认法期望「缩量」2 处，照新认法改了期望（见提交 6eee7fc） |
| 全量 | `python3 ~/.claude/skills/test-suite/scripts/run_suite.py run` | 合票 02 之前（26f18ae）ran=2498、ok=207；合票 02 并对齐之后（ba32a07）ran=2542、ok=208。两次失败的都只有清单里登记过的已知失败（throwback_v2/v4、self_contained、bb_v1、serialize_tbseg 共 8 条，known=5 个单元） |
| 真标注拷贝上的重数 | `named_detail.py`（改动前后各一次，输出 named-before.txt / named-after.txt） | 「放量」被点名从 5 处降到 1 处：少掉的 4 处（f-pc-94、f-pc-95、f-pc-107、f-pc-108）都是原子「持续放量」里的「放量」，和 spec 量的 4 处一致；别的特征逐处不变 |
| 真标注拷贝上前后端逐处核对 | `dump_inputs.py` + `cross_check.ts` | 经存储的读法（text_marks）取 28 条记录的原话（反馈、样本、pattern 定义、特征定义、框 note）、50 处，前后端 0 处不同 |
