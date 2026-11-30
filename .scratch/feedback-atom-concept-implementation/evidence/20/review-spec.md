# 票 20 独立审查：Spec 轴

- 审查对象：worktree 分支 `impl/20-round-ledger-and-head-rules`，`git diff 9cc825ecce796ea02708b6704dfb9275a2f68477...HEAD`，HEAD = 7da7290
- spec 来源：主目录票文件 `20-round-ledger-and-head-rules.md`、`.scratch/feedback-atom-concept/spec.md` 票面引的各条、`.scratch/annotation-round-scripts/spec.md`「会话账本写入模块」
- 子代理原文（未改动）：

对照票 20 和 spec 看下来，这次改动大体忠实。验收点名的两组规矩都有对应文字，没有缺条：第 12 节「读行首的规矩」11 条写在 `line-heads.md` 第 2～12 节，SKILL 第 2～5、7、8 步也有；第 13 节靠会话规矩的三行（现象时段、只拨不写、持续放量）同样在内。两份测试 206 项全过。命中 `docs/research` 的只有两份 spec 原有的旧行，新加的行里没有。完成记录还没写，这一条暂时核不了。

**(a) 缺或只做了一部分**
1. spec 要求「『会话侧』归类改读行与行首」，但旧 spec 6.13「归类只看 `note`、点出的 node」和 `checklist.md`「归类的依据只有：note、点出的 node…」都没改。新加的按行读条目和它们并排放着，意思互相抵触。
2. spec 要求「node 改名时记旧名到新名的对应」，现在只做了写入。没有代码、也没有哪一步去读它，下一轮「按它找到新名」落不了地。

**(c) 看着做了，但不对**
1. 行首切法题里「拨过的头和定过的认法相反」那一行推荐了「有意改」。spec 只写「也问一句是不是有意」；同一文件自己给的不推荐理由（问的是「他自己的几句话以哪句为准」）正好适用于这一行。
2. 反方向题答「看不准」时按「不是」处理、先分开，违背「会话不自己拆组或合并」。
3. `ledger.md` 说旧名还在 app 里的情形「照 line-heads.md 出题」，但 `line-heads.md` 里没有拆分题，这个指引是空的。

**(b) 范围蔓延**：只有 `cut --end` 一项，问题不大。
