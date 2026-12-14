# 票 04 独立审查：Standards（code-review，固定点 8fe88cde，审到 df66a25a）

**Standards 审阅：impl/04-self-seeding（8fe88cde...HEAD）**

改动在 `path2_web_ui/e2e/` 下。已删掉的标签和环境变量，在 `.scratch` 之外没有残留；清单的生成块和 PNG 截图都没审。

**一、违反成文规范（较硬）**

依据是 CLAUDE.md「文档只反映当前代码状态，不写开发历史」，以及编码规范「身份别用已退役的 event_id / class_id」。

1. **subchart-band-zoom.spec.ts 第 13–17 行**：文件头还写着「goto → 清 → reload 一次」，但 diff 已删掉 `page.reload()`，现在第二次导航是 `openSeedChart` 里的 goto。第 75 行还写着「BTMWW/bottom_burst」，种子里已经没有这只股票。两处都是本次改动让它失真的。
2. **subchart-tooltip-crosshair.spec.ts 第 29 行**：注释「showTip 到 chartSub 第 0 系列第 0 项」与下面按名字找 intervals 的代码相矛盾。第 22 行的「现在是族底线」带了时间口吻。
3. **新增行里写了开发历史**：
   - smallScan.ts 第 107 行：「同原来各文件的做法」
   - flow.spec.ts 第 199 行：「不再另有「X 候选」标题」
   - flow.spec.ts 第 9 行：「现在的声明」
   - dev-ui-replication.spec.ts 第 302 行：「旧身份字段 class_id / event_id 已退役」，既是历史，又在说明文字里点了退役词。
4. **原有问题（非本次引入）**：
   - shift-pair-feedback.spec.ts 第 101 行这次被改过，但保留了「Task 4 mutate 路径已回滚」。
   - dev-ui-replication.spec.ts 第 29、206、351 行指向 `chart-helpers.spec.ts` 里的用例，那些用例已经不存在。

**二、可酌情处理的代码坏味道（判断题）**

- **Duplicated Code**
  - `SCAN_NAME + let symbol + useBackend(runSeedScan → pickSeedSymbol)` 这 5 行加同一段「种子：…见那里的说明」注释，在 7 个文件里重复。可以收成一个 `useSeedSymbol(seed, tag, minHits)`。
  - 「getItemGraphicEl → 取范围 → applyTransform → 算中心」有三份：shift-pair 第 65 行、dev-ui 第 369 行、feedback.spec.ts 的 `itemBoxes`。
  - tooltip spec 里「按名找系列 + showTip」写了 3 遍。
  - band-zoom 与 blankclick-yaxis 的 `setupChart` 一模一样。
- **Middle Man**：下面几个函数都只转一手，其中 `ensureScanLoaded` 的名字也已经和它做的事对不上。
  - `runSmallScan`（smallScan.ts 第 59 行）：与 `runSeedScan` 两套入口并存。
  - dev-ui 的 `ensureScanLoaded`（第 42 行）
  - shift-pair 的 `setupChart`（第 31 行）
  - scan-dialog 的 `gotoApp`（第 15 行）
- **Mysterious Name**
  - 同一模块里「smallScan」和「seed」两套叫法混用：`smallScanName` / `openSmallScan` 对 `runSeedScan` / `openSeedChart`。
  - shift-pair 第 102 行，传进来的是 instance_id，参数却还叫 `eid`。
  - flow.spec.ts 调 `pickSeedSymbol` 只为让它在没命中时报错，返回值丢掉了，名字看不出这个用法。
- **Data Clumps**：`(seed, name, symbol)` 总是一起传，可以合成一个「已扫好的种子」对象。
- **Primitive Obsession**：系列名 `'intervals'` 在 tooltip spec 里是常量 `MARKER_SERIES`，在 shift-pair 里却是裸字符串。
- **Shotgun Surgery 风险**
  - flow.spec.ts 第 12 行的 `NODES / EDGED / ISOLATED` 是 bottom_burst 声明的手抄副本，app 一改，测试就得跟着改。
  - smallScan.ts 里 `BOTTOM_BURST_SEED` 的说明没提「换股票要重拍 dev-ui 截图基线」，这条约束只写在 dev-ui-replication.spec.ts 里。
  - 同一说明里的「2026-12-11 照当时…挑的」带日期出处。仓库里有先例（WEIGHT 注释），所以只算轻微。
