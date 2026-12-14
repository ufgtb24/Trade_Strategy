# 照标注写 app：声明层的契约与陷阱

改 app 时读（SKILL.md「改 app」）；第 11 节每轮改 app 都要过一遍，没有要改的地方也过。这里只写「看代码也不容易看出来」的东西：考题怎么批、分工、契约、会静默出错的写法。每条后面括号里的字母是它防的那类错，见 SKILL.md「防的错」。

**红线：具体数值、现有的 node / 边 / where、字段名，一律现场读代码**——`path2_apps/<app>/dag_spec.py`（开头的说明里有拓扑和「用户的词 → where」对照表）、`params.py`、`params.yaml`、detector 所在的文件。本文件不含任何快照；别的文档、注释里抄着的数值和结构也不作数。样板 app 是 `path2_apps/new_step/`（照标注做出来的第一个 app），新建时对着它读。（D、M）

## 1. 从标注到声明

- **用户框过的例子就是考题**：正样本那天 app 必须买得到，它收的每个框对应的那一块 app 必须认得出。写完照第 2 节的判法逐张核对（`look.py` 看样本日前后几天），不凭「逻辑上应该认得出」。（D、M）
- **用户的词怎么落**（M）：

  | 用户说的 | 落成 |
  |---|---|
  | 一段有起止的东西（框），或框里套的子框 | 一个 node；套在里面的是它的子段（见第 5 节「子结构 node」） |
  | 这一段自己的性质（「放量」「波动小」），框上的属性 | 这个 node 上的一条 where，读事件上算好的字段 |
  | 两段之间的先后、间隔、包含 | 一条边 |
  | 「不能有 X」 | 反过来写的 where，或否定边 |
  | 一串同类的东西当整体看（「连着几次突破」） | 一个宽事件 node（内部带成员），不要写成重复的 node 或循环 |
  | 现成的 detector 认不出的形状 | 新 detector：转 `write-detector`（见 SKILL.md「转给别的 skill」） |

- **where 用用户的词命名**（英文短标识符），并在 `dag_spec.py` 开头的对照表里写一行「用户的词 → where 名：读哪个字段」；同时在 `mapping.yaml` 的 `notes` 里给这条 where 写上用户定义里的原话。用户在页面上看到的就是这个名字和这句话。（N）
- **用户不区分 node 和 where，也不定门槛**：这类选择不拿去问用户。门槛的初值——照标注做的条件，从正样本量出来、留余量；由 issue 推出的条件，按用户那句话的字面意思取，不按被挑刺那几天的实测值取。都在 `params.yaml` 里标「待验证」。（F、L）
- **零手搓编排**：业务约束一律落成 node / 边 / where 的声明，app 里不写循环、不自己拼命中。声明表达不了，说明要新 detector 或新字段，不在 app 里绕。（M）
- **带形状偏见的名字和门槛只能留在 app 包里**。只为这一个走势服务的 detector 写在 app 包内（如 `path2_apps/new_step/plateau.py`）；`path2/atoms/` 是公共的，改它之前先问用户，并照 `write-detector` 的回归规定做。（M、C）

## 2. 考题怎么批（M）

页面按下面的判法给结论，app 要照着它设计。容差的数值在 `path2_web/annotation/match.py`，现场读。

- **样本**：只看买点日和样本日。正样本——样本日前后几根 K 线之内有买点日就算买到；负样本同理（容差更小），有就算买错。买点日 = `eval_meta` 声明的买点 node 的事件所占的每一根。所以买点 node 的事件要落在用户放样本的那种日子上，而不是提前或滞后一截。
- **框**：看 `mapping.yaml` 的 `features` 把这个特征对到哪个 node，再看**框终点那天**这个 node 有没有「跨度盖住那天、到那天已经确认」的事件；框的起点不看。那天一个都没有，页面上这个框就是 `missing`。
  - 所以「特征对到哪个 node」决定它的框去和谁比：对到的 node 要在用户画完框的那种日子上有事件在场。一个每天产一个「截到当天」实例的复合事件（`path2/GLOSSARY.md:62`）天然满足；只在形态走完之后才产一次的事件，框画在途中时就对不上。
  - 框里套的子框对子段：子段终点落在子框终点前后几根之内算对上。
