# 账本按特征记出处

Status: ready-for-agent
Progress: done
Claimed: 2026-12-06 parallel-tickets ticket-07 @ worktree impl/07-ledger-by-feature
Blocked by: 04

## Purpose

账本里记下的「这条条件出自哪」在特征改名之后还找得到；改名也不会让以前存下的引文全部报对不上。

## Source

- spec `.scratch/feature-unification/spec.md`：第 11 节 R4、R5（账本一侧）、R19；第 6 节「改名后别处存着的旧字」；D21、D22、D27。
- 现状：账本记「出自原子『X』，会话读出对着特征 F 的第 n 条」；会话拿存下的引文（定义的出处、账本里的原话）逐字对现在的原话。

## Inherited Direction

- 共用执行边界全部（`../ticket-breakdown.md`「各票共用的执行边界」）。
- **账本是用户的东西，已记下的一个字不改**。
- **D27 先重数**：账本里「出自原子」和旧组名的存量 2026-12-06 是 0。仍是 0 就不留旧写法；不是 0 就归 `owned`，开问题文件，按「字 = 当时的名字」接到特征上、照旧读得出。
- **引文只放宽一种差异**：只差一个改过名的引用的算对上，别的差异照旧报（D21）。防的是：改一次名，旧出处全部报错；也防放宽过头，真改了字的看不出来。
- 改名查得到靠票 03 的名字历史。

## What to build

- 账本条件行记「出自特征 F」：特征编号加当时的名字；引定义条目照旧按「段 + 编号」；「出自原子……会话读出对着特征……」那半句转接去掉（R4、D22）。
- 账本脚本里按原子记的子命令、升级时的组名换成按特征（R5）。
- 会话拿存下的引文对现在的原话时：只差一个改过名的引用算对上（R19）。定义里挂的出处、账本里记下的用户原话两处都走它。
- 文字（随本票改）：`.claude/skills/annotation-round/references/ledger.md`「行首上的几样」「每种回答怎么记」、`references/line-heads.md` 里说账本记法的句子、`scripts/ledger.py` 的说明；`.scratch/feedback-atom-concept/spec.md` 第 12 节「账本」。

## Scope and exclusions

- 处理清单与检查在票 06；摘要在票 04、05。
- 不改账本文件的格式与已有内容；不改特征定义的写入规则（已挂的出处不重核）。

## Acceptance criteria

- 新记一行「出自特征 F」带编号和当时的名字；之后把 F 改名，按编号仍找得到这一行、当时的名字原样留着。
- 存下的引文和现在的原话只差一处「改过名的引用」（旧名换成了现名）时算对上；另外还差一个字时照旧报；差的那处不是改过名的引用时照旧报。
- 现有账本文件读得出、逐字不变。
- D27 的重数结果写进完成记录；不是 0 时问题文件已开。
- 相关单测比基线没有新增失败；合回前全量只剩登记过的已知失败；改动文件里 grep `docs/research` 为空。
- 无人审：全部可机检。

## Validation responsibility

- 无。

## 完成记录

2026-12-06 ticket-07。合回：`a5fdbbc975603d1df9c743efdda27b056b265339`（分支 `impl/07-ledger-by-feature`；全量测过的提交 `c7c1bc04f2e276c1a31834f00e8cd585bc27927f`，之后只改了 `.scratch` 下的证据）。证据在 `evidence/07/`：`ledger_recount.py` 与 `recount_before.txt` / `recount_after.txt` / `recount_compare.txt`（真账本拷贝上的重数与逐项比对）、`test-runs.md`、`review-standards.md` / `review-spec.md`（独立审查）。

**做了什么**
- 账本条件行记「出自特征」，取代「出自原子……会话读出对着特征……」（R4、D22）：
  - 句子 `出自特征 <特征编号>「<当时的特征名>」[，<段> <n>[ / 口径 <m>]（会话读出|用户定）]`，由 `path2_web/annotation/ledger.py` 的 `feature_source_sentence` / `record_feature_source` 写、`feature_sources` 认；引定义条目照旧按「段 + 编号」，谁认的写在括号里。
  - 认编号：判重、按编号找行都看编号，名字只给人看，改名后照样留着。
  - 写之前核：这个特征要在这一行 `from` 某条记录的原话里被引用。认引用用票 04 的 `feature_checks.mention_places`（主动引用、自动匹配都算，退出的不算，写着旧名的主动引用照名字历史认），由 `ledger.feature_lines` 算成 `{特征编号: [(记录, 行)]}` 交给写入函数。
