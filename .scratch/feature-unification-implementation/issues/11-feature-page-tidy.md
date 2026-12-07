# 特征页收拾：删空着的特征、按用在哪分段

Status: ready-for-agent
Progress: done
Blocked by: 10
Claimed: 2026-12-06 parallel-tickets ticket-11 @ worktree impl/11-feature-page-tidy

## Purpose

每标一个新说法就多一条特征记录之后，特征页不能越积越乱：标错的能删掉，认真画过框的和只在原话里说过的分得开。

## Source

- spec `.scratch/feature-unification/spec.md`：第 5 节「空着的特征可以删」；第 8 节「特征页」；D2、D15、D17；第 13 节动作表「标错了一个说法」「`all to text` 之后删掉空着的特征，再标同样的字」「删一个有框或有定义的特征」三行；Testing Decisions 测试接缝第 2 项「删特征」。

## Inherited Direction

- 共用执行边界全部（`../ticket-breakdown.md`「各票共用的执行边界」）。
- **只有空着的能删**：没有框、没当过属性、没有定义、没有主动引用、没对到 node。防的是：标错一次就永久留一条记录；也防删掉还在用的东西。
- **「delete」只指这个动作**，不指 `all to text`。
- **空着的特征不自动删、不弹提示**（D15）。
- 删除的拦法不能写成「存储里删掉的特征不许还有引用」一刀切：被并掉的特征在盲看标记里还留着写它名字的主动引用是合法的（票 16）。拦在哪一层由执行者定，写进完成记录。
- D2 是 `owned`：特征页会多出只有名字的特征，这件事票 09 合回前已告诉用户；分段排法本身可按用起来的情况调。

## What to build

- 特征页上空着的特征带 `delete`；点了删掉这条记录，可撤（D17：和 `all to text`、改名共用「最近一次」）。
- 不空的特征没有 `delete`，或点不了并在悬停里写明还用在哪。
- 特征页按用在哪分段：有框或属性的、只在原话里引用的、空着的；空着的排最后（D2）。
- 文字（随本票改）：`.scratch/annotation-path2/spec.md` 里说特征页的各节加上删空着的特征。

## Scope and exclusions

- 自动匹配开关的显示已在票 10；改名在票 15；带主动引用的合并与拆回在票 16。
- 不做自动清理、不做批量删。

## Acceptance criteria

都在临时后端加临时标注目录上验：

- 空着的特征能删，删后特征页、提示里都没有它；撤销后原样回来。
- 有框、当过属性、有定义、有主动引用、对到 node 的特征各一例，都删不了。
- 对一个特征 `all to text`、删掉它、再标同样的字并保存：建的是一条新特征，自动匹配开着。
- 分段排法对：三类各有一例时各在各的段，空着的在最后。
- 新上的固定文字与悬停中英两版列进完成记录。
- 前端构建（`npm run build`，含类型检查）通过；相关单测、e2e 比基线没有新增失败；合回前全量只剩登记过的已知失败；改动文件里 grep `docs/research` 为空。
- 未安排人审：分段排法顺不顺眼；原因：存下的东西由测试核对，界面不对只改界面；截图与新文字列进完成记录。

## Validation responsibility

- 无。

## 完成记录

2026-12-06 ticket-11。合回：`3f4778ce182cd482a7947ad39a1d130ecb246e01`（分支 `impl/11-feature-page-tidy`；全量在 `f975d02` 上，最终代码上的 e2e 也是这份代码，之后只改了 `.scratch` 下的测试记录）。证据在 `evidence/11/`：截图 `features-segments.png`、`deleted-feature-notice.png`；`test-runs.md`；两份审查报告 `review-standards.md`、`review-spec.md`。

**看得到的做法**
- `features` 页按用在哪分三段，每段前一行写段名和个数（`box / attr ×n`、`words ×n`、`empty ×n`），悬停写这一段收什么；没有特征的段不列；段内照词表的先后。`box / attr`：有框或当过属性的；`words`：没在框上，但原话里有主动引用、写了定义，或写进了某个 app 的 mapping 的；`empty`：五样都没有的，排最后。
- `delete` 只在 `empty` 段，放在原来 `box×0 · attr×0` 的位置。点了一批只删这一条特征记录；图上方出 `deleted feature <名字> undo ok`，`undo` 用原编号放回原值（`auto_match: false` 一起回来），和删框、删样本、删反馈、`all to text` 同一份「最近一次」（D17）。删了以后再标同样的字，保存时建的是一个新特征，自动匹配开着（票 10 的补建规则）。
- 别的段没有 `delete`（票面二选一里的「没有 delete」）。
- 删的那一刻和保存那一刻各按当时的读结果再判一次框、属性、定义、主动引用：保存时已不空（被拒重读后另一台同步来了框等）就什么都不写，也不留可撤的记录。
- 删后又有特征叫了这个名字（又标了同样的字、保存时补建了一条，或别的特征改成了这个名字）时，`undo` 点不了、悬停写明；撤销也不放回，免得两条同名。
- mapping 还没读到，或有一个 app 的 mapping 读不出（带着问题、一个特征编号都没读出来）时，说不清对没对到 node：`empty` 段的 `delete` 点不了、悬停写明。
- 选好的合并（预览行）用到被删的特征时一起清掉。
- 空着的不自动删、不弹提示（D15）。

