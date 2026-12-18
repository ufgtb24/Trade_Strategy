# Glossary Map

本仓库有两个上下文：事件表达框架本身，和它的调试可视化工具。两者说的不是一门语言，所以分开。

## Contexts

- [path2](./path2/GLOSSARY.md)：事件表达框架与走势词汇——把股票走势建模成多级不可变事件，再用 DAG 约束求解出命中。覆盖 `path2/` 与 `path2_apps/`。
- [path2_web](./path2_web/GLOSSARY.md)：调试可视化工具的词汇——事件在图上怎么摆、显示到哪一档、参数怎么试。覆盖 `path2_web/`（FastAPI 后端）与 `path2_web_ui/`（Vue3 前端）。

## Relationships

- **path2 → path2_web**：path2_web 是 path2 的纯投影层，它渲染的对象就是 path2 里的 event / node / hit。读 web 词条时如果碰到核心词，以 `path2/GLOSSARY.md` 那份为准。
- **path2_web 不含走势语义**：界面不知道 bo 和 burst 各是什么，只按 node 分轨、按 where 分列。

## 命名规则

给新东西起名、写词条、写界面固定文字和数据字段时照此执行。

1. **英文名为规范名**，中文作别名跟在词头后面。词性分工固定：名词指东西（pattern、sample、hit、event），动词指动作（annotate、map、recognize、match），过去分词 / 形容词指状态和修饰（annotated、mapped、matched、qualified、positive）。
2. **一个名字只占一格，一格只用一个名字。** 格由维度交叉而成，主表是「谁的、定义还是实物 × 概念层级」：

   | | pattern | feature |
   |---|---|---|
   | 概念（不加修饰） | pattern | feature |
   | 用户的实物（annotate） | sample = annotated pattern | box / 属性 / 引用 / 例图 = annotated feature |
   | app 的定义（map） | dag = mapped pattern | node / where = mapped feature |
   | app 的实物（recognize） | hit = recognized pattern | event = recognized feature |

   同一格里并列的几个名字按「落在哪」分，说的事不同，不能互相顶替：node 是声明里的一个位置，where 是位置上的一条条件；box 是图上的一段日子（这几天有它），引用是用户文字里的一处（这句话提到它），属性是框上的一条（这个框上有 / 没有 / 没看过），例图是特征定义点名的一处（这一处算它 / 不算它）。

3. **组合名 = 修饰词 + 概念。** 阶段修饰词取那一行动作的过去分词；其余修饰词只能取这一格允许的状态词（在该格词条里列出，如 sample 允许 positive / negative、matched / unmatched，event 允许 detected / qualified）。个数不限，顺序固定：越是东西自身、越早定下的属性越靠近名词，即「比较结果 + 判断 + 阶段 + 概念」，如 unmatched positive annotated pattern。短词算作已展开的组合：positive sample = positive annotated pattern。
4. **短词**：要进界面固定文字、数据字段，或在讨论中反复使用的组合，起短词；短词和组合名并存（node / where 与 mapped feature 指同一格）。讨论中遇到还没命名的格子，可直接用组合名，用到第二次就起短词、进词表。
5. **词条定义**：第一行写组合名，再写一句英文定语从句，写明动作的主体和条件（如 unmatched sample = unmatched annotated pattern; a sample that no hit matches）；之后用中文补充条件、容差和容易误读的地方。
6. **词表跟界面走。** 界面上看得到的东西（固定文字、状态值、悬停里的键），词条用界面上的那个词，会话据此从对话找到页面、数据和代码里的同一样东西。界面上没有的概念，先试着用界面上的词说清（如「note 按哪个 node 读」），说不清才另起词条；出局、暂时利空这类判断上的概念照旧收。

## 写词条

`/grill-with-docs` 一谈定术语就当场写入，不攒着。

- **词头多写**：同一概念的各种正当说法（标识符、中文名、口头简称）全列上、`/` 分隔，**第一个是规范词**；其余只为抬高查词命中率而存在，**不规范用户怎么说**。
- **`_Avoid_` 只放不正当的说法**：自造词（where 别叫「定语」）、已退役的名字（`event_id` / `class_id`）、会误读的（FP 别读成 false positive）。它们 grep 一样命中同一词条，所以命中率不受损；正当的同义说法一律进词头，不进 `_Avoid_`。**两个集合不相交**——同一个词不能既在词头又被 `_Avoid_`，这是词条的自检式。写法统一为「被避免的词打头，理由跟后面」。
- **只收会出现在用户与 cc 讨论里的领域概念**：只在某个功能内部用的机制名、字段名、内部标识符（如预置流、引用槽、端点选择器、node_id）写在代码 docstring 里，不进词表——词表里的词会被当成正当用语用在给用户的解释里，内部词进了词表就会漏到对话里。功能废弃时，它专用的词条随代码一起删。
- **并列概念用顿号**：`点事件、span 事件`、`确认型、回顾型`、`detected、qualified、in_hit` 是一个词条里讲一组不同的东西，「取第一个」不适用。

## 不在本 map 内

`BreakoutStrategy/` 是 path2 的前身突破选股流水线、日常不动，它的词汇（factor / trial / 模板组合）不属于以上任何上下文；代码地图见 `.claude/breakout_strategy_map.md`。
