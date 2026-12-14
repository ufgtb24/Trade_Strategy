# 代码审查：规范一轴（票 02）

固定点 `5f115b5d`，审到 `f6ed3ca0`。独立子代理（opus）报告原文：

注：路径都相对于 worktree 根目录 `Trade_Strategy-02-new-skeleton`。

**硬违反**
1. **本次新造了两个词。** 违反 CLAUDE.md「编码规范·术语」和 GLOSSARY-MAP「命名规则」。
   - SKILL.md:189「毛病时段」，应改用「现象时段」（path2_web/GLOSSARY.md:119）。
   - SKILL.md:81「他挂的阶段」，应改用「行首挂的 node」（同一文件:117 的 _Avoid_）。
   - README.md:46「检测器」是沿用旧文，规范词是 detector（path2/GLOSSARY.md:50）。
2. **两处没写防哪类。** 违反执行边界第 13 条：SKILL.md:111「起修的运行」，以及 :222 转给 diagnose-event 那一行。
3. **README 把没做出来的功能写成现成的。** 答题那一块、页头一格、「不对」按钮都没标未实现，违反 CLAUDE.md「不写未实现的设计」。票 02 只允许在索引里占位。

**判断题**
- **Shotgun Surgery：** SKILL 正文散着约 20 处「票 NN」，票 15、票 16 各 5 处，跨 4 节。后续票摘掉占位就得改好几节，超出第 13 条「一两行加索引一行」的额度。建议只在索引里留。
- **Duplicated：**
  - 「不问拓扑、选型、门槛」写在 SKILL:10、83、210 三处。
  - 「以后别买当暂时利空」写在 :118、182 和 between-rounds:39。
- **沿旧文：** 「翻译归你」（:10）和「译法」（:120）撞上 path2/GLOSSARY.md:147 的 _Avoid_。
- **evidence 脚本：** 硬编码了 worktree 的绝对路径，还读一份没提交的 hits.json。不合 implementation-tickets.md「Completion artifacts」对输入稳定的要求。

**已核过、没问题：** 没有引用研究目录，也没有 D、SL-V 编号；README 五处行号都指对；「主目录」用法对；提到的脚本都在。派代理时没带调工具纪律片段，但旧版也没有。
