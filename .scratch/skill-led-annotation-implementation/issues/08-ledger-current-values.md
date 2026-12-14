# 账本只存现在的值（旧账本照读）

Status: ready-for-agent
Progress: done
Claimed: 2026-12-14 parallel-tickets ticket-08 @ worktree impl/08-ledger-current-values
Blocked by: 02, 04

## Purpose

会话不再读到他改过口的旧话：账本里每处每件事只留一个现在的值；他说「这个 pattern 该怎样」的话只住在定义里，账本只存 skill 自己的东西、只管一处的值和待办，并且分清哪句是他说的、哪句是 skill 判的。

## Source

- spec `.scratch/skill-led-annotation/spec.md`：§2.1；§2.2（三个住处、取晚的、标识符沿用）；§2.6（skill 的话与他的话分开存；正样本日不写账本）；§2.8（历史留在哪）；§4.6 待办的字段；§6.4 账本一句。
- D15（skill 判的逐天在账本）、D17。
- 采用表 `.scratch/skill-led-annotation/research/spec-adoption.md` 第二节：`by_session` / `pos_sample`、正样本日不写账本。

## Inherited Direction

- 共用执行边界全部；**真账本 25 之前不写**。
- **新代码读得了旧格式**：真账本与旧轮次的 `mapping-before.yaml` 读时在内存里转成新形状，文件逐字不动；写一律新格式（只在副本与测试里写）。防：本票合回后用户开着的页面读不出账本（后端现在就读账本里的逐天判断）；重放读不了旧 4 轮。
- **旧账本里属于定义的他的话**（§2.2 第 1 住处），转换时单列成待迁移的一组：不丢、不当现行值用，由 23 / 25 起草进定义。
- **账本只经脚本写、事务式**（红线 9 用意照留）。防 O 类：账本被写坏。
- **「skill 判的」与「用户说的」分开存、标明谁说的**（§2.1、§2.6）。防 C 类。
- **同一处两边都有值取时刻晚的**，两台钟差不另处理（D17）；skill 记下对话里的值而页面上已有值时，返回盖掉的是哪个，供会话告诉他（§2.2）。防：同一天页面点「还算」、对话里说「不算」，读的时候不知道信哪个。
- **被换掉的旧值不留在现行记录里**，靠 git、标注批次、每轮副本找回，不设例外（§2.8）。
- 用户 11-18 认过的 `by_session`、`pos_sample` 在概念还在的地方沿用；正样本日不写账本（§2.6）。

## What to build

- 新账本形状：
  - skill 自己的东西：条件读定义的哪一句、门槛及由哪个样本定、skill 判的逐天；
  - 只管一处的值：某几天算不算、某处切到哪、某条反馈说的是哪段、还作不作数、升级题怎么答过——每处每件事一个现在的值，标「用户说的」、带原话、记到秒；
  - 待办：带原话、写明什么时候做（§4.6 的字段）。
- 旧形状到新形状的转换（读时用；23 也用它出逐项清单）。
- 取晚的：读某一处现在的值时，把页面写进标注的回答（05 的记录）和账本里的值按时刻取晚的。
- 账本脚本：写、改、删一处的值与待办，记一句对话里的话时先记再定格可用（§1.2）。
- 后端读逐天判断改读新形状（反馈状态照旧算）。
- 原因标签（11-09 他定）照留：新账本里每条还在买的反馈仍记一个原因标签，页面照旧显示。
- `references/ledger.md` 照新形状重写；`between-rounds.md` 里记对话里的值与待办那段的细则。

## Scope and exclusions

- §2.7 各项判断改读现在的值在 09；迁移真账本在 23、25；skill 判逐天的判法在 11；起草进定义在 12。

## Acceptance criteria

