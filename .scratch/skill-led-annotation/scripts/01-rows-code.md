# 票 01 代码侧：核对与拒写逐项列行（原始材料，非结论）

基准：HEAD eb773fa3；开工时 `git status --short .claude/skills/annotation-round path2_web/annotation` 为空（工作区与 HEAD 一致）。
出处查法：`bash 01-origin.sh '<报错文字或说明里的长句>'`（原始输出追加在 `01-code-raw.txt`），再 `git show -s --format=%B <提交>`。

覆盖的文件（行数 = 文件总行数；「读了」= 按函数范围读过、并非逐行整读）：

| 文件 | 行数 | 读了哪些 |
|---|---|---|
| `.claude/skills/annotation-round/scripts/check.py` | 199 | 全读 |
| `path2_web/annotation/round_checks.py` | 2261 | 模块说明 1–178；`_plan` 863–877；`_check_plan` 1442–1581；`self_check` 1590–1641；`_heads_report_problems`、`session_text_problems`、`finish`、`amend_check` 1696–1934；`resume`/`opening` 的结论串（grep）与说明、2047–2062、2200–2240、2242–2261；K3 `_read_node_problems`、`_bad_tokens`、`_sentence_needs`/`_head_needs` 只读了报错句（grep），未逐行读判法；`escalations` 656–749、`outbound_support` 784–823 只读模块说明，未读函数体 |
| `.claude/skills/annotation-round/scripts/round_state.py` | 251 | 说明 1–39、打印部分（grep） |
| `.claude/skills/annotation-round/scripts/freeze.py` | 48 | 全读 |
| `.claude/skills/annotation-round/scripts/ledger.py` | 399 | 说明 1–80、报错处（grep） |
| `path2_web/annotation/ledger.py` | 2446 | 模块说明 1–160（含「输入校验」「固定句」）、`snapshot_problem`、`freeze_round`、`record_pool_answer` 2381–2446；118 处 `raise LedgerError` 未逐处读 |
| `path2_web/annotation/revision.py` | 2621 | 模块说明 78–128、`start_round` 拦截 370–410、`_find_mapping` 250–300（grep）、报告各节固定句（grep）、`revision_report` 1290–1335、①节 760–790、`_fb_label`、`_group_lines` |
| `.claude/skills/annotation-round/scripts/pool_sample.py` | 208 | 说明 1–38、`answer` 66–78 |
| `.claude/skills/annotation-round/scripts/write_definition.py` | 87 | 报错与打印处（grep）、说明 |
| `path2_web/annotation/pattern_write.py` | 150 | 模块说明 1–30 |
| `.claude/skills/annotation-round/scripts/write_feature_definition.py` | 207 | 说明 1–20、9 处 Refused 全列 |
| `path2_web/annotation/feature_write.py` | 364 | 模块说明 1–50 |
| `.claude/skills/annotation-round/scripts/feature_check.py` | 203 | 说明 1–23 |
| `path2_web/annotation/feature_checks.py` | 995 | 模块说明 1–80（四项核对口径读到第 80 行为止） |
| `path2_web/annotation/before_asking.py` | 330 | 模块说明 1–44 |
| `path2_web/annotation/plan_marks.py` | 646 | 模块说明 1–93 |

漏读（明确列出）：
- `round_checks.py` 的 `_boundary_needs`（1068–1119）、`_pos_conflict_needs`（1120–1142）、`escalations` 函数体、`outbound_support` 函数体、`_bad_tokens` 函数体（1346–1398）只看了说明与报错句，判法细节照模块说明写。
- `path2_web/annotation/ledger.py` 的 118 处拒写只按模块说明「输入校验」的条目归行（C-H1～C-H21），没逐处核对说明与代码是否一一对应；说明里没列、只在代码里的拒写可能漏掉。
- `feature_checks.py`、`before_asking.py`、`feature_write.py`、`plan_marks.py` 的函数体都没读，各行照模块说明写。
- 没读：`changes.py`、`cut_check.py`、`day_cells.py`、`heads.py`、`match.py`、`membership.py`、`mentions.py`、`standardized.py`、`store.py`、`where_eval.py`、`feature_definition.py`、`giveback.py`，以及 skill 的 `look.py`、`giveback.py`、`cutoff_chart.py`（不在派工点名的范围；其中有没有会拦的核对没查）。`store.py` 的写入校验（因果校验、冲突、未同步）只经 C-J2、C-K9 间接出现。

列的填法照票 01（主执行者给的固定判法）：「防什么错」只取代码说明/注释原文、引入提交的说明、带日期的「用户定」；三样都没有写「没写」。「谁定的」没有正面字样一律「分不清」。

几个反复出现的提交（下文只写短哈希）：

- **a0c1ad86**（2026-11-18）「annotation-round：机械活写成脚本（写账本、开头判断、遗留题、升级、出局核对、清单与走完检查）……」：说明只列做了什么，不写各项防什么。它没改 `.scratch`；同日 1586320e（只改 `.scratch/annotation-round-scripts/`）说明为「spec：annotation-round 机械活写成脚本（新 spec，11-18 定的四件事已标用户认）」——a0c1ad86 引入的各项，规格在 `.scratch/annotation-round-scripts/spec.md`，未查。round_checks.py 模块说明 5–10 行给这一批一个总理由：「这些步骤以前由会话照 skill 的文字规则手做,会漏:上一份报告留给这一轮的题没人去读;已经不买的反馈还挂着原因标签。……没有放行开关」——点名的只有遗留题、原因标签两项。
- **96865661**（2026-12-12）「annotation-round 加出题前事实核对与逐天判读两个 agent……由检查拦着……」：一次带进十几项；说明里写「用户定」的只有「延期日子的「按字面读」写「问到那一轮再判」（用户定，改掉票 17 结论 3）」；「复审（audit2）修 amend 倒查旧报告、答题后补派判读卡死、重排序号误判核后改过、口头切法锁成只改切法、重核撞名（.re.md / .redo.md）、@unchecked 收场」这几项是审查时改的；并写「研究、审计与用户决定在 docs/research/2026-12-12_annotation-round-agents/」（未查）。
- **票 20～23（2026-11-26～12-01）** = `.scratch/feedback-atom-concept-implementation/issues/20-round-ledger-and-head-rules.md`、`21-round-checks-and-report.md`、`22-standardize-script.md`、`23-standardize-run.md`；**票 02～05（2026-11-22）** 同一 effort 的 `02-feature-definition-writer`、`03-cutoff-chart-tool`、`04-ruler-drift-checks`、`05-session-reading-four-rules`；**票 06/08（2026-12-06）** = `.scratch/feature-unification-implementation/issues/06-plan-and-checks-by-mention.md`、`08-reading-rules-and-trial-read.md`；**票 20（2026-11-17）** = `.scratch/annotation-path2-implementation/issues/20-round-per-day-verdicts.md`。这些票本身都未查。
- K 编号：round_checks.py:20 「K 编号同 `.scratch/feedback-atom-concept/spec.md` 第 12 节「处理清单与检查」」；R5、R6、R9 出自 `.scratch/feature-unification/spec.md` 第 11 节（round_checks.py:88、103）。规格未查。

## A. check.py 子命令（`.claude/skills/annotation-round/scripts/check.py`）

| 编号 | 在哪 | 要求什么 | 防什么错 | 谁定的 | 摆到用户面前？ | 长度 |
|---|---|---|---|---|---|---|
| C-A1 | check.py:1–45（说明）、`STOP` 常量 | 任一项不过以 1 退出，末尾固定印「照 SKILL 红线 10 办：……认为是检查脚本本身错了，停下告诉用户，不自己放行」；没有放行开关 | round_checks.py:9–10「没有放行开关:是这一轮漏做的,会话补上重跑到通过;会话认为是这里错了,只能停下说明、修好再走」（防会话自己放行）。现行字面始于 a0c1ad86 | 分不清 | 不摆（停下时由会话用业务话转述） | 1 行常量 + `_print_outcome` 22 行 |
| C-A2 | check.py `REREAD`、`main` 的 `finally` | 任何情况下末行都印「规则：上下文压缩过或记不清时，重读 SKILL.md 与当前这一步标着「先读」的 reference」 | 注释（`main` 末）「什么情况下都印:压缩后最近的工具输出里仍有这句指针」——防压缩后会话凭摘要印象做事 | 分不清（字面最早 72ec173c，a0c1ad86 起在 check.py） | 不摆 | 2 行 |
| C-A3 | check.py `plan --before-answers` → `round_checks.check_plan(before_answers=True)` | 出题前跑：除「第二段每条都答了」外全部照查，另查事实核对与逐天判读两份产物 | check.py 说明「好在发清单、出题之前先查出漏项」（round_checks.py:142–143） | 分不清（a0c1ad86；两份产物那半 96865661） | 不摆（拦下时由会话转述） | 子命令分支 3 行；本体见 C-B |
| C-A4 | check.py `plan` → `check_plan` | 题答完后完整检查清单漏项（见 C-B 各行） | 见 C-B 各行 | 分不清（a0c1ad86） | 不摆（拦下时由会话转述） | 同上 |
| C-A5 | check.py `selfcheck` → `round_checks.self_check` | 第 6 步：测试、注册、mapping、看图脚本、特征对到 node（见 C-C） | 见 C-C | 分不清（a0c1ad86） | 不摆 | 52 行 |
| C-A6 | check.py `finish` → `round_checks.finish` | 第 8 步：全部通过才把草稿存成 `.report.md`、删草稿（见 C-D） | round_checks.py:32「有它 = 这一轮走完了」——存档即「走完」的唯一标记 | 分不清（a0c1ad86） | 不摆 | 130 行 |
| C-A7 | check.py `amend` → `round_checks.amend_check` | 封存后、下一轮定格前更正时只核更正可能弄坏的几项（见 C-E） | round_checks.py:171–172「旧报告不该被封存之后才加的规矩倒查,app 与账本也可能已经往前走了」 | 审查时加的（96865661 说明「复审（audit2）修 amend 倒查旧报告」） | 不摆 | 25 行 |
| C-A8 | check.py `outbound` | 单独跑出局清单核对（同 C-B 出局那几行） | 见 C-B10 | 分不清（a0c1ad86） | 不摆 | 1 行分支 |
| C-A9 | check.py `legacy`、`escalation` | 只列遗留题、升级组；数不了才以 1 退出 | 见 C-B5、C-B6 | 分不清（a0c1ad86） | 不摆 | 约 25 行 |
| C-A10 | check.py `factcheck-stamp <R> N...` | 给核对员印清单第 N 条的节首标记 `<!-- @factcheck N <摘要值> -->`；清单里没有的条号报「读不出」 | 注释「有的先印:少印一条不该让别的几条也拿不到」；标记用途见 C-H（before_asking：核的是不是现在的正文） | 分不清（96865661） | 不摆 | 13 行 |
| C-A11 | check.py `main` 的 except | round 文件、清单、草稿读不出（CheckError、标记错、yaml 错、文件不存在）印「读不出：…」以 1 退出；走完重跑 app 抛错印「app 跑崩了：…」 | check.py 说明「可预期的错」与 app 自己的错分开报；不写防什么 | 分不清（a0c1ad86） | 不摆 | 10 行 |

## B. 处理清单漏项 `check_plan`（`path2_web/annotation/round_checks.py:1434–1581`）

