# 页面测试的后端盯梢收窄到接口层

Status: ready-for-agent
Progress: in-progress
Blocked by: 04
Claimed: 2026-12-11 parallel-tickets ticket-07 @ worktree impl/07-narrow-backend-watch

本文件中所有项目内路径均相对 repo root。

## Purpose

只改引擎或 app 的票不再被挑中全部 56 个页面测试（每次约 5 分钟）；改前端、接口层时照旧挑中相关的。

## Source

- spec `.scratch/e2e-suite/spec.md`：「三、e2e 清单」C2 末尾「票 03 合回后用户改定」那一条（范围、理由、代价）；「各票共用的执行边界」。
- 票 03 的完成记录「先看这条：挑相关的范围」：改后端、引擎、任何 app、配置或 Python 依赖都挑中全部的原因。
- test-suite skill：`~/.claude/skills/test-suite/SKILL.md` 的「慢清单」（「按测试查的行为写盯着的路径」「清单与代码同步」两条，2026-12-11 `~/.claude` 提交 dce5558）与「接入项目」（修改清单的流程、第 5 步验证）。
- 代码：`scripts/e2e_suite_manifest.py`（模块说明第 5 条与 `BACKEND`：点名了 `e2e/` 里 Python 脚本的单元整个盯 `path2_web`、`path2`、`path2_apps`、`configs`、`pyproject.toml`、`uv.lock`）；同步检查 `tests/test_e2e_suite_manifest.py`；清单 `.test-suite-e2e`；`CLAUDE.md`「开发环境」测试一条里「改后端、引擎、app、配置或 Python 依赖时会挑中全部」那句。

## Inherited Direction

- **照 test-suite「接入项目」修改清单的流程做，盯着的路径照它「慢清单」里「按测试查的行为写」那条原则推**（用户 2026-12-11 定）：本票是替 test-suite 在本项目里走一遍修改清单，原则在 test-suite，本项目的具体路径与推算脚本在项目里。
- **页面测试的后端只盯会直接影响界面行为的部分**（用户 2026-12-11 定，spec C2）：接口层 `path2_web/`、网页配置 `configs/path2_web.yaml`、各 app 的 `mapping.yaml`（接口层直接读）。引擎 `path2/`、app 的其余文件、其余配置、Python 依赖交给 pytest。防的是只改引擎或 app 的票白花 4.5 分钟；标准化之前这类改动本来就不跑页面测试，收窄后不比以前差。
- 这个范围是写规格时定的起点（待验证）：实现中发现别的引擎或 app 文件也被接口层直接读、改了会直接改变界面行为的（像 `mapping.yaml` 那样），照同样的理由加进来，在完成记录里列出；不要因此退回整目录盯。
- 共用执行边界全部。

## What to build

- `scripts/e2e_suite_manifest.py`：后端那一档改成上面的范围；模块说明第 5 条照改，写清理由（页面测试查的是界面怎么反应，不查扫描结果；引擎、app 改坏到后端起不来由 pytest 全量报）与代价（种子扫描用到的 app 改到种子没命中，要等碰界面的票或手动全跑才报）。
- 重跑脚本重写 `.test-suite-e2e`，同步检查照旧通过；照 test-suite「接入项目」第 5 步验证（`collect` 报 `match=true`）。
- `CLAUDE.md` 测试一条里「改后端、引擎、app、配置或 Python 依赖时会挑中全部」那句照新范围改，挑中全部的说法与用时按实测改写。

## Scope and exclusions

- 不改前端那几档的推法，不改清单的单元、参数与已知失败。
- 不改 test-suite skill（盯着的路径是项目自己的事）。

## Acceptance criteria

- 只改一个引擎文件（如 `path2/dag/_solve.py`）、只改一个 app 的非 `mapping.yaml` 文件（都在暂存改动上试，不提交）：`select_tests.py --manifest .test-suite-e2e` 一个页面测试单元也不挑。
- 只改 `path2_web/api.py`、只改 `path2_apps/new_step/mapping.yaml`、只改 `configs/path2_web.yaml`：照旧挑中点名了后端脚本的那些单元。
- 只改一个前端组件：挑中的与改动前相同。
- 上面每次试验的输入与 `changed= picked=` 输出写进完成记录。
- 同步检查通过；`.test-suite` 全量照实施票规则跑；页面测试按 `CLAUDE.md` 测试一条的规矩跑（本票不改页面测试与产品代码，合回前挑出的一批按改动挑，多半为空）。

## Comments

- 2026-12-11 写票：用户在与写规格的会话的对话里同意（「好」）。人审来源——挑不挑由上面的试验判明，没有只有用户能判断的部分，不设人审闸。前置票 04：它也在重写清单。
- 2026-12-11 票 04 合回（c39133e2）后改了 Purpose 里的页面测试个数与用时：票 04 把默认不跑的 10 个文件挪进清单，现为 56 个、挑中全部约 5 分钟（票 04 实测 301 s）。
