# 票 08 独立审查：Standards 轴

固定点 `4300c3ea`（与 annotation-path2 的分叉点），审查时分支尖 `297dd71b`。审查子代理只读，看不到执行过程。以下是它的报告原文（轻度整理）。

## 审查结论（Standards 一轴，只读）

先交代两点。`ledger_legacy.py` 的改名没被 `-M` 认出来：旧路径 `ledger.py` 还在，所以 diff 把整个文件当成新增。我单独比了旧 `ledger.py` 和 `ledger_legacy.py`，真实改动只有 +18/-159。里面的「票 04/05/20」「D27」等字样都是原样搬过来的旧文本，不算这次新引入。第 6 条要求的收尾 grep 有一处命中，在 `types.ts:352`，也是早就有的，不是本次改动。

### 违反文档规范（硬）

1. **写了未实现的设计**（违反项目 `CLAUDE.md`「文档只反映当前代码状态，不写开发历史、不写未实现的设计」）
   - `path2_web/annotation/ledger.py` 模块说明里有：「新种类往 PLACE_KINDS 里加(整天判断等由各自的票加)」，还有「别的种类以后有了页面上的写法,在 page_values 里把它对到这一处」。
   - `path2_web_ui/src/types.ts` 有一句「老接口没有这个键」，属于开发历史。
   - `ledger_legacy.py` 新写的开头有「skill 的命令行不再调它们」，同上。
2. **新增的公开函数缺 docstring**（违反 `CLAUDE.md`「类/函数说明用途、参数、算法逻辑」）
   - `ledger.py` 里的 `remove_reading`、`unjudge`、`remove_tag`、`Ledger.skill`/`user`、`Value.brief`。
   - 命令行脚本里的 `run`、`_show`、`_convert`、`_records`。改写前这几个辅助函数原本都有 docstring。
3. **规矩没标防哪一类**（违反 ticket-breakdown 第 13 条）
   - `references/ledger.md` 的「手修」整块没有字母：「只改到脚本下得了手为止，不顺手改内容」「注释会丢，挪到会话段外面」「改完重跑…」。
   - `--from` 那行「不是 issue 名」也没有字母，而且旧版写的理由也删掉了。
   - 其余条目我抽查了字母，O、A、F、K、L、J、E2 都对得上 §6.1 表。

### 判断项（不是硬伤）

- **引了 spec 编号**：`ledger.py` 模块说明里有「§2.1/§2.8/§2.6/§2.2」「spec §2.2、D17」「spec §8,`owned`」。第 6 条字面上只禁研究材料的编号，基线里 `questions.py` 也已经这样写过，所以不算硬伤。但 effort 归档以后这些引用会指向不存在的地方。
- **Primitive Obsession（一处的键直接拿字符串拼拆）**：明明有 `place_key`/`parse_place`，却还有约 8 处手工 `key.split(" ")` 或 `f"days {fid} {d}"`。位置在 ledger.py 390、656、685、877、1118、1317、1375 行，以及命令行脚本 257 行 `places = [f"days {a.target[0]} {d}" ...]`。
- **Repeated Switches**：`place_key` 和 `_check_value` 各有一串按 `kind` 分支的 if/elif，旁边又有一张 `PLACE_KINDS` 表，取值说明在两处重复。
- **Duplicated Code**：
  - `_app_name` 在新旧两个模块里逐字相同。
  - 命令行脚本里「读 round 文件、核对 pattern 不符就报错」写了两遍，一处在 `_read`，一处在 `snapshot` 分支。
- **Feature Envy、Middle Man**：
  - 新模块直接调旧模块的私有函数：`legacy._mask_quotes`、`_first_comment`、`_write_atomic`、`_feature_item`、`_outside_snapshot`，还有 `mapping_mod._read_one`。这样迁移完成后旧模块也删不掉。
  - `mapping.py` 为了避开循环导入，在函数里面临时导入 ledger。
  - `_app_nodes` 只是转调旧模块，还重复判了一次 `mod is None`。
- **Divergent Change**：`freeze_round`、`record_pool_answer`（抽看的回答）也放进了账本模块，和「账本只存现在的值」无关。
- **Speculative Generality**：旧模块大约 26 个写入函数（`add_condition`、`record_*`）在正式代码里已经没人调，只剩测试拿来造旧格式的账本。票只要求读旧格式，没要求留这些写入函数。
- **Mysterious Name**：命令行脚本里的 `L`（模块）、`a`、`c`、`qt`、`kw`，以及 `_show(L, led, page)` 把模块当参数传。

### 查过、没发现问题

- 悬停说明中英两版：`session_problem_bi` 经 `shape_problem_bi` 出两版，中文版用全角标点，没有发现问题。
- 命令行脚本用 argparse：这是 skill 自己调起的脚本，不受「入口脚本不用 argparse」那条限制。
- 同时读两种格式：是票本身要求的，账本也不是扫描文件，不归 `scan-file-no-backcompat.md` 管。