- **属性**（框上的是 / 否）是特征，但没有自己的框：把它对到带那条 where 的 node，where 的名字在 `notes` 里写上用户的原话。
- 一个特征只能对一个 node，几个特征可以对同一个 node；`features` 的键是特征编号（摘要里每个特征带着），不是特征名。没写进 `features` 的特征，它的框轨在页面上一直挂 `unmapped`。

反馈「还在不在买」的判法在 `path2_web/annotation/match.py`，现场读。（D）

## 3. 由 issue 加一条条件

1. **只能用当天及以前看得到的东西。** 用户写反馈时整张图都看得见，note 里常带后来的走势（「第二天就跌了」）。where 读的是事件上的字段，字段由 detector 用事件确认那根及以前的 K 线算出；note 里靠后来走势的那部分做不成条件，去处写「当天看不出」。（H）
2. **先看事件上现成有什么**：

   ```bash
   uv run python .claude/skills/annotation-round/scripts/look.py <app> <股票> <起> <止> --fields
   ```

   它列出这几天每个事件及其子段的全部标量字段和实测值。带 `--fields` 时日期范围取两三天就够：每个事件要占好几行，给一个月的范围会出几百行。现成字段够用就只加一条 where；不够就要给事件加字段，转 `write-detector`。（M）
3. **一句 note 里的每层理由都要有去处**（什么算去处、多行 note 怎么逐行标，见 [reading-feedback.md](reading-feedback.md) 第 1 节）。「阶跃阶段涨幅过大，机构已经派发获利」是两层：涨幅、派发。每层落一个去处——翻成条件、归「当天看不出」、或出题问。几层都当天看不出时可以一起归一条，不必拆开。量取哪个，照这层理由讲的道理定（讲冲高回落、上方有人被套，读的是价位），不照定义里碰巧找得到出处的那个词定。（B、E）
4. **条件判的那一段，就是用户指的那一段。**（E）
   - 反馈点了 node 的，翻出的条件读那个 node 自己的量。例（new_step f-pc-92，2026-11-17 用户定）：点在 step 上的「相对成交量不够大」，读阶跃本身相对旧平台的放量，不读新平台的量。
   - 一行一行写的反馈，判的是这一行行首给的那段：挂的 node（拨过的头按他的）、现象时段，读法见 [line-heads.md](line-heads.md)。读的不是这一行挂的 node、或读整个复合事件上字段的，记账时用 `cond <where> --segment … --lines …` 写明读哪一段（[ledger.md](ledger.md)「条件」）。切法记录不进条件：不写成 where，不拿它的日期定门槛。
   - 用户在对话里说的条件，判他说的那一段。例（new_step，2026-11-17 用户定）：「阶跃冲高有没有越过前高」判阶跃的最高点，不判每天的收盘。这样改成读定型段的，照第 11 节过一遍能不能回来。
   - 换写法时（涨幅换成价格、比平均换成比最大），判的那一段保持不变。
   - 想让条件判别的 node，或改成逐日判断，就出题问。选项挂在他标的图上，按他指的那一段读的选项排第一。定义里恰好有一句话对得上 note 的关键词，不构成换对象的理由。