- 账本脚本（R5 账本一侧）：`scripts/ledger.py` 的 `atom` 子命令换成 `source --feature <编号或名字>... [--item … [--user]] [--round R]`，经同一次 `read_annotations` 取状态与名字历史；升级题组名的说明改成按特征成组写特征编号，`atom:<原子的字>` 拒写并说明是旧写法。
- 轮次检查 K3 的退路（`round_checks._read_node_problems`）：没写「出自」时，退到「出自特征」那几个特征在 `from` 记录里被引用的行，按编号认；定格时的名字历史随同一次读标注取。
- 存下的引文对现在的原话（R19、D21），两处都走 `mentions.renamed_back`：
  - 特征定义新挂的出处，指着反馈的（`feature_write.check_definition` 多收 `history`，`write_feature_definition.py` 从同一次读标注传）；
  - 账本里读法所指的那一行（`revision._stale_readings`：摘要 issue 一节、样本一节的「读法过时」）。
  - 指着账本和旧定义的出处不放宽：改名不动账本的字和定义的字，那两处不会因改名对不上。
- 文字：`ledger.md`「行首上的几样」「每种回答怎么记」、`line-heads.md` 第 13 节两句、`scripts/ledger.py` 说明、`SKILL.md` 两行（调度 2026-12-06 允许：第 8 步那句、「对用户怎么说」表那一格）、`.scratch/feedback-atom-concept/spec.md` 第 12 节「账本」。

**验收逐条**
- 新记一行「出自特征 F」带编号和当时的名字；F 改名后按编号仍找得到、当时的名字原样留着；用新名字再记同一个特征认得出是同一个、不重写：`test_feature_source_written_and_read_back`、`test_feature_source_found_by_id_after_rename`、命令行 `test_ledger_cli_source_after_feature_rename`（存储里真改名，`--round` 记旧名、不给记现名）；K3 按编号找行（写着旧名的主动引用、写着现名的自动匹配两种）：`test_k3_feature_source_found_by_id_after_rename`。
- 引文只差改过名的引用算对上；另外还差一个字、差的那处是没标的字、是没改过名的特征的引用、是被并掉的特征叫过的名字，照旧报：`test_quote_differs_only_by_renamed_mentions`、`test_quote_with_a_merged_away_name_is_still_reported`（Q01：同一批删掉企稳、原话那处换成稳住，引「企稳」照报）、命令行 `test_cli_takes_name_history_from_the_same_read`、读法 `test_digest_reading_survives_renamed_mentions`。临时让 `renamed_back` 返回空表，这几条全部失败。
- 现有账本读得出、逐字不变：四份拷贝（`path2_apps/new_step/mapping.yaml` 与三份定格前存下的原样）读前读后 sha256 相同；各行经 8 个识别函数认出的结果改前（`847074274add`）、改后（`c7c1bc0`）逐项相同；`mapping._read_one` 读拷贝，会话段没有问题，21 行。
- D27 重数（用账本自己的识别函数逐行跑，另原始搜一遍）：「出自原子」0 句、升级题组名 `atom:` 0 个，四份都是 0，所以不留旧写法。拷贝的 sha256：
  - `mapping.yaml` `6ae5f35900003ac56ac55d7fa691f788435f33695265e6677e7dde7d8307bce3`
  - `2026-11-16-1.mapping-before.yaml` `efb6ab0e6f39ed3b509964bc3554b342c8d223ccda45548fe781e4f6d9fc3a63`
  - `2026-11-16-2.mapping-before.yaml` `d9585fa31722670aacabf8d1426b1ac4a733804b6816002030e3d9ac973cbfe7`
  - `2026-11-19-1.mapping-before.yaml` `54108d047debb6eb25f3cf52579205883cd49c329d149d289c279fe6d91630a4`
- 相关测试（32 个文件）通过；合回前全量在 `c7c1bc0` 上只剩登记过的 5 个文件的已知失败，没有未跑的、没有新登记的；改动文件新增的行里 `docs/research` 0 处。

**agent 默认的改动（detail）**
- D21：原值「只差一个改过名的引用的算对上」，新值「差的各处都是改过名的主动引用（各自换回这个特征改名前的名字就逐字对上）算对上」。理由：一次改名会把同一句里这个特征的每处主动引用都换掉，按「一处」算，引文里名字出现两次的照样报错，正是 R19 要防的「改一次名，旧出处全部报错」。每一处仍要是主动引用、换回的是它自己的旧名，没标的字和别的差异照旧报。
- D22 照原值：特征编号加当时的名字。

**中间态（合回时告诉调度）**
- 07 合回到 06 合回之间：摘要「升级」还按原子印 `atom:<字>` 组名（票 06 换成特征编号），账本已经不收，那段时间按原子成组的升级题记不进账本。
- 10 合回、用户第一次保存之前：现有 9 个说法、36 处主动引用还没有特征记录，`source` 记不了它们的出处。
- 两段都在拆分总览「这一段别开新一轮 annotation-round」的窗口里；票 06、10 合回后自然消失。票 10 之后剩下的没接上的，只有被删掉的特征叫过的名字（以及旧名指向不止一个），spec 第 6 节已定由用户处理，会话不代认，所以不开问题。