- [x] 同一处写两次只剩后一次，返回盖掉的是哪个；页面值与账本值按时刻取晚的（两种先后各一例）。
- [x] 旧格式真账本的拷贝与旧 4 轮 `mapping-before.yaml`：读出的条件、标签、逐天判断与改前代码逐项对得上（不一致的逐项解释）；属于定义的他的话一条不少地出现在待迁移组里；文件 sha256 读前读后不变。
- [x] 后端反馈状态在账本拷贝上和改前一致。
- [x] 重放（04）旧 4 轮：不同之处都能由格式变化解释，逐项写进完成记录。
- [x] 写到一半失败时原文件逐字不变。
- [x] 无人审：全部可机检。

## Validation responsibility

- 无。

## 完成记录

合回提交 `3e0ba935`（本票分支尖 `7edae7dc`）。全量与页面测试挑选在 `5fdef029` 上跑（调度分支到 `c95a09f1` 已合进来；之后两个提交只改 `evidence/08/`）。读法核对、反馈状态、重放三项在 `af97e178` 上跑（与合回的代码相同）。证据在 `evidence/08/`：`README.md`（索引、输入文件与 sha256）、`baseline.py` 与 `check_conversion.py` → `conversion.md`（旧格式读法核对）、`feedback-status.txt`、`replay.brief.md`、`review-standards.md` / `review-spec.md`（两轴审查原文，处理见下）、`tests.md`。

**做了什么**

- 新账本形状（`path2_web/annotation/ledger.py`，形状、取晚的、写法、旧格式转法都写在模块说明）：
  - mapping.yaml 的会话段仍是最后一个顶层键，整段由脚本事务式重写，段外字节不动。新格式带 `format: 2`，分三块（另有 `snapshot` 照旧）：
    - `by_session`（会话定的）：`conditions`（app 里现有的每条条件一个现在的值：from、读定义哪一句、读哪一段 / 哪几行、出自特征、对着切法记录、门槛及由哪几个样本定、理由）、`readings`（skill 对他某一行话取的读法）、`days`（skill 判的逐天）、`tags`（原因标签）；
    - `user`（他在对话里说的、skill 记下）：`places` 只管一处的值，每处一个现在的值，带原话、他说的时刻到秒；`todos` 待办，带原话和什么时候做（`next` / `round <轮次>` / `after <一句话>`）。
  - 一处的种类：`days <反馈> <日期>`（upheld / cleared）、`cut <股票> <node> <日期>`、`segment <反馈>[/<行>]`、`counts <反馈>`（no / yes，可撤回）、`escalation <组>`、`answer <题号>`（该不该买：yes / no / drop / later；选择题：a / b / c / drop / later）。
  - 取晚的：页面上的作答（`questions.answers` 读出，按题号对到 `answer <题号>`，选择题取选项键）与账本里的值按各自记下的时刻取晚的，时刻一样取页面。`say` 返回盖掉的是哪个、或页面更晚仍以页面为准。账本里同一处也按他说的时刻：补记一句比现有那句早说的话不盖它。
  - 他说的与 skill 判的分开存：记他说的某天时拿掉同一天 skill 判的那条；他说过的那天 skill 不再判；反馈状态只拿他说的。
  - 写：只写新格式。旧格式账本上拒写新值，提示「账本还没迁移，这不是工具的毛病」；只有定格写快照（只换快照那一块）和 `write_session(replace_legacy=True)`（迁移在副本上用）两样例外。写到临时文件、读回校验、换上去前再核原文件没被改，任何一步不过原文件逐字不变。
