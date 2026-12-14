# 票 22 代码审查：Standards（`76943c4e...857b2fd8`）

审查子代理原文（轻度整理）。处理结果见文末。

**结论：没有硬违规，只有几条判断项。** 已核过、没问题的：只改了五份说明和 `evidence/22/`，SKILL.md 没动（共用边界 13）；五份里 grep 不到 `.scratch/skill-led-annotation`、`docs/research`、票号、D 编号（共用边界 6）；类别字母都在 SKILL.md「防的错」表里；新指向的落点都找得到（between-rounds 第 4、5 节，digest「看图」，ledger「读法 / 行首上的几样 / 引特征条目」，`round_state.py` 输出的「没注册上的 app」，`match.py` 的反馈判法）；词表 `:198`、`:203` 行号对，invalidation、setback 是词头第一名；旧步号、处理清单分段、`@covers`、`check.py plan`、`.plan.md` 都已清掉；「清单第 n 种」指特征定义里列的那几种；「上一轮以来的变化」仍是摘要里现成的一节。

判断项：

1. 漏改的落点：writing-app.md:154「照 SKILL.md 记 `for_tuning`」，02 之后 SKILL.md 里已没有这个标识符，只在 ledger.md 出现，逐条表也没有这一行。
2. 按条号指向（Shotgun Surgery）：line-heads.md:72、85「SKILL.md 第 4 步第 4 条」，后续票给第 4 步加行会指错；改成语义锚。
3. 「说明」没地方贴：market-behavior 第 4 节例图考题的「该认没认」「判不了」写进说明、reading-feedback 第 2 节两种对不上写进那张图旁的说明——SKILL.md 第 4 步第 5 条把说明限定为多推一步的读法，这两样落在哪要写明。
4. 重复的句子（Duplicated Code）：line-heads.md:109 和 market-behavior.md:22 都新写了「不拿它当他已说过、可以不问就改的依据」。
5. 指向不明：writing-app 第 11 节「其余改成能回来的写法（末段）」。
6. 字母贴得勉强：cutoff-chart「每次只画少数几处。（F）」更像会话自己的成本；writing-app 第 2、4～11 节只在节标题上标字母，如第 4 节「不用自己去重启服务」更像 O。

证据脚本（低权重）：`TAG`、`fmt()` 在 build.py、show.py 重复；旧规格路径表在 grep_hits.py、tiers.py 重复；tiers.py 被 `exec` 进来、依赖调用方的 `ROOT`；tiers.py 里旧规格的行号区间写死；grep_hits.py、tiers.py 没有模块说明。

## 处理

- 1 改：「只差门槛的不拧（SKILL.md 红线 7），记账时记 `for_tuning`（ledger.md「开头词」）」，逐条表 WA26 改为「留·改落点」。
- 2 改：两处都写成 SKILL.md 第 4 步「判同一次形状上新挪出来的买点日」。
- 3 改：例图考题两处写明「那张例图旁的说明」。两种对不上本来就写「那张图旁的说明」，照新 spec §4.3「其余说明贴在页面上它说的那张图或那道题旁边」，不限于「读成 X」，不改。
- 4 不改：两份说明各管一处（行首上账本记的「会话读出」、市场行为认成哪一种），各自读时都要看到这一句；指过去会让读其中一份时多跳一次。
- 5 改：「（见本节末「把 setback 写成能回来的」）」。
- 6 部分改：「不用自己去重启服务」后补 O。「每次只画少数几处」是他批过的（批 FAC:258），图要给他看，F 留着。节标题上的字母照 02 的记法（规矩挂在带字母的段头下）不逐条拆。
- 证据脚本不改：grep_hits.py、tiers.py 是从 `evidence/02/disposition-build/` 原样拷来的，好让两票的 grep 口径一致；build.py、show.py 只在这里跑一次。
