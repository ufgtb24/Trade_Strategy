# 图头收起多少：各看法按自己那一列算，还是三种看法都按 compare 那一列算

Status: open
Blocks: none
Raised: 2026-12-17 ticket-10
Recommended: 三种看法都按 compare 那一列算

## 在决定什么

图头（图上方那一条）宽度不够时会依次收起：先收起 app 名，再收起 `mode`、`tool` 两个键名，还放不下就改成两行。改成两行会让 K 线图往下挪 24 像素。

规格写的是「图头按 compare（三种看法里最长的）算宽度，三种看法在同一宽度下压法一样……再放不下时，三种看法一起改两行」。这句话默认三种看法的图那一列一样宽，实际上不一样宽：

- compare、annotate 右边有标注侧栏（默认 320 宽）；
- app 右边默认只有一条栏边，所以 app 的图那一列比 compare 宽约 320。

票 10 现在的做法是每种看法按自己那一列有多宽来收。在你的窗口下（约 1640 宽，左栏的大涨段清单到了以后约 335 宽）：

- compare 那一列约 965 宽，收起了 app 名，一行；
- app 那一列约 1285 宽，什么都没收，一行；
- 三种看法都是一行，来回切 K 线不跳（页面测试量过）。

风险在左栏拖宽的时候。左栏再拖宽约 105（或窗口窄约 105），compare 那一列就得改两行，app 那一列还宽，仍是一行。这时在 compare 和 app 之间来回切，图头高度差 24，K 线会上下跳一下。

没人决定的话，维持现在的做法：你常用的宽度下不出问题，只在左栏拖得很宽时换看法会跳。票 10 照常完成，不等这个问题。

## 可选路线

### A. 三种看法都按 compare 那一列算

app 看法下，也按「这时如果是 compare，图那一列有多宽」来决定收起多少。这个宽度等于窗口里给图和右栏的宽度，减去标注侧栏。

- 好处：同一个窗口里换看法，图头永远一样高，K 线永远不跳。
- 代价：只要 compare 会收起 app 名，app 看法里也收起；compare 改两行时，app 也改两行，哪怕 app 那一列其实放得下。在你现在的宽度下，app 看法里的 app 名会收起。名字仍在 `compare` / `app` 按钮的悬停里，页头的 pattern 名也说明了是哪个 app。
- 规格：不改原意（原话就是「按 compare 算宽度」「三种看法一起改两行」），只补一句一列不一样宽时怎么算。要另开一张小票改代码：图头收起多少的宽度来源从「图头自己的宽度」换成「compare 那一列的宽度」。

### B. 维持各看法按自己那一列算

- 好处：app 看法里多露一个 app 名。
- 代价：左栏拖得很宽（或窗口窄）时，compare 两行、app 一行，换看法 K 线跳一下。
- 规格：补一句「同一宽度」指图那一列的宽度；换看法时图那一列跟着右栏变宽变窄，图头可以不一样高。代码不用改。

## 推荐理由

推荐 A。这次重排的目的之一，就是「换到哪种看法，K 线图都不跳」。规格的原话也是按 compare 算。A 多付的代价只是 app 看法里少露一个 app 名，而这个名字在按钮悬停里一直看得到。

## 修订措辞

选 A 时：

- `.scratch/page-header-redesign/spec.md`「约束」中「图头按 compare（三种看法里最长的）算宽度，三种看法在同一宽度下压法一样。」后面加一句：
  > 三种看法的图那一列不一样宽（compare、annotate 右边是标注侧栏，app 右边是诊断侧栏或只有栏边）时，都按 compare 那一列的宽度算：窗口里给图和右栏的宽度减去标注侧栏（收着时只减栏边）。
- 受影响的未完成票：无（本批最后一张票 10 已按现做法完成）；另开一张小票实施。

选 B 时：

- 同一处后面加一句：
  > 「同一宽度」指图那一列的宽度；三种看法的右栏不一样宽，换看法时图那一列跟着变宽变窄，图头可以不一样高。
- 受影响的未完成票：无。

## 挡哪些票

不挡。票 10 按现在的做法在你的宽度下通过验收，照常合回。

## 证据

- 收起多少只看图头自己的宽度：`impl/10-width-only-heights-and-closure:path2_web_ui/src/components/headerFit.ts` 的 `chartHeaderFit`、`CHART_ONE_ROW_MIN`（全露要 1032，只收 app 名要 931，再收键名要 861，窄于 861 改两行），`ChartHeader.vue` 量自己的宽度。
- 右栏宽度：`path2_web_ui/src/components/columnLayout.ts` 的 `ANN_SIZE`（标注侧栏默认 320）、`DETAIL_SIZE`（诊断侧栏默认 280，app 默认收着）；`ChartArea.vue` 里 annotate / compare 是标注侧栏，app / 扫描块是诊断侧栏。
- 你的宽度下的几何：1640×850、左栏清单到了以后，compare 的副图从 x≈345 起、宽 965；app 的副图宽 1285（票 10 补拍截图的脚本 `impl/10-width-only-heights-and-closure:.scratch/page-header-redesign/evidence/10/d7-band-stripe-shot.cjs.txt` 打出来的数）。
- 页面测试：`impl/10-width-only-heights-and-closure:path2_web_ui/e2e/header-heights.spec.ts` 第一例末尾，把 compare 那一列定在 965，量三种看法都是一行、一样高，annotate 下 K 线区上沿 ≤ 71。
- 独立审查（需求一轴）报了同一件事：`impl/10-width-only-heights-and-closure:.scratch/page-header-redesign/evidence/10/review-spec.md`（c）。

## 用户的回答

## Comments

- 2026-12-17 ticket-10 提出：票 10 不等这个问题，照常合回；选 A 时另开小票。