- 旧格式照读：`convert_legacy` 读时在内存里转成新形状，文件不动；另给逐句去处清单（`Conversion.sentences`）。属于定义的他的话一律进「待迁移」一组，分不清的也放进去（宁多不少）。旧格式的识别与旧写法移到 `path2_web/annotation/ledger_legacy.py`（`git mv`），还读旧格式的几个模块改从它导入。
- 后端：`/feedback/status` 的原因标签与逐天判断改经 `ledger.status_inputs` 读（两种格式都行，和页面上的值取晚的）。`/mappings` 每项多一个 `verdicts`（取晚之后他说的逐天判断），原有各键不变。`mapping.py` 的会话段检查对新格式改用 `ledger.shape_problem_bi`。
- 前端：`appLink.ts` 的逐天判断先读 `/mappings` 的 `verdicts`，没有时退回读旧会话段的 `verdicts`（本票合回后用户开着的旧后端照样给得出）。
- 会话侧命令 `.claude/skills/annotation-round/scripts/ledger.py` 重写：`show`、`convert`、`say` / `unsay`、`todo add` / `todo rm`、`cond`、`reading`、`judge` / `unjudge`、`tag` / `untag`、`rename`、`snapshot`。
- skill 文字：`references/ledger.md` 照新形状重写（每条规矩带 §6.1 字母）；`between-rounds.md` §3（记对话里的值与待办）；SKILL.md 只改了说明索引里 ledger.md 一行、删掉「还没做出来的」里 08 一行。另把别的票已合回的几份说明里指向旧命令、旧节名的指针改成新的，只改命令名与节名：`line-heads.md`、`writing-app.md`、`market-behavior.md`、`reading-feedback.md`、`questions.md`（先放着的进待办）、`digest.md`。

**验收**

1. 同一处写两次只剩后一次、返回盖掉的是哪个；页面值与账本值按时刻取晚的，两种先后各一例：`tests/path2_web/test_annotation_ledger.py` 的 `test_say_twice_keeps_only_the_later_and_names_what_it_replaced`、`test_page_and_ledger_take_the_later_in_both_orders`（另有时刻一样取页面），通过。
2. 旧格式读法（`conversion.md`）：真账本拷贝与旧 4 轮里有会话段的 3 份 `mapping-before.yaml`（2026-11-16-1 那份没有会话段），读出的快照、原因标签、逐天判断、每行条件（from、引条目、出自特征、切法记录、读哪一段）、待办、读法、升级题、不再作数与改前代码逐项对得上，没有不一致；每行句数改前改后相同。真账本里决策期分类为「定义」的 18 句全在待迁移组里；待迁移组共 46 句，另 28 句是分不清的（宁多不少）。5 份文件读前读后 sha256 不变；主目录真账本全程 `048f6651…` 没变。转出的新形状在临时拷贝上整段写得进新格式、读回一样。
3. 反馈状态（`feedback-status.txt`）：账本拷贝加标注副本上，改前改后 23 条逐键一样；`/mappings` 原有各键一样，多出的 `verdicts` 等于旧会话段的逐天判断。
4. 重放旧 4 轮（`replay.brief.md`，A = `4300c3ea`，B = `af97e178`，158 秒）：76 步里 2 处不一样，都在 2026-11-16-1 的定格。那一轮定格前 mapping 没有会话段，改后第一次写出的就是新格式，所以：
   - mapping.yaml 差 9 行：多一行 `format: 2`，样本数组写成一行（固定次序写出）；
   - 定格的输出差 5 行：写账本后给会话的说明句子换了。
   其余 3 轮定格时已有旧格式会话段，只换快照那一块，和改前一样。
5. 写到一半失败时原文件逐字不变：`test_failed_check_after_writing_leaves_the_file_untouched`、`test_failure_before_the_replace_leaves_the_file_untouched`，以及拒写的各例（形状不对、旧格式、段里有注释、不是最后一个键）都核文件字节不变，通过。
6. 无人审：以上全部机检。

测试（`tests.md`）：新单测 30 个、旧格式单测 199 个通过；全量 207 个单元通过、已知失败 5 个（清单里登记过）；页面测试挑中全部 58 个单元，56 个通过、已知失败 1 个（清单里登记过），`e2e-annotate-rally-random` 并行时没过（random 抽图的图窗 322 根超过 250）、单独重跑通过（`conflict?`），它不碰账本、反馈状态与 `/mappings`，`57336ecb` 那一遍通过；看着与随机抽到的图窗有关、不是和哪个文件相撞，没给共用清单加 `exclusive` / `serial`。没有新登记的已知失败，没有没跑的。

