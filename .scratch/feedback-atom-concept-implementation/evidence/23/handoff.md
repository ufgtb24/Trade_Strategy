# 票 23 收尾材料（给 /human-ticket 23 写完成记录用）

## 做成的样子

- 开工时不在一轮中间（`runs.md` 第一行）。
- 表：D39 的两份，主目录 `outputs/annotation_rounds/new_step/standardize/2026-12-01.{json,md}`；副本 `table-2026-12-01.{json,md}`；
  用户说「同意」时的 sha256 见 `table-sha256.txt`（json `427833bc…`、md `eaedd379…`），`--write` 前重算一致。
- 题：6 道「这几处以后算同一件事吗」全答「是，统一成「X」」；JZ 原来点的 `plateau` 用户定「不挂」（`questions.md`）。
- 写入：一批，批次 `pc-20261201T080615.692Z-322`（主目录 `annotations/` 下的批次文件），20 条（18 条反馈、2 张正样本）；
  脚本自己的写前核对与写后重放核对都通过（`write-output.txt`）。
- 写后核对（MG-1 前四样，另用 `store.batch_changes` 独立核）：83 项全过（`post-write-check.txt`，前后值 `batch-changes.json`）——
  原话逐字（D36 那几处按表）；原来点的 node 都在行首（f-pc-108 的 `plateau` 是用户说不挂的）；三组共享的旧 issue（i-pc-1、i-pc-2、
  i-pc-3）仍共享同一行、不再带顶层 issue；行首和原来不同的 7 行（f-pc-109 第 1、3 行，f-pc-107 第 1、2 行，f-pc-108 第 1～3 行）
  都在表里单列、带理由；其余键逐键不变；重放现值等于写的值，没有冲突、没有没同步的。
- 账本：`path2_apps/new_step/mapping.yaml` 会话段 conditions 第 21 行（`noted 2026-12-01 旧反馈换成新写法：批次…；表 outputs/annotation_rounds/new_step/standardize/2026-12-01.json；用户答题：「…」`，from 是这 20 条），
  `ledger-output.txt`。
- 「上一轮以来的变化」归成一项：用票 22 的算法（`standardized.prior_state` + `change_items` + `revision._digest_changes`）对上一轮定格
  2026-11-19-1 核：这一批归成一项排最前；不归一时会逐条报 87 处，归一后 0 处另列（`one-item-check.txt`）。旧 issue 到新组的对应也在里面。
- 删除（照票 22「给 23 的删除清单」六项）：`standardize_feedback.py`、`test_standardize_feedback.py`、SKILL.md 红线 4 那一句、
  between-rounds.md 第 7 节整节、项目 CLAUDE.md 那半句、store.py 模块说明那两行。`git grep standardize_feedback -- ':!.scratch'` 为空。
  清单之外改了一句：`tests/path2_web/fixtures/head_block_examples.json` 的 about 原说「标准化的脚本取块时也要过同一份」，改成只说后端那一半
  （`test_head_block_examples.py`），否则成了假话。
- 测试：相关测试 38 个单元全过、app 测试 88 passed（`test-runs.md`）。全量留到合回前。
- 代码审查：`review-standards.md`、`review-spec.md`（原文要点与处理）。

## agent 默认改了的（`detail`）

- D39 表的位置：原值「放在这个 pattern 的轮次目录里」；新值「轮次目录下的 `standardize/` 子目录」；理由：`round_checks.round_files`
  遇到轮次目录本层任何不是 round 文件的 `.json` 就报「读不出」，下一轮的检查会被它挡住；子目录不被扫（同 `pool/`）。

## 限制、留给第一轮验的

- `MG-1` 状态保持未验证：前四样本票当场验过（上面）；最后一样（会话照换过去的行首读、没读错 node）在标准化之后第一轮 annotation-round
  的改版报告用户看过以后，由那一轮会话验。
- 审查指出的三行：CPOP 2024-02-28 第 1、3 行与 JZ 2023-02-17 第 3 行挂的是 `new_plat`，原话没点它的名、原来点的是 `plateau`
  （会话照图上「阶跃回落后」「阶跃之后的阴跌」落在新平台推的）；表里单列、带理由、用户已同意。第一轮用户指出挂错就在页面上改；
  同一类错两处以上，照 MG-1「不过」把同类行一起列给用户看。
- TNXP 2024-12-30：只有一行，照规矩挂原来的阶跃、新平台；当前版在这天取到的是另一次（阶跃 2024-11-19～11-20，不是写反馈时的 12-19），
  和页面上加这个 node 取到的一样。IZM 2024-04-16 的新平台取不到段（当前版没有候选、写反馈那一版也没存），块里只有名字。
- 「持续放量」标成了原子；「放量」是用户建过的特征。D35 只排除特征名本身，照旧，第一轮交用户看。
- 六题都答「统一」后，旧 issue i-pc-2、i-pc-3 并进了同一个原子组（「阶跃阶段涨幅过大」），i-pc-1 所在的「持续阴跌」组也多了 5 处别的反馈。照票 22 的口径（`standardized.issue_map`、升级豁免只管原来那个旧 issue 的处），并进来的那几处算新标的，第一轮可能重问 11-19 答过的升级题；这是用户答案的直接后果，不是错。
- 证据脚本 `scripts/gen_table.py` 依赖已删的脚本，只能在 fed6bec7 上重跑（`runs.md`）。

- 收尾前（审查之后）再读一次标注：pc 仍到第 322 批、冲突 0、没同步的 0，20 条都还是新写法、最后一次修改都是这一批——没被旧页面盖回去。
- 「上线时同步改」分给 23 的只有两行（拆分总览：红线 4 临时例外与 between-rounds.md 一次性的一步；项目 CLAUDE.md 与 store.py 的第三个临时例外），都已删；旧 spec `.scratch/annotation-path2/spec.md` 里没有这个临时例外的字样，不用改。

## 写到共享位置的

- 主目录 `annotations/`：新增批次文件 `pc-20261201T080615.692Z-322.json`（唯一的写，经用户认过的表）。
- 主目录 `outputs/annotation_rounds/new_step/standardize/2026-12-01.{json,md}`（git 忽略；账本那一行指向 json）。

## 交付说明里要告诉用户的

- **先合回、再开第一轮**：账本那一行和四处删除现在只在票分支上。合回之前在主目录开新一轮，摘要会把这一批逐条报成 87 处改动；合回之前在主目录跑 `ledger.py` 写账本，会和这一行冲突。
- 合回之后可以开第一轮新写法的 annotation-round；`MG-1` 最后一样在那一轮改版报告你看过以后验。