「该有去处」= 清单里某一条的 `@covers` 写了这个编号（round_checks.py:1520–1522）。全按定格时的标注、round 文件里改之前的买点、定格前的账本算（round_checks.py:79）。

| 编号 | 在哪 | 要求什么 | 防什么错 | 谁定的 | 摆到用户面前？ | 长度 |
|---|---|---|---|---|---|---|
| C-B1 | round_checks.py:863–877 `_plan` | 每轮必须有 `.plan.md`，三段都为空也要写（三个段名写「没有」加出局清单块）；标记有错、读不出都算不过 | round_checks.py:29–30「每轮都必须有……这样出局清单每轮都核对得到」。另：`.scratch` 提交 f6364cf4（2026-11-18）说明「处理清单每轮都写归回会话自己定（会话内部文件，用户收不到多余消息）」 | 会话自己加的（f6364cf4 说明「归回会话自己定」；该提交只改 `.scratch`，不在本票路径内） | 不摆（`.plan.md` 是会话内部文件） | 15 行 |
| C-B2 | round_checks.py:1468–1469 | 摘要里每条用户挑的反馈（不论现在还买不买）都有去处 | 没写自己的理由；上位总理由：round_checks.py:7「这些步骤以前由会话照 skill 的文字规则手做,会漏」；另：（这一项的理由在 SKILL/checklist 文字侧）；总理由见文件头 a0c1ad86 条 | 分不清（a0c1ad86） | 不摆（拦下时由会话转述） | 2 行 |
| C-B3 | round_checks.py:1470–1478 | 同一次形状上还有没评日子的反馈，要有 `unjudged:<反馈编号>` 的去处且在第二段（挂着 `redefined` 的免） | 注释 1474「用户说过不再作数的,不再要求出逐天题」（只说豁免的理由）；要出逐天题本身的理由没写 | 分不清（`unjudged:` 现行字面始于 96865661，逐天题概念早于它：25290507 票 20） | 题（间接）：强制出逐天题，题面归 checklist「还没评的日子」 | 11 行 |
| C-B4 | round_checks.py:1479–1482 | 每张和 app 相反的样本有去处 | 没写自己的理由；上位总理由：round_checks.py:7「这些步骤以前由会话照 skill 的文字规则手做,会漏」 | 分不清（a0c1ad86） | 不摆 | 4 行 |
| C-B5 | round_checks.py:1488–1490（`_legacy`、`legacy_questions` 453–503） | 上一份报告「下一轮要问你的」每条 `legacy:K` 有去处且在第二段；或 `@withdraw` 写明撤掉（撤掉的仍要落在某一段） | round_checks.py:7「会漏:上一份报告留给这一轮的题没人去读」 | 分不清（a0c1ad86） | 题（间接）：遗留题必须进第二段出题或写 `@defer` | 3 行 + 读法 50 行 |
| C-B6 | round_checks.py:1491–1495（`escalations` 656–749） | 连续两份报告都没走到改好了的组 `escalate:<组名>` 有去处且在第二段；算不出记为问题（不当成没有） | round_checks.py:39–40「缺 round 文件、缺 mapping 原样、会话段读不出 → 数不了(problems),不当成没有」（只说算不出时不放行）；升级本身防什么没写。计数口径见主执行者「从账本句子算出来的判断」表 | 分不清（a0c1ad86；按组计改自 26ffc533 票 21） | 题（间接）：升级题必须进第二段 | 5 行 + 计数 95 行 |
| C-B7 | round_checks.py:1485–1487 | 定格前账本里每一行开头词 `pending` 的条件 `pending:<where>` 有去处 | 没写自己的理由；上位总理由：round_checks.py:7「这些步骤以前由会话照 skill 的文字规则手做,会漏」 | 分不清（a0c1ad86） | 不摆 | 3 行 |
| C-B8 | round_checks.py:1483–1484 | 每个还没对到 node 的特征有去处（只在反馈原话、负样本原话里用到的不算） | 没写自己的理由；上位总理由：round_checks.py:7「这些步骤以前由会话照 skill 的文字规则手做,会漏」 | 分不清（a0c1ad86） | 不摆 | 2 行 |
| C-B9 | round_checks.py:1496–1497（`_pool_no` 879–897） | 这一版抽看答「不是」的 `pool:<股票>/<日期>` 有去处 | 没写自己的理由；上位总理由：round_checks.py:7「这些步骤以前由会话照 skill 的文字规则手做,会漏」；另：（抽看本身的理由在 SKILL「定格之前」，2026-11-17 用户定） | 分不清（a0c1ad86） | 不摆 | 2 行 |
| C-B10 | round_checks.py:1515–1519（`outbound_support` 784–823、`check_outbound` 824–835） | `.plan.md` 出局清单每条要有用户的话撑着：`definition「原话」` 要逐字出现在现在的定义里；`ledger <where>` 要账本那一行最晚一句是「用户定为 invalidation」或两轮之间明说「这样就算这次失败」；撑不住或写 `none` 的进第二段 `out:<名字>` | round_checks.py:73–74「用户选的、说的是好转了照样买,或没明说这样就算这次失败,撑不住回不来的写法」；66771f5b 说明「invalidation 只认用户明说算失败的话」 | 分不清（66771f5b 只写了做法，没写用户的话；a0c1ad86 写成脚本） | 题（间接）：撑不住的出局项进第二段出题 | 约 55 行 |
| C-B11 | round_checks.py:1498–1499（`feature_checks.unlinked_mentions`） | K6：mapping 说明与账本条件行提到特征名却没引它任何一条的，`cite:<where>/<特征编号>` 有去处（放哪段由会话定） | 没写自己的理由；上位总理由：round_checks.py:7「这些步骤以前由会话照 skill 的文字规则手做,会漏」；另：（引入提交 1dc0a436「票 04：按审查修——……K6 进清单漏项（cite: 编号）」只写做法） | 审查时加的（1dc0a436「按审查修」点了「K6 进清单漏项」） | 不摆 | 2 行 |
| C-B12 | round_checks.py:1500–1505、1523–1525（`_sentence_needs` 955–996、`_single_note_ids` 997–1009） | K1（句与引用）：反馈、盲看标记、正样本原话里旧写法多行 note 每行 `line:`、新写法每行引用之外的字 `text:`、每处引用 `mention:` 或 `feature-group:` 都有去处 | round_checks.py:87–88「只覆盖整条记录会让其中一句不见了也照样放行;单位是句和引用」 | 分不清（按行核 9b368f37 票 05；按引用核 6dbc78fa 票 06；规格出处 feature-unification spec 第 11 节 R5、R6，未查） | 不摆 | 约 55 行 |
| C-B13 | round_checks.py:1504（`_head_needs` 1021–1036） | K1（行首）：每份切法记录 `cut:`/`deny:`/`add:`、每行挂的现象时段 `stretch:` 都有去处（含不挂反馈、不挂样本的切法记录） | 同 C-B12 的理由（模块说明 K1 一节共用一句）；引入提交 40045a3b「票 21：K1——切法记录、现象时段要有去处……」只写做法 | 分不清 | 不摆 | 16 行 |
| C-B14 | round_checks.py:1534（`_bad_tokens` 1346–1398、`_mention_problem` 1297–1323） | 清单里写的 `line:`/`text:`/`mention:`/`feature-group:`/`cut:`/`stretch:`/`unjudged:` 等编号要对得上这一轮标注；写了认出的引用里没有的 `mention:`，或 `feature-group:` 指的特征这一轮一处都没被引用，都拦 | round_checks.py:103–105「会话不自己加引用:R9。会话觉得一句话说的是某个特征、程序没认出的,在正文里写「我觉得这句说的是 X,但没算成引用它」」 | 分不清（9b368f37 / ad9c330d 票 05「照审查修——line: 与读法认反馈和样本」；R9 部分 6dbc78fa 票 06） | 不摆 | 约 80 行 |
| C-B15 | round_checks.py:1506–1511、1526–1533（`_boundary_needs` 1068–1119） | K2：同一次形状上两份切法记录，相对的两头 app 切成同一条边界、用户两头都拨了却对不上（重叠、空档、同一头两个日子）的，要由第二段同一条同时覆盖这两份记录；判不了只写一句说明不拦 | 没写自己的理由；上位总理由：round_checks.py:7「这些步骤以前由会话照 skill 的文字规则手做,会漏」；另：（5c9e8ecc 只写做法；模块说明 109–115 只写判法） | 分不清（5c9e8ecc 票 21；「判不了只写说明」c85c2e16「复查修两处误拦」） | 题（间接）：强制进第二段出题 | 约 60 行 |
| C-B16 | round_checks.py:1506（`_pos_conflict_needs` 1120–1142） | K2：正样本日落进用户给的段（切法记录的段、现象时段）的，同一条要同时覆盖样本编号和那份记录或现象时段；算不算冲突、放哪段由会话判 | 没写自己的理由；上位总理由：round_checks.py:7「这些步骤以前由会话照 skill 的文字规则手做,会漏」 | 分不清（5c9e8ecc 票 21） | 不摆 | 23 行 |
| C-B17 | round_checks.py:1541–1542（`_read_node_problems` 1217–1285） | K3：这一轮新写或接着写过的条件行，读的段要在推出它的那几行挂的 node 里；不在的要进第二段；读整个复合事件字段或对不上 where 的要用 `reads` 声明 | round_checks.py:126「推出它的那几行都没挂 node 的……谈不上读错 node,不核」（反推：防条件读错 node） | 分不清（b0b33dcc 票 21；「都没挂 node 时不核」c85c2e16 复查） | 题（间接）：读错 node 的进第二段 | 约 70 行 |
| C-B18 | round_checks.py:1535–1540 | 定格时账本有 `pending` 的 `<node>.cut` 行，清单必须写 `<!-- @only cut -->`；写了 `@only cut` 而账本没有这种行也拦 | 报错句 1537–1538「这一轮只改切法……(升级计数据此跳过这一轮的报告)」；round_checks.py:136–138 | 分不清（96865661；「口头切法锁成只改切法」是该提交复审项，指的是 record_cut 自动 pending，不确定是否即此项） | 不摆 | 6 行 |
| C-B19 | round_checks.py:1543–1551 | 遗留题、升级、要问的出局项、逐天题覆盖它们的条里要有一条在第二段 | 没写自己的理由；上位总理由：round_checks.py:7「这些步骤以前由会话照 skill 的文字规则手做,会漏」 | 分不清（a0c1ad86） | 题（间接） | 9 行 |
| C-B20 | round_checks.py:1552–1554、`unanswered` 1427–1431 | 完整模式：第二段每条要有回答标记（`@answer`/`@days`/`@redefined`）或 `@defer` | 没写自己的理由；上位总理由：round_checks.py:7「这些步骤以前由会话照 skill 的文字规则手做,会漏」；另：（`unanswered` 说明只写「处理清单漏项与续跑判断共用这一个口径」） | 分不清（a0c1ad86） | 不摆 | 3 行 + 5 行 |
| C-B21 | round_checks.py:1555–1557 | `@withdraw` 撤掉的遗留题号要真存在 | 没写自己的理由；上位总理由：round_checks.py:7「这些步骤以前由会话照 skill 的文字规则手做,会漏」 | 分不清（a0c1ad86） | 不摆 | 3 行 |
| C-B22 | round_checks.py:1452–1456 | 定格前存下的 mapping 原样的会话段读不出记为问题，不当成空的 | 报错句「待办行、还没评的日子按它算,数不了」；round_checks.py:143「不当成空的」 | 分不清（a0c1ad86） | 不摆 | 5 行 |
| C-B23 | round_checks.py:1562–1573（before_asking 见 C-H） | 出题前模式另查事实核对结果与逐天判读 | 见 C-H | 见 C-H | 见 C-H | 12 行 |
| C-B24 | round_checks.py:1574–1580 | 完整模式只查两份产物在不在、处理过没有，不核摘要值和指纹；app 没改过时 `@unchecked` 不认 | round_checks.py:133–134「答题后补的标记、交还后追加的更正说明不该让核对作废,跳过了核对的照样拦下」 | 审查时加的（96865661 复审项「答题后补派判读卡死」「@unchecked 收场」） | 不摆 | 7 行 |

