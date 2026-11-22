# 票 13 测试记录

环境：worktree 自己的 `.venv`（`uv sync` 建，没借用主目录的）；前端在 worktree 里 `npm ci` 后跑。本票不改界面，没跑 e2e，没动 `configs/path2_web.yaml`。

## 开工前基线（代码 4cc0822，即调度分支 annotation-path2 加认领提交）

| 命令 | 结果 |
|---|---|
| `python -m pytest -p no:cacheprovider tests/path2_web tests/scripts` | 1167 通过、2 跳过、1 失败（`test_serialize_tbseg_walked_from_container`，读本机没有的 `datasets/pkls/ACUT.pkl`，前几张票记过） |
| `npx vitest run`（path2_web_ui） | 138 个文件、1856 例全过 |

## 改完、审查修改之后（代码 c8c6a92）

| 命令 | 结果 |
|---|---|
| `python -m pytest -p no:cacheprovider tests/path2_web tests/scripts` | 1202 通过、2 跳过、1 失败（同上那一例，与本票无关） |
| `npx vitest run`（path2_web_ui） | 138 个文件、1862 例全过（多出的 6 例是例子文件里新加的 6 个并上切法记录的例子） |
| `npx vue-tsc --noEmit -p tsconfig.json` | 0 个错误 |
| 改动文件新加的行 grep `docs/research` | 空 |
| 真数据核一次接通（`real_data_check.py`，见同目录 `.out`） | 见下 |

真数据核一次接通（当前 new_step，app_ver 5b25f7264e95fc23；两份切法记录只写在 scratchpad 的临时标注目录里）：

- GOVX f-pc-107：不带切法记录时 `unmatched`、没有还没评的日子；并上阶跃 07-25→08-01 那份后 `unjudged`，还没评的日子正是 08-09、08-15。和 spec 写的一致。
- GOVX 那份切法记录的核对：这一版买点用的阶跃是 07-28～08-01（hit 3、4），终点 08-01 和用户的同一天、差 0 根；用户那段里另有一段没进任何 hit 的阶跃 07-25～07-26（上一版存下的那段），两段不共用 K 线，归类 `split`。
- JZ 那份切法记录（阶跃 01-05→01-13）：这一版那里没有 hit，阶跃只有两段候选，都是旧平台候选里的子段：01-04～01-11（spec 说的那段）报起点差 −1 根、终点差 −2 根，和 spec 一致；另一段 01-04～01-06（一个 01-09 就结束的平台候选里的阶跃）报起点 −1、终点 −5。终点在两项里不同（`varied` 为真），归类 `off`。
