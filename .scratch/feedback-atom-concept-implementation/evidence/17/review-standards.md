# 票 17 代码审查：Standards 轴

审查对象：`git diff ace93f77...HEAD`（提交 fa6fadad、5b4ad4c5、ad96c903），由 code-review（mattpocock-skills 1.3.1）派出的独立子代理做，看不到执行过程。下面是它的报告原文，「处理」一节是执行者的处理。

## 报告

**审查结论：两处硬违规，五处坏味道（判断题）**

**硬违规（成文标准）**

1. **用了词表划掉的「理由」**。依据是 `path2_web/GLOSSARY.md:91` issue 词条的 _Avoid_ 栏，加上 AGENTS.md「编码规范·术语」。本次新写的文字里仍有它，应改作 note：
   - `FeedbackPage.vue` 的头注释「旧形状的理由」
   - `spec.md` 6.13「旧反馈的理由」
   - `manual.md`「以前那种写法的理由」，以及改过的那行「点出的 node、理由、状态」
   - `components.feedback-page.spec.ts` 的注释「node 与理由」
2. **用了词表划掉的「时段」**。依据是 `GLOSSARY.md:121`，划掉的理由是它会和反馈的那段日期混。`tests/annotate.feedback-groups.spec.ts` 的用例名写「不同时段上仍是一组」，指的正是日期范围，正好撞上这种混淆。应改作「日期范围」。

界面固定文字、配色、`docs/research` 引用、前端「不为具体走势写分支」这条红线，都没发现问题。

**坏味道（判断题）**

- **Duplicated Code**：`feedbackGroups` 和 `issueGroups` 是同一个「按键聚、由首处定内容」的形状，`sharedPlaces` 又手写了一遍按行共享标识聚。
- **Shotgun Surgery（文档）**：「旧形状数 issue、一行一行写的数共享最多的那一行」这句口径抄在四处：`feedback.ts` 的头注、`stores/feedback.ts` 的头注和行注、`feedbackStrip.ts`。改口径就要改四处。
- **Primitive Obsession**：组的种类已经有 `kind` 字段，组键又用拼字符串（`atom:` 前缀、`编号/行号`）再编码一次；它和 issue 值放在同一张表里，不撞全靠约定。不过这是照后端 `heads.py` 镜像来的。
- **Repeated Switches**：模板里 `g.kind === 'issue'` 判断了三次，再加上 `KIND_TIP` 的强转。可以让分组函数直接给出组头要显示的内容。
- **Middle Man（轻）**：`countOf` 只做了一件事，把状态表绑给 `groupCount` 再往下传。

## 处理

- 硬违规 1、2：照改。本票新写、改写的文字里「理由」一律换成 note（`FeedbackPage.vue` 头注、旧 spec 6.13 组头一条、说明书侧栏一段与改过的记号悬停那一行、组件测试与单测的注释）；单测用例名「不同时段上」改成「不同日期范围上」。没动的旧文字里原有的「理由」不在本票范围，不改。
- Shotgun Surgery（文档）：改。口径只留在 `annotate/feedback.ts` 的 `sharedPlaces` 说明里，`stores/feedback.ts` 的头注、行注和 `render/feedbackStrip.ts` 改成指向它。
- Duplicated Code：不改。`issueGroups` 是面板里挑旧 issue、改共享内容用的分法（组上带 issue 值，`planIssueSave` 等靠它），侧栏的分法另有种类、按行与按原子的键；合成一个要给面板那边加种类分支，反而把两件事绑在一起。`sharedPlaces` 里按行共享标识数处数只有几行。
- Primitive Obsession：不改。组名照会话侧 `heads.group_places` 的组名写，页面上的 `data-key` 就是会话报告里的组名；issue 值与「编号/行号」「atom:字」三种写法不会撞（issue 值是 `i-<机器名>-<n>`，编号是 `f-…`）。
- Repeated Switches：不改。模板里按种类分三种组头是界面本身的三种样子（旧形状写 node 与 note、原子组字在第一行、按行成的组字在第二行），收进分组函数就是让纯函数管排版。
- Middle Man：不改。`countOf` 是模板里少写一个参数的便利，没有别的层。
