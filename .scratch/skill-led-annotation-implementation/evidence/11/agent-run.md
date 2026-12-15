# 逐天判读代理在副本材料上跑一遍（验收 3、4）

结论：走得通。两个代理（`general-purpose`，`model: opus`，prompt 是本票改后的 `.claude/agents/annotation-unjudged-days.md` 去掉头几行的正文，外加材料与结果两个路径）各判一份材料，`days.py apply` 把两份并成一份照办：判出的记成 skill 判的、读不出的摆成不带推荐的逐天题，两边分开；`days.py count` 给的天数和账本里的逐天对得上。只验走得通，判得对不对没人审（票面「未安排人审」那一行）。

## 输入（都是拷贝，放会话临时目录，不进 git）

- 标注：主目录 `annotations/` 整份拷贝。
- 账本：主目录 `path2_apps/new_step/mapping.yaml` 拷贝（sha256 `048f6651…41c`，开工时与跑完后一样），拷贝上用 `write_session(replace_legacy=True)` 转成新格式。
- 轮次：主目录 `outputs/annotation_rounds/new_step/2026-12-11-1.json` 拷进临时轮次目录（只为 `<R>`；题也摆在这个临时目录里，主目录轮次目录没有 `questions/`，跑完仍没有）。
- 命令都带 `--mapping <拷贝> --annotation-dir <拷贝>`，app 用本分支现在的 new_step。

## 要判的日子（现在的 app，真数据拷贝）

`days.py material` 不带 `--feedback`：10 条反馈、98 天（与决策期试走那次的 98 天同数）。这一遍只派其中 4 条（22 天），分两份：

| 份 | 反馈 | 天 |
|---|---|---|
| 1 | f-upc-116（SMMT 2023-01-12） | 16 |
| 2 | f-pc-111（CYPH）、f-pc-74（CRNC）、f-upc-129（TECX） | 1 + 1 + 4 |

材料：`agent-run/material-1.md`、`material-2.md`；代理交回：`agent-run/result-1.md`、`result-2.md`（各约 6～8 分钟）。

## 照结果办（`agent-run/apply.txt`）

- 判了 9 天：还带毛病 7 天（f-upc-116 6 天、f-pc-74 1 天）、不带 2 天（f-upc-129 2 天）；理由照代理写的进了账本（9 条都有）。
- 读不出 13 天，摆成 13 道逐天题，都不带推荐；每道带反馈编号、他标的那几天、原话连同挂的阶段与现象时段、引到的特征定义。
- 问读法 0 天。
- 「要判却没交回的」列出了没派的另 6 条反馈的 76 天（这一遍有意只派 4 条）；之后不带 `--feedback` 重备材料，正好剩这 76 天；只备派过的 4 条，打印「没有要判的日子」（判过的、摆了题的都不再要判）。
- 拷贝账本上只有 `by_session.days` 变了，会话段其余各处与 apply 之前一样。

## 分方向计数（`agent-run/count.txt`）

每条反馈「判 a 天还带毛病、b 天不带」与账本 `by_session.days` 逐天一致：f-pc-74 upheld 2025-02-10；f-upc-116 upheld 2023-01-10、01-13、01-20、01-23、02-01、02-02；f-upc-129 cleared 2023-02-17、03-02。旧轮次文件没有定格时刻，所以没标「这一轮判的」。
