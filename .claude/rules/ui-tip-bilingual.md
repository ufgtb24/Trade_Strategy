---
paths:
  - "path2_web_ui/src/**"
  - "path2_web/**"
---

# 悬停说明写中英两版

界面顶栏有 `tip: en | zh`，只切换悬停说明（原生 `title`、ECharts 悬停框里的固定说明句子），以及弹层里显示出来的说明句（如通知区 `other` 下拉里那句，模板里 `{{ tipText(X) }}`）；按钮、字段名、表头、占位文字等别的界面文字不随之改变。新增或修改悬停说明时，两版都要写，缺一版测试不过。

## 前端（`path2_web_ui/src/i18n/tipText.ts`）

- 固定说明写成 `bi(en, zh)`，在显示处才 `tipText(...)` 取当前语言：模板 `:title="tipText(X)"`；拼说明的函数、computed 返回 `Bi | null`；条件式 `tipText(cond ? A : B)`。没有说明时用 `null`，不写 `bi('', '')`。
- 悬停里显示的是数据（用户写的字、日期、node 名、后端原样透传的报错）用 `rawTip(x)`；数据外面套固定句子的，用带插值的 `bi(...)` 或 `biJoin([...])`（`biJoin` 里的普通字符串按数据处理，两版相同）。`rawTip` 的参数不能是字面量。
- 不缓存取好语言的字符串：Bi 一路传到显示那一刻。ECharts 的 `formatter` 写成函数、在里面 `tipText()`；命令式赋值写成 `el.title = tipText(...)`。
- 收说明的 prop（`tip`、`tips`、`close-tip`、`open-tip`）类型是 `Bi`，用 `:` 绑定。
- 自动检查：`path2_web_ui/tests/tip-text.coverage.spec.ts` 扫全部源码（静态 `title="…"`、`:title` 不经 `tipText` / `rawTip`、说明类 prop 写成字符串、命令式 title、`bi` 空串、`rawTip` 字面量都算违规）；`tipText` 收到普通字符串会抛错。ECharts 里的说明句子扫不出来，在对应的单元测试里切到 zh 断言。

## 后端（`path2_web/tip_text.py`）

接口里会进悬停的固定说明句子，原字段原值保留（Python 一侧的代码和测试读它），另加同级 `<字段>_bi`（`bi(en, zh)` 的结果），前端只读 `_bi`。原字段等于同一个 bi 里原来那种语言的版本，文字只写一处。现有的：`/mappings` 的 `problem_bi`、`session_problem_bi`；`/feedback/status` 的 `reason_bi`、`items[].reason_bi`；保存被拒的 `reasons[].message_bi`；`/annotations` 的 `fingerprint.local_error_bi`；`/questions` 的 `problems_bi`（读不出的题文件，原因是逐字段的形状原话，同保存被拒的例外原样带着）；`/remarks` 的 `problems_bi`（读不出的说明文件，同 `/questions`）；`/progress` 的 `patterns.<pattern>.problems_bi`（读不出的步记录、不止一轮开着、读不出的改了几处记录）与顶层 `fixes_problems_bi`（读不出的毛病记录，同 `/questions`；数不出修工具的两个数时的那一句照常两版）。

## 翻译规则

1. **术语**：说明里的词按意思对到 `path2/GLOSSARY.md`、`path2_web/GLOSSARY.md` 的某个词条时，中英两版都写该词条的第一名称（词头第一个 ` / ` 之前的部分；顿号并列的每项各算一个），中文第一名称在英文版里也写中文（`this 事件 should not be here`、`the 主图`），英文第一名称在中文版里也写英文（`这个 node`、`sample`）。同形的普通动词照普通词翻（`the app cuts it` 是「切」，不是「切法」）。
2. **界面标签**照界面上显示的写，两版一样：按钮、页签、字段名、取值、按键（`deny`、`+stretch`、`dates`、`cut` 面板、`feature` 字段、`pos` / `neg`、`Esc`、`Shift+Enter`）。「标签: 解释」开头的说明，冒号前照写。
3. **插入的数据**（node 名、app 名、日期、数字、用户的字）两版原样。
4. 其余正常翻译：中文版白话、短句、全角标点；中英文之间留一个空格；英文版里的中文术语不加复数、冠词用 `a`；中文版里的英文术语用单数原形。保留 `·`、`→`、`◂` 等符号。
5. 同一句英文在各处译成同一句中文：改之前先 `grep -rn` 那句英文，照已有的译法写。
6. 原本是中文的说明，英文版照同样规则写。
7. 词表外、但像本项目专有概念的词（如 box、line、block、place）按普通词翻；觉得该进词表就向用户提一句，不自己改词表。
