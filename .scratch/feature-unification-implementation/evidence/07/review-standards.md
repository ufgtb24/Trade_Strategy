# 票 07 独立审查：规范轴（mattpocock-skills:code-review，固定点 847074274add）

这次只审规范，一个文件都没改。真正违反成文规范的只有一处，下面其余各条都要看判断，最多算轻微问题。

## 一、违反成文规范（硬伤）

**1. 文档说明指向了已删除的函数**
- 位置：`path2_web/annotation/ledger.py:2093`，`reads_sentence` 的说明里写着「(要给 records,同 atom_sentence)」。
- 问题：`atom_sentence` 在这次改动里已经删掉，这句说明跟着失效。
- 依据：CLAUDE.md「上下文入口」末尾的注「文档只反映当前代码状态」，以及「编码规范」的 Docstrings 条。

## 二、要看判断的气味（已按严重程度排序）

**2. 重复代码**
- `ledger.py` 新加的 `_feature_named` 是 `_feature_item` 前四行的翻版：都先 `find_feature`，再 `check_text(... "特征名")`，再判断名字里有没有「」或「；」并报错。`_feature_item` 可以直接调用它。
- `feature_write._feedback_notes` 和 `revision._renamed_line` 写法一样：先 `text_marks(...)`，再 `renamed_back(m["text"], m["atoms"], features, history)`。`_renamed_line` 还用 `startswith("s-")` 判断记录种类，又从整段的下标切出单行；store 里已经有按单行算的 `body_marks`。

**3. 函数放错了模块（Feature Envy）**
- `ledger.feature_lines` 只用到 `feature_checks.mention_places` 的结果，和账本无关。
- 它的说明里自己承认「feature_checks 引了本模块,这里在函数里引它」，也就是为避开循环引用才在函数里导入。
- 搬到 `feature_checks` 后，函数内导入就可以去掉。

**4. 长链取值（Message Chains）与总是一起传递的参数（Data Clumps）**
- 这次新加了 5 处 `read["name_history"]["by_name"]`，分布在 revision、round_checks、scripts/ledger.py、write_feature_definition 四个文件里。
- `(features, history)` 两个参数总是一起往下传，经过 `_digest_issues`、`_stale_readings`、`_renamed_line`、`renamed_back`、`_feedback_notes`、`check_definition` 一路。
- 同叫 `features`，在 `_digest_issues` 里是列表，在 `_digest_samples` 里却是字典。

**5. 一个名字身兼多义**
- 依据：GLOSSARY-MAP「命名规则」第 2 条「一个名字只占一格」。
- `source`：已经有反馈的 `source`（picked）和 `feature_write.Source`（出处，其中 `fid` 是反馈编号）。这次又加了 `source` 子命令和 `FeatureSource`，其中 `fid` 是特征编号；而同一模块里 `Reading.fid` 指反馈编号。
- `lines`：在 `feature_source_sentence` 里是 `{特征编号: [(记录, 行)]}`，在 `reads_sentence` 里是 `"rid/k"` 字符串。
- 票里没有规定必须叫这些名字。

**6. 没人用的可选参数（Speculative Generality）**
- `feature_lines(history=None)`、`_stale_readings(features=(), history=None)`、`_read_node_problems(by_feature=None)` 都带有「不给就……」的分支，但所有调用方都会传。
- `check_definition(history=None)` 不在此列：有一个测试不传这个参数。

**7. 名字看不出用途（Mysterious Name）**
- 脚本里的 `_read` 返回的是「状态加名字历史」，名字太笼统。

**8. 措辞轻微不一致**
- `FeatureSource` 的说明写「写下时的名字」，`Cite` 写「写下时的特征名」，后者合词表（`path2/GLOSSARY.md:137`）。
- `ledger.py:1205` 用「原子并入特征 spec agent 默认 D27」指称规格，不如同模块其他地方「`.scratch/…/spec.md` 第 N 节」的写法好搜。

**9. 核对脚本缺说明**
- 核对脚本 `ledger_recount.py` 里的 `_plain`、`scan`、`compare`、`main` 都没有说明文字（Docstrings 条）。
- 它用 argparse 没问题，因为是给 agent 跑的脚本。

## 三、查过、没发现问题的

- 新增行里没有 `docs/research`，也没有 `event_id`、`span_id`、`class_id`、`source_tag`、「定语」。
- 引用 `.scratch` 规格和「票 NN」「默认 DNN」的写法，与现有模块一致，不算违规。
- 「主动引用」「自动匹配」是规格里定的词，改词表归票 19，不算这张票偏离词表。
- 测试改动看过，没有发现规范问题。