**拦在哪一层**：五条都在页面层判（`annotate/featureRecords.ts` 的 `usedBy`、`featureSegment`、`canDelete`；动作在 `stores/annotation.ts` 的 `deleteFeature`），存储 `path2_web/annotation/store.py` 没动、没加拒收规则。理由：
- 对到 node 记在 app 的 mapping 里，存储读不到；
- 合并也是一批删掉一个特征，连同定义，盲看标记里的主动引用照旧写着它的名字（票 16），存储分不出这一批是合并还是单独删，所以「有定义」「有主动引用」在存储层拦会连合并一起拦掉；
- 「有框、属性」这一条存储拦得了（需求审查 (a)1 指出），没加：页面保存前已按存储刚回来的读结果再判一次，能让框指着已删特征的只剩「两台同步前各改一次」，而第 0 节的前提排除了它，存储那条规则也看不到另一台还没同步来的框，加了拦不住任何页面没拦住的情形。
- spec 测试接缝第 2 项「删特征：空着的放，有框 / 属性 / 定义 / 主动引用 / 对到 node 的拒」落在：单测 `tests/annotate.feature-used-by.spec.ts`（五样各一例拒、空着的放、自动匹配不算、说不清时不能删）、`tests/components.features-delete.spec.ts`（不空的从 store 删也不写、保存时已不空不写、删与撤、同名不放回）、e2e `e2e/feature-page-tidy.spec.ts`。

**验收逐条**（都在临时后端加临时标注目录上）
- 空着的能删、删后特征页、提示里都没有它、撤销后原样回来：e2e 第 3 条（删前敲「标错」提示里有「标错了」，删后没有；存下的记录里没有它；`undo` 后同一编号、同一个值，仍在 `empty` 段）；单测同上。
- 有框、当过属性、有定义、有主动引用、对到 node 的各一例都删不了：e2e 第 2 条（五个各在 `box / attr`、`words` 段，都没有 `delete`）；单测五样各一例 `canDelete` 为假，store 的 `deleteFeature` 对不空的不写。
- 对一个特征 `all to text`、删掉、再标同样的字并保存：建的是新特征（新编号、只有 `id` 与 `name`），没标的同样的字画线（自动匹配开着）：e2e 第 4 条；同一条还看到删掉后 `to text … undo` 那一行被 `deleted feature` 换掉（共用「最近一次」），以及这时 `undo` 点不了。
- 分段排法：三类各有一例时各在各的段、空着的在最后：e2e 第 1 条（截图 `features-segments.png`）、单测。
- 新上的固定文字与悬停中英两版：见下一节。
- 构建、类型检查、单测、e2e、全量、研究目录自查：见 `test-runs.md`。全量只剩登记过的 5 个已知失败；e2e 在最终代码上 43 条全过，没跑的一条是 `columns.spec.ts` 里对用户平常后端发 `POST /scan` 的那条（不经过本票的代码，票 10 同样没跑）。改动文件里新增的行没有 `docs/research`（`.scratch/annotation-path2/spec.md` 原有的 12 处不是本票加的）。

**合回后真标注上看得到的样子**（经 `read_annotations` 只读重数，没有拷贝；数会随标注变）
- 现在 7 个特征：`box / attr` 5 个（底部平稳、站上新平台、平台交界放量、触底放量、新平台有很长下影线），`words` 1 个（派发，有定义），`empty` 1 个（放量）。第一次保存补建的 9 条只有名字的特征都有主动引用，会进 `words`（变成 10 个）。
- 「放量」落在 `empty`、带着能点的 `delete`：它没有框、属性、定义、主动引用，也没写进 mapping（new_step 的 mapping 只写了站上新平台、平台交界放量），但 pattern 定义里「大涨幅，放量」自动匹配到它 1 处、别的特征定义里 4 处（票 10 的 `FU-V5`）。删掉它，这 5 处就不再算引用了放量（字不动，可撤）。这是照票面「没有主动引用」的字面判的；spec 第 14 节那一行写的是删掉的特征「本来就没有框、属性、定义、引用」，第 10 节的「用到」也算自动匹配，两处字面和第 5 节不完全一样。`delete` 与 `empty` 段的悬停都写了「没标、和名字一样的字（自动匹配）不算用着 / 之后不再算」。

