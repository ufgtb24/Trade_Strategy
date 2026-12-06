# 票 04 代码审查：Standards（独立子代理，固定点 b45de81，审到 9d2d1dc）

没有硬性违规。有一处轻度违反用词规则，其余是一处取舍和几处小毛病。

## 一、对照文档标准

1. R20 用词，轻度违反（spec 第 11 节 R20：规则文字里指原话中的一处，要写「引用」，不写「原子」）。
   - `path2_web/annotation/feature_checks.py:32` 口径说明写「主动引用是这一行第几个原子」；
   - `Place` 的 docstring（`feature_checks.py:164`）写「nth 是主动引用在这一行第几个原子」；
   - 摘要输出已改成「第 N 个主动引用」，口径说明和输出说法不一致。
2. 术语首名，取舍问题（CLAUDE.md「上下文入口」：输出只用词表第一个名字）：新节里「positive sample 原话 / feedback 原话」和「正样本收的框 / 负样本收的框 / 带 lines 的反馈」混用；revision.py 原有代码大量用「正样本」，spec 第 9 节自己也混写。
3. 其余满足：中文 docstring 写了用途和参数；代码里没有具体特征的名字；新增行不含 `docs/research`；证据脚本由 cc 运行，用 argparse 不受限；`by_feature` 只给会话摘要用，不碰后端投影层红线。

## 二、代码坏味道（都属取舍）

- Duplicated Code：`revision.py` 三处同一形状 `f"[{sym} {span}]({ctx_link(sym, start)})" if ctx_link else f"{sym} {span}"`。
- Repeated Switches：按（记录种类, 来源）分类的逻辑散在 `Place.counted_as` / `Place.aside`、`revision._PLACE_KIND`、`_place_ref` 的 if 链、`_place_line` 里重推的 `r.kind == "feedback" and r.source == "picked"`。
- Primitive Obsession：`counted_as` 返回裸字符串；`revision.py` 直接写 `"marked"` / `"auto_matched"` / `"picked"`，而常量已有；`ByFeature.unlinked`、`duplicates` 是裸元组；`ExcludedDay.example: object`。
- Mysterious Name：`fid` 在 feature_checks 指特征编号，在 `_still(fids, …)`、`_no_mention_lines` 里指反馈编号；`place_now` 与别处 `now` 不一致。
- Data Clumps：`ctx_link`、`now`、`cuts`、`fbs`、`current` 一起在几个渲染函数间传递。
- 原有重复（不算本票引入）：四项核对仍用 `_mentioned(_marks(...))` 读反馈与样本原话、不传名字历史，和新的 `mention_places` 走同一批文字，以后可能分叉；属票 05 / 06 范围。
