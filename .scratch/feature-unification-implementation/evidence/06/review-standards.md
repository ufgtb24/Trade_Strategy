# 票 06 代码审查：Standards 轴

固定点 c29fe63（本票分支与调度分支的分叉点），审到 34dc87f。审查子代理原文如下。

---

**硬违规：几乎没有。** 字面上对得上文档条款的只有一处，而且很轻：`.scratch/feature-unification-implementation/evidence/06/real_copy_check.py:40/44/51/92/139` 这五个函数没有 docstring，不合 CLAUDE.md「编码规范·Docstrings」。它是一次性证据脚本。

**已核过、没问题的：**
- 新增行里没有引用 `docs/research`。
- argparse 只用在 cc 调起的脚本里，规范允许。
- 残留的「原子 / atom」各有来由：存储键、旧编号拒收、spec 名，其余在票 19 的清扫范围。
- 新词还没进词表，是 spec 明文推迟的（spec.md:424、:576）。
- 测试只写临时目录。

**判断题（气味）：**
1. **Duplicated Code**
   - 先推记录种类、再取引用的写法有 3 处：round_checks.py:902，revision.py:1082、:2213。
   - 「取这一行的引用」的过滤有 8 处：round_checks.py:943/954/1242/1278/1299，revision.py:1085/2222，heads.py:393。
   - 引用的说法有两套：round_checks.py:906-912 和 revision.py:1069。
2. **Data Clumps**：features 和 history 总是成对传，穿过七八个签名。
3. **缺省值会悄悄退化**：heads.py:376、standardized.py:133、revision.py:2200 的 `features=()`。漏传时引用全部改按行成组。现有生产调用方都传了。
4. **Mysterious Name**：round_checks.py:899 的 `record_places` 和 feature_checks 里的同名函数形状不同；同一样东西在 :1242 又叫 `record_mentions`。
5. **Primitive Obsession**：组的种类靠组名前缀 `w-` 和 `n is None` 反推（revision.py:1564）；`"mention"` 是裸字面量，`FEATURE_GROUP` 却有常量。
6. **零碎**
   - round_checks.py:915 只做转发，是 Middle Man。
   - round_checks.py:1283-1284 同一个调用连写两次。
   - real_copy_check.py:159 从给人看的文案里解析数据。
   - plan_marks.py:55 写的「清单里没有存量」是某个时点的事实，会过期，算 CLAUDE.md「不写开发历史」的边缘。

---

## 处理

- 证据脚本五个函数补了 docstring；从给人看的文案里解析数据（:159）改成直接读各处引用（第 6 条第 3 项）。
- 第 3 条：`heads.group_places`、`standardized.issue_map`、`revision._digest_lines` 的 `features` / `history` 改成必传，漏传在调用时就报错，不再悄悄按行成组。
- 第 4 条：round_checks 里的改名为 `places_by_record`，参数 `record_mentions` 改名 `by_record`。
- 第 1 条第 2 项：round_checks 里五处「取这一行的引用」收成 `_line_places`；revision、heads 各自的一两处不动（各在自己的循环里，抽出来要跨模块共用一个两行函数）。
- 第 6 条第 2 项：mention: 的核对抽成 `_mention_problem`（处理清单和报告共用，见 Spec 轴的处理），连写两次的调用随之改成一次。
- 第 6 条第 4 项：plan_marks 说明里那句时点事实删掉，只留 D27 的出处。
- 不改：第 1 条第 1、3 项（三处推记录种类各取各的那一份记录；两套说法一份给检查的报错、一份给摘要，格式不同）；第 2 条（成对传的两项就是 mentions() 认引用的输入，并成一个类型要改到票 01、04 的共用接口）；第 5 条（`n is None` 是 group_places 写明的契约；`"mention"` 和 `"line"`、`"text"` 等前缀同样是字面量，只有组用的 feature-group 是常量，因为别处要拼它）；第 6 条第 1 项（`_line_outside` 把取一行的字和去引用两步合起来，三处调用）。
