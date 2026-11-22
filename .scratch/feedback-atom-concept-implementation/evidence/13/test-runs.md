# 票 13 测试记录

环境：worktree 自己的 `.venv`（`uv sync` 建，没借用主目录的）；前端在 worktree 里 `npm ci` 后跑。本票不改界面，没跑 e2e，没动 `configs/path2_web.yaml`。

## 开工前基线（代码 4cc0822，即调度分支 annotation-path2 加认领提交）

| 命令 | 结果 |
|---|---|
| `python -m pytest -p no:cacheprovider tests/path2_web tests/scripts` | 1167 通过、2 跳过、1 失败（`test_serialize_tbseg_walked_from_container`，读本机没有的 `datasets/pkls/ACUT.pkl`，前几张票记过） |
| `npx vitest run`（path2_web_ui） | 138 个文件、1856 例全过 |

## 改完（代码 5d86c59）

| 命令 | 结果 |
|---|---|
| `python -m pytest -p no:cacheprovider tests/path2_web tests/scripts` | 1201 通过、2 跳过、1 失败（同上那一例，与本票无关） |
| `npx vitest run`（path2_web_ui） | 138 个文件、1862 例全过（多出的 6 例是例子文件里新加的 6 个并上切法记录的例子） |
| `npx vue-tsc --noEmit -p tsconfig.json` | 0 个错误 |
| 改动文件新加的行 grep `docs/research` | 空 |
| 真数据核一次接通（`real_data_check.py`，见同目录 `.out`） | GOVX f-pc-107 并上切法记录后 08-09、08-15 成还没评；JZ 那份核对报起点差 1 根、终点差 2 根（对 app 的 01-04→01-11） |
