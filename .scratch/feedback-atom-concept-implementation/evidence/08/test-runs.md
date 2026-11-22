# 票 08 测试记录

代码版本：04c7260（之后只改了本目录下的证据文字）。worktree 工作区干净。

## 环境

worktree 自己的 `uv sync` 两次都卡在下载 torch 与 nvidia 包上（第一次约 70 分钟后报错退出，第二次重试约 11 分钟仍在下载，按进程号 3304257 停掉）。后端测试改在 scratchpad 里用 `uv venv` 新建的环境里跑（只装 pytest、pandas、numpy、pyyaml、fastapi、uvicorn、sse-starlette、httpx、ruamel.yaml、akshare、curl_cffi、yfinance；本项目没有装进去，导入的是 worktree 根目录的代码），没有借用主目录的 `.venv`。前端在 worktree 里 `npm ci` 后跑。

## 结果

| 命令（worktree 根目录） | 结果 |
|---|---|
| `python -m pytest -p no:cacheprovider tests/path2_web tests/scripts` | 1167 通过、2 跳过、1 失败；失败的是 `test_serialize_tbseg_walked_from_container`（读本机没有的 `datasets/pkls/ACUT.pkl`，前几张票记过，与本票无关） |
| `python -m pytest tests/path2_web -k annotation` | 665 通过 |
| `npx vitest run`（path2_web_ui） | 138 个文件、1855 例全过（开工前基线 137 个文件、1847 例全过） |
| `npx vue-tsc --noEmit -p tsconfig.json` | 0 个错误（开工前基线同样 0 个） |
| 改动文件里新加的行 grep `docs/research` | 空 |

## 真标注重放核对（只读）

`real_replay_check.py` 用改之前（cf0cda1）和改之后的 `store.py` 各经 `read_annotations` 读一遍 `annotations/`（321 个批次、18 条反馈、16 个样本、17 个框），state、conflicts、unsynced、violations、next_seq、ignored_files、machines、merges 逐键相同；revs 只多一个空的 `annotated_cut` 桶。输出见 `real_replay_check.out`。
