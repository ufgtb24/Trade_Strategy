# 票 05 测试记录

代码版本：提交 2da4484945f6ec957e5c3032887ea1d6bd31f65c（本票分支最后一个改代码的提交，已合进调度分支 d84aaf4），工作区干净；各命令都在 worktree 根目录、worktree 自己的 .venv 下跑。

| 命令 | 结果 |
|---|---|
| `uv run pytest -q tests/path2_web tests/path2_apps tests/path2 tests/scripts` | 2123 通过、2 跳过、6 失败 |
| 其中本票新加与改到的：`tests/path2_web/test_annotation_round_checks.py`、`test_annotation_ledger.py`、`test_annotation_plan_marks.py`、`test_annotation_revision.py` | 全过 |

6 个失败都和本票无关，和票 04 记的是同一批：
- `tests/path2_web/test_serialize_tbseg.py::test_serialize_tbseg_walked_from_container`：本机完整行情目录缺 `datasets/pkls/ACUT.pkl`。
- `tests/path2/atoms/test_throwback_v4.py` 四例、`tests/path2/test_self_contained.py::test_no_breakoutstrategy_imports_in_path2`：本票没动 `path2/` 与 `tests/path2/`（`git diff --name-only d84aaf4...HEAD -- path2/ tests/path2/` 为空）。

`tests/scripts/test_data_download.py` 里切节点的那一例用的是假的换节点进程，不碰 Clash。

收尾自查：改动的新增行里 `docs/research` 只出现在 `evidence/05` 两份审查报告里（检查项的名字，不是引用）；代码、测试、skill、spec 改动行里没有。

## 真数据只读核对（不写任何文件）

脚本 `realcheck.py`（同目录；在 worktree 根目录 `uv run python .scratch/feedback-atom-concept-implementation/evidence/05/realcheck.py` 重跑；只经 `read_annotations` 读真标注，结果随标注会变）。2026-11-22 跑的结果：

- new_step 用户挑的反馈 18 条，6 条是多行 note（CPOP f-pc-109、CYPH f-pc-111、GOVX f-pc-107、JZ f-pc-108、YYAI f-pc-112、f-pc-113），按句核共要 15 行各有去处；这 6 条都不共享 issue。f-pc-113 没写「1.」「2.」，行号照换行数，和用户写了编号的几条一样认得出。
- 摘要里 JZ 那条按「第 1 行 > …」逐行标号，单行的 f-pc-104 照旧整段引用。
- 读法句子在真数据上写得出：`读法（会话读出）：f-pc-108/1 #74fd7b 读作：「机构吸筹不足」是理由，不译成条件`；第 4 行拒写，报出有字的是第 1、2、3 行。
