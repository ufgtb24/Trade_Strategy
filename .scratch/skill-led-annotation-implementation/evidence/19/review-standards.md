# 票 19 Standards 审查（59763bf2...HEAD）

没有硬违规。按严重程度排：

## 有书面规范可依（偏软）

1. **CLAUDE.md「文档只反映当前代码状态…不写未实现的设计」**：`tool_fixes.py:3-5` 写着「修的模块与起修的运行只用这里的常量(FIX_BRANCH)和 Tainted,开头判断与续跑用 status_line」，其实票 07、17、20 都还没开工，`resume.md` 也没调 `status_line`。这句要么删，要么改成「留给…」。
2. **GLOSSARY-MAP「命名规则」1（数据字段的词性分工）**：说明记录里的 `kind: merge | question | unfixable | unfounded` 把动词、名词、形容词混在一起；而且和毛病记录现有的状态 `fixed / asked / unfixable / unfounded` 是两套平行词。直接用那几个状态名就行。
3. **SKILL.md「对他说话」（N 类：文件名不出现）**：`between-rounds.md` 第 8 节新写了「用他的话告诉他是哪几个文件挡着」，和这条冲突。要么写明这是例外，要么改成用业务话描述（比如「这一轮还没看的改动」）。
4. **执行边界第 10 条（两台机器都读得了）**：`read_briefs` 没有照 `tool_bugs.read` 的做法核文件名是不是编号、`id` 和文件名对不对得上。结果是 Syncthing 冲突副本 `…Z.sync-conflict-….brief` 会被当成第二份同 `id` 的记录读进来；而且所有调用处都只取 `read_briefs(...)[0]`，读不出的文件从来不报。

核过、没问题的：第 6 条（grep `skill-led-annotation` 与 `docs/research` 结果为空）；第 13 条（SKILL.md 只改了一行步骤加索引，括号里的字母 O/P/G/N/F/C 在表里都查得到）；命令行用 argparse 属于 skill 脚本的豁免；引 `spec §` 有 23 处先例。这是 `path2_web` 下第一个会写 git 的模块，不含走势语义，不违反投影层红线，但代码地图里没提到这类会话侧模块。

## 代码异味（都是判断题）

- **重复代码**：`live_fixes` 和 `tool_bugs.effective_ids` 几乎逐行一样，它自己的说明都写了「认法与 tool_bugs.effective_ids 相同」。建议在 `tool_bugs` 里提出按提交给结果的函数，`effective_ids` 改成取它的并集。小件同理：`_REVERT_RE`、`_BRIEF_RE`（和 `tool_bugs._ID_RE` 一模一样）、`_write_brief`（和 `_write_new` 同形）、`_replace`、`_dump`、`_iso`。
- **重复且已经分叉**：`HANDBACK_SUFFIX = ".handback.md"  # (… backlog.py 的 HANDBACK_SUFFIX)` 是重新声明，没从 `backlog.py` 导入。`open_rounds` 和 `revision._unfinished_rounds` 对「开着的轮」各认各的：前者认交还记录或报告，后者只认 `.report.md`。新流程交还之后，两者给出相反的结论，而红线 11 正靠它。
- **没人用的预备代码**：`status_line` 只有测试在调，票的 What to build 里也没有它。
- **基本类型代替领域概念 / 同一判断反复写**：`picked` 是 `(kind, e, words, section)` 四元组，用裸字符串 `"fixed"/"notice"/"internal"/None` 分段，`_compose` 里对它重复过滤了 7 次。`_told` 返回一个各项不相干的三元组。
- **名字不达意**：`Outcome.said` 指「要对他说的话」，而 `tool_bugs.SAID` 和 `--said` 指「他说过的话」，方向正好相反。`internal_words` 新加的种类叫「毛病编号」，但同一个正则也会命中说明编号。`brief()` 还会经 `_settle` 改写毛病记录的状态，光看名字看不出来。
