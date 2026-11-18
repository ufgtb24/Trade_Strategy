# 记账

第 8 步读（逐天题答完、两轮之间记逐天判断时也读「`verdicts`」一节）。账本是 `path2_apps/<app>/mapping.yaml` 顶层的 `session`，只有 `snapshot` / `conditions` / `tags` / `verdicts` 四样；形状规则在 `path2_web/mapping.py` 开头的说明里。不加新的键。它随 app 进 git，页面读它给红着的反馈挂原因标签、按逐天判断定反馈的颜色，下一轮的摘要也读它。

## `conditions`：每条条件一行

每个处理过的 issue（或样本）推出的条件记一行 `{where, from, state}`：

- `where`：改动落在 app 的哪里——`node.where 名`、边；detector 或拓扑层面的改动写 node 名；没进 app 的候选条件写拟用的名字。
- `from`：这个 issue **各处的反馈编号**（摘要里每一处行尾括号里的 `f-…`；由样本推出的写样本编号 `s-…`），不是 issue 标题上的那个名字。写成 issue 名不报错，但下一轮摘要里这个 issue 会显示「还没有条件」，等于没记。
- `state`：以下面六个词之一开头，后面跟日期和一句理由。整句用双引号括起来（里面有冒号、逗号时不括会把这一行写坏）。

  | 开头词 | 意思 | 条件在不在 app 里 |
  |---|---|---|
  | `from_definition` | 照用户定义里已有的话改的 | 在 |
  | `unmeasured` | 用户同意新加的条件，还没量；写明用户哪天同意 | 在 |
  | `declined` | 用户说不加 | 不在 |
  | `for_tuning` | 条件已有，只差门槛，留给调参 | 在 |
  | `not_worth` | 量过，不值得加 | 不在 |
  | `pending` | 两轮之间用户定下、待下一轮实施（[between-rounds.md](between-rounds.md)）；这一轮实施了就把开头词改成现在的去向，接着写「第 N 轮实施」 | 不在 |

  例：`- {where: node_a.where_a, from: [f-xx-1, f-xx-2], state: "unmeasured YYYY-MM-DD 用户同意新加"}`

连条件都翻不出来的（纯「当天看不出」）不记行，只挂标签，理由已在改版报告里。

出局核对（[checklist.md](checklist.md)「出局核对」）里用户选了 invalidation 或 setback 的，也记一行：`where` 写那条 where（detector 的截断写 node 名加一个自起的短名，如 `plateau.fall_back_end`，同一 node 的几处截断各写各的），`from` 写空数组 `[]`（这一处是你查出来的，没有反馈编号；空数组合法），`state` 以 `from_definition` 开头（用户在题里的选择就是他的定义，定为 setback 的也一样），接日期、「出局核对：用户定为 invalidation / setback」和改法。下一轮核对见到这一行就照它办，不再问。选了「先放着」的不记行。

  例：`- {where: node_a.where_b, from: [], state: "from_definition YYYY-MM-DD 出局核对：用户定为 setback；改成只读当天"}`

升级题（[checklist.md](checklist.md)「几轮不兑现要升级」）用户答了的，记在这个 issue 的行里：接在 `from` 含它各处编号的那几行 `state` 后面写「；<日期> 升级题：用户定为接受 / 这一类当天看不出 / 换个译法」，开头词不动；一行都没有（纯「当天看不出」只挂了标签的那种），新起一行：`where` 写这个 issue 点出的 node（几个写第一个，没点写 `none`），`from` 写它各处的编号，`state` 以 `declined` 开头（不再为它加条件），接日期和上面那句——只用于答「接受」「这一类当天看不出」的；答「换个译法」的，新译法照常记一行（它进 app），不另起 `declined` 行。下一轮清单前对「几轮不兑现」时，见到「接受」「这一类当天看不出」就不再问，见到「换个译法」「去图上标」就从那一轮重新数。用户选「我去这几张图上标出差在哪」的，写「；<日期> 升级题：用户选去图上标（<股票 日期、股票 日期>）」；一行都没有时不新起行（他没说不加），下文在改版报告「下一轮要问你的」里。

