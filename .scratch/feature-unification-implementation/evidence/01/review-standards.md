# 票 01 独立审查：规范轴（code-review skill 的子代理报告，原样）

审查范围：`git diff 980ca7e9f162820c073991acc548341c063c6dde...6eee7fc`

**规范审查结果（票 01，980ca7e...HEAD）**

结论：没有明确违反文档规范的硬伤。改动文件里搜 `docs/research` 结果为空。代码引用 `.scratch` 规格在仓库里早有先例。前后端各写一份认引用的规则，以及给还没存的输入留参数，都是票要求的，不算问题。

**一、文档规范：两处靠判断的偏离**

1. 违反 CLAUDE.md「文档只反映当前代码状态，不写未实现的设计」。
   - `path2_web/annotation/mentions.py` 的模块说明（`mentions.ts` 照抄了同一段）写了几样还没做的东西：
     - 「退出照样输出，页面要靠它画出退掉的地方、让用户能恢复」——退出按钮在票 09；
     - `auto_match`「只存 false」——存储在票 02；
     - history 里的「被并进别的特征的」——合并在票 16。
   - `feature_checks.named_features` 写着「名字历史……还没有来源，先不给」，也是在讲以后的事。
   - 建议改成接口约定的写法，例如「这几样调用方目前传空」。
2. 违反 `GLOSSARY-MAP.md` 命名规则第 1 条：状态要用过去分词或形容词。新数据字段的取值里，`link: "old_name"` 是名词，`state: "auto"` 不是分词。spec 只定了 `marked`，这两个是实现时自己起的。这些值已经写进共用例句表的 JSON，以后再改名代价更大。

**二、代码坏味道（都属判断）**

- **重复代码**：
  - `feature_checks._bodies` 自己又写了一遍「有 lines 取 lines，否则取 note」，现成的 `heads.record_lines` 已经做这件事。两者对 note 的处理还不一样：前者整段算一段，后者按换行拆。
  - `hints.featureMarks` 里的 `body.map(e => typeof e === 'string' ? e : e.atom).join('')` 和 `model.lineText` 是同一段逻辑。
  - `LinesEditor.featsOf` 先把文字和原子拼成 body，`featureMarks` 再把 body 拼回文字，等于转了一圈。
- **名字费解 / 调用链长**：`HintPool` 里 `features: Entry[]` 和 `featureList: readonly AnnFeature[]` 并排，名字分不清。`featureList` 只是把 `state.features` 原样带着走，组件里要写 `props.hints.pool.featureList` 才拿得到。
- **用裸字符串代替领域概念**：`mentions.py` 给状态和 link 都定了常量，记录种类却没有，`feature_checks.py` 第 126/130/133/323/351/355 行直接写 `"pattern_definition"`、`"feedback"`、`"sample"`。
- **同一组参数顺序不一**：同样是正文、记录种类、特征清单三样，`mentions(body, kind, features)` 和 `featureMarks(body, features, kind)` 的顺序不一样。
- **参数可以是两种类型**：`_mentioned(bodies, ...)` 既收字符串也收列表，里面用 `isinstance` 分支；调用方又已经写了 `state or ""`，两头都在处理同一件事。

**三、查过、没算问题的**

- 注释里的具体特征名（「持续放量」「放量」）：只是举例，不在实现逻辑里。
- `.claude/skills/annotation-round/SKILL.md` 与 `.scratch` 下的文档改动：和代码一致。
- 界面文字：这次只改了注释，悬停说明的文字没变，双语规则不适用。