**改了的共享机制，核过的未开始票**
- 改了的：`ledger.py` 删掉 `atom_sources` / `atom_sentence` / `record_atom` / `ATOM_MARK`，加上 `FeatureSource`、`feature_sources`、`feature_lines`、`feature_source_sentence`、`record_feature_source`，固定句开头「出自特征 」进 `FIXED_MARKS`；`_check_issue` 拒收 `atom:`；命令行 `atom` → `source`；`mentions.renamed_back`；`feature_write.check_definition(..., history)`；`revision._digest_issues` / `_digest_samples` / `_stale_readings` 多收特征与名字历史；`round_checks._check_plan` 一次读出状态与名字历史，`_read_node_problems` 多收 `feature_refs`。
- 核了未开始的 05、06、08～19：没有哪一条因此变得不对。06 写的「账本与 `scripts/ledger.py` 在票 07」照旧成立，它的组键换成特征编号后账本现在就收。

**留给别的票**（现行文字里不归本票改的、已不准的）
- `line-heads.md` 第 13 节首句「每个原子、每份切法记录……都要有去处」（去处的单位，R6）；`ledger.md`「每种回答怎么记」反方向题的题面「这几处用的是同一个说法」（R7）：06 的文字清单里没有这两个文件，按 R20「余下的 19」。
- `.scratch/feedback-atom-concept/spec.md`「写入脚本只能写两样」那句「逐字找到」没写改名的放宽（第 12 节「账本」已写明）：不在本票分工内，留给 19。

**`.scratch/feedback-atom-concept/spec.md` 第 12 节「账本」新文字**
> **账本**：条件行能记出自哪个特征（特征编号加当时的名字，按编号认，特征改名后照样找得到这一行、当时的名字原样留着；引定义条目照旧按「段 + 编号」）、切法记录、读哪一段、特征的哪一条；会话认出的「这条条件对着定义里哪一条」「这段是派发第 n 种」标明是会话认出的，只用来找定义里那句话，不当归段依据、不记成用户的；node 改名时记旧名到新名的对应。用户的陈述留在标注里，不抄进账本。切法题照现成的切法子命令按 node 分行记；升级题的组名，按特征成组的写特征编号。会话拿存下的引文（特征定义里挂的出处、账本里读法所指的那一行）对现在的原话时，差的各处都是改过名的主动引用（换回这个特征改名前的名字就逐字对上）的算对上，别的差异照旧报；被并掉的特征叫过的名字不算改过名（`.scratch/feature-unification/spec.md` 第 11 节 R4、R5、R19）。账本格式与写入仍只经现成的账本脚本，校验规则以 `.scratch/annotation-round-scripts/spec.md` 为准。

**审查**（两份报告在 `evidence/07/`）
- 已修：`reads_sentence` 说明指向已删的 `atom_sentence`；`_feature_item` 改为复用 `_feature_named`；读法一侧改用单行 `body_marks`，引文一侧只对被引的那条反馈现算；参数 `lines` 改名 `refs`、脚本里 `_read` 改名 `_state_and_history`；去掉没人用的缺省；措辞统一为「写下时的特征名」、D27 改写成可搜的 spec 路径；核对脚本补说明；补被并掉名字的用例；D21 放宽（见上）；撤掉第 9 节那句括注；新文字列进本记录。
- 没改的，各一句理由：
  - `feature_lines` 留在 `ledger.py`：`feature_checks.py` 在票 05 的改动范围内（调度约定本票不碰）；它只服务账本写入和 K3，两处都已引 `ledger`，函数内引用是为避开 `feature_checks` → `ledger` 的环。
  - `read["name_history"]["by_name"]` 多处取值、`features` 与 `history` 一起传：票 04 的摘要就是这样取的，另起一个类型只为三四个私有函数传参，不值。
  - 子命令叫 `source`、`FeatureSource.fid` 是特征编号：子命令只在会话的命令行里用；`fid` 与同模块 `Cite.fid` 同义。
  - 特征名带「」或「；」拒写：沿用引特征条目的同一条（写进句子认不回来）。

**新起的名字**：都是会话侧内部写法，不上界面、不进词表——子命令 `source`、固定句开头「出自特征 」、`FeatureSource`、`feature_sources`、`feature_lines`、`feature_source_sentence`、`record_feature_source`、`renamed_back`、参数 `refs` / `feature_refs`。

**写到共享位置的**：无。真账本只拷到会话暂存区读，拷贝已删；`path2_apps/new_step/mapping.yaml` 合回前后 sha256 不变。

**人审**：无（票面「无人审：全部可机检」）。

## Comments

- 人审行写自建议，用户 2026-12-06 批准拆分时认可。
