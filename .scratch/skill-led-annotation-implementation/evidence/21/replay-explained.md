# 票 21 重放（04）旧 4 轮：逐类解释与对照

本文只写分类和数，不抄各步原始输出（里面有他的原话）；原始输出在执行者本机的临时目录，不入库。

## 做了什么

- `replay.py new_step --a ae4d3d26 --b a07f3c8c --brief`，旧 4 轮（2026-11-16-1、-2、2026-11-19-1、2026-12-11-1）。
  - A = 本票分支最后一次合进来的调度分支提交（含票 14、17），B = 本票分支尖。两边只差本票的改动。
  - 报告原样见 `replay-brief.md`：111 处不一样，护栏四项都没动。
- 另跑过一次 A = 认领时的提交 0b39b3a2：112 处，多出的 1 处是 2026-11-16-1 的 `open`，即票 17 加的「修的运行」那一行（17 的 Comment 已登记），不是本票改的。

## 111 处逐类解释

| 步 | 处数 | 原因 |
|---|---|---|
| `legacy` `escalation` `outbound` `plan.before` `plan` `finish` `amend` | 7 步 × 4 轮 × 2（退出码、输出）= 56 | B 边 `check.py` 已没有这些子命令（usage，退出码 2）。去掉的检查各由谁管见完成记录的表 |
| `diff` `diff.original` | 2 × 4 × 2 = 16 | A 边还没有 `version_diff.py`（退出码 2）；B 边 11-16 两轮报「算不出」（mapping 没写基准 node），后两轮出各节 |
| `report` `report.original` | 2 × (2 + 2 × 2) = 12 | B 边没有 `revision_report`：11-16 两轮两边都退出码 1（A 拒算、B 导入不到），只有输出不同；后两轮退出码、输出都不同 |
| `state.frozen` `state.planned` | 2 × 4 = 8 | B 边少了「处理清单 .plan.md」「报告 .report.md」两行 |
| `open` | 3 | 各轮列表那几行从「处理清单 有 / 报告 有」改成「已交还（….report.md）」；2026-11-16-1 是第一轮，列表为空，所以一样 |
| `state.closed` | 4 | 同上；2026-12-11-1 那一轮的结论「只改切法」不再带「清单开头写 @only cut」那半句 |
| `freeze` | 4 | 11-16 两轮：「没写基准 node」那句提示的后半句（原来说出不了改版报告，现在说和改之前比不了、交还前的检查也跑不了）；后两轮：round 文件 `backlog.at` 的墙钟时刻（已知噪声，09 的 Comment 已登记） |
| `digest` | 4 | 只有四种改动，按字符逐处归类过：`mention:` 号去掉（4 轮共 41 行）；「遗留题」「升级」两节去掉；旧 note 段首「每一行在处理清单里都要有去处，写 `line:…`」改成「逐行标出行号」，「进第二段」「处理清单里这一组的组名」「清单里写 `cite:…`」这几处说法去掉；逐行那一节的段首从「处理清单的行号」改成「账本里记读法用的行号」 |
| `selfcheck` | 4 | 还没对到 node 的特征从拦改为照列（调度同意）：A 每个特征一条拦，B 一行 info 列全部；B 列得比 A 多（后三轮），因为 A 把清单里写明这一轮不对的那几个算作通过 |
| `features` | 0 | 前三轮两边都报「两边都没走到实质内容」，不算核过（见下面「空档」） |

合计 56 + 16 + 12 + 8 + 3 + 4 + 4 + 4 + 4 = 111。

## 验收第 3 条：留下的命令对改前改版报告

`version_diff`（B 的 `diff` / `diff.original`）对 A 的改版报告（`report` / `report.original`），逐节比（一次性核对脚本，没有入库）：

| 轮 | ① 反馈状态变了的（= 改了几处） | ② ③ ④ 变了的买点 | ⑤ ⑥ 样本结论翻转 | 切法记录对上几处 |
|---|---|---|---|---|
| 2026-11-16-1、-2 | 两边都拒算（mapping 没写基准 node） | 同左 | 同左 | 两边都没有切法记录 |
| 2026-11-19-1 | 各行一样 | 一样 | 一样 | 两边都没有切法记录 |
| 2026-12-11-1 | 各行一样 | 一样 | 一样 | 两边都没有切法记录 |

- ① 唯一不同在「基准 node 对不上的反馈」段首：报告那句「每条请交代…」的后半句随报告的待填一起去掉。
- 比 ① 之前先去掉了报告里只出在报告的三小段：「还没评的日子」「还算与正样本冲突的日子」（仍在摘要里，逐天判在 `days.py`，11），以及「改写过的反馈」（02 去向表 RP02、CL12 随报告删）。
- 所以这一条的证据只落在 4 轮里的 2 轮上；切法那一节在旧轮里没有材料，靠构造测试 `test_cuts_each_record_and_the_count`。

## 空档（§5.8：碰到空档的「一样」不算核过）

重放工具这一版还不数空档，这里手工列出本票碰到、旧 4 轮副本里一条都没有的材料，以及管它的构造测试：

| 旧 4 轮里没有的 | 本票碰到它的地方 | 构造测试 |
|---|---|---|
| 账本里对话样本（`sample`） | 定格跑 app 的股票集合、摘要与 version_diff 的反馈状态并进它 | `test_annotation_revision.py::test_dialog_whole_day_samples_count_like_page_samples` |
| 切法记录 | version_diff 切法那一节 | `test_annotation_version_diff.py::test_cuts_each_record_and_the_count` |
| 样本结论翻转 | version_diff ⑤ ⑥ | `test_annotation_revision.py` 里按原因拆开的那一例 |
| `@only` 清单标记、只做一件事的一轮 | 只认定格时记的 `single_task` | `test_annotation_backlog.py` 里带 `only` 参数的几例 |
| 事实核对结果、页面上的题与说明 | 摆题、贴说明的闸（重放不走摆题） | `test_annotation_factcheck.py`（8 例）及 questions、remarks、move_out 测试 |
| 交还前的检查（重放步骤里没有 `handback`） | 「要做的」里原因标签对不上那一条 | `test_annotation_backlog.py::test_tag_mismatch_is_listed_not_blocking`（只有在买、不买两支；unjudged、lost 两支没有构造） |
| 例图考题走到实质内容 | `feature_checks` 只去掉了 `Unlinked.token` 和「清单里写」的说法 | `test_annotation_feature_checks.py` |