**改了的共享机制（给后续票）**

- `path2_web/annotation/ledger.py` 现在是新格式模块；旧格式的识别与写法在 `ledger_legacy.py`。旧写法函数只有测试在用（造旧格式账本），正式代码不调。
- 只读旧格式会话段的代码（在新格式账本上会**悄悄读成空**，迁移落盘之前要改读新形状，见下面给 09 的条文）：`round_checks.py`（逐天判断、原因标签、条件行、引条目、出局核对）、`revision.py`、`feature_checks.py`、`feature_write.py`、`standardized.py`、`scripts/feature_check.py`、`scripts/write_feature_definition.py`。
- `/mappings` 多 `verdicts`；`mapping.py` 认新格式会话段。
- 会话侧 `ledger.py` 的旧子命令（`add`、`append`、`verdict`、`said`、`cite`、`reads`、`consent`、`escalation`、`cut`、`cutref`、`source`、`between`、`outbound`、`standardize`）没了。`round_checks.py` 里还有两处提示写「用 ledger.py reads」（约 1267、1274 行），属于 09 改读现在的值那一批。
- 核对了用到账本的未开始票 09、10、11、13、14、15、23：条文仍成立，没改；在各票 Comments 里补了接口说明（见各票）。

**agent 默认与自己定的**

- D15：只用了题号对回答（`answer <题号>`），没改题与回答的格式。
- D17：照做，两台钟差不另处理。另定：时刻一样取页面（他亲手点的）；从旧账本转来只到天的时刻按那天 0 点比，没有时刻的当最早；补记一句比账本里现有那句早说的话不盖它（§2.1「只留他最新的一句」按说的先后，不按记的先后）。
- 会话定的那块沿用用户 11-18 认过的 `by_session` 作键名（§2.2「标识符沿用」）。`pos_sample` 没进账本（正样本日不写账本，§2.6）。
- 原话必有；只有从旧账本转来、当时没存原话的值（时刻只到天或为空）可以为空，迁移时补。

**界面与数据的新词（25 上线前给用户过目，共用边界 7）**

- 页面上没有新的固定文字。
- 账本数据字段：`format`、`by_session`（沿用）、`user`、`places`、`todos`；一处的种类 `days`、`cut`、`segment`、`counts`、`escalation`、`answer`；升级题的值 `accept`、`hindsight`、`retranslate`、`mark`；待办的 `when`（`next`、`round`、`after`）；条件的 `reads`、`segment`、`lines`、`sources`、`cuts`、`threshold`。
- `/mappings` 的 `verdicts`。

**审查的处理**

- 修了：文档里写未实现设计的句子；缺的 docstring；`references/ledger.md` 手修一节与 `--from` 一行补字母；`_app_name` 去重；命令行读轮次文件的重复；旧账本转出的值没原话写不进新格式（转来的值允许原话为空）；补记的早一句盖掉晚一句（改成不盖、说明里写明）；前端退回读旧会话段；会话定的那块键名改成 `by_session`；skill_note 的说法；选择题作答。
- 没改的坏味道及理由：
  - 一处的键在几处手工拆拼：键是对外的、校验过的字符串接口，`place_key` / `parse_place` 在入口处把关，内部按空格拆不另造类型；
  - `place_key` 与 `_check_value` 按种类分支、旁边又有 `PLACE_KINDS` 表：前者是校验，表是给人和命令行看的说明，合成一处反而难读；
  - 新模块调旧模块的私有函数（原子写、首行注释、快照那一块的切法）：有意共用同一份实现，免得两份写法分叉；旧模块随迁移后的清理一起删；
  - `mapping.py` 在函数里导入 ledger：ledger 导入 mapping，顶层导入会成环；
  - 定格、抽看回答放在账本模块：改前就在这里，搬走超出本票；
  - 旧写法函数留着：还读旧格式的模块的测试要用它们造旧账本，随 09 / 迁移后清理；
  - 命令行里的短名：照改前脚本的写法；
  - 模块说明里引 spec 节号：与 `questions.py` 的先例一致。
