# 票 04 独立审查：编码规范（code-review skill，Standards 子代理）

审查对象：`git diff 779ae60...HEAD`（提交 473b8aa、a846b08、5265016）。下面是子代理原报告，原样保存；处理见文末。

这次 diff 没有违反任何文档标准的硬伤。几处与标准关系紧张的地方都是判断题，此外有一些重复代码类的坏味道。

**一、对照文档标准**

- **「代码里不出现派发」红线（spec §0）**：守住了。生产代码里没有任何按派发分支的逻辑。`path2_web/annotation/ledger.py` 里出现的派发都在 docstring 里作例子，brief 允许这样用。唯一出现在 docstring 之外的是 `scripts/ledger.py` 中 `cite --use` 的 argparse `help=` 文本「(如没派发才买)」。它性质接近 docstring，算擦边，属判断题。
- **docstring 规范（CLAUDE.md「编码规范」）**：轻微不足。`feature_checks.py` 里 `_rows`、`_one_line`、`_span`、`_recognized`、`Change.text`、`Change.part`、`FourChecks.lines` 没有 docstring。其中 `_recognized`（拿来挡时结果取反）有逻辑，最该补。脚本里 `_parser`、`_feature` 也没有。
- **「运行时只对用户暴露业务层」（CLAUDE.md「创作 skill」，以及 SKILL.md「对用户怎么说」表）**：`market-behavior.md` §3 的报告模板写了「app 的 dump_ratio 读 0.38」，把 app 字段名放进了给用户看的报告行。不过 spec 第 245、346 行就是这样写的，所以这是 spec 和标准之间的冲突，不算实施者违规。
- **术语 `_Avoid_`（`path2/GLOSSARY.md:143`）**：「读法」已改称释义，词表专门提醒它「两义相混」。新写的 `ledger.md`「会话对…的读法」和 `market-behavior.md`「对立的读法」用的是日常意思，属判断题。
- **其余均不构成问题**：docstring 引用 `.scratch/…spec.md` 有先例；`role` 字段沿用 `feature_definition.ROLES`；argparse、`--apps-pkg` 与兄弟脚本一致；skill 的 description 没改，也没有新的用户口语触发词需要加。

**二、Fowler 坏味道（全是判断题）**

1. 重复代码：脚本 `_feature` 与 `ledger._cited_feature` 逻辑相同；`feature_checks._split_part` 与 `ledger.parse_part` 解析同一种写法；「段 编号 / 口径 n」拼写重复；`_PART`、`_RE_CITE` 把四种作用硬写进正则；`'挡' if use == 'block' else '要求'` 出现三次而 `ledger.CITE_USES` 已有对照表。
2. 自己读 mapping：`feature_check.py::_mappings` 自己 `yaml.safe_load`、写死 `session_problem: None`；`check.py` 的 `--mapping` 走 `mapping._read_one`，两个脚本同名参数形状不一样。
3. 基本类型偏执 / 数据泥团：条目编号以字符串传来传去；`kind`、`use`、`verdict` 是裸字符串；`exam` 返回 dict 而四项核对是 dataclass；`by_day` 元组里第一个布尔值恒为 True；「名字（编号）」拼写散在几处。
4. 含义不明的名字：四项核对输出里带「（K6）」，skill 文档里没定义 K6。
5. 边界说明：`exam` 在事件上跑 where 并给出「认出」的结论，不在代码地图给 `path2_web` 列的例外里；只被 skill 脚本和摘要调用、没接进 FastAPI，不算越界。

## 处理（审查后的修正提交，见完成记录）

- 已改：`help=` 去掉「派发」；补 `_recognized`、`_rows`、`_one_line`、`_span`、`Change.text`、`Change.part`、`FourChecks.lines`、`Decider.text` 的 docstring；`读法` 两处改说法；报告模板不写字段名、改用 mapping 说明里用户的词；脚本 `_feature` 删掉、改用 `ledger.find_feature`；`_split_part` 删掉、改用 `ledger.parse_part`；「挡 / 要求」统一用 `CITE_USES`；`exam` 改返回 `ExamResult` dataclass、去掉恒为 True 的布尔；输出不再写「（K6）」。
- 不改（坏味道，留理由）：`_PART`、`_RE_CITE` 里写死四种作用——正则与 `feature_definition._HEADER` 同一写法，作用名是词表定的四个、不会单方面变；`_mappings` 自己读 yaml——只给试跑的 `--mapping` 用，四项核对与考题只读 notes、features、session，走 `_read_one` 要 app 模块、试跑副本常常没有；裸字符串的 kind / use / verdict——取值各只有三四个、都在模块说明里列明，另立类型不换来检查；代码地图——`exam` 和 `look.py` 一样是会话侧的只读工具，后端红线管的是给前端的投影，不另写。
