# 三个脚本能指向标注副本，轮次文件记下代码版本

Status: ready-for-agent
Progress: done
Claimed: 2026-12-14 parallel-tickets ticket-01 @ worktree impl/01-annotation-dir-param-and-round-commits
Blocked by: none

## Purpose

让重放和修的运行能在标注副本上跑定格与写定义、碰不到真标注；以后每一轮都知道是哪一版 skill 与会话侧代码跑出来的。

## Source

- spec `.scratch/skill-led-annotation/spec.md`：§5.9 前两条；§0 第一条（会话只读标注）；§5.5 第一道护栏；§10 第 1 步。

## Inherited Direction

- 共用执行边界全部（`../ticket-breakdown.md`「各票共用的执行边界」）。本票合回前，任何票都不跑这三个脚本（共用边界 2）。
- **不带新参数时行为不变**，照旧写配置里的标注目录。防：改坏用户平时一轮的跑法。
- **改指只改「写到哪个目录」**，不放宽任何写入核对（写定义的白名单、出处核对、存储的因果校验照旧）。防：副本上的试跑和真写走两套规矩。
- **提交号记 skill 目录与会话侧代码各自所在的提交**，工作区有没提交的改动要记出来，不能只记 HEAD。防：重放拿错代码比（§5.9：旧 4 轮没记，只能拿修之前和修之后比）。

## What to build

- 定格脚本、写 pattern 定义脚本、写特征定义脚本各加一个参数，指向另一个标注目录；这一次的读和写都走它。
- 定格写出的轮次文件记下当时 skill 与会话侧代码的提交号，以及工作区是否干净（不干净时写明是哪些文件）；旧轮次文件没有这几项，读的地方照常读。
- 三个脚本的说明里写明这个参数给谁用（重放与修的运行）。

## Scope and exclusions

- 不改定格、写定义的逻辑与输出；重放工具在 04。
- 不改配置文件里默认的标注目录。

## Acceptance criteria

- [x] 三个脚本带参数在临时标注目录上跑：写进的是临时目录；真标注目录的批次清单（文件名与大小）前后一致。
- [x] 不带参数时行为与改前一致（现有相关测试通过）。
- [x] 新定格的轮次文件里有两份提交号与工作区是否干净；工作区有改动时写明文件；旧 4 轮的轮次文件照旧读得出。
- [x] 相关单测通过；合回前全量只剩登记过的已知失败。
- [x] 无人审：全部可机检。

## Validation responsibility

- 无收口；为 SL-V7（04）、SL-V6（17）打前提。


## 完成记录

合回提交 `b08b480f`（本票分支尖 `0c895ab7`）。全量与页面测试在 `9119a463`（本票改动合进调度分支 `359f7575` 之后）上跑，合回时与它相比只多了 `.scratch/` 下的证据，不重测。证据在 `evidence/01/`，`commands.txt` 是索引。

**做了什么**

- 三个脚本（`freeze.py`、`write_definition.py`、`write_feature_definition.py`）加 `--annotation-dir <目录>`：这一次读写的标注改成那个目录，相对路径按当前目录解析；目录不存在就拒（定格打「定格没做成：改指的标注目录不存在」，写定义打「没写：…」），不回落到配置里那份。只换标注目录这一项（`path2_web/config.py` 新增 `with_annotation_dir`），写定义的白名单、出处核对、存储校验照旧。不带参数时，定格照旧传 `cfg=None`，两个写定义脚本照旧用 `load_config()`。
- 定格在 round 文件里记 `code_version` 键：skill 目录与会话侧代码（`path2_web` 包）各一份，每份有所在工作目录、目录相对路径、那个工作目录 HEAD 的完整提交号，以及 `dirty`（那个工作目录里全部没提交的文件，含没跟踪的、删了的、改名的两头）。取不到 git 时提交号与 `dirty` 为空并写原因，定格照常做。格式写在新模块 `path2_web/annotation/code_version.py` 的说明里。`revision.start_round`、`ledger.freeze_round` 加了 `code_version` 入参；格式标记不变，所以不带这个键的旧 round 文件、带这个键的新文件，新旧代码都读得了。
- 三个脚本的说明和 `--help` 写明这个参数给重放与修的运行用，平时不带。