## C. 自查 `self_check`（round_checks.py:1590–1641）

| 编号 | 在哪 | 要求什么 | 防什么错 | 谁定的 | 摆到用户面前？ | 长度 |
|---|---|---|---|---|---|---|
| C-C1 | round_checks.py:1599–1602 | 有已注册的 app 写这个 pattern | 没写自己的理由；上位总理由：round_checks.py:7「这些步骤以前由会话照 skill 的文字规则手做,会漏」 | 分不清（a0c1ad86） | 不摆 | 4 行 |
| C-C2 | round_checks.py:1603–1608 | 这个 app 的测试（`tests/path2_apps/<app>/`）要过；没有测试目录也算不过 | 没写自己的理由；上位总理由：round_checks.py:7「这些步骤以前由会话照 skill 的文字规则手做,会漏」 | 分不清（a0c1ad86） | 不摆 | 6 行 |
| C-C3 | round_checks.py:1609–1612 | mapping.yaml 没问题（compare 用得了）、会话段读得出 | 报错句「mapping.yaml 有问题(compare 用不了)」——防用户页面上的 compare 用不了 | 分不清（a0c1ad86） | 不摆 | 4 行 |
| C-C4 | round_checks.py:1613–1626 | 在一只有正样本的股票上跑通看图脚本 | 没写自己的理由；上位总理由：round_checks.py:7「这些步骤以前由会话照 skill 的文字规则手做,会漏」 | 分不清（a0c1ad86） | 不摆 | 14 行 |
| C-C5 | round_checks.py:1627–1640 | 「还没对到 node 的特征」都对到了 node，或清单第二、三段有一条覆盖它（写明这一轮不对） | 没写自己的理由；上位总理由：round_checks.py:7「这些步骤以前由会话照 skill 的文字规则手做,会漏」 | 分不清（a0c1ad86） | 不摆 | 14 行 |

## D. 走完 `finish`（round_checks.py:1778–1907；K4、K5 在 `_heads_report_problems` 1696–1732）

| 编号 | 在哪 | 要求什么 | 防什么错 | 谁定的 | 摆到用户面前？ | 长度 |
|---|---|---|---|---|---|---|
| C-D1 | round_checks.py:1789–1790、`_save_report` 1759–1775 | `.report.md` 已存在就什么都不查不改，只回报；存档用临时文件 + 硬链接，目标已存在不覆盖 | `_save_report` 说明「目标已存在(检查期间别处存下了)就不覆盖、不删草稿」 | 分不清（a0c1ad86） | 不摆 | 2 + 17 行 |
| C-D2 | round_checks.py:1791–1794 | 没有报告草稿 → 读不出（「先把第 7 步那份报告……整份写进它」） | 没写自己的理由；上位总理由：round_checks.py:7「这些步骤以前由会话照 skill 的文字规则手做,会漏」 | 分不清（a0c1ad86） | 不摆 | 4 行 |
| C-D3 | round_checks.py:1796–1805 | app 注册上、mapping 没问题、会话段读得出 | 没写自己的理由；上位总理由：round_checks.py:7「这些步骤以前由会话照 skill 的文字规则手做,会漏」 | 分不清（a0c1ad86） | 不摆 | 10 行 |
| C-D4 | round_checks.py:1806–1809 | 会话段里的快照是这一轮定格那份（seen、samples 一致） | 没写自己的理由；上位总理由：round_checks.py:7「这些步骤以前由会话照 skill 的文字规则手做,会漏」 | 分不清（a0c1ad86） | 不摆 | 4 行 |
| C-D5 | round_checks.py:1812–1814 | 先跑一遍完整的清单漏项（C-B 全部），问题全部并进来 | 没写自己的理由；上位总理由：round_checks.py:7「这些步骤以前由会话照 skill 的文字规则手做,会漏」 | 分不清（a0c1ad86） | 不摆 | 3 行 |
| C-D6 | round_checks.py:1823–1831 | 有反馈的股票要用现在的 app 重跑；mapping 没写基准 node（reference）或指向不存在的 node 算不过；app 抛错 → 「app 跑崩了」 | 报错句「反馈的状态判不了」 | 分不清（a0c1ad86） | 不摆 | 9 行 |
| C-D7 | round_checks.py:1842–1844 | 还在买（matched）的反馈必须挂原因标签 | 没写自己的理由；上位总理由：round_checks.py:7「这些步骤以前由会话照 skill 的文字规则手做,会漏」；另：（总理由 round_checks.py:7–8 点名的是反方向「已经不买的反馈还挂着原因标签」） | 分不清（a0c1ad86） | 不摆 | 3 行 |
| C-D8 | round_checks.py:1845–1847 | 还没评（unjudged）、不买了（unmatched）的反馈不能还挂标签（`redefined` 除外） | round_checks.py:7–8「会漏:……已经不买的反馈还挂着原因标签」 | 分不清（规则字面最早在 25290507 票 20 的 skill 文字里，a0c1ad86 写成脚本） | 不摆 | 3 行 |
| C-D9 | round_checks.py:1848–1852 | 基准 node 对不上（lost）又没挂标签的反馈，报告「基准 node 对不上的反馈」那段里它那一行的待填要填掉 | 报错句「还没交代是改好了还是认法变了」 | 分不清（a0c1ad86） | 报告/消息：要求报告里有标题含「基准 node」的那一节且逐条交代（见 O 表 R-O6） | 5 行 |
| C-D10 | round_checks.py:1856–1857、1705–1708 | K4：有一行一行写的记录或切法记录时，草稿有「切法记录现在怎样」「你标的现象时段这一版落在哪」「会话读出、没记成你的」三节 | 没写自己的理由；上位总理由：round_checks.py:7「这些步骤以前由会话照 skill 的文字规则手做,会漏」；另：（861be0dd 票 21 只写做法） | 分不清（861be0dd；没有 app 的那一轮不要求：c85c2e16 复查） | 报告/消息：三节标题原样进报告（见 O 表 R-O15～R-O17） | 4 行 |
| C-D11 | round_checks.py:1709–1722 | K4：「切法记录现在怎样」每份切法记录一行，写的这一版归类与用现在的 app 重算的一致 | round_checks.py:161–162「报告之后 app 又改了就对不上,要重出报告」 | 分不清（861be0dd） | 不摆 | 14 行 |
| C-D12 | round_checks.py:1723–1725 | K5：这一轮当考题用的切法记录那一行下面要有「这一轮当考题（清单第 N 条）：…」一句 | 没写自己的理由；上位总理由：round_checks.py:7「这些步骤以前由会话照 skill 的文字规则手做,会漏」 | 分不清（861be0dd） | 报告/消息：报告里出现「清单第 N 条」指向用户收到的清单 | 3 行 |
| C-D13 | round_checks.py:1726–1731 | K4：每段现象时段在「你标的现象时段这一版落在哪」那一节有一行 | 没写自己的理由；上位总理由：round_checks.py:7「这些步骤以前由会话照 skill 的文字规则手做,会漏」 | 分不清（861be0dd） | 不摆 | 6 行 |
| C-D14 | round_checks.py:1860、`report_mention_problems` 1328–1344 | 报告草稿里写的每个 `mention:` / `feature-group:` 编号对得上定格时认出的引用（R9 报告一侧） | 没写自己的理由；上位总理由：round_checks.py:7「这些步骤以前由会话照 skill 的文字规则手做,会漏」；另：（d995ff2a「票 06：审查修改——报告草稿里的 mention: / feature-group: 编号同清单一个核法（R9 报告一侧）」只写做法） | 审查时加的（d995ff2a「审查修改」点了这一项） | 不摆（编号写进 HTML 注释，见 C-D15） | 17 行 |
| C-D15 | round_checks.py:1861、`session_text_problems` 1735–1751 | 会话补写的各节（这一版按清单做了什么、这一版的 invalidation、下一轮要问你的、引用读成了什么、会话认成了哪一种）去掉注释后正文里没有内部编号（f-/s-/w-/c-/i- 开头）、规格编号、app 的 where 名 | 说明 1736–1737「用户只认得原话、股票和日期;要给检查核的编号写进注释」；96865661 说明「报告补写各节的内部编号收进注释」 | 分不清（96865661） | 防摆：拦的正是内部词进报告；只覆盖会话补写的 5 节，脚本生成的各节不查 | 17 行 |
| C-D16 | round_checks.py:1862–1865 | 报告草稿里没有「待填」 | 没写自己的理由；上位总理由：round_checks.py:7「这些步骤以前由会话照 skill 的文字规则手做,会漏」 | 分不清（a0c1ad86） | 不摆 | 4 行 |
| C-D17 | round_checks.py:1866–1869 | 「这一版按清单做了什么」「这一版的 invalidation」「下一轮要问你的」三节在（Markdown 标题） | 没写自己的理由；上位总理由：round_checks.py:7「这些步骤以前由会话照 skill 的文字规则手做,会漏」 | 分不清（a0c1ad86） | 报告/消息：「invalidation」作节名进报告（见 O 表 R-O15～R-O17） | 4 行 |
| C-D18 | round_checks.py:1870–1873 | `@only cut` 那一轮，账本里改切法那一行开头词不能还是 `pending` | 报错句「不换,下一轮开头还会判成只改切法」 | 分不清（96865661） | 不摆 | 4 行 |
| C-D19 | round_checks.py:1874–1879 | 清单每条的序号都在「这一版按清单做了什么」里以不缩进的「N.」起头出现 | 没写自己的理由；上位总理由：round_checks.py:7「这些步骤以前由会话照 skill 的文字规则手做,会漏」 | 分不清（a0c1ad86） | 报告/消息：报告按清单序号逐条交代 | 6 行 |
| C-D20 | round_checks.py:1880–1883 | 写了 `@unchecked` 的条，「这一版按清单做了什么」那一条要写明「这一条出题前没核过」，并告诉他选择可能建在没核过的事实上、可撤回 | 报错句「这道题的选择可能建在没核过的事实上、觉得受影响可以撤回」 | 审查时加的（96865661 复审项「@unchecked 收场」） | 报告/消息：报告里出现「出题前没核过」——暴露出题前有核对这一内部步骤 | 4 行 |
| C-D21 | round_checks.py:1884–1889 | `@defer` 的每一条，「下一轮要问你的」读出的各条里要有一条写着「清单第 N 条」 | 注释 1884「和下一轮读遗留题同一套读法」（只说读法一致；防什么没写） | 分不清（a0c1ad86） | 报告/消息：报告里出现「清单第 N 条」 | 6 行 |
| C-D22 | round_checks.py:1890–1896 | 清单里逐天题（`@days`）的回答都已记进账本的逐天判断 | 没写自己的理由；上位总理由：round_checks.py:7「这些步骤以前由会话照 skill 的文字规则手做,会漏」 | 分不清（a0c1ad86） | 不摆 | 7 行 |
| C-D23 | round_checks.py:1897–1901 | 每个 `redefined` 标签在账本里找得到用户同意的记录（只认账本） | 注释「只认账本:清单里的回答挂标签时已随同记进账本」；防什么没写 | 分不清（a0c1ad86） | 不摆 | 5 行 |
| C-D24 | round_checks.py:1902–1906 | 全部通过且 save 时才存档；存档失败（别处已存）按已走完回报 | 同 C-D1 | 分不清 | 不摆 | 5 行 |