- Spec 轴没修、留给后续票的：
  - 旧账本转换不搬门槛：旧账本的门槛写在自由文字里，哪句是现在的值机械上分不出，一律当 skill 的注记、不当现行值；由 23 的迁移照逐句清单定（新形状有 `threshold` 字段可存）。
  - 一处的值混进待迁移组（KULR 切法题作答、f-pc-92 说的是哪段、step_short 先放着、与 no_dump 的两处冲突）：转换是机械的，分不清的宁多不少放进待迁移，由 23 分拣；§8.2 的待办只转出了 GOVX 一条（t-1）。
  - 与 09 重叠（node 改名、不再作数可撤回、挂 `redefined` 前要他现在的「不再作数」）、与 11 重叠（skill 判逐天的存法与 `judge` / `unjudge`）：是新形状的地基，留着；已写进 09、11 的 Comments。

**写到共享位置的**

- 给 ticket-06（选择题作答对到哪一处）、ticket-12（`write_feature_definition.py` 第 190 行「账本接着写」的提示与 `between-rounds.md` §5 末句指向旧写法；`feature_write.py` 改从 `ledger_legacy` 导入）、ticket-22（照留说明里的旧指针，22 已合回，由本票改）发过消息。
- 主目录里只改了票文件（本票，以及 09、10、11、13、14、15、23 的 Comments）。真账本、真标注、轮次目录没写。

**合回后补（调度会话要求，22 合回后）**

合回提交 `2fc9edba`（分支尖 `5cd98fa4`，只改 skill 文字；全量在 `5cd98fa4` 上重跑：207 个单元通过、已知失败 5 个，同前）。22 列的照留说明里指向旧账本的几处，逐处核过、全部改成新的；只改指针，其余条款没动：
- `line-heads.md` 第 13 节：「行首上的几样」改指 ledger.md「条件」「node 改名」（随 `3e0ba935` 合回）；
- `writing-app.md` 第 3 节第 4 条：`reads` 改成 `cond <where> --segment … --lines …`（随 `3e0ba935`）；
- `writing-app.md` 第 3 节第 8 条：`rename` 改指 ledger.md「node 改名」，说的是把账本里的旧名换成新名、行首与切法记录存的仍是旧名（新格式不留改名链，标注里旧名怎么对见 09 的 Comments）；
- `writing-app.md` 第 10 节：`for_tuning`（ledger.md「开头词」）——新账本没有开头词，改成在那条条件上写明只差门槛、留给调参（`cond <where> --why …`，ledger.md「条件」）；
- `market-behavior.md` 第 4 节：`ledger.py cite` 与「引特征条目」改成 `cond … --reads-feature … --item … --use …`（随 `3e0ba935`）；「`cite` 加 `--user`」改成用 `cond --reads-feature` 记、他的回答留在那道题的作答里；
- `reading-feedback.md` 第 1 节「记账时」那条与第 4 节：改成 `cond` 与 `reading`，`not_worth` 是原因标签（随 `3e0ba935`）。

未安排人审：无。

## Comments

- 2026-12-14 拆票：人审规划按 `docs/agents/review-planning.md` 写（无人审）。
- 2026-12-14 02 合回后补（parallel-tickets，ticket-02，调度同意）：原因标签照留。出处：`.scratch/annotation-path2/spec.md` 1.11（2026-11-09 他定，拍板层）「每条红着的旁边挂会话写的原因标签」；新 spec §2.2 列的新账本形状里没有它，02 已在 SKILL.md 第 4 步第 6 条写「还在买的反馈照旧各挂一个原因标签」。
