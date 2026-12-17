# 票 09 Standards 审查

结论：1 处小的硬性违规，其余 5 条都是判断题。悬停中英两版按翻译规则核过：词表里的词用了第一名称，界面标签两版写法一致；新加的英文句在全部前端源码里 grep 过，同一句的译法一致。

**硬性违规**

1. `path2_web_ui/src/components/FlowPanel.vue:55` 注释写「导航悬停里原来的完整说明」，这是开发历史，违反项目 CLAUDE.md「文档只反映当前代码状态，不写开发历史」。

**判断题**

2. `FlowNav.vue:122` 用 `keepPress` 认领 DOM 区域。FlowNav 自己的注释讲了理由，理由成立。但 `pressKeep.ts:4` 还写着「DOM 控件用 data-feedback-keep」，`popovers.ts:13/25` 还写着「开关和弹层根上挂 data-feedback-keep」，两处都没跟着补。依据同一条「文档只反映当前代码状态」。
3. 整段导航都登记成了流程面板的开关（opener），`questions N` 也在这一段里。下面是读代码推出来的，没实跑：显示设置或通知下拉开着时按 `questions N`，`popovers.ts` 的 `onDown` 经 `onAnyOpener` 判定这一下按在别的弹层的开关上，于是不吞这一下。结果这一下同时做了三件事：收起弹层、跳到 questions 页、关掉作答面板。这不符合共用规矩「点外面只是收起弹层、不顺手关掉作答面板」，也不符合 opener 的含义（「打开它的开关」）。
4. 命名。`asked`、`answered`、`changed`、`open`、`between` 都是票里点名的，不算违规，但和 ui-text-style「字段名用名词」、GLOSSARY-MAP 命名规则 1 有冲突。`earlier` 不在票列的名字里，是新起的，要写进完成记录（D8）。另外，界面上 `open` 指没答的题数，round 那格的英文悬停却写 "the round now open"，代码里 `open`、`isOpen` 也同时存在，碰了命名规则 2「一个名字只占一格」。
5. Duplicated Code：`FlowPanel.vue:81` 的 `OPEN_TIP` 和 `:85` 的 `BETWEEN_OPEN_TIP` 中英两版一字不差；`.qbtn` 样式整块抄了一份（`FlowPanel.vue:115-119` 对 `FlowNav.vue:151-155`）；`z-index: 10000005` 这已是第三处写死（DisplaySettings、NoticeArea、FlowNav）。
6. Mysterious Name：`annotate/progress.ts:258` 的 `const R = progress?.numbers_round ?? null`，名字只有一个大写字母。