5. **note 里的词在词表（`path2/GLOSSARY.md`）里有词头、app 里却没有对应的 node / where / detector 时，先拿词表的意思去对用户标的那几处。** 有现成 detector 的，在这几只股票上直接跑一次（一次性的，放 scratchpad，不挂进 app）；没有的，照词条的描述看 K 线。对不上——标的那几处不出现，没标的正样本附近反倒出现——说明用户说的不是词表那个意思：出一道选项题，选项挂在他标的图上，把你的理解排第一（例：「冲高后几天之内跌回去，像 IXHL 07-24 之后那几天（推荐）」「单根放量、收阴、带长上影」「都不是，我来描述」）；并提示一句「这个词要不要改词表」（只提示，不动词表）。（E）
6. **这条条件砍的是整族还是其中几天。** 同一族的 hit（起点相同）共用前面已经定型的段（如同一次阶跃）。读这些段的字段，同族各天的值都一样，条件一加砍掉的是整族；读逐日变化的字段（当天、到当天为止的那一段）才只挡其中几天。`look.py` 的表里一列对同族各行都相同，就是前一种。对照用户标的范围：他标一族说的是整族，标一天或拖一段说的是那几天。砍掉整族、或从某天起砍掉之后各天的写法，还要过第 11 节（能不能回来）。（E、J）
7. **加一条 where 要一起动的地方**（漏一处的后果在括号里）（M）：
   - `dag_spec.py`：node 的 `where` 加一项；开头的对照表加一行；
   - `params.py`：对应 section 的 dataclass 加字段和默认值；`params.yaml`：同一个 section 加同名的键（两处的值要一致，见第 8 节）；
   - 条件作用在子段上、又想让页面上那一段显示它：子结构 node 的 `where` 挂**同一个条件对象**（第 5 节）；
   - 新参数加长了买点当天的回看：`eval_meta` 里算首部缓冲的式子跟着加（第 8 节）；
   - `mapping.yaml` 的 `notes`：`node.where 名: 用户原话`（键指向不存在的 where 时整个 mapping 判为有问题，`compare` 变灰）；
   - `tests/path2_apps/<app>/`：钉住 where 名单、参数个数与默认值、合成 K 线上哪几天买、mapping 的 `features` 的测试会红，照新的声明改，并给新条件补一条「卡在它上面就不买、放开就买」的测试。
8. **不随手改 node 名和 where 名。** `mapping.yaml` 的 `features`、`notes`，会话段 `conditions` 的 `where`，还有用户每条反馈里点出的 node，都按名字指过来；反馈存在用户的标注里，会话改不了。改了 node 名，旧反馈上点的那个 node 就成了「当前 app 已没有的」。非改不可时，同一步把 mapping 里的引用全部改掉，记账时照 [ledger.md](ledger.md)「node 改名」用 `rename` 把账本里引旧名的地方换成新名（行首、切法记录存的仍是旧名），并告诉用户。（M、B、G）

## 4. app 包的骨架（M）

`path2_apps/<app>/` 下的文件，对着 `path2_apps/new_step/` 的同名文件写：

- `dag_spec.py`：
  - `build_pattern(params) -> PatternSpec`：detector 的实例化和 where 的门槛都在这里闭合；
  - `analyze, has_hit, PATTERN_DAG = make_app(default_params=Params.default, build_pattern=build_pattern)`（`path2/stdlib/app.py`，两个参数都只能按名字传）——这三样不手写；
  - `eval_meta(params=None)`（第 8 节）；
  - `from .params import Params, load_params, DEFAULT_YAML_PATH`：**必须在 `dag_spec.py` 里再导出一次**，网页只导入 `<app>.dag_spec` 这个模块，在它上面取这三个名字。
- `params.py`、`params.yaml`（第 8 节）。
- `__init__.py`：导出 `build_pattern, PATTERN_DAG, analyze, has_hit, eval_meta, Params, load_params, DEFAULT_YAML_PATH`。它出错时网页同样找不到这个 app。
- `mapping.yaml`：格式与每个键的含义在 `path2_web/mapping.py` 开头的说明里，照它写。一条特征都还没对上时 `features` 也要写成空映射 `features: {}`；只写键名、后面留空会被判为有问题。

几条容易漏的：

- 网页、mapping、本 skill 的命令都按 `PATTERN_DAG.pattern_id` 认 app，不是按目录名。**目录名和 `pattern_id` 取同一个词**；`pattern_id` 全仓唯一，撞名会悄悄盖掉另一个。
- `pattern_id`、`node_id` 直接显示在页面上，没有另外的显示名字段：起成用户面板上想看到的英文短标签，不用中文、不用 `n1` 这类占位名。
- `PATTERN_DAG` 和不带参数的 `analyze(df)` 用的是 `params.py` 里 dataclass 的默认值，不是 `params.yaml`；网页、定格、`look.py` 都走 `load_params()` 读 yaml。两处的值要一致（测试用的是前者，用户看到的是后者），默认值本身也必须能在导入时构造成功。
- 测试放 `tests/path2_apps/<app>/`，照 `tests/path2_apps/new_step/` 的几个文件写（声明、`eval_meta`、参数、合成 K 线上买得到与买不到、mapping 没问题）。
- 新建的 app 不用自己去重启服务：用户开着的后端随 `.py` 改动自动重启，刷新页面就认得。（O）页面上一直看不到新 app 时，先用开头判断的命令（[resume.md](resume.md)）看它在不在「没注册上的 app」里；不在、页面仍没有，请用户重启一次后端（他在调试模式下开的后端不会自动重启）。

