# 票 28 规范轴审查（code-review，mattpocock-skills 1.3.1）

固定点 2c824cdec703458fcf4e994ac9d30127f0d878df，审到 0fe45bc（提交 0676fe5、bce1efb、0fe45bc）。审查子代理原文：

**审查结论（只看规范和坏味道）**

**一、违反成文规范的地方：没有。** 逐条查过的依据：
- 整个 diff 里没有一处引用 `docs/research`。
- 没改 .vue 文件，也没碰任何悬停说明，所以 `ui-tip-bilingual.md`、`UI.md` 和 `~/.claude/rules/ui-text-style.md` 管不到这次改动。
- 后端新增的只是认切法记录是哪一份、对上哪一块，没越出 CLAUDE.md 给 path2_web 划的边界（后端只做存储与因果校验）。
- 新注释都是中文，有 docstring；`heads.py` 和 `headCuts.ts` 仍互相指向「两边要一起改」。
- 用词都在 GLOSSARY.md 的词头里，没有用到被 `_Avoid_` 掉的说法。
- e2e 注释里写「票 28」，现有 e2e 文件里已经这么写，不报。

**二、坏味道（都是判断题，按影响排）：**

1. **样本日参数到处跟着走（Data Clumps，近于 Shotgun Surgery）。**
   - `heads.py` 的 `block_hits_cut`、`block_cuts`、`block_cut`，`headCuts.ts` 的 `sameAdd`、`blockHasCut`、`cutsOfLines`，都多了一个 `day` 参数。
   - `changes.py` 和 `revision.py` 一共五处调用，各自写一遍 `heads.record_day(rec)`。
   - 样本日是这条记录的属性，不是块的。可以直接传记录进去，或者挂到 `HeadPlace` 上。前端已经用 `dayOf(d)` 收在一处，后端没有。

2. **「这条记录是不是样本」判了三处（Duplicated Code）。**
   - 新加的 `record_day` 用 `"start" in record` 判。
   - `revision.py` 的 `_record_near` 是同样写法，`round_checks.py` 的 `_record_text` 用 `"date" in rec`。可以抽成一个函数。

3. **等待拖日期时的状态把补认的字段抄了一份（小 Data Clumps）。**
   - `lineDraft.ts` 里 `SpanWait` 的 add 那种手抄了 node、ref、sample_date 三个字段。
   - `waitsOn` 再用 `{ ...w, seen: [] }` 把它装成一份切法记录交给 `sameAdd`。可以让这一种直接用补认那三个字段的类型，免得再装一次。

4. **命名不统一（Mysterious Name）。** 同一个概念有五种叫法：`sampleDay`、`dayOf`、`record_day`、`day`、`sample_date`。