## E. 封存后更正 `amend_check`（round_checks.py:1910–1934）

| 编号 | 在哪 | 要求什么 | 防什么错 | 谁定的 | 摆到用户面前？ | 长度 |
|---|---|---|---|---|---|---|
| C-E1 | round_checks.py:1917–1918 | 没有存下的 `.report.md` → 读不出（还没封存的直接改草稿再跑 finish） | 没写自己的理由；上位总理由：round_checks.py:7「这些步骤以前由会话照 skill 的文字规则手做,会漏」 | 分不清（96865661） | 不摆 | 2 行 |
| C-E2 | round_checks.py:1920–1924 | 这一轮之后已定格新的一轮 → 拦下：不改旧报告，更正写进新一轮报告「这一版按清单做了什么」里单列「上一份报告的更正」 | 没写自己的理由；上位总理由：round_checks.py:7「这些步骤以前由会话照 skill 的文字规则手做,会漏」；另：（模块说明 172–173 只写做法） | 分不清（96865661） | 报告/消息：新一轮报告单列「上一份报告的更正」 | 5 行 |
| C-E3 | round_checks.py:1926–1927 | 报告里至少有一处「更正：」 | 报错句「改了哪里就在那里写「更正：…」,不悄悄覆盖」 | 分不清（96865661） | 报告/消息：用户看到「更正：<原来写的>，实为 <对的>」 | 2 行 |
| C-E4 | round_checks.py:1930 | 报告里的 `mention:` 编号对得上定格时的标注 | 同 C-D14 | 分不清 | 不摆 | 1 行 |
| C-E5 | round_checks.py:1931–1933 | 只在写了「更正：」的行（和标题行）里查内部编号，其余正文不倒查 | 注释 1931「更正能弄坏的只有它自己写的字……其余正文不拿封存之后才加的规矩倒查」 | 审查时加的（96865661「复审（audit2）修 amend 倒查旧报告」） | 防摆（同 C-D15） | 3 行 |

## F. 开头判断的结论（`round_state.py` 是外壳，251 行，只读；判法在 round_checks.py `opening` 2124–2240、`resume` 2014–2122）

round_state.py 说明（1–39 行）给的唯一理由句：「会话段里 conditions 几行、tags 几条、verdicts 几条(定格前后对一下,防写快照时把它们弄丢)」。末行固定印 `REREAD`，同 C-A2。下表「停下告诉用户」「问用户」两类都要用户回话才能往下。

| 编号 | 在哪 | 要求什么（结论） | 防什么错 | 谁定的 | 摆到用户面前？ | 长度 |
|---|---|---|---|---|---|---|
| C-F1 | round_checks.py opening（2135–2140 附近） | 问用户：标注里有几个 pattern、没给 `--pattern` 时问处理哪个；给的名字标注里没有时问是哪个 | 没写自己的理由；上位总理由：round_checks.py:7「这些步骤以前由会话照 skill 的文字规则手做,会漏」 | 分不清（a0c1ad86 写成脚本；问法最早在 72d6b5aa「new skill」） | 题：问哪个 pattern（不需懂内部机制） | 约 8 行 |
| C-F2 | opening 2147–2151 | 停下告诉用户：各轮目录里有读不出、或不是定格写的 round 文件；不定格、不续跑、不自己删改它 | 结论句自带「分不清有没有没走完的一轮」 | 分不清（a0c1ad86） | 消息：停下等用户（要用户处理一个工具产物目录的问题） | 5 行 |
| C-F3 | opening 2156–2158 | 停下告诉用户：这个 pattern 有不止一轮没走完 | 结论句「定格命令不让开新的一轮」 | 分不清（a0c1ad86） | 消息：停下等用户 | 3 行 |
| C-F4 | opening 2159–2161 → resume | 有一轮没走完：续跑，带上 resume 的结论（C-F5～C-F18） | SKILL 红线 2「重新定格会把这一轮用户改的标注从报告里漏掉」（SKILL 侧，主执行者列） | 分不清 | 不摆 | 3 行 |
| C-F5 | resume 2035 | 这一轮已经走完（有报告）：跑不带参数的 round_state.py 看下一步 | 没写自己的理由；上位总理由：round_checks.py:7「这些步骤以前由会话照 skill 的文字规则手做,会漏」 | 分不清（a0c1ad86） | 不摆 | 1 行 |
| C-F6 | resume 2043 | 先修 `.plan.md`：标记有错，只改标记、修到读得出 | 没写自己的理由；上位总理由：round_checks.py:7「这些步骤以前由会话照 skill 的文字规则手做,会漏」 | 分不清（a0c1ad86） | 不摆（SKILL 第 0 步「不用问用户」） | 2 行 |
| C-F7 | resume 2066、opening 2165 | 先修 mapping：读不出它对哪个 pattern | 没写自己的理由；上位总理由：round_checks.py:7「这些步骤以前由会话照 skill 的文字规则手做,会漏」 | 分不清（问法最早 72d6b5aa，a0c1ad86 写成脚本） | 不摆 | 各 2 行 |
| C-F8 | resume 2074–2075 | 从第 5 步续跑：app 是这一轮改到一半、导入不了，按报错修到能导入 | 没写自己的理由；上位总理由：round_checks.py:7「这些步骤以前由会话照 skill 的文字规则手做,会漏」 | 分不清（a0c1ad86） | 不摆 | 2 行 |
| C-F9 | resume 2076–2077、opening 2185 附近 | 停下告诉用户：目录 X 的 app 没注册上（这一轮还没动过 app 时加一句「不是你改坏的」） | 没写自己的理由；上位总理由：round_checks.py:7「这些步骤以前由会话照 skill 的文字规则手做,会漏」 | 分不清（a0c1ad86） | 消息：停下等用户回「那你修」（SKILL 红线 1 例外） | 各 2–3 行 |
| C-F10 | resume 2081 附近 | 先修 mapping 的 pattern 那一行（定格时的 app 现在写的是别的名字） | 没写自己的理由；上位总理由：round_checks.py:7「这些步骤以前由会话照 skill 的文字规则手做,会漏」 | 分不清（a0c1ad86） | 不摆 | 2 行 |
| C-F11 | resume 2083 附近 | 停下告诉用户：定格时的 app 现在找不到了（mapping.yaml 删了，或目录挪了） | 没写自己的理由；上位总理由：round_checks.py:7「这些步骤以前由会话照 skill 的文字规则手做,会漏」 | 分不清（a0c1ad86） | 消息：停下等用户 | 2 行 |
| C-F12 | resume 2092、opening 2190 附近 | 停下告诉用户：pattern 被几个 app 的 mapping 写了 | 没写自己的理由；上位总理由：round_checks.py:7「这些步骤以前由会话照 skill 的文字规则手做,会漏」 | 分不清（概念最早 397baf4d 2026-11-09 标注工具反馈功能，a0c1ad86 写成结论） | 消息：停下等用户 | 各 2 行 |
| C-F13 | resume 2097、opening 2197 附近 | 先修 mapping 的会话段（只动 session 段） | 没写自己的理由；上位总理由：round_checks.py:7「这些步骤以前由会话照 skill 的文字规则手做,会漏」 | 分不清（a0c1ad86） | 不摆 | 各 2 行 |
| C-F14 | `_snapshot_stuck` 1979–1983（resume、opening 共用） | 先修：mapping 写不进快照（同定格前那道拦，ledger.snapshot_problem） | 见 C-G 定格「会话段不在文件末尾」那一行 | 分不清 | 不摆 | 5 行 |
| C-F15 | resume 2106 | 先补写快照：`ledger.py <P> snapshot <R>` | 没写自己的理由；上位总理由：round_checks.py:7「这些步骤以前由会话照 skill 的文字规则手做,会漏」 | 分不清（a0c1ad86） | 不摆 | 1 行 |
| C-F16 | resume 2053–2056（step3） | 从第 3 步末尾续跑：题都答了但出题前那次事实核对、逐天判读没做完；补派、跑出题前检查通过再往第 5 步；答过的题不重问 | resume 说明（2019–2022）只写判法 | 审查时加的（96865661 复审项「答题后补派判读卡死」） | 消息：「核出要改的条，改完告诉用户改了什么」 | 3 行 |
| C-F17 | resume 2057–2060（step4） | 从第 4 步续跑：第二段还有没答也没 `@defer` 的；先跑出题前检查，通过后先把清单重发、等他回话再出题；账本里已记的逐天判断补进 `@days`、不再问 | 结论句「通过后用户可能没见过清单」 | 分不清（96865661） | 消息：清单重发给用户 | 4 行 |
| C-F18 | resume 2047–2051（ok_tail）、说明 2023–2024 | 这一轮没有题、第一或第三段有内容时，续跑先把清单作收尾消息重发、等他回「好」或异议 | 说明 2023–2024「清单要他回过「好」或异议才往下(2026-12-12 用户定),续跑看不到对话」 | 用户定（2026-12-12） | 消息：没题也要用户回「好」 | 4 行 |
| C-F19 | resume 2115–2121 | 从第 2 步续跑（还没有清单，题要重新问）/ 从第 5 步续跑（题都答了）/ 从第 6 步续跑（app 已改过，先对照 `.plan.md`）；app 改过而题没问完的另说「先把题问完」 | 没写自己的理由；上位总理由：round_checks.py:7「这些步骤以前由会话照 skill 的文字规则手做,会漏」 | 分不清（a0c1ad86） | 不摆 | 约 8 行 |
| C-F20 | opening 2206–2210 | 新开一轮，按「上一次没交过」办（上一轮是按旧名字记的、没走完）；清单第一行写明「上一次改到一半的那些,这次不能单独报」 | 没写自己的理由；上位总理由：round_checks.py:7「这些步骤以前由会话照 skill 的文字规则手做,会漏」 | 分不清（a0c1ad86） | 消息：清单第一行告诉用户 | 4 行 |
| C-F21 | opening 2211–2213 | 问用户：上一次我有没有把改版报告交给你（会话段有快照、各轮目录却没有 round 文件） | 没写自己的理由；上位总理由：round_checks.py:7「这些步骤以前由会话照 skill 的文字规则手做,会漏」；另：（结论句只写成因「换过工作目录或清过 outputs」） | 分不清（问法最早 72d6b5aa，a0c1ad86 写成结论） | 题：报告交没交（不需懂内部机制） | 3 行 |
| C-F22 | opening 2214–2218 | 另记、不拦定格：mapping 问题留到第 5 步修；标注冲突、越界、数据指纹不一致写进清单第一行 | 没写自己的理由；上位总理由：round_checks.py:7「这些步骤以前由会话照 skill 的文字规则手做,会漏」 | 分不清（a0c1ad86） | 消息：清单第一行写给用户 | 5 行 |
| C-F23 | opening 2219–2225 | 账本有 `pending` 的 `<node>.cut` 行：新开一轮（只改切法），不看没标过的股票，直接定格，清单开头写 `@only cut` | 没写自己的理由；上位总理由：round_checks.py:7「这些步骤以前由会话照 skill 的文字规则手做,会漏」；另：（opening 说明只写判法；理由在 SKILL「只做一件事的一轮」） | 分不清（96865661） | 不摆 | 7 行 |
| C-F24 | opening 2226、`_fresh` 2258–2261 | 新开一轮：先看没标过的股票（pool_sample），再定格 | 没写自己的理由；上位总理由：round_checks.py:7「这些步骤以前由会话照 skill 的文字规则手做,会漏」；另：（抽看的理由在 SKILL「定格之前」，2026-11-17 用户定） | 分不清（代码 a0c1ad86；抽看本身 66771f5b） | 不摆 | 4 行 |
| C-F25 | opening 2228–2230 | 有反馈却找不到 app：停下告诉用户 | 结论句「它有 N 条反馈,一定有过 app」 | 分不清（问法最早 72d6b5aa，a0c1ad86 写成结论） | 消息：停下等用户 | 3 行 |
| C-F26 | opening 2231–2233 | 新开一轮（还没有 app）：照「还没有 app 时」走，不做抽看，定格加 `--no-app` | 没写自己的理由；上位总理由：round_checks.py:7「这些步骤以前由会话照 skill 的文字规则手做,会漏」 | 分不清（a0c1ad86） | 不摆 | 3 行 |
| C-F27 | opening 2234–2240 | 问用户：这个 pattern 是不是改过名字，原来叫 X | 没写自己的理由；上位总理由：round_checks.py:7「这些步骤以前由会话照 skill 的文字规则手做,会漏」 | 分不清（问法最早 72d6b5aa） | 题：是否改过名（不需懂内部机制） | 7 行 |

