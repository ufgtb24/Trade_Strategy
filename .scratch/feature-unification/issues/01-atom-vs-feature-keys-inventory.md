# 哪些地方按原子的字认、哪些按特征编号认

Type: research (AFK)
Class: fact —— 有查得到的答案：代码、脚本和规则文件里各处拿什么当键
Status: claimed
Claimed: 2026-12-06 建图会话（TS 调度）派出的研究子代理

## Question

### Purpose

统一后每一处读写都要指向同一个特征；这张票给出现在各处拿什么认「同一样东西」的清单，供票「存下的原子怎么接到特征上」和票「会话把什么当成点了一个特征」定范围。

### 要查的

列一张表，一行一处，写明：在哪（文件与函数或规则的节）、拿什么当键（原子的字 / 特征编号 / 特征名的字面）、它做什么、统一后是要改键还是只改说法。范围：

1. 页面与后端：`path2_web_ui/src/annotate/`、`src/stores/`、`src/components/` 里和原子有关的（标原子、提示列表、侧栏按原子分组、对照窗、`places`、`locate`、`rename`、`all to text`、整行挑选与共享的一行）；和特征有关的（特征页、框与属性、特征名画线）；后端 `path2_web/annotation/` 里的存储校验、`feature_checks.py`、`heads.py`、`revision.py`、`changes.py`。
2. 存储形状：原话的 `body`（字串与 `{atom}`）、特征记录、框的 `feature` 与 `attrs`、`path2_apps/<app>/mapping.yaml` 里特征到 node 的对应。
3. 会话侧：`.claude/skills/annotation-round/` 的 SKILL.md、references、scripts 里读原子和读特征的每一处（摘要的「按原子分组」「被点名的特征」「还没对到 node 的特征」、账本的 `atom` 记法、处理清单的 `atom:`、`atom-group:` 覆盖写法、核对脚本）。
4. 现有账本里已经记下了多少条「出自原子」，分别是哪几个原子（只读 `path2_apps/*/mapping.yaml` 的会话段）。

### 做法与约束

- 只读。标注只经 `path2_web/annotation/store.py` 的 `read_annotations` 读，不自己解析标注文件，不写 `annotations/`。
- 结论写进 `.scratch/feature-unification/research/01-atom-vs-feature-keys-inventory.md`，脚本和原始输出放 `.scratch/feature-unification/scripts/`，文件名以 `01-` 开头。
- 只报事实，不提方案。
