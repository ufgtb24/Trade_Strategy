# 票 03 独立审查：编码规范

结论：没有硬违规，以下都是判断题，按轻重排。

## 有文档出处的

1. **把还没实现的写法写成现状**。store.py 模块说明把「合并」定义成「原话里写着被并的词名字的原子换成留下那个的名字」，`_merged_by_mentions` 的 docstring 写「和票 16 约定的那一批」。但现在唯一写合并的 `mergePlan`（model.ts:797）只改框，这种批次还没有人写。对照的是 CLAUDE.md「文档只反映当前代码状态…不写未实现的设计」（这条管不管 docstring 有争议）。行为本身是票 03 Inherited Direction 要求的，问题只在措辞。建议改成「读的时候认得出的那种批次形状」，并去掉票号；裸写「票 16」也不如 revision.py 里「决策票 17」的写法明确。
2. **同一个字段名有两种意思**。`merges[].into` 是那一批直接并进的词，`name_history.features[].into` 却是 `_merge_end` 一路跟到底的终点：测试 B 里并进的是 w-pc-2，列出来的却是 `into: w-pc-6`。对照的是 GLOSSARY-MAP「命名规则」第 2 条「一个名字只占一格」，这一节明说也管数据字段；按基线也可算 possible Mysterious Name。另外 `former`（形容词，装的是一串名字）和 `by_name`（介词短语，装的是一张映射）也偏离第 1 条「名词指东西」，问题较轻。
3. **「词」和「特征」混用**。store.py 新加的注释通篇说「词」「词编号」，同一次改动里的 model.ts 和测试说的是「特征」；词表定下的规范词是「特征」（path2/GLOSSARY.md:133）。不过「词」不在 _Avoid_ 里，store.py 原来也这么叫，所以算判断题。
4. **证据**（implementation-tickets.md「Completion artifacts」）：
   - golden 读了真标注，结果里只记了「325 个批次文件」，没有记输入的身份（比如批次文件名清单的哈希），按「Record identity… for external inputs」应在完成记录里补上。
   - 脚本会把真标注的 name_history 原样写进入库的结果文件。今天它是空的，所以只是潜在问题。

## 基线 smell（都是判断题）

- **possible Data Clumps**：按框认出的合并，同一个去向存了两份，即 `r.last_merge[fid] = m` 和 `r.merged_into[fid] = into`，写回时又成对 pop。
- **possible Repeated Switches**：`_atom_counts` 里的 `"definition_lines" if kind == "pattern" else "lines"` 和现成的 `text_marks`（`_TEXT_KEYS`、`definition_lines`）做的是同一件事；`_MENTION_KINDS` 和 `_TEXT_KEYS` 也是两份平行的清单。
- **possible Duplicated Code**：构造器 `feature()` 和 `mentions()`（三处反馈）在接口测试、名字历史测试、证据脚本里各有一份。证据脚本要独立运行，它那份可以豁免。
- **possible Mysterious Name**：`a, c = _atom_counts(...)`。
- **已压下**：`by_name` 和暂时没人用的 `NameHistory` 类型都是票面指定的，不算 Speculative Generality。

## 查过、合规

- **边界红线**：不含走势语义，和已有的按框认合并是同一类。
- 改动文件里 grep 研究目录路径为空。
- 没有带变量的 rm，也没有大文件。
- 新测试文件的开头写明了它钉住哪些要求。
- **键的先后**：name_history 排在 merges 后面，返回说明已经同步改了，证据也验过其余键（连同先后）不变，不需要另加兼容说明。

小瑕疵：测试文件开头写「除新增的 name_history 外逐键不变，见 test_annotation_store.py 的 golden 测试」，但那里的测试只逐个比 state 等几个键；而且「新增的」是讲开发经过的措辞。