## G. 定格没做成（`freeze.py` 外壳 49 行；拦截在 `ledger.freeze_round` ledger.py:2394–2428、`revision.start_round` revision.py:340–410、`revision._find_mapping` 200–300）

freeze.py 把 LedgerError、ValueError、OSError、yaml 错一律印成「定格没做成：<原因>」，以 1 退出；旧版 app 跑崩的异常原样抛出。

| 编号 | 在哪 | 要求什么 | 防什么错 | 谁定的 | 摆到用户面前？ | 长度 |
|---|---|---|---|---|---|---|
| C-G1 | revision.py:379–382 | round 文件已存在 → 拦：不再定格、不换文件名重来 | 原文「再定格一次,这一轮用户改的标注就从报告里漏掉了」 | 分不清（72d6b5aa「new skill」，说明无理由） | 不摆 | 4 行 |
| C-G2 | revision.py:383–386 | 这个 pattern 还有没走完的一轮（没有同名 `.report.md`）→ 拦 | 原文「不要再定格,接着那一轮做完(出报告、记账、存报告)再开新的一轮」（只说做法） | 分不清（72d6b5aa） | 不摆 | 4 行 |
| C-G3 | revision.py:387–394 | 没有哪个已注册 app 写这个 pattern 又没带 `--no-app` → 拦 | 原文「这不一定是还没有 app:pattern 改过名、mapping.yaml 丢了或 pattern 写错、app 没被认出来……当成没有 app 去定格就存不下旧版买点」 | 分不清（72d6b5aa） | 不摆 | 8 行 |
| C-G4 | revision.py:395–396 | 已有 app 却带了 `--no-app` → 拦 | 没写 | 分不清（72d6b5aa） | 不摆 | 2 行 |
| C-G5 | revision.py:397–399 | mapping 会话段写坏了 → 拦，先修好 | 没写 | 分不清（397baf4d 2026-11-09，标注工具反馈功能） | 不摆 | 3 行 |
| C-G6 | revision.py:405–407 | 标注里没有这个 pattern 的任何东西 → 拦（名字敲错了?） | 没写 | 分不清（72d6b5aa） | 不摆 | 3 行 |
| C-G7 | revision.py:250–256（`_ensure_no_app`） | 有 app 的 mapping.yaml 读不出 pattern → 拦：先修好它，不要当成还没有 app 去定格 | 原文「分不清 pattern 有没有 app」 | 分不清（72d6b5aa） | 不摆 | 约 6 行 |
| C-G8 | revision.py:258–265 | 磁盘上有目录的 app 没注册上、它的 mapping 写的正是这个 pattern → 拦：不要定格、也不要改 app，把原因告诉用户 | 原文「这不是还没有 app」 | 分不清（72d6b5aa） | 消息：要会话把没注册上的原因告诉用户 | 约 8 行 |
| C-G9 | revision.py:208 | pattern 被几个 app 的 mapping 写了 → 拦 | 没写 | 分不清（397baf4d） | 不摆 | 1 行 |
| C-G10 | revision.py:295 附近 | app 的 mapping.yaml 没写基准 node（reference）或指向不存在的 node → 拦 | 没写（引入提交 7399f326「票 17：改版报告按基准 node 判整族反馈……没声明基准 node 不出报告」只写做法） | 分不清（7399f326，`.scratch/annotation-path2-implementation/issues/17-reference-node-family-status.md`，未查） | 不摆 | 约 3 行 |
| C-G11 | ledger.py:2401–2405、`snapshot_problem` 2381–2391 | mapping 写不进快照（会话段不是最后一个顶层键、写法认不出）→ 先不定格（不写 round 文件） | 注释 2404「写快照的前提不满足就先别定格:否则 round 文件写了、快照写不进去」；`snapshot_problem` 说明「两处口径一样——开头判断放行了、定格却拦下,会话就会在两条命令之间打转」 | 分不清（a0c1ad86） | 不摆 | 5 + 11 行 |
| C-G12 | ledger.py:2416–2422 | round 文件存下了但快照没写进 → 报「已经存下(这一轮已定格,不要再定格)」，给补写快照的命令 | 原文「不要再定格」（同 C-G1 的理由） | 分不清（a0c1ad86） | 不摆 | 7 行 |
| C-G13 | ledger.py `write_round_snapshot`（freeze_round 说明 2397） | 写快照后核对除快照那一块外逐字没变，不过就用原样恢复、报错 | 没写自己的理由；上位总理由：ledger.py:6-8「手写会出两种补不回的错:写坏一个字,整份 mapping 读不出…用户以前的判断被悄悄改掉」；另：（round_state.py 说明另有「定格前后对一下,防写快照时把它们弄丢」，指 conditions、tags、verdicts） | 分不清（a0c1ad86） | 不摆 | 见 C-I 通用写入 |

## H. 账本拒写「没写：」（外壳 `.claude/skills/annotation-round/scripts/ledger.py` 399 行，说明 1–80 读过；判法在 `path2_web/annotation/ledger.py` 2446 行，读了模块说明 1–250 与 `freeze_round`、`record_pool_answer`；118 处 `raise LedgerError` 未逐处读，按模块说明「输入校验」逐条列行）

外壳把 ValueError、OSError、yaml 错一律印成「没写：<原因>」，以 1 退出，原文件一个字没动（外壳 77、391–392 行）。

