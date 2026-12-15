# 票 14：两台机器读得了、现有标注重放不变（共用执行边界第 10 条）

## 现有标注批次重放逐键不变

拿主目录 `annotations/` 的一份副本（2026-12-15，346 个批次文件，拷进 scratchpad、用完删掉），分别用调度分支 `annotation-path2`（合进票 17 之后、本票合回之前）的 `path2_web/annotation/store.py` 与本票的 `store.py` 各重放一遍：

- 原有的每个键（state、conflicts、unsynced、violations、fingerprint、merges、name_history、revs、next_seq、ignored_files、machines）逐字一样；
- 本票只多一个键 `sample_judged`（页面上各天的样本最后一次变的那条修改），副本上 25 项（现有样本 16 张；删掉、挪走过的那几天也在里面）。

脚本是一次性的（scratchpad，不入库）：用 importlib 载入旧版 `store.py`，`read_annotations` 两遍，逐键 `json.dumps(sort_keys=True)` 比。

## 账本里用了新种类之后，旧版代码报错、不读错

账本（`path2_apps/<app>/mapping.yaml` 的会话段，随 git 走、不走 Syncthing）里有了 `sample <股票> <日期>` 一处之后，调度分支的旧版 `ledger.py`：

- `shape_problems` 报「认不出的种类 'sample'」，`read_session` 拒读（会话段读不了），`/mappings` 的 `session_problem` 里看得到；
- `status_inputs` 读不了给 `({}, {})`：那台机器上反馈状态暂时不按他说的逐天与原因标签算，直到更新代码。

没用这个种类的账本，新旧两版读出一样。另一台机器 pull 到带 `sample` 的 mapping 时，代码同时更新（同一个 git 仓库），一般不会出现只更新一半的情形；上线时（票 25）两台一起更新。

## 页面

- `/mappings` 多一个键 `said_samples`、`GET /annotations` 多一个键 `sample_judged`：旧版前端不读它们，照旧画页面样本（看不到对话样本）。
- 新版前端遇到没有 `said_samples` 的旧后端：当空（`saidOn` 收 `undefined`）。
