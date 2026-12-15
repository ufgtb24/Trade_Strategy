# 票 11 证据索引

改前代码 = 认领提交 `8e03f087`（与 annotation-path2 的分叉点）；改后代码 = 本票分支审查修完的 `d7c3b642`，之后只加了证据文件与 `feedback-skill-days.spec.ts` 的第二例（只改测试，单跑过）。

真标注、真账本、主目录轮次目录全程没写：输入一律拷到会话临时目录（不进 git）；主目录 `path2_apps/new_step/mapping.yaml` 开工时与收尾时 sha256 都是 `048f6651…41c`，主目录 `outputs/annotation_rounds/new_step/` 没有 `questions/`。

| 文件 | 是什么 | 对应验收 |
|---|---|---|
| `rule_one.py` → `rule-one.md` | 在 11-16-2 那份账本的拷贝上（转成新格式）重演 11-17：会话从他对读法的回答推出 QBTS 05-08、05-09「还算」要记成他说的 → 拒；同一推断记成 skill 判的；他那条点名 05-08→05-09 的消息说不算 → 记成他说的，skill 那两条换掉（挪进 overruled）。对话记录照他输入历史里的原字写成一份（那天的会话记录已被清掉） | 1 |
| `skill-days-panel.png`、`day-question-card.png` | 页面测试 `e2e/feedback-skill-days.spec.ts` 两例的截图。第二例：读不出的那天摆成逐天题，卡片带他标的那天、原话连同 nodes 与 stretch、特征定义，不标 rec；点 upheld 存成带题号、反馈编号与日期的回答记录，题不再摆着，那天成了他说的。第一例：反馈面板里 skill 判的单列（`skill_upheld` / `skill_cleared`），每天 `upheld` / `cleared` 一点就改判；测试同时核「改好了」不含 skill 判的、改判后成了他说的、undo 撤回 | 2 |
| `agent-run.md`、`agent-run/` | 逐天判读代理（opus，改后定义正文）在真数据拷贝的材料上跑一遍：两份材料、两份交回、`apply` 与 `count` 的输出；判了 9 天（带着 7、不带 2），读不出 13 天成了 13 道不带推荐的逐天题；计数与账本对得上；审查后补的「他标的那几天不买时附读数」的材料 | 3、4 |
| `compat.md`、`dump.py`、`write_new.py`、`read_any.py` | 共用边界 10：现有标注副本新旧代码重放逐字节相同；旧代码读到逐天的回答记录报错、读到逐天题点名先更新、读到 `by_session.overruled` 报会话段问题 | 共用边界 10 |
| `review-standards.md`、`review-spec.md` | code-review 两个独立子代理的报告 | 收尾审查 |
| `tests.md` | 合回前的全量与页面测试挑选：只有清单里登记过的已知失败 | 合回 |