| 编号 | 在哪 | 要求什么 | 防什么错 | 谁定的 | 摆到用户面前？ | 长度 |
|---|---|---|---|---|---|---|
| C-H0 | ledger.py:4–31（「为什么要有它」「事务的做法」） | 每次写入是一个事务：只换被碰的那一小块，写临时文件读回校验（形状、只动了该动的、读出来对），任何一步不过不落盘 | ledger.py:6–8「手写会出两种补不回的错:写坏一个字,整份 mapping 读不出(compare 跟着不能用);写快照时顺手动了已有的条件、标签、逐天判断,这一轮的对照、用户以前的判断被悄悄改掉」 | 分不清（a0c1ad86） | 不摆 | 说明 28 行 |
| C-H1 | ledger.py:13–17（「前提」） | 会话段必须是文件最后一个顶层键、块状写法；各块单独解析要和整份解析一样，对不上不猜、拒写 | 没写自己的理由；上位总理由：ledger.py:6-8「手写会出两种补不回的错:写坏一个字,整份 mapping 读不出…用户以前的判断被悄悄改掉」；另：（只写「不猜」） | 分不清（a0c1ad86） | 不摆 | 5 行 |
| C-H2 | ledger.py:57 输入校验第 1 条 | 开头词不在九个 HEADS 之内拒写；被接着写的行原开头词不在九个之内又没给新开头词也拒写 | 没写自己的理由；上位总理由：ledger.py:6-8「手写会出两种补不回的错:写坏一个字,整份 mapping 读不出…用户以前的判断被悄悄改掉」；另：（ledger.py:51「开头词只管账本读起来如实:任何检查都不靠它判来源,固定句才是认用户的话的依据」） | 分不清（a0c1ad86） | 不摆 | 2 行说明 |
| C-H3 | ledger.py:58–59 | 标签不在六个之内拒写；挂 `redefined` 而账本和本轮 `.plan.md` 都找不到用户同意「不再作数」的记录拒写 | 没写自己的理由；上位总理由：ledger.py:6-8「手写会出两种补不回的错:写坏一个字,整份 mapping 读不出…用户以前的判断被悄悄改掉」 | 分不清（a0c1ad86） | 不摆 | 2 行 |
| C-H4 | ledger.py:60–61 | 理由、原话等文字里有半角双引号、换行，或「」不成对，拒写 | 原文「识别固定句时成对的「…」里面会遮掉,不成对的会把后面真的固定句一起遮掉」 | 分不清（a0c1ad86） | 不摆 | 2 行 |
| C-H5 | ledger.py:62–67 | 原话以外的自由文字里出现固定句开头或固定标志，拒写：固定句、标志只能由专用子命令生成（用户原话里出现照写） | 原文「固定句、固定标志只能由专用的子命令……生成」；ledger.py:51「固定句才是认用户的话的依据」（防会话手拼出一句被当成用户的决定） | 分不清（a0c1ad86；标志清单后来随票 04/05/20/07 加长） | 不摆 | 6 行 |
| C-H6 | ledger.py:68 | where 不是标识符写法（`node`、`node.where`、`node.cut`；没点 node 写 `none`）拒写 | 没写自己的理由；上位总理由：ledger.py:6-8「手写会出两种补不回的错:写坏一个字,整份 mapping 读不出…用户以前的判断被悄悄改掉」 | 分不清（a0c1ad86） | 不摆 | 1 行 |
| C-H7 | ledger.py:69 | 出局核对、上限题的选择不是 setback / invalidation 拒写；去图上标的图里有全角括号拒写 | 没写自己的理由；上位总理由：ledger.py:6-8「手写会出两种补不回的错:写坏一个字,整份 mapping 读不出…用户以前的判断被悄悄改掉」 | 分不清（a0c1ad86） | 不摆 | 1 行 |
| C-H8 | ledger.py:70 | 同一天既记还算又记不算：某天已在另一边，不给 `--move` 拒写 | 原文「挪是用户改了主意,要明说」 | 分不清（a0c1ad86） | 不摆 | 1 行 |
| C-H9 | ledger.py:71 | 条件的 from 不是反馈 / 样本编号，标签与逐天判断的键不是反馈编号，拒写 | 没写自己的理由；上位总理由：ledger.py:6-8「手写会出两种补不回的错:写坏一个字,整份 mapping 读不出…用户以前的判断被悄悄改掉」 | 分不清（a0c1ad86） | 不摆 | 1 行 |
| C-H10 | ledger.py:72–73 | 写完是 pending 的行 where 是 none 拒写 | 原文「清单里按 pending:<where> 认待办行,none 分不清是哪一行」 | 分不清（a0c1ad86） | 不摆 | 2 行 |
| C-H11 | ledger.py:74–76 | 新起的条件行 where 和已有某行重名拒写（none 除外） | 原文「以后接着写要靠 where 认行,重名就认不出是哪一行」 | 分不清（a0c1ad86） | 不摆 | 3 行 |
| C-H12 | ledger.py:77–78 | 要接着写的行按 where、行号、反馈编号找不到恰好一行拒写；`--where none` 不回退到别人的 none 行 | 没写自己的理由；上位总理由：ledger.py:6-8「手写会出两种补不回的错:写坏一个字,整份 mapping 读不出…用户以前的判断被悄悄改掉」 | 分不清（a0c1ad86） | 不摆 | 2 行 |
| C-H13 | ledger.py:79–81 | 要换掉或删掉的那一块带注释拒写（快照块例外：整块换、不拦） | 原文「换掉会把注释一起丢掉,请会话先挪走」；快照例外：「拦了定格就停在半截」 | 分不清（a0c1ad86） | 不摆 | 3 行 |
| C-H14 | ledger.py:82–83 | 出局核对的作答、两轮之间明说算失败的话落在 where 为 none 的行上，拒写 | 原文「出局清单按 where 找撑着的话,none 是占位、对不上 app 里的哪一处」 | 分不清（a0c1ad86） | 不摆 | 2 行 |
| C-H15 | ledger.py:84–85 | 引特征条目：特征找不到或名字不唯一、定义不是四段写法、条目或口径在现在的定义里没有、用法不是 block/require、特征名里有「」或「；」，拒写 | 原文「特征名里有「」或「；」(写进去认不回来)」；其余没写 | 分不清（473b8aad 票 04 ruler-drift-checks） | 不摆 | 2 行 |
| C-H16 | ledger.py:86–87 | 记读法：记录不在这个 pattern、note 没有这一行、接着写的那一行 from 不含这条记录，拒写 | 没写自己的理由；上位总理由：ledger.py:6-8「手写会出两种补不回的错:写坏一个字,整份 mapping 读不出…用户以前的判断被悄悄改掉」 | 审查时加的（ad9c330d「票 05：照审查修——line: 与读法认反馈和样本……读法 --round 按定格时的标注取指纹」） | 不摆 | 2 行 |
| C-H17 | ledger.py:88–89 | 切法题：作答不在 CUT_ANSWERS 与 `to:<node>`、`prevail:<编号>` 之内，说的那一头不是 start/end，新起的行 where 不是 `<node>.cut`（一个 node 一行），拒写 | 没写自己的理由；上位总理由：ledger.py:6-8「手写会出两种补不回的错:写坏一个字,整份 mapping 读不出…用户以前的判断被悄悄改掉」 | 分不清（4c5ef67a 票 20 round-ledger-and-head-rules） | 不摆 | 2 行 |
| C-H18 | ledger.py:90–93 | 记出自哪个特征：特征找不到、名字不唯一或含「」「；」、这个 pattern 的原话里没引用它、这一行 from 里没有一条记录的原话引用它，拒写 | 没写自己的理由；上位总理由：ledger.py:6-8「手写会出两种补不回的错:写坏一个字,整份 mapping 读不出…用户以前的判断被悄悄改掉」 | 分不清（de4f698e 票 07 ledger-by-feature） | 不摆 | 4 行 |
| C-H19 | ledger.py:94 | 记切法记录：编号写法不对、不是这个 pattern 的切法记录，拒写 | 没写自己的理由；上位总理由：ledger.py:6-8「手写会出两种补不回的错:写坏一个字,整份 mapping 读不出…用户以前的判断被悄悄改掉」 | 分不清（4c5ef67a 票 20） | 不摆 | 1 行 |
| C-H20 | ledger.py:95–96 | 记读哪一段：node 不是标识符、不是这个 app 现在的 node；出自的行写法不对、记录或行不在、记录不在这一行的 from 里，拒写 | 没写自己的理由；上位总理由：ledger.py:6-8「手写会出两种补不回的错:写坏一个字,整份 mapping 读不出…用户以前的判断被悄悄改掉」 | 分不清（4c5ef67a 票 20） | 不摆 | 2 行 |
| C-H21 | ledger.py:97–99 | 记 node 改名：旧名新名不是标识符或一样；新名不在 app 里、旧名还在 app 里拒写（改回去照记） | 原文「旧名还在 app 里(那是拆分或另起,不是改名)」 | 分不清（4c5ef67a 票 20） | 不摆 | 3 行 |
| C-H22 | 外壳 ledger.py:255、276、320 | 没有已注册 app 写这个 pattern、round 文件不是这个 pattern 的，拒写 | 没写自己的理由；上位总理由：ledger.py:6-8「手写会出两种补不回的错:写坏一个字,整份 mapping 读不出…用户以前的判断被悄悄改掉」 | 分不清 | 不摆 | 各 2 行 |
| C-H23 | ledger.py `record_pool_answer` 2432–2446 | 抽看回答只能是 yes/no/unsure；抽样文件里这只股票不是恰好一个买点，拒写；写后读回核对 | 没写自己的理由；上位总理由：ledger.py:6-8「手写会出两种补不回的错:写坏一个字,整份 mapping 读不出…用户以前的判断被悄悄改掉」 | 分不清 | 不摆 | 15 行 |

## I. 抽看 `pool_sample.py`（208 行；说明 1–38、`answer` 66–78 读过）

| 编号 | 在哪 | 要求什么 | 防什么错 | 谁定的 | 摆到用户面前？ | 长度 |
|---|---|---|---|---|---|---|
| C-I1 | pool_sample.py:135 | 这个 pattern 还没有 app：不做这一步（退出） | 没写 | 分不清（66771f5b） | 不摆 | 1 行 |
| C-I2 | pool_sample.py 说明「做什么」第 2 步 | 这一版指纹已抽过就不重抽，原样打印已抽的和已记的回答 | 原文「所以压缩、中断后重跑本命令就是续上」 | 分不清（66771f5b） | 不摆 | — |
| C-I3 | pool_sample.py 说明第 3 步 | 排除有这个 pattern 的样本、反馈（任何来源）或切法记录的股票，以及以前抽过的股票；每只股票最多一天 | 原文「都算标过:他已经看着 app 在这只股票上的结果写过东西」（SKILL 侧理由：2026-11-17 用户定，主执行者列） | 分不清（66771f5b；SKILL.md:92 的「2026-11-17 用户定」只管「每一版看几个没标过的买点」，怎么抽是默认值） | 操作：用户点链接去 `compare` 看每个买点 | — |
| C-I4 | pool_sample.py 说明末段 | 不读、不存后续收益（全池扫描算出的收益列直接丢掉） | 没写（SKILL「尚未实现」节另有「不是盲看：不藏后续走势」） | 分不清（66771f5b） | 不摆 | — |
| C-I5 | pool_sample.py:73、`record_pool_answer` | `--answer`：这只股票要恰好在一份抽样文件里；回答只能是 yes/no/unsure；原话无半角双引号、无换行；写后读回核对 | 没写（说明只写「和写账本同一套校验」） | 分不清（a0c1ad86） | 不摆 | 6 + 15 行 |

## J. 代写 pattern 定义 `write_definition.py`（82 行，全读）/ `pattern_write.py`（150 行，说明 1–30 读过）

| 编号 | 在哪 | 要求什么 | 防什么错 | 谁定的 | 摆到用户面前？ | 长度 |
|---|---|---|---|---|---|---|
| C-J1 | write_definition.py:1–15、49、60、63 | 不带 `--write` 只预览；标注里没有这个 pattern、新定义是空的拒写；文字一样「没有变化，不写」 | 没写 | 分不清（72ec173c「两轮之间的决定记进会话记录，定义只用用户原话更新」只写做法） | 消息：预览给用户看改前改后全文（between-rounds 第 4 步） | 约 10 行 |
| C-J2 | write_definition.py:78 | 这个 pattern 有冲突或还没同步到的修改：拒写，请用户先在页面上处理，不要重试 | 没写 | 分不清（72ec173c；现行字面 96865661） | 操作：用户在页面上处理冲突或等另一台机器同步 | 2 行 |
| C-J3 | pattern_write.py:4–12（`rewrite`） | 新文字换进去时，没动到的主动引用、行里的退出原样带过去；落在改了的字上的不带，预览里列出「不再带的」 | pattern_write.py:7–10「把 definition_lines 整个丢掉,又会悄悄丢掉用户标过的引用和退出(丢掉一处退出,那几个字又被自动匹配认回去,而用户看改前改后全文时看不出来)」；只换纯文字又会被存储拒收 | 分不清（6dbc78fa 票 06；规格 feature-unification spec 第 11 节 R18、D23，未查） | 消息：预览里「落在改了的字上、不再带的……退出的那几个字可能又被自动匹配认回去」——要用户懂引用与退出、自动匹配 | 说明 9 行 + 函数 |

## K. 代写特征定义 `write_feature_definition.py`（外壳，Refused 9 处全列）/ `feature_write.py`（364 行，说明 1–50 读过）

feature_write.py:5–6 给这一组的总理由：「特征定义是用户的话:会话照他的话起草,他对这一次改动同意后才写……这里把查得了的几样做成机械的核对,任何一样不过就不写」。引入提交 2ea750d7「票 02：写特征定义的核对模块与命令行外壳（格式、K7、出处引文、锁、白名单、预览给 base）」（`.scratch/feedback-atom-concept-implementation/issues/02-feature-definition-writer.md`，未查）。

