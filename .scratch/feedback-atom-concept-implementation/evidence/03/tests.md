# 测试记录（代码提交 d1a4575；跑测试时代码与 SKILL.md 无未提交改动）

- `uv run pytest tests/path2_web/test_annotation_cutoff_chart.py -q`：7 passed in 0.86s
- `uv run pytest tests/path2_web -q`：1 failed, 1133 passed（-x 停在第一处）；唯一失败 `test_serialize_tbseg.py::test_serialize_tbseg_walked_from_container` 读 `datasets/pkls/ACUT.pkl`（完整行情里没有这只股票，FileNotFoundError），与本票改动无关；剔除它后 1195 passed, 2 skipped。
- 变异核对（scratchpad 一次性脚本，不入库）：把截窗改成多画当天之后一根，`test_last_bar_is_today_and_nothing_after` 失败；把当天改成往后取交易日，`test_non_trading_days_snap_backward_or_inward` 失败。

## 按审查修过之后（代码提交 2acc111）

- `uv run pytest tests/path2_web/test_annotation_cutoff_chart.py -q`：7 passed（测试条数不变；在非交易日那一条里加了一段断言：段止于给定的周六当天照画、往前收到周五）。
- `uv run pytest tests/path2_web -q --deselect tests/path2_web/test_serialize_tbseg.py::test_serialize_tbseg_walked_from_container`：1195 passed, 2 skipped（剔除的那条原因同上）。

## 合进调度分支最新（合并提交 f3a9739，带入票 01、02 的改动）之后

- `uv run pytest tests/path2_web -q --deselect tests/path2_web/test_serialize_tbseg.py::test_serialize_tbseg_walked_from_container`：1223 passed, 2 skipped。

## 最后一次（代码提交 6bed54b，只改了 SKILL.md 一句与本文件措辞；调度分支没有再前进）

- `uv run pytest tests/path2_web -q --deselect tests/path2_web/test_serialize_tbseg.py::test_serialize_tbseg_walked_from_container`：1223 passed, 2 skipped。