**验收**

1. 带参数在标注副本上跑（主目录 `annotations/` 整份拷到临时目录）：定格（new_step，24 只股票）、写 pattern 定义、新建特征定义都成功，副本多出 2 个批次；真标注批次清单（346 个文件，本次重数）前后逐字相同：`real-annotations-before.txt` 与 `-after.txt`。
2. 不带参数时行为不变：现有测试全过。`test_freeze_cli_exit_codes` 里两个假 `freeze_round` 只加了 `**_kw` 接住新传的关键字参数，断言没动。新测试钉住：读也只走给的目录（pattern 只在副本里，读了配置那份就报错）、配置那份一个文件不动、目录不存在不回落。
3. `round-code-key.json`：两份提交号，`dirty` 为空。`dirty-and-old-rounds.txt`：工作区有没提交的文件时逐个列出；旧 4 轮用新代码照读；改动前的代码（`42174f18`）读带 `code_version` 键的新文件也照读。
4. 相关单测（挑出 47 个文件）通过。全量：已知失败 5 个单元，通过 201 个。页面测试：改到 `path2_web/`，56 个全被挑中，已知失败 1 个，通过 55 个。失败的全是清单里登记过的（`tests.txt`）。

**改动的共享机制**（给后续票）：`start_round` 和 `freeze_round` 新加的 `code_version` 入参；round 文件 `code_version` 键的格式（本票钉下，04 消费，要改先开问题文件）；`config.with_annotation_dir`；新模块 `code_version`。用到它们的未开始票有 04、12、17，逐条核过，条文仍成立，没改。

**局限 / 给 04 的提醒**

- 改指只管标注。定格照旧把快照写进运行那份代码的 `path2_apps/<app>/mapping.yaml`，`prev` 也从它读。拿主目录的工作区当一份代码去定格，写的就是真账本；要在一次性 worktree 里跑，或跑完还原。
- `dirty` 只是整个工作目录的文件名，不含内容。一轮开头 app 与 `mapping.yaml` 常常还没提交，所以它通常不空。要按 `dir` 前缀筛出工具代码那部分；筛出来不空，就说明那份代码按提交号取不回。
- 旧 4 轮没有这个键（§5.9）。

**实施中自己改的**（实现上的选择，不是决策）：`dirty` 原先只查各自目录，code-review 指出票面要的是「工作区是否干净」，而且 `path2/` 引擎没提交的改动会漏掉，改成查整个工作目录。键名 `code` 改成 `code_version`，原名和退出码、拒写原因码都叫 `code`，容易混。

**code-review**（`review-standards.md`、`review-spec.md`，审的是 `f680c0d8`，修在 `df787250`，修完用新代码重跑了定格验收）

- Standards 两条硬违规已改：说明里写了开发历史、还不存在的读者和重放机制，现在只写现状。
- 已改的坏味道：`code` 改名；测试里列目录的重复写法抽成 `_listing`。
- 没改的三条：
  - 「重放」在 `store.py` 指重放批次，这里指 spec §5.8 的重放工具。spec 和票都用这个词，换掉反而对不上。
  - 三个脚本各写一遍参数与说明。三个独立命令行各要有自己的帮助文字，共用的解析与拒绝已经收在 `with_annotation_dir`。
  - `code_version` 每一部分是裸 dict。它直接序列化进 JSON 文件，包一层类型没有读者受益。
- Spec 轴（a）1 已修（见上）；（a）2 已补全量与页面测试。审查点到的实跑写 mapping：写的是 worktree 里受跟踪的那份，不是主目录真账本；跑完 `git checkout` 还原、md5 核对一致，没提交。

**写到共享位置的**：无。真标注、主目录轮次目录、主目录 mapping 都没写。临时目录里的两份标注副本和旧轮次拷贝已删。

未安排人审：无（全部可机检）。

## Comments

- 2026-12-14 拆票：人审规划按 `docs/agents/review-planning.md` 写（无人审）。