**新上的界面固定文字与悬停（中英两版）**
- 固定文字：段名 `box / attr`、`words`、`empty`（后面 `×n`）；`delete`；提示条 `deleted feature <名字>`（`deleted`、`undo`、`ok` 是原有的）。
- `box / attr` 段：`box / attr: 特征 drawn as a box or recorded as an attribute on a box` / `box / attr：画成了框，或记成了框上属性的特征`
- `words` 段：`words: 特征 on no box, but still used: marked by hand in your own words (主动引用), with a 定义, or written in the mapping of an app` / `words：没在框上，但还用着的特征：原话里亲手标过（主动引用）、写了定义，或写进了某个 app 的 mapping`
- `empty` 段：`empty: 特征 with no box, attribute, 定义 or 主动引用, and in no mapping; only these can be deleted. Words equal to the name that are not marked (自动匹配) do not keep a 特征 here` / `empty：没有框、属性、定义、主动引用，也没写进 mapping 的特征；只有它们能删。没标、和名字一样的字（自动匹配）不算用着`
- `delete`：`delete: remove this 特征 (nothing uses it); undo is at the top of the chart. Words equal to its name that are not marked (自动匹配) no longer count` / `delete：删掉这个特征（没有地方用它）；图上方有 undo。没标、和它名字一样的字（自动匹配）之后不再算`
- `delete` 点不了：`delete: off — the mappings are not read yet (or one of them cannot be read), so it is unknown whether an app uses this 特征` / `delete：点不了——mapping 还没读到（或有一个读不出），不知道有没有 app 用到这个特征`
- 提示条 `undo` 点不了：`undo: off — another 特征 now has this name; putting this one back would make two 特征 with the same name` / `undo：点不了——现在已有别的特征叫这个名字，放回去就有两个同名的特征`
- 代码里新加的名字：testid `features-segment`（`data-key` 为段名）、`feature-delete`，特征块多 `data-segment`；store 动作 `deleteFeature`；`annotate/featureRecords.ts` 的 `usedBy`、`UsedBy`、`featureSegment`、`FeatureSegment`、`canDelete`、`mappedFeatures`、`nameTakenByOther`。

**本票自己定的（detail，及 D2 的调整）**
- D2（`owned`，票面允许按用起来的情况调排法）：原值「按用在哪分段（有框或属性的、只在原话里引用的、空着的），空着的排最后并带删除」。新值：中间一段收「没有框和属性、但不空的」——有主动引用、有定义或对到 node 的都在这里，段名 `words`。理由：每个特征必须恰好落一段，而只有定义（派发）、只对到 node 的特征既不在框上、也不空，照原值无处可放；`words` 指原话和定义这两种文字，只对到 node 的（今天没有）靠悬停说明。空着的排最后、带删除照旧。
- 自动匹配不算用着：只有自动匹配上的字的特征算空着、能删（见上「放量」）。
- `patterns[].flags` 不算对到 node：页面没有写它的地方（spec 里列为不搬的原型死代码），真标注里也没有。
- mapping 说不清时不能删：还没读到，或有一个 app 的 mapping 读不出（审查后加，需求审查 (c)3）。
- 撤销删除遇同名不放回、`undo` 点不了（需求审查 (b)：算必要的防护）。
- 不空的不显示 `delete`；`empty` 段的 `box×0 · attr×0` 换成 `delete`（第一版每块都带 `delete`、不空的点不了，侧栏窄，每块多折一行、点得了和点不了看着一样，改成现在这样）。

