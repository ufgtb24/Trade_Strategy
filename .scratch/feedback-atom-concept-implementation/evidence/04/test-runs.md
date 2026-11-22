# 票 04 测试记录

代码版本：工作区 = 本票分支审查修正后的提交（完成记录里写提交号）；各命令都在 worktree 根目录、worktree 自己的 .venv 下跑。

| 命令 | 结果 |
|---|---|
| `uv run pytest -q tests/path2_web tests/path2_apps tests/path2` | 2083 通过、2 跳过、6 失败 |
| `uv run pytest -q -p no:cacheprovider tests/scripts` | 15 通过 |
| `uv run pytest -q tests/path2_web/test_feature_checks.py tests/path2_web/test_annotation_ledger.py tests/path2_web/test_annotation_round_checks.py tests/path2_web/test_annotation_revision.py` | 339 通过 |

6 个失败都和本票无关：
- `tests/path2_web/test_serialize_tbseg.py::test_serialize_tbseg_walked_from_container`：`FileNotFoundError: datasets/pkls/ACUT.pkl`，本机完整行情目录缺这只股票（票 01、02、08 记过同一条）。
- `tests/path2/atoms/test_throwback_v4.py` 四例、`tests/path2/test_self_contained.py::test_no_breakoutstrategy_imports_in_path2`（`path2/GLOSSARY.md` 里有 BreakoutStrategy 字样）：本票没动 `path2/` 与 `tests/path2/`（`git diff --name-only 779ae60...HEAD -- path2/ tests/path2/` 为空），这几例跑的代码和基线逐字相同。

收尾自查：改动文件的新增行里 grep `docs/research` 为 0 处（`git diff 779ae60...HEAD | grep '^+' | grep -c docs/research`）；旧 spec 里原有的研究目录引用是之前就有的，不是本票加的。

## 真数据只读核对（不写任何文件）

脚本存在同目录的 `realcheck.py`（在 worktree 根目录 `uv run python .scratch/feedback-atom-concept-implementation/evidence/04/realcheck.py` 重跑；只读，结果随标注和 app 改版会变）：用 `read_annotations` 把真标注读进内存，加一个带条目的假特征「派发」（编号 w-pc-999，定义照 spec 第 10 节「内容」写成四段写法，含 7 张例图），在真的 new_step mapping 上跑；「no_dump 引了第 1 种」只改在内存里的 mapping 副本上，真账本一行没加。

- K6：只列出 `plateau.no_dump`（mapping 说明「机构已经派发获利」+ 账本第 11 行）和 `plateau.new_calm`（账本第 3 行写着「加了派发作废后它单独挡掉 14 天」，只是提到）。`step_vol` 那几条（「平台交界放量」里的「放量」）没出现：特征「放量」「平台交界放量」都不是四段写法，长名也占住了「放量」。内存里给 no_dump 那一行加上引用后，只剩 new_calm。
- 被点名的特征：底部平稳（f-pc-108）、站上新平台（pattern 定义）、放量（pattern 定义与 4 条反馈）、派发（6 条反馈）。
- 例图考题（no_dump 引第 1 种、拿来挡，现在工作区里的 new_step 与默认参数，只读训练段副本）：7 张里对不上 2 张——「算」的 TNXP 2024-12-17 起 20 个交易日一天都没认出；「不算」的 CAPR 2025-12-05 认出了。IZM 2024-04-16 那天 plateau 上没有事件，判不了。其余 4 张对上（IXHL 07-24～08-06 最早认出的那天是 05-02 起那次旧阶跃的事件，输出里写明了是哪个事件）。这只是工具接通的核对，不是 MB-V5 回归：派发还没写进特征定义、no_dump 也还没引它，回归归票外第 1 件事。
- 四项核对（加一条有一种就算）：① 列出 no_dump 那一行的引用与 new_calm 那一处提到；② 列出 6 条反馈 note 与账本两行用户原话；③ 因 new_calm 那一处没写怎么用，正样本与旧反馈都列；④ 判为变宽。
