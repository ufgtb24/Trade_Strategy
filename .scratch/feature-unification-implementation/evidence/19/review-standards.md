# 票 19 Standards 审查（598e7bf…HEAD）

## 硬违反（有文档依据）

1. **测试记录没写跑的是哪版代码**：`evidence/19/test-runs.md` 里「文档改完之后」那三组（build、e2e、select_tests）没写提交号，也没写工作区状态；第一组只有短号 `672b5d3`。依据：`docs/agents/implementation-tickets.md`「Completion artifacts」要求证据写明跑的是哪版代码，测试运行还要写工作区状态。
2. **扫描结果只写了「在本票分支尖上跑」**：`atom-sweep.md:3` 是这样写的，`glossary-refs-after.txt` 则什么都没写。提交 `792bdfb` 同时改了 manual，所以「分支尖」到底指哪一版说不清。依据同上一条。
3. **引了没入库的临时文件**：`test-runs.md` 引了 `path2_web_ui/playwright.tmp19.config.ts`（经 `git ls-files` 确认没入库）。依据同一节的「Temporary… Never cite it」和「confirm every cited file is tracked」。它的设置正文里已经写了，把路径删掉即可。

## 判断项

4. **改名后出处成了同义反复**：`annotation-path2/spec.md:192` 现在写「第 1 节「逐处退出」；同日改成逐处退出」，等于什么都没说。同一出处在 `feedback-atom-concept/spec.md:148` 写的是「同日由「退回普通文字」改成逐处退出」，两份说法对不上。
5. **同一个条件有两种写法**：
   - 悬停和后端都写「主动引用」。
   - 文档多处写「标了特征 / 标上特征 / 不标特征」：`manual.md:531`、`:557`、`:561`；`annotation-path2/spec.md:190`、`:592`、`:1063`、`:1075`、`:1089`。
   - `manual.md:544` 一句里两种都有：「有主动引用的反馈…只标了特征也是」。
   - `atom-sweep.md` 自己定的规则是「说亲手标的 → 主动引用」。

   另外「标特征」和框的「标着一个特征」写法一样，容易混。建议统一写成「主动引用」，或「标成特征（主动引用）」。
6. **改写过的行里留着单说的「标记」**：`feedback-atom-concept/spec.md:146`（「去掉全部标记」）和 `:204`（「字串与标记交替」），而词表 `path2_web/GLOSSARY.md:112` 的 `_Avoid_` 收了「标记」。这里的「标记」泛指主动引用加退出，不是能一对一换掉的词，可以接受，记一笔。
7. **一个括号里一中一英**：`store.py:898` 英文版写 `(主动引用 and exits included)`，「主动引用」留中文，「退出」却译成英文。词表英文行 `path2_web/GLOSSARY.md:110` 三种状态都写中文，对照 `.claude/rules/ui-tip-bilingual.md` 规则 1。不过现有悬停里「退出」一向按普通词翻，所以算 nit。
8. **Duplicated Code（重复内容）**：D35、D36、D41（`:658`、`:659`、`:664`）各贴了一遍同一段注，原文是「（注：这是标准化当时的做法，不改；「特征名不标成原子」这条限制已不存在——…第 1 节）」。`feature-unification/spec.md:646` 只要求「注明」，没要求写三份，可以只写一处，另两处指过去。注里引用的「原子」是那份 spec 要求写明的旧限制名，不算违反。
9. **Mysterious Name（名字看不出意思）**：`glossary_refs.py` 的变量名 `gl`、`L`、`k`、`e` 看不出意思；它和 `sweep.py` 的各函数都没有 docstring，对照 CLAUDE.md「编码规范」。这些是证据脚本，影响小。

## 查过、没问题

- 三处悬停中英两版齐全：英文版保留中文术语、冠词用 `a`，同一句英文译法相同（ui-tip-bilingual 规则 1、4、5），和 `FeaturesPanel`、`seenTips` 已有的写法一致。
- 用「主动引用」而不用词头第一名称「引用」：只有亲手标的才触发新存法和共享校验，词表 `_Avoid_` 也明说「说主动引用」，不算违反。
- 「被点名的特征」已照词表改称「被引用的特征」。
- 改过的词表行号抽查 16 处，全落在词头上。
- 改动没有新引用 `docs/research`。
- 证据只含现行文档和代码的摘录，没有敏感内容。
- `{atom}`、`prior: "atom"` 和「原子反馈 spec」这个文档名都是有意不改的。