## 5. node（`path2/dag/nodes.py` 的 `NodeSpec`）（M）

**除 `node_id` 和 detector 外，其余参数一律按名字传。** 第三个位置参数是 `event_cls`：`NodeSpec("x", det, (("w", fn),))` 不报错，where 却被悄悄丢掉。

- 有 detector 的 node 只写 `node_id` + detector（+ `where`、`children`）。事件类型由 detector 决定，自己写的 `event_cls` 会被覆盖。
- **where** 是 `(名字, 条件)` 的序列，同一个 node 内名字不重复；各条之间恒为「且」。要「或」就写进一条里（`("a_or_b", W.any(A, B))`），拆成两条就变成「且」。
- **子结构 node**（复合事件里的子段：没有 detector，由父事件带出来）：
  - 父 node 写 `children={"槽名": "子 node_id"}`，子 node 另起一行 `NodeSpec("子 node_id", event_cls=子事件类)`，`event_cls` 必须写；
  - 它不参与求解、不能当边的端点。它上面可以挂 where，但**只影响页面上这一段显示到哪一档**，不决定买不买；要让子段的性质决定买不买，写在父 node 的 where 里（`W.child("槽名", 条件)`）。两处用同一个条件对象，页面显示和实际判定才不会分家（`path2_apps/new_step/dag_spec.py` 就是这么写的）；
  - `children` 的声明要和事件类实际带出的槽一致，对不上在跑的时候报错。某只股票一个事件都没有时查不到，所以要在有事件的股票上跑过才算数。
- **同一个 detector 实例不要给两个 node 用同一条流**：第二个 node 会拿到第一个的事件，身份塌成一个。同一类 detector 要扮两个角色，各造一个实例。
- **点事件要钉在主图价格轴上**（如突破点）写 `render_grid='price'`，事件类须是点事件；其余一律用默认（画在副图）。宽事件写 `'price'` 构造时就报错。
- **只显示、不决定买不买的 node 写 `solve=False`**。哪些 node 参与求解：有 detector、`solve` 为真、不是否定边的 dst，并且（整个 pattern 一条边都没有时）全部都算，（有边时）只算当了边端点的。所以没有边的 pattern 里多加一个只为显示的 node 而不写 `solve=False`，它的每个事件都会自己成为一次命中，取买点时出错。`solve=False` 的 node 也不能当边的端点（跑的时候报错）。一趟产几条流的 detector，每条流都要有一个 node 认领（各写 `produces_stream="流名"`）；只为凑齐认领、不参与判定的那条流，它的 node 同样写 `solve=False`。

## 6. 边（`path2/dag/edges.py`）与 where 的分工（M）

**分工**：只读一个事件自己的字段 → 这个 node 的 where；读两个事件之间的关系 → 边。两者不混写，跨 node 的约束不进 where。

**`min_gap`、`max_gap` 等一律按名字传。** `TemporalEdge("a", "b", 1, 20)` 构造时不报错：两个数字落进了别的字段，间隔仍是不限，跑到有候选的股票才冒出一个看不出原因的 `KeyError`。

| 要表达 | 用 | 留意 |
|---|---|---|
| dst 在 src 之后，间隔在范围内 | `TemporalEdge(src, dst, min_gap=, max_gap=)` | 间隔 = dst 起点 − src 终点，两端都含；`strict=True` 表示「紧跟的下一个」，漏写就是「任意一个」；「下一个」按 dst 的全部候选算，不管它过没过自己的 where |
| src 整个包住 dst | `ContainmentEdge` | dst 的终点也受约束；dst 是很宽的事件时常常过严 |
| src 只包住 dst 的起点 | `StartContainmentEdge` | |
| dst 起于 src 之内、延伸到 src 之后 | `OverlapEdge` | 严格不等，端点重合不算 |
| 两段起止完全相同 | `EqualsEdge` | |
| src 之后的窗口里不许出现 dst | `NegationEdge(src, dst, min_gap=, max_gap=, inner_predicate=)` | dst 不出现在命中里；dst node 上挂的 where 对它不起作用，要筛就用 `inner_predicate`；间隔写反（下限大于上限）不报错，这条边就什么都不拦 |