分不开题（[checklist.md](checklist.md)「出题」）：选「这种可以买」的，照「不加，这种可以买」记一行 `declined`、各处挂 `accepted`；选「我去这几张图上标出差在哪」或「先放着」的不记行，各处挂 `unhandled`，前者的下文在改版报告「下一轮要问你的」里。

  例：`- {where: node_b, from: [f-xx-3, f-xx-4], state: "declined YYYY-MM-DD 升级题：用户定为这一类当天看不出"}`

切法题（[checklist.md](checklist.md)「先怀疑切法」）用户选了「改切法」或「现在的切法对」的，同样记一行：`where` 写切出那一段的 node 名加短名 `cut`（如 `plateau.cut`），`from` 写引出它的反馈编号（全由样本引出时写 `[]`），`state` 以 `from_definition` 开头，接日期、「切法题：用户定为改切法 / 现在的切法对」和涉及的那几次形状（股票 + 日期）。和出局核对不同，这一行不免问：同一次形状上又出现新的、不同的较劲时照样再问。选了「先放着」的不记行。

## `tags`：还红着的每一处一个原因标签

按**改完之后**的状态：各处现在的状态 = 摘要里那一处的状态，改版报告 ① 逐条列出「变了」的以报告为准。只给用户自己挑的反馈挂（摘要 issue 一节里的那些编号）。

- 还在买（`matched`）的每一处反馈都要有标签；还没评（`unjudged`，浅黄）的不挂，原来挂着的去掉（`redefined` 除外）：它等的是用户的判断，不是你的原因；基准 node 对不上的看你在报告里怎么交代的——交代为「改好了」的不挂，交代为「认法变了」、同一次形状挪了位置还在买的挂 `unhandled`，毛病还在不在由用户逐天定，不由你判；在买的那几天他都说了「不算」的，按改好了交代、去掉标签。标签取值：

  | 标签 | 用在 |
  |---|---|
  | `for_tuning` | 条件已有，只差门槛 |
  | `not_worth` | 量过不值得加 |
  | `hindsight` | 当天看不出（事后才看得出） |
  | `accepted` | 用户说过这种可以买 |
  | `redefined` | 用户改过定义，这条不再作数（挂了它的不再算红） |
  | `unhandled` | 还没处理，含用户选了「先放着」的、这一版改了但还在买的 |

- 已经不买的处去掉它的标签（`redefined` 除外：它说的是定义，不随 app 变）。

## `verdicts`：用户的逐天判断

用户对某条反馈逐天说的「还算」「不算」：按反馈编号、按天记。`upheld` 是「还算」（这天 app 在买，就还算这条的错，页面朱红），`cleared` 是「不算」（这天不计）。

