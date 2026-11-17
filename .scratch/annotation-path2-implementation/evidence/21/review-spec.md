# 票 21 Spec 轴审查（c2b581b...HEAD，不含 evidence/）

结论：ticket「What to build」三块都已落地（存储放开、新建必带；前端取起止、拖边重取；判法纳入），没有 scope creep。有一处 spec 文字和实现对不上，建议改 spec，不改代码。后端 match、store 两组单测本地 187 例全过；e2e 我没有跑。

## (a) 缺失或只做了一部分

1. 验收「e2e 比基线没有新增失败」目前没有证据：`evidence/21/` 里只有 pytest、vitest 基线，最后一次提交写着「下一步跑 e2e」。合回之前要补上。
2. 拖边时新范围里有 ▼、但这些 hit 里取不出基准 event：`stores/feedback.ts` 的 `resize` 返回 null，`KlineChart.vue:313` 只处理 `'same'`，所以用户拖完什么反应都没有。6.13「改起止」只列了 `no buy in range` 和 `same range as another feedback` 两种提示。mapping 正常时（声明的基准 node 每个 hit 都有）基本碰不到，优先级低。

## (b) 没要求却做了的

没有。`盲看标记不能带 reference` 看着像新加的限制，其实盲看标记的 target 只能是 point，按旧规则同样带不了，两者等价。`test_annotation_revision.py` 用 monkeypatch 关掉 `_reference_kept` 只是测试夹具，没碰 revision.py。

## (c) 看着做了、但可能做错的

3. 带 reference 的一天、一段认不出同一次形状时，`match.py` 第 4 步记 `lost`。6.13「状态判法」照字面读：「整族反馈：当前 app 的基准 event 与每一段都不共用 K 线、或 mapping 现在声明的基准 node 与 `reference.node` 不同……记第三态 `lost`」，后面接着「其余为 `unmatched`」。照这样读，带 reference 的一天、一段认不出时应该落进「其余」，也就是 `unmatched`。
   但另外几处都支持实现的读法：
   - 1.11「三种反馈都还看同一次形状……新一版里一个这样的 event 都没有、或声明的基准 node 换了时，自动结论两头都不信」；
   - 决策 17 结论 5「和整族反馈一个规矩」「没带的……不进第三态」；
   - 6.13 自己那句「一天、一段的反馈没有 `reference`（补存前）只按范围判，不进第三态」，特意加了「没有 reference」这个限定。
   页面上 `lost` 并进 `unmatched`，看不出差别；差别只在改版报告的逐条交代和 `shown_tag`。
   - 判定：实现是对的。建议主会话把 6.13 第三条开头的「整族反馈：」，以及第 10 节「反馈的冲突判法」那一行的「整族反馈基准 node 对不上记第三态」，改成「整族反馈，以及带 reference 的一天、一段」。「没有 reference 记 lost」仍然只限整族。
   - 提醒票 20：revision.py 第 65 行写的是「这时旧版的整族反馈都判不了、记 lost」。mapping 没写或写错基准 node 时，实际上带 reference 的一天、一段也会记 lost。

## 逐项核对通过的

- 新建必须带 reference：三种 target 都查，带 answer 的也查。
- 起止没变时 reference 原样保留，改了、去掉了都拒。
- 旧记录改 note 时不补：前端 `openRecord` 不去取；后端允许补上，留给票 22 补存用。
- 拖边按当前版重取：整族拖成一段时也重取，没存过的也取。
- 范围跨几次形状就存几段：去重，不合并。
- 前后端共用 `reference_examples.json`：`ranges` 加 `cases` 覆盖了决策 17 表里 CAPR、「还没补存」、「新建没带」、拖边这四行。
- e2e 用 `referenceOf.py` 比对一天、一段、拖边存下的 spans。
- 存下的起止没有用到颜色和报告以外的地方。
