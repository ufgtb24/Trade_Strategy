# 票 08 独立审查：规范一轴

固定点 `6b1ac0b`（本票分支与 annotation-path2 的分叉点），审到 `f213f8c`。子代理只看 diff 与规范文件，没看执行过程。原文照录（路径相对 worktree 根），只把第 1 条引出的几个原话用字换成了说明。

**硬违规**
1. 证据里抄了用户原话：`.scratch/feature-unification-implementation/evidence/08/trial_result.md` 的「依据」列和 `trial_score.py` 的 EXPECTED 里抄了 7 处点名句子和 JZ 那一句里引用外面起作用的几个字（否定、程度、假设用字）。这违反「证据只记编号、特征名、计数」的约定，也和这个脚本自己文档串写的「不抄原话」矛盾。其中有几处的用字在 spec 第 13 节的表里没有。
2. `references/reading-feedback.md` 第 2 节写了「和以前一样」，违反项目 CLAUDE.md「文档不写开发历史」。
3. `references/checklist.md`「出题」规定「没算成引用它」「可能是一回事」这两种题不给推荐，和用户级 CLAUDE.md「推荐的放第一位」相冲突。旧有的不推荐例外是用户 11-17 定的，这两条是会话自己加的，spec 的 D18、R11 也没定。不用改字，列进完成记录请用户定。

**判断题**
- Duplicated Code：「默认读法看记录种类」在 reading-feedback 的表和 SKILL.md 的开头、第 2 步、第 7 步共写了四遍；「不自己加引用」「不代合」在 reading-feedback、checklist、line-heads 三份文件里重复。
- Primitive Obsession：`trial_score.py` 用正则解析 `trial_counts.txt` 里给人看的中文行，把它当成两个脚本之间的接口。
- 报告每条都带 `mention:` 编号，把内部格式露给了用户（票 06 的核对需要它）；新写的句子里「条件」指的是 where，属于词表 _Avoid_，但整个 skill 早就这么用。
- 小项：FU-V8～V10 的指针没写删除条件；证据脚本的函数没有 docstring，还调了私有的 `_digest_features`。

**没问题的**：「原子」「被点名」只剩 `checklist.md:291` 一处退役说明；新增行里没有研究目录引用；新写的句子用的都是词表第一名称；description 没改，现在仍然合用。