- **端点指向复合事件内部的某个子事件**：把端点写成 `Child("node_id", "键")`，要求那个事件类实现了 `child("键")`。键写错构造时不报，跑到那里才报。
- **「必须是由这一个触发的」**：只靠间隔不够时（同一簇事件会带出一族起点相同、终点不同的实例），在边上加 `anchor_field="dst 上的字段名"`，要求 dst 的这个字段等于 src 端事件的身份。样例见 `path2_apps/bottom_burst/dag_spec.py`。
- 有边的 pattern 里，参与求解的 node 要连成一片；断成几片时每片各自出命中，取买点会出错。
- **换一条边的端点或类型时，先看原来那条边顺带管着什么。** 一个 `min_gap` 常常同时保证了「后一段在前一段确认之后才开始」；换掉它，这层先后就没人管了，构造期的校验一道都不拦，表现是买点变多、结果好得反常。

## 7. where 的写法（`path2/dag/where.py`，习惯 `from path2.dag import where as W`）（M）

| 写法 | 意思 |
|---|---|
| `W.attr("字段", ">=", 门槛)` | 事件的字段与门槛比；算子只有 `>= > <= < == !=` |
| `W.child("键", 条件)` | 条件作用在复合事件的某个子事件上 |
| `W.children("键", 函数)` | 函数作用在一组子事件上（事件类要实现 `children("键")`） |
| `W.all(...)`、`W.any(...)`、`W.not_(...)` | 且、或、非，可以任意嵌套 |

- **字段为 None 时比较判不满足**，不报错；被 `W.not_` 包着就翻成满足。字段可能为空时想清楚要哪一种。
- **字段名、键名写错构造时不报**，跑到有事件的股票才报。
- 裸函数（`lambda e: ...`）也能当条件，但页面和 `look.py` 上只显示过没过、没有实测值；要看得到实测值就用 `W.*`。

## 8. 参数与 `eval_meta`（M）

- **`params.yaml` 是网页实际用的值**，改完下次跑即生效。`params.py` 定结构：每个有 detector 的 node 一个 section（一个 frozen dataclass，装这个 node 的 detector 构造参数和它的 where 门槛），再由 `class Params(ParamsBase)` 持有各 section。section 的名字和个数由这个 app 自己定。
- 读写方法（`default` / `from_yaml` / `to_dict` / `from_dict`）全部继承 `path2_apps/_params_base.py` 的 `ParamsBase`，不自己重写；yaml 里出现没声明的 section 或字段会报错（防拼错）。
- 同一个值被 detector 和边都用时只写一处（归到定义它的那个 node 的 section），另一处引用它。
- **`eval_meta(params=None)` 必须有**，返回 `{"end_node": 买点 node, "head_buffer_trading_days": 整数}`；缺了或形状不对，网页直接跳过这个 app，没有兜底。
  - `end_node`：买点所在的 node；买点是复合事件里的一个子段时写 `"父 node_id.槽名"`（是槽名，不是子 node 的名字），最多一级。
  - `head_buffer_trading_days`：买点当天最远要回看多少根，**从参数算出来**，不写死；写死的话改了窗口参数后缓冲不够，会悄悄切错窗、少认事件。

## 9. 选 detector（M）

- 现成的先试：公共的在 `path2/atoms/`（每个文件开头的说明写了它认什么、产什么字段），只为某个走势写的在各 app 包里。
- 选之前**现场读它的判据函数**，问两件事：用户框过的那几段，它切得出来吗？什么情况下它一个事件都不产？只凭名字和说明选，常见的结局是标注和 app 对不上。
- 选完在有正样本的股票上跑 `look.py`，看用户框的终点那天这个 node 有没有事件（第 2 节）。认不出时先排除判法的问题（特征对错了 node、框画在事件还没确认的日子），仍认不出再转 `write-detector` 新写。拿一个认得「差不多」的现成 detector 将就，标注和 app 会一直对不上。