- **只记用户的话**：逐天题里他选的（SKILL.md 第 4 步，当场记），或两轮之间他在对话里直接说的（[between-rounds.md](between-rounds.md)）。你不凭自己译出的条件替他记「不算」，也不替他记「还算」。
- **他自己的正样本日记「不算」**：还没评的日子正好是他在这只股票上放了正样本的那一天（[checklist.md](checklist.md)「他自己的正样本日」，只认样本日当天），记进 `cleared`，并在 `conditions` 里这条反馈的那一行接着写「；<日期> 你的正样本 <样本编号> 在这天，记不算」（一行都没有时照 between-rounds.md「逐天判断」第 3 条新起一行 `declined`）。这只正样本后来被删掉或挪了日子（改版报告「删掉、挪走的正样本」那一段），就把那一天从 `cleared` 里撤掉，在同一行接着写「；<日期> 正样本 <编号> 删了 / 挪走了，撤回不算」，那天回到还没评。他选 note 按哪个 node、哪个量来读，也不是逐天判断：哪天记 `upheld`、哪天记 `cleared` 要他另说，不从他选的那种理解推出来。「先放着」不记。
- **每一天都要找得到他的原话**：这里只存日期。逐天题的答案写在 `.plan.md` 和改版报告「这一版按清单做了什么」里；两轮之间说的，原话记在 `conditions` 里（between-rounds.md 第 3 步）。
- **记下后不随版本变**：下一版那天不买了，记录也留着，以后哪一版又买回那天不再问。他对某一天改了主意，就把那天从一边挪到另一边（同一天不能两边都有），原话照上一条留下。
- **范围里的日子也能记「不算」**：他明说范围里某几天不算这条的错，就把那几天记进 `cleared`（只说「这几天可以买」的，照 between-rounds.md「逐天判断」第 1 条先问清），不删、不缩短反馈——缩短会让原来那几天不再当回归核对。
- **改写反馈不作废**：他改了 note、点出的 node，或挂到别的 issue，以前记的照旧保留；改版报告会请他核对。
- **用途划死**：只决定反馈的颜色和改版报告怎么写；不进 app 的条件、不进门槛量取、不当正样本，也不在处理清单里当「这天该不该买」的论据。

## 写法

只动 `session` 下的 `conditions`、`tags`、`verdicts`；`snapshot` 是第 1 步写的，不改。完整的一段长这样：

```yaml
session:
  snapshot:
    seen: {pc: 171}
    samples: [s-xx-1, s-xx-2]
    at: 'YYYY-MM-DD'
  conditions:
    - {where: node_a.where_a, from: [f-xx-1, f-xx-2], state: "unmeasured YYYY-MM-DD 用户同意新加"}
    - {where: node_a.where_b, from: [f-xx-3], state: "declined YYYY-MM-DD 用户说这种可以买"}
    - {where: node_a.cut, from: [], state: "pending YYYY-MM-DD 两轮之间用户定：「<原话>」；图：<股票 日期>；待下一轮实施；YYYY-MM-DD 已写进定义"}
  tags:
    f-xx-2: for_tuning
    f-xx-3: accepted
  verdicts:
    f-xx-1: {upheld: [YYYY-MM-DD, YYYY-MM-DD], cleared: [YYYY-MM-DD]}
    f-xx-3: {cleared: [YYYY-MM-DD]}
```

- `conditions` 每行恰好 `where`、`from`、`state` 三个键，多一个少一个整段都读不出；`from` 是编号的数组，`state` 是一个字符串。
- **三种笔误会让整份 `mapping.yaml` 读不出**（不只是会话段坏，`compare` 也跟着用不了），引用户原话时最容易犯：
  - `state` 没加引号，里面又有半角冒号——`state` 整句一律用半角双引号括起来；
  - 双引号里又套了半角双引号——引用户原话用「」括，不用 `"`；
  - `tags` 下面的行缩进和别的行没对齐——每行前面的空格数照上面的例子。
- 同一条条件只占一行：动笔前先看现有的行，这一轮已经记过的（中断后接着做时会遇到）只补缺、不重记。
- 上一轮留下的行不删：条件的去向变了（量过了、用户改主意了）就在那一行的 `state` 后面接着写，开头词换成现在的。
- `tags` 的值只能是上表六个词之一。
- `verdicts` 每条反馈下只能有 `upheld`、`cleared` 两个键（可省一个），值是日期的数组，日期写 `YYYY-MM-DD`（加不加引号都行）；同一天不能两边都有。写错了整个会话段读不出，页面上的逐天判断也一起失效。

## 写完核对

```bash
uv run python .claude/skills/annotation-round/scripts/round_state.py <R>
```

`round_state.py <R>` 打印「快照已写进会话段: True」，且「mapping 问题」「会话段问题」都是 None。三样缺一不可：文件被写坏到整份读不出时，「会话段问题」那一格什么也不会报，只有「快照已写进会话段」会变成 False。没过就照输出里的提示修 `mapping.yaml`，再跑一遍。