**改了的现行文字**（`.scratch/annotation-path2/spec.md`）
- User Story 11：「改名、合并（先预览波及多少框、可以拆回）、看用量」后加「、删掉空着的」。
- 5.4 `features` 页：`box×n · attr×m` 一条后加「（`empty` 段的都是 0，那里换成 `delete`）」；「列出全部特征……」一条末尾改成分号，后加两条：
  - 「按用在哪分三段，每段前一行写段名和个数，悬停写这一段收什么，没有特征的段不列，段内照词表的先后：`box / attr`（画成了框，或记成了框上属性的）、`words`（没在框上，但原话里亲手标过（主动引用）、写了定义，或写进了某个 app 的 mapping 的）、`empty`（空着的），空着的排最后（12-06 加，`.scratch/feature-unification/spec.md` 第 8 节）；」
  - 「`empty` 段的特征没有框、属性、定义、主动引用，也没写进任何 app 的 mapping（原话里没标、和名字一样的字，即自动匹配，不算用着），只有它们带 `delete`：删掉这一条特征记录，图上方出一行 `deleted feature <名字> undo ok`，`undo` 用原编号放回原值，和删框、删样本、删反馈、`all to text` 同一份「最近一次」；删后又有特征叫了这个名字（又标了同样的字、保存时补建了一条，或别的特征改成了这个名字）时 `undo` 点不了，悬停写明放回去就有两个同名的。删了以后再标同样的字，保存时建的是一个新特征，自动匹配开着。别的段没有 `delete`；mapping 还没读到、或有一个 app 的 mapping 读不出时，说不清对没对到 node，`delete` 点不了，悬停写明。空着的不自动删、不弹提示，只排在最后（12-06 加，同一 spec 第 5 节）。」

**审查**（两份报告在 `evidence/11/`）
- 已修：e2e 注释里的「原子」；`delete` 悬停的中文照已有译法写「图上方有 undo」；段名悬停英文照已有写法用 `attribute`、`your own words`；`mappedApps`（app 名排序去重，源码只看有没有）收成 `mappedFeatures`（特征编号集合，说不清为 null），`FeatureUses.mapped` 成布尔；`featureUses` 和已有的 `featureUsage` 只差词尾，改名 `usedBy` / `UsedBy`；段名、悬停、先后三张表并成一张 `SEGMENTS`；`deleteFeature` 的注释写明 mapping 用点的那一刻的；mapping 读不出时说不清、不能删。
- 没改的、各一句理由：`storedValue`、`undoOps`、提示条 `deleted` 三处各加一个特征分支（可能的 Repeated Switches）——三处各管一件事（取删前的值、撤销时防同名、提示条的写法），按种类分支是这几处原有的写法；需求审查 (a)1 存储层拦框和属性——见上「拦在哪一层」。

**改了的共享机制，核过的未开始票**：`stores/annotation.ts` 的「最近一次删除」（`lastDeletion`）现在也装特征（`storedValue` 认特征，`undoOps` 遇同名不放回）；`FeaturesPanel.vue` 的块按段排、多 `data-segment`，`empty` 段的用量换成 `delete`；`AnnotationNotices.vue` 的 `deleted` 一行认特征。存储没动。核了 12～19，没有哪一条因此变得不对，没改别的票。给后面的票：
- 给 12：只有自动匹配、没有主动引用的特征在特征页 `empty` 段、能删；侧栏按特征成组后，它的组和特征页上的 `delete` 同时存在，删了组就没了（可撤）。
- 给 15：改名要和 `all to text`、删除共用「最近一次」（票面已写），记改名时清掉 `lastDeletion`；被删的特征撤销时若名字已被改名占用就不放回（`nameTakenByOther`）。
- 给 16：存储没加删除规则，合并照旧一批删掉被并的特征；`deleteFeature` 会清掉指到被删特征的 `pendingMerge`。合并做好、被并的特征不空时照旧走合并，不走 `delete`。
- 给 19：新界面词 `box / attr`、`words`、`empty`、`delete`、`deleted feature` 进汇总。

**研究副产品**：读过 `.claude/rules/feature-candidates-capture.md`；本票没有量任何特征和后续涨跌的关系，没有可登记的。

**写到共享位置的**：无。真标注只经 `read_annotations` 只读两次（开工时、合回前，数特征用在哪），没有拷贝。e2e 都用临时后端加临时标注目录；跑 e2e 的临时 playwright 配置（系统 Chrome、端口 5311）没入库，已删。

**未安排人审：** 分段排法顺不顺眼（段名 `box / attr`、`words`、`empty` 读不读得懂，`delete` 放在 `empty` 段用量的位置合不合适；截图 `evidence/11/features-segments.png`、`deleted-feature-notice.png`）；原因：存下的东西由测试核对，界面不对只改界面。顺手请看一处：真标注里「放量」今天落在 `empty`、能删，删了 pattern 定义与别的特征定义里自动匹配到它的 5 处不再算（见上「合回后真标注上看得到的样子」）。

**人审**：无闸。

## Comments

- 人审行写自建议，用户 2026-12-06 批准拆分时认可。
- 待决 2026-12-06（parallel-tickets，question-Q01）：见 [Q01](../questions/Q01-merge-record-storage.md)
- 2026-12-06 question-Q01：照 Q01 批准的修订措辞改写（去掉重名两条的并排与合并入口：标题、Purpose、Source、继承方向、What to build、文字清单、验收）。
- 放行 2026-12-06（parallel-tickets）：Q01
