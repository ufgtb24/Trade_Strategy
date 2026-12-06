# 票 06 代码审查：Spec 轴

固定点 c29fe63（本票分支与调度分支的分叉点），审到 34dc87f；spec 来源是票 06 和它引用的 feature-unification spec 条款。审查子代理原文如下。

---

**审查结论：没有阻断性问题。** 重点项都有代码和测试对应：自动匹配要有去处、退出的不要，pattern 定义、特征定义、框的 note 里的引用不要；没接上的主动引用逐处编号；R9 的拦与放；升级与反方向题按同一特征；R18 三处。相关 1116 个测试全过。新定义里有空行时，存储照样收下。

**(a) 缺或只做一半**
1. R9 只做了清单一侧。spec.md:314 原文是「会话在处理清单、报告里写…程序核对」，代码只核清单里的引用编号和特征组（round_checks.py:1285、1303），报告一侧没有机器核对。ticket-breakdown.md:137 把 R9 整条分给 06，别的票都没接。R9 是 spec 条款，不是执行者可改的默认，需要开问题文件或由主会话明示接受。
2. D27 的重数在 evidence/06/real_copy_result.txt:3-7，3 份清单都是 0。它没数账本里的升级句，我查了主目录的 mapping.yaml，也是 0。完成记录还没写，属于待补。

**(b) 没被要求的行为（不与 spec 冲突）**
- 特征改名不算「改过」，不作废升级豁免（round_checks.py:688）。
- standardized.py:133 改了签名，只是把特征清单透传下去；拆票文档写的是 standardized.py「不动」。

**(c) 小问题**
- revision.py:86 和前端 feedback.ts:40、503 仍说分组和侧栏一样；前端测试 annotate.feedback-groups.spec.ts:7-8 引用的后端测试已改名。这些说法在票 12 之前不成立。
- 两份改动的 spec 里 grep 到的 docs/research 都是原来就有的行，本票新增 0 行。

---

## 处理

- (a)1：补上报告一侧。走完（finish）时把报告草稿里写的每个 `mention:` / `feature-group:` 编号和处理清单同一个核法核一遍（round_checks `report_mention_problems`，和清单共用 `_mention_problem`），对不上就不过；`mention:<…>` 这种说明写法不算编号。只用话写、不带编号的「某条记录引用了某特征」仍然机器查不出，由会话照 skill 交代。新测试 `test_finish_report_mentions_must_be_recognized`；checklist「会话不自己加引用」、check.py 的 finish 说明、原子反馈 spec 第 12 节 K1 单位那一条、annotation-path2 spec 6.13「会话核新写法」同步写上「清单和报告」。取编号只收 ASCII 字母数字、`/`、`-`、`_`：最初的写法排除一串标点，编号后面紧跟的汉字（「feature-group:w-pc-14的各处」）会被吞进编号、误拦，合回前改掉，测试的放行一半加了这几种写法。
- (a)2：证据脚本加数账本（path2_apps/*/mapping.yaml 里的 `atom:`、`atom-group:`、`escalate:atom`、「出自原子」），0 处；改动之前的 plan_marks 解析对照也改由脚本自己算。重跑后标注拷贝的输入身份不变。
- (b)：照留，完成记录里写明。
- (c)：revision 说明改成「组 = heads.group_places 的分组，升级、处理清单的组同它」；前端 feedback.ts 两处、FeedbackPage.vue 一处说明改成「会话侧按特征分组，和这里不同」；前端测试去掉对已改名后端测试的引用、测试标题不再说和会话侧相同（只改注释和标题，断言不动）。