## 10. 改完没买点、或该买的没买到（L、M）

先分清是哪一种，再动手：

1. **某个正样本没买到**：对样本日前后几天跑 `look.py`，看「没成买点的候选」那张表卡在哪条 where。表是空的（连候选都没有），或一行里 where 全过却没买，转 `diagnose-event`。不要凭猜放宽门槛；只差门槛的不拧（SKILL.md 红线 7），记账时在那条条件上写明只差门槛、留给调参（`ledger.py cond <where> --why …`，[ledger.md](ledger.md)「条件」）。
2. **改完买点大面积消失**：几条收紧的条件叠在一起，效果是相乘的。逐条单独放开看各自挡掉多少，找出主要的那一条，再决定怎么改。
3. **间隔类的边不满足**：先怀疑锚的位置（锚整段的终点，还是内部某个子事件），再怀疑数值。
4. **窗口边上的买点对不上**：先看 `head_buffer_trading_days` 够不够。

## 11. 能不能回来：invalidation 与 setback（J）

用户的定义、negative sample 的理由、反馈的 note，默认都是 setback（`path2/GLOSSARY.md:203`）：只挡它成立的那几天，同一次之后好转了照样买。invalidation（`path2/GLOSSARY.md:198`）只来自用户明说的「这样就算这次失败」，撑不撑得住照 SKILL.md「改 app」认。所以 app 里每一处**回不来**的写法——对同一个已定型的形状（如同一段阶跃）往后的各天看，一旦不满足、之后各天就都不满足——每轮改 app 时都过一遍：把每一条 where（复合的拆开看各半）和 detector 的每一处截断逐条认，有他的话撑着的留着，其余改成能回来的写法（见本节末「把 setback 写成能回来的」）。不算回不来的：决定这一次有没有开始的截断（开不开段、跳过不够格的段）与坏数据造成的截断；定义原话对形态本身的要求（下面第 2 类）。会话定的上限（往后最多看多少根、一段最长多少根）照 SKILL.md「会话定的数值上限」。

回不来的写法有三类，逐条认：

1. **where 读的量整个就是「从一个固定起点累计到当天」的最大、最小或振幅**（某段以来的最低收盘、从起点到当天的最高与最低之比；除以一个定型的数也一样，窗口含不含当天也一样）：窗口只会变长，这个量只会往一个方向走，一次不满足就永远不满足。拿当天自己的值去和这种累计值比的（当天收盘比以来最高）不算，那个比值每天都能变回来。看字段的说明（detector 文件里事件类的 docstring）里它的窗口从哪起、怎么取。
2. **where 只读已经定型的段**（往后各天读到的都是同一个值）：第一天就定死，之后怎么走都翻不过来。注意「起点相同」不等于「同一个形状」：一段阶跃的几个前缀起点相同，字段各算各的，要按形状看，不按 `look.py` 表里同族各行是否相同看。用户定义里的形态本身（「这一段要够大」「要够平」）这样写是对的，它决定的是这一次算不算这个 pattern，不是算了之后还能不能回来，不归本节；用户说的是「暂时不该买」（「涨得太猛，先别买」），这样写就把 setback 写成了 invalidation。定义原话在「形态本身的要求」和「暂时不该买」之间两可的，出题问一次。反馈 note 说形态本身不够（「阶跃放量不够」）也一样：它不是定义原话，没明说就算失败，默认是 setback；为它新加的条件写成能回来的。
3. **detector 自己的截断**：族尾（跌回某个价位，往后就不再产）、最多往后看多少根，以及切段、坏数据造成的截断。where 名单里看不到，要读 detector 的判据；哪几种不算回不来见本节开头。

能回来的：只读当天的；读最近固定几根的；读到当天为止、但后来的日子能把它拉回来的（中间值、平均值）。

把 setback 写成能回来的：只看最近一段，而不是从起点累计；或者让它随时间解除（如 new_step 2026-11-16 用户按 setback 同意新加的「涨得越猛，要在新平台上站得越久」：读定型段的字段和距起点的根数）。事件上没有现成字段就转 `write-detector`（SKILL.md「转给别的 skill」）。新写一条 where 时同样照这一节：默认写成能回来的。