| 编号 | 在哪 | 要求什么 | 防什么错 | 谁定的 | 摆到用户面前？ | 长度 |
|---|---|---|---|---|---|---|
| C-K1 | feature_write.py:8 | 格式：四段写法，每一行认得出、有释义 | 只有上位总理由：同组总理由 | 分不清（2ea750d7） | 不摆 | — |
| C-K2 | feature_write.py:9–12 | K7：释义、每条条目、每条口径下都挂了出处；「会话加」标出的字在那一条措辞里找得到（例图不要求挂） | 原文「只查得出有没有挂、有没有标,查不出措辞是不是越出了原话,那一层靠用户看全文时确认」；例图例外：「用户在题里选「这里不算」也会记成例图,那不是他说出内容的话」 | 分不清（2ea750d7） | 消息：给用户看的定义全文里每条带「出处：…」「会话加」 | — |
| C-K3 | feature_write.py:13–15、出处写法 21–33 | 这一次新挂的出处，引的原话在所指处（反馈 note、账本那天的用户原话、旧定义）逐字找得到；只差改过名的引用也算 | 没写自己的理由；上位总理由：feature_write.py:6-8「特征定义是用户的话…这里把查得了的几样做成机械的核对,任何一样不过就不写」；另：（只写判法；「只核这一次新挂的出处……出处照样常挂、不删」） | 分不清（2ea750d7；改名放宽 de4f698e 票 07） | 消息：出处里出现反馈编号 `f-pc-107`、「账本 new_step 2026-11-22」这种所指处 | — |
| C-K4 | feature_write.py:16–18 | 定义的锁：同一编号的条目、口径措辞不改字；新号取现有最大号之后；留下来的各项原来挂的出处一条不少 | 没写自己的理由；上位总理由：feature_write.py:6-8「特征定义是用户的话…这里把查得了的几样做成机械的核对,任何一样不过就不写」 | 分不清（2ea750d7） | 不摆 | — |
| C-K5 | feature_write.py:19–23 | 白名单：一批只一条操作，要么只改一个已有特征的定义（编号、名字、auto_match、definition_exits 原样），要么新建只带编号、名字、定义的特征；样本、框、反馈、属性、特征名、合并一律拒 | 原文「会话不改它们,也不能因为重新拼对象把它们悄悄丢掉」（指 auto_match、definition_exits） | 分不清（2ea750d7） | 不摆 | — |
| C-K6 | write_feature_definition.py:82、87、89 | 带 `--new` 而已有同名特征拒写；没有叫这个名字的特征（不带 `--new`）拒写；几个特征同名拒写（改用编号） | 没写自己的理由；上位总理由：feature_write.py:6-8「特征定义是用户的话…这里把查得了的几样做成机械的核对,任何一样不过就不写」 | 分不清（2ea750d7） | 不摆 | 各 1 行 |
| C-K7 | write_feature_definition.py:158 | 核对没过（C-K1～C-K4）：不写，改好草稿再预览 | 只有上位总理由：同组总理由 | 分不清（2ea750d7） | 不摆 | 1 行 |
| C-K8 | write_feature_definition.py:163 | `--write` 必须带上给用户看的那次预览打印的 base；预览之后特征又被改过、改名、删了或别处新建了同名特征，base 对不上就不写 | 说明 10–12「给用户看的全文就是那次预览的」 | 分不清（2ea750d7） | 不摆 | 约 4 行 |
| C-K9 | write_feature_definition.py:170 | 这个特征有冲突或未同步的修改：不写 | 没写自己的理由；上位总理由：feature_write.py:6-8「特征定义是用户的话…这里把查得了的几样做成机械的核对,任何一样不过就不写」 | 分不清（2ea750d7） | 操作：用户在页面上处理冲突 | 1 行 |
| C-K10 | write_feature_definition.py:178、182 | 白名单不过、存储拒收：不写 | 同 C-K5 | 分不清（2ea750d7） | 不摆 | 2 行 |
| C-K11 | write_feature_definition.py:54 | `--mapping` 写法不对拒写（试跑用） | 没写自己的理由；上位总理由：feature_write.py:6-8「特征定义是用户的话…这里把查得了的几样做成机械的核对,任何一样不过就不写」 | 分不清 | 不摆 | 1 行 |

## L. 特征核对 `feature_check.py`（203 行，说明 1–23 读过）/ `feature_checks.py`（995 行，模块说明 1–80 读过，函数体未读）

feature_checks.py:1–2 给这一组的总理由：「让 app 的量和用户的判定分家、定义一改用它的条件就找不到这两种错露出来(规矩见 .scratch/feedback-atom-concept/spec.md 第 12 节「读市场行为的规矩」「让尺子量偏露出来的三件」)」。引入提交 a846b083「票 04：特征核对模块与命令行（被点名的特征、K6、四项核对、例图考题）」（`.scratch/feedback-atom-concept-implementation/issues/04-ruler-drift-checks.md`，未查）。都是只读、只列不拦，「读不出：…」只在特征找不到、参数写错时。

| 编号 | 在哪 | 要求什么 | 防什么错 | 谁定的 | 摆到用户面前？ | 长度 |
|---|---|---|---|---|---|---|
| C-L1 | feature_checks.py:6–9 `by_feature` | 这个 pattern 五种文字里认出的引用按特征成组，列三种次数、两种对不上、没接上的主动引用 | 原文「没画过框、没对到 node 的特征(如只在原话里引用的市场行为)靠它和下面的「用到」被会话看见」 | 分不清（a846b083） | 不摆（进摘要给会话读） | — |
| C-L2 | feature_checks.py:63–69 `unmapped_features` | 「还没对到 node 的特征」只收来源里有 mapping、框与属性、pattern 定义、正样本原话之一的；只在反馈原话、负样本原话里用到的不进 | 原文「反馈原话里的由处理清单「每一句都有去处」逐句管,抱怨里提到的东西不当成 app 必须认出来的一段」 | 分不清（424e022e 票 05 WIP，2026-12-06，feature-unification-implementation） | 不摆 | — |
| C-L3 | feature_checks.py:12–13、K6 口径 72–78 | K6：mapping 说明与账本条件行提到特征名、却没引它任何一条的列出（只看四段写法的特征；noted/declined/not_worth 行不算） | 只有上位总理由：同组总理由（「定义一改用它的条件就找不到」） | 分不清（a846b083；进清单漏项 1dc0a436 按审查修） | 不摆 | — |
| C-L4 | feature_checks.py:14–16、四项核对口径 80 起 | 四项核对：增删条目之前（或用户在页面上改了之后）列出 ① 用到它的定义、mapping、账本行 ② 提到它的原话 ③ 用到它的 pattern 的正样本与旧反馈 ④ 框与属性按作用宽窄会不会翻转；判断留会话 | ①里原文「定义写到它,它的意思一变,那个特征读起来的意思跟着变」；另有同组总理由 | 分不清（a846b083） | 不摆 | — |
| C-L5 | feature_checks.py:17、feature_check.py 说明 `exam` | 例图考题：拿每个 app 现在的字段判定义里的每张例图，算的该认出、不算的不该认出，列出对不上与判不了的；只看账本里引了这个特征条目的条件；只给起点的例图查 20 个交易日（待验证） | 只有上位总理由：同组总理由（「让 app 的量和用户的判定分家」） | 分不清（a846b083；「都要有×有一种就算组合判」1dc0a436 按审查修） | 报告/消息：对不上的写进报告「会话认成了哪一种」一节（SKILL 第 6 步） | — |
| C-L6 | feature_check.py:21–22 | 只读：不写标注、不写 mapping；找不到特征、参数写错打印「读不出」 | 没写自己的理由；上位总理由：feature_checks.py:1「让 app 的量和用户的判定分家、定义一改用它的条件就找不到这两种错露出来」 | 分不清 | 不摆 | — |

## M. 出题前的两份产物 `before_asking.py`（330 行；模块说明 1–44 全读，函数体未逐行读，17 处报错）

before_asking.py:5–10 给这一组的总理由：「处理清单里写给用户看的日期、段的起止、读数、引的原话,用户照着做选择;事实错了,他的选择就建在错的前提上而他看不出来。会话自查用的是自己写题时的同一套错前提,查不出……光有规矩会被跳过,所以出题前的检查查产物在不在、核后有没有改过、每处问题有没有处理。它证明不了产物是不是独立核对员写的、核对员有没有漏报,只保证这一步没被跳过、核完没被悄悄改」。全部引入于 96865661。

| 编号 | 在哪 | 要求什么 | 防什么错 | 谁定的 | 摆到用户面前？ | 长度 |
|---|---|---|---|---|---|---|
| C-M1 | before_asking.py:29–31（`factcheck_problems`） | 第一段每条、第二段没写 `@defer` 的每条，要有恰好一节事实核对，节首摘要值等于这一条现在的正文（摘要值对不上的节不算数） | 只有上位总理由：同组总理由（「核完没被悄悄改」） | 分不清（96865661） | 不摆（SKILL 表：不提核对、核对员） | — |
| C-M2 | before_asking.py:16–19 | 「错」「撑不住」「口径没写清」三种问题下面都要有一行缩进的「处理：…」 | 只有上位总理由：同组总理由（「每处问题有没有处理」） | 分不清（96865661） | 不摆 | — |
| C-M3 | before_asking.py:27–28 | 一节里至少一行认得出的结论；顶格列表行认不出的报出来 | 原文「核对员写走了样,检查要看得见,不悄悄放行」 | 分不清（96865661） | 不摆 | — |
| C-M4 | before_asking.py:32–33 | 对得上的节不止一份（重派了没删旧的）报出来，请删旧文件里那一节，不替会话挑 | 没写自己的理由；上位总理由：before_asking.py:6-7「事实错了,他的选择就建在错的前提上而他看不出来」 | 分不清（96865661） | 不摆 | — |
| C-M5 | before_asking.py:33–34 | 认节按摘要值、不按条号：挪段、插题后重排序号，核过的不算改过 | 原文「挪段、插题后重排了序号,核过的不算改过」 | 审查时加的（96865661 复审项「重排序号误判核后改过」） | 不摆 | — |
| C-M6 | before_asking.py:13–15 | 重核写新的一份 `.re.md`、不覆盖第一遍；结果写走样删节重派的写 `.redo.md`，与 `.re.md` 分开 | 原文「不覆盖第一遍那份:认重核靠它」「免得撞名」 | 审查时加的（96865661 复审项「重核撞名（.re.md / .redo.md）」） | 不摆 | — |
| C-M7 | before_asking.py:19–25 | 只改措辞的写「处理：只改措辞，事实没动 <新摘要值>」；重核又核出错、照它改正文的只认「处理：照这一节「错：『原句』」那一处的事实改了正文，不再重核 <新摘要值>」这一种写法（停止线不许核第三遍），没点名的报出来 | 原文「要写明照的是哪一处「错」,复盘时看得出改的依据」 | 分不清（96865661） | 不摆 | — |
| C-M8 | before_asking.py:46–51（`unjudged_problems`） | 第二段没写 `@defer`、写了 `unjudged:<反馈编号>` 的逐天题，`.unjudged.md` 要有这条反馈一块，和现算的还没评日子逐天对上（缺、多都报），每行是读不出 / 不带着 / 带着之一 | 没写自己的理由；上位总理由：before_asking.py:6-7「事实错了,他的选择就建在错的前提上而他看不出来」；另：（只判延期的不判——这一半对应 96865661 说明「延期日子的「按字面读」写「问到那一轮再判」（用户定，改掉票 17 结论 3）」） | 用户定（只判这一轮要问的那半，96865661 说明）；其余分不清 | 不摆 | — |
| C-M9 | before_asking.py:52–53 | `.unjudged.md` 末行 `@done` 的指纹要等于现在的 app | 原文「app 改过,看图看到的就不是题里那一版,要重判」 | 分不清（96865661） | 不摆 | — |
| C-M10 | before_asking.py:35–37、53–54（`presence_problems`） | 答题后（完整检查、走完、续跑判断）只查每条有核对、处理过、问了的逐天题有那一块，不核摘要值和指纹 | 原文「答题后补的标记、交还后追加的「更正见报告第 N 条」不该让核对作废,但跳过了出题前那次核对的照样拦得住」「题答完、app 一改指纹必然对不上」 | 审查时加的（96865661 复审项「答题后补派判读卡死」） | 不摆 | — |

## N. 清单标记 `plan_marks.py`（646 行；模块说明 1–93 读过）

| 编号 | 在哪 | 要求什么 | 防什么错 | 谁定的 | 摆到用户面前？ | 长度 |
|---|---|---|---|---|---|---|
| C-N1 | plan_marks.py:3–5、9–12、92–93（`parse_plan` 377–576） | `.plan.md` 的标记要单独一行 HTML 注释、不跨行、不和正文同一行；三个段名各一次、按次序；要有出局清单块；编号认得出；序号与正文「N.」一致；同一天不能既答还算又答不算；按原子写的旧编号 `atom:` / `atom-group:` 不再收——任一不过 PlanMarkError，一次报全 | plan_marks.py:3「标记只写在 .plan.md 里,给用户看的清单不带……(Markdown 渲染时看不见)」（防标记露给用户）；其余没写 | 分不清（a0c1ad86；不收 atom: 6dbc78fa 票 06） | 不摆（标记是注释，用户看不见） | 约 200 行 |

## O. 改版报告里写死的节名与固定句（`path2_web/annotation/revision.py` 2621 行；模块说明 78–128「报告的六节」与 `revision_report` 1300–1335、①节 760–790、`_fb_label` 484–496、各组 733–756 读过）

SKILL 第 9 步：报告全文「原样给，不改写」；SKILL「对用户怎么说」开头：「`revision_report` 出的报告正文原样给用户，不照这张表改写」。所以下表每一行都直接到用户眼前。摘要 `round_digest`（「# <P> 这一轮的输入」，revision.py:2565 起）只给会话读，不列。

| 编号 | 在哪 | 节名或固定句 | 防什么错 / 写它的理由 | 谁定的 | 内部词或内部结构 | 字数 |
|---|---|---|---|---|---|---|
| R-O1 | revision.py:1306–1326 | 「# <P> 改版报告」，下列「app：<名>（这个 app 自己的代码和默认参数没改/改过）」「对照：上一轮定格时的标注配改版前的买点……」「读不到行情、没比的股票」 | 没写 | 分不清（397baf4d 2026-11-09 起） | 「定格」（SKILL 表把它列为内部词，要说成「我先把你现在的标注和 app 的买点记了一份」） | 约 60 |
| R-O2 | revision.py:1191–1197 | 「会话段读不到（原因：…），原因标签没读到，朱红按没有标签算」/「注意：<app> 的 mapping.yaml 里的定格不是这一轮开头那份；没写进去的话先写上」 | revision.py:83–84（只写做法）；SKILL 第 7 步：「那是给你的提醒……交给用户的那份里不应再有这两句」 | 分不清（397baf4d） | 会话段、mapping.yaml、定格（按 SKILL 交给用户前应已消失） | 约 40 / 45 |
| R-O3 | revision.py:762–777、`_fb_label` 484–489 | 「## ① 反馈的状态」，每条变了的写「[股票 日期范围](链接)（落在 <node>）「理由前几个字」（<反馈编号>，issue <值>）：旧 → 新」，末尾「其余 N 条没变」 | 没写 | 分不清（397baf4d） | 反馈编号（`f-pc-74` 这种）、issue 值、node 名——SKILL「对用户怎么说」表要求会话自己写的话不出现反馈编号、node 名不带用户的词，这里是脚本生成、不受那张表管 | 约 20 + 每条 |
| R-O4 | revision.py:786–790 `_now_summary` | 「现在 N 条反馈：朱红 a 条、还没评 b 条、基准 node 对不上 c 条、`unmatched` d 条」 | 没写 | 分不清 | 「基准 node」（SKILL 允许对用户说「基准 node 对不上」，带解释）、`unmatched` | 约 35 |
| R-O5 | revision.py:733–756 `_group_lines` | 「各组现在：」每组一行「- `<组名>`…：n 处，还在买 a 处，还没评 b 处，基准 node 对不上 c 处，这一版变了 d 处」，末尾「另有 N 组各处都不买了、这一版没变」 | 没写（861be0dd 票 21 只写做法） | 分不清（861be0dd） | 组名 = 特征编号（`w-…`）、反馈编号或 `<反馈编号>/<行号>`，用反引号包着出现 | 约 40 + 每组 |
| R-O6 | revision.py:517–523 `_lost_lines` | 「基准 node 对不上的反馈（页面上显示成 `unmatched`），每条请交代一句是改好了、还是认法变了」+ 每条「（待填：改好了 / 认法变了）」 | 没写；走完检查 C-D9 拦未填 | 分不清（397baf4d） | 「基准 node」「认法」；待填由会话填 | 约 40 |
| R-O7 | revision.py:637–655 | 「还没评的日子：同一次形状上、你没标的这些日子还在买，等你逐天说「还算」还是「不算」这条的错」；逐天三格（离标的范围几根、译出的条件挡没挡、按原话字面读）+ 事实一行；第三格一律写「问到这几天的那一轮再判」 | revision.py:93「(决策票 17 结论 3)」；revision.py:171「报告和摘要都不判,问到这几天的那一轮由读原话的人判(用户 2026-12-12 定)」 | 用户定（第三格，2026-12-12）；段本身分不清（7de763d6 票 20） | 「译出的条件」按 96865661 取 mapping 说明的用户说法；「离基准段终点几根」「落在哪几段」 | 约 50 + 每天 |
| R-O8 | revision.py:659–676 | 「还算与正样本冲突的日子：你对这条反馈说过这天「还算」，这天又是你的正样本；以你说的「还算」为准，…」 | revision.py:99–101「以他明说的「还算」为准」（只写取舍） | 分不清（a0c1ad86） | 无 | 约 50 |
| R-O9 | revision.py:690 | 「改写过的反馈（以前记的逐天判断照旧保留，请核对）：」 | revision.py:103–104「判断照旧保留,不作废重问」 | 分不清（7de763d6 票 20） | 无 | 22 |
| R-O10 | revision.py:836 | 「## ② 反馈范围里砍掉的买点」（只给个数） | 没写 | 分不清（397baf4d） | 无 | 11 |
| R-O11 | revision.py:838 | 「## ③ 反馈范围外砍掉的买点（按族）」「## ④ 新长出来的买点（按族）」，每族一行「X 天剩 Y 天」 | 没写 | 分不清（397baf4d） | 「族」（hit 起点日期分组，revision.py:107） | 各约 13 |
| R-O12 | revision.py:933 | 「## ⑤ 样本结论的翻转」：按「你改标注造成的」「app 改动造成的」拆；点名用户改动的正样本落在旧版/新版买点日上的 | revision.py:113–114「旧版买点是用户改标注时页面上看得到的,要防的是照着它放样本」 | 分不清（397baf4d） | ✓ / ✗ 记号 | 9 + 每张 |
| R-O13 | revision.py:962 | 「## ⑥ 删掉、挪走的正样本」 | revision.py:115「它们在新标注里没有结论,进不了⑤」 | 分不清（397baf4d） | 无 | 9 |
| R-O14 | revision.py:1329 | 「**无变化**：反馈的状态、买点日、样本结论都和改版前一样。」 | 没写 | 分不清 | 无 | 25 |
| R-O15 | revision.py:986、1047 起；`_KIND_WORDS` 991–993 | 「## 切法记录现在怎样」：每份切法记录一行，这一版、上一版归类（跟上 / 偏了 / 被切成几段 / 被并进更大的一段 / 这一次没了 / 这个 node 没了），末尾「你给了 n 处，这一版对上 m 处，上一版 k 处」；当考题的留「这一轮当考题」待填；第一次给切法的留待填写代价 | 没写（861be0dd 只写做法） | 分不清（861be0dd） | 「切法记录」、node 名、切法记录编号（`block[0]` 以 ` <id>（` 认行，revision.py 1715 的认法说明编号在行里） | 约 9 + 每份 |
| R-O16 | revision.py:987、1091 起 | 「## 你标的现象时段这一版落在哪」：每段一行，下面逐个买点日的落点（标会话读出） | 没写 | 分不清（861be0dd） | 现象时段的键 `stretch_key(<反馈编号>, 行号)`（round_checks.py:1730 按它认行，说明行里带反馈编号/行号） | 13 + 每段 |
| R-O17 | revision.py:988、1126 | 「## 会话读出、没记成你的」+「下面是会话按你的标注读出来的，不是你说的；不对就告诉我。」「每处引用按哪段读：」，其余几类留待填 | 固定句本身即理由：把会话的判断和用户的话分开标出 | 分不清（861be0dd） | 「引用」「段」 | 约 45 |
| R-O18 | revision.py:989、1159 | 「## 这一版已不买的几处，行首见到的段从哪来」 | 没写 | 分不清（861be0dd） | 「行首」「段」 | 18 |
| R-O19 | revision.py:1226–1231 | 「# <P> 改版报告（第一版）」+「## 样本结论」（定格时还没有 app 的那一轮） | 没写 | 分不清 | 无 | 约 15 |
| R-O20 | round_checks.py:204–214（走完检查要求在、由会话补写） | 「## 这一版按清单做了什么」「## 这一版的 invalidation」「## 下一轮要问你的」「## 引用读成了什么」「## 会话认成了哪一种」 | C-D15、C-D17（标题必须在，正文不许有内部编号） | 分不清（前三个 a0c1ad86；「引用读成了什么」204d48bc 票 08；「会话认成了哪一种」5265016e 票 04） | 「invalidation」（英文内部词作节名）；「这一版按清单做了什么」按清单序号「N.」逐条——清单本身用户收到过 | 各 9–12 |
| R-O21 | （已删）5265016e 引入、96865661 删 | 「定格后的核对（两份规格的验证契约）」 | 96865661 说明「删定格后对照 .scratch 规格的核对」 | — | map 引的「内部词漏到用户面前」的例子；现行代码与 skill 里 grep「验证契约」已无命中 | — |

## 计数与拿不准的

- 主表（C-A～C-N）169 行；报告固定句表（O）21 行（R-O21 是已删的一节，只作对照）。
- 「谁定的」能写成「用户定」的只有 3 行：C-F18（2026-12-12）、C-M8 的「只判这一轮要问的」那一半（96865661 说明）、R-O7 第三格（2026-12-12）。「审查时加的」11 行：C-A7、C-B11、C-B24、C-D14、C-D20、C-E5、C-F16、C-H16、C-M5、C-M6、C-M10。「会话自己加的」1 行：C-B1，所据的 f6364cf4 在 `.scratch` 路径、不在本票路径内。其余全部「分不清」。
- 拿不准的：
  - a0c1ad86 一次带进约 60 项核对，说明只写做法；它实施的规格 `.scratch/annotation-round-scripts/spec.md`（1586320e 说「11-18 定的四件事已标用户认」）没查，哪四件是用户认的、对应哪几项，分不清。
  - 96865661 的复审项与核对项的对应是我按字面配的：「口头切法锁成只改切法」我没能对到具体哪一项（C-B18 只标了不确定）；「答题后补派判读卡死」我配给了 C-B24、C-F16、C-M10 三处。
  - 72d6b5aa「new skill」带进了定格的大部分拦截（C-G1～C-G8）和开头判断的三种问法，说明为空；它们自带的理由句是原文里的，提交那一路「没写」。
  - 票 02～08、17、20～23 的票文件与 feedback-atom-concept、feature-unification 两份 spec 都没查；凡写「没写」的行，理由可能在那里。
