# 票 19：「原子」扫除的逐处处置

范围照票 19 验收第 1 条：页面源码的固定文字与悬停、`.claude/skills/annotation-round/`、三份现行文档（`.scratch/annotation-path2/spec.md`、`.scratch/annotation-path2/manual.md`、`.scratch/feedback-atom-concept/spec.md`），另对照后端发出去的字符串。扫描脚本 `sweep.py`，结果 `sweep-result.txt`；两样核对结果都在审查修正后的提交上重跑（提交号见 `test-runs.md`「审查修正后」）。

每处四选一：说那样东西 → 特征；说原话里那一处 → 引用；说亲手标的 → 主动引用（存法、共享这几句只有主动引用会触发，用「有主动引用」「标上主动引用」，不写「标了特征」，免得和给框标特征混）；留着并写原因。存储写法 `{atom}`、`prior: "atom"` 是内部写法，不改。

## 改了的

### 页面（悬停，中英两版）

| 文件 | 原来 | 现在 |
| --- | --- | --- |
| `path2_web_ui/src/components/FeedbackPanel.vue` `UNPLACED_HINT` | `saving with 行首 or 原子 drops them` / `带着行首或原子存，就会丢掉它们` | `saving with 行首 or 主动引用 drops them` / `带着行首或主动引用存，就会丢掉它们` |
| 同上 `LEAVES_HINT` | `saved with 行首 or 原子 it leaves that issue` / `带着行首或原子存，它就离开那条 issue` | `主动引用` / `带着行首或主动引用存` |
| `path2_web_ui/src/components/SamplePanel.vue` `PROBLEM_TIP.note` | `a line has a 行首 or a 原子` / `有一行挂了行首或标了原子` | `a line has a 行首 or a 主动引用` / `有一行挂了行首或有主动引用` |

测试期望随改：`path2_web_ui/e2e/feedback-lines.spec.ts`、`path2_web_ui/tests/components/FeedbackPanel.spec.ts`。

### 后端发到页面上的一句

`path2_web/annotation/store.py` 共享行不一致的拒收理由（`issue_diverged`，经 `message_bi` 显示在页面上）：`(原子 and exits included)` / `（连同原子、退出）` → `(主动引用 and exits included)` / `（连同主动引用、退出）`。

### 三份文档

逐条新文字见票 19 完成记录「改了的现行文字」。归属：

- `.scratch/annotation-path2/manual.md` ⑤ 作答面板：`issues` 一条、「原子只能整个删」整条、逐处退出、恢复退出的、输入法组字、存法、提示里的筛法、「挑原子 / 挑特征」整条（和上一条「挑一个特征插进去的就是主动引用」矛盾，照现行行为重写）、挑整行、改共享的一行、`cut` 面板、改以前存下的反馈、侧栏收起状态的注。属票 10（⑤ 按特征与引用重写）、09（怎么退怎么恢复）、13（挑特征）漏掉的余项。另改「新版第一次保存先在一台上做」末句：带引用的合并票 16 已做好，「并不掉」不再成立。
- `.scratch/annotation-path2/spec.md`：1.11「评多大」「怎么点」与写旧名的虚线框一句（10、09、16 的余项；「怎么点」里引的节名随原子反馈 spec 改成「逐处退出」）；5.5 `selection` 页（10、13）；6.13 记录各条（02 写时原子仍是现行说法，10 上线后没改到）；6.13 作答面板的画线一句（01 写时同上，含「被点名的特征」）与提示、存形状、共享各句；`cut` 面板；侧栏一节的注；6.13 测试里的 e2e 一段（按原子分组、`to text`、`all to text`、对照窗几句照现行 e2e 改写）、会话侧变化求差一句、说明书一段；6.14 第 2 步之后的变化一句。
- `.scratch/feedback-atom-concept/spec.md`：第 1 节编辑器做法、四条不变量、标字一条的末句、退出一条（条目名「原子退回普通文字」改成「逐处退出」）、提示的触发字与排法两处注、画线一句（含「被点名的特征」）、`locate` 的「防」；第 4 节节名与共享一条；第 5 节原话元素、共享校验、变化一句；第 7 节收起状态的注与 `all to text` 的「防」；User Stories 31、32、33；Testing Decisions（分到本票）；验证契约 ED-1、AF-V1、AF-V2、MB-V1、MG-1 的说法（分到本票，判据不变；MB-V1 补「今后由自动匹配承担」）；agent 默认 D5、D6、D11、D26 的说法，D35 加注、D36 与 D41 写「注同 D35」（分到本票的是后三条）。另补两处表外的：第 9 节写入脚本的出处核对补上改名放宽（票 07 留给本票）；「页面上只有给框选特征才建得出新特征」改成原话里标字也建得出（票 10 改了 skill 里同一句，这里没改到）。
- `.claude/skills/annotation-round/`：「原子」只剩下面列的一处；本票只改了 `references/reading-feedback.md` 一个词表行号。

## 留下的（逐类写原因）

| 位置 | 原因 |
| --- | --- |
| `AnnotationNotices.vue:62` `{{ ann.lastToText.record.atom }}` | 显示的是用户标的字（数据），不是固定文字；`atom` 是内部字段名 |
| `annotation-path2/spec.md` 1065、1070、1071、1074、1076、1080～1084、1088、1089 的「原子反馈 spec」「原子反馈实施问题」 | 文档名：`.scratch/feedback-atom-concept/spec.md` 的标题与它的实施目录，按名引用 |
| `feedback-atom-concept/spec.md:1` 标题 | 文档名，各处按「原子反馈 spec」引用它 |
| 同上 :43（Solution 9）、:121（Story 73）、:401、:407、:415、:430、:431、:434、:470（Testing 7 标准化脚本） | 第 16 节旧反馈标准化：已做完的一次性动作的记录（spec「上线时同步改」：第 16 节不改，只在节首加注，:401 就是那句注） |
| 同上 :191（第 4 节）、:635（D12）「没有原子库」 | 退役说明：明说这样东西已不存在 |
| 同上 :246「要等原子反馈新编辑器的一律不等」 | 引的是票 04 的原话，「原子反馈」是文档名 |
| 同上 :388、:389（第 14 节头两行） | 动到用户东西的记录：388 是上一份 spec 上线时的那一步，389 是票 12 照 spec 加的「再换成按特征分组」，都在说分组依据从什么换成什么 |
| 同上 :477 票名「原子反馈做不做、第一批多大」「原话里嵌原子」 | 已关的决定票的票名 |
| 同上 :521～526 AF-V6、:560～567 AF-A1、AF-A2 | spec「上线时同步改」：原契约不动（家是已交付的实施票），由 `FU-V9`、`FU-V10` 接着记 |
| 同上 :647（D24）「按原子写的 `atom:`、`atom-group:` 旧写法……不再收」 | 退役说明：说旧写法被拒收 |
| 同上 :656（D33）「原子复用观察期三轮」 | 是 `AF-A1` 的观察期参数，`AF-A1` 原契约不动（spec「上线时同步改」），这里跟着它不改；分给票 05 的只是 D33 里「嵌套」那一句 |
| 同上 :657（D34）「原子反馈研究」 | 研究文档名 |
| 同上 :658、:659、:664（D35、D36、D41 正文） | spec：标准化当时的做法，不改，只加注；D35 的注里「特征名不标成原子」是 spec 要求写明的那条已不存在的限制，D36、D41 写「注同 D35」 |
| 同上 :678、:682、:694、:697、:703（「上线时同步改」） | 上一份 spec 上线时的同步改清单，:682 是抄的旧词条；已做完的记录 |
| 同上 :721（Out of Scope 括注） | 票 15 写的经过说明（「原在这里……现在走特征改名与特征合并」） |
| `.claude/skills/annotation-round/references/checklist.md:291` | 退役说明：按原子写的旧编号不再收 |
| 后端 `ledger.py:1207`、`plan_marks.py:114` | 退役说明：拒收按原子写的旧写法时告诉会话新写法 |
| 后端 `store.py:1347`、`:1364`、`:1368`、`:1421` | 存储格式校验句，说的是存储元素 `{atom}` 的写法（和 `store.py` 模块说明同一叫法），只在写入不合格式时出现，页面照协议写不会触发 |

不在验收范围、照票面不动的：代码注释与 docstring 里的「原子」（例如 `LinesEditor.vue` 的 CSS 注释、各模块说明）；内部标识符 `AtomPeek`、`atomToText`、`atomLocate`、`ATOM_*`、`ToTextRecord.atom`、testid `peek-body-atom`、`data-target="atom"` 等（票 10、12、14、15、16 的完成记录写「名字的扫除在 19」，和票 19 的「不重命名代码里的内部标识符」冲突，照票面）。代码注释和测试名里引用的旧节名「标原子」「原子退回普通文字」随文档改名后对不上原子反馈 spec 的新节名，同在不改之列。

## 词表行号

`glossary_refs.py` 核对：三份文档、skill、`.scratch/feature-unification/spec.md`、`GLOSSARY-MAP.md` 与两份词表里的 92 处，改后 91 处落在对的词头上，1 处落在词条正文（见下）。改的这些是本 effort 之前就漂了的（`path2/GLOSSARY.md` 在本 effort 里一直是 221 行；后加的 `dag / mapped pattern`、`reference node` 等词条把后面的词条往后推了）：

| 文件:行 | 原来 → 现在 | 词条 |
| --- | --- | --- |
| `manual.md:43`、`:44` | `path2/GLOSSARY.md:152` → `:158` | sample（judgment 在它里面） |
| `manual.md:45` | `:157` → `:163` | positive sample |
| `manual.md:46` | `:162` → `:168` | negative sample |
| `manual.md:47` | `:167` → `:173` | sample date |
| `manual.md:48` | `:171` → `:177` | member box |
| `manual.md:49` | `:175` → `:181` | unsorted |
| `manual.md:50` | `:144` → `:145` | mapping |
| `manual.md:55` | `:183` → `:189` | match |
| `annotation-path2/spec.md:58`～`:60` | `:152`、`:157`、`:162`、`:171`、`:167` → `:158`、`:163`、`:168`、`:177`、`:173` | sample、正样本、负样本、成员框、样本日 |
| `annotation-path2/spec.md:63` | `:175` → `:181` | unsorted |
| `annotation-path2/spec.md:66` | `path2_web/GLOSSARY.md:66`、`:81`、`:85` → `:73`、`:101`、`:105` | off_pattern、review、known |
| `annotation-path2/spec.md:68` | `path2/GLOSSARY.md:179` → `:185` | tracked |
| `annotation-path2/spec.md:72` | `:144` → `:145` | mapping |
| `annotation-path2/spec.md:1030` | `path2_web/GLOSSARY.md:71` → `:78` | feedback |
| `feedback-atom-concept/spec.md:9` | `path2/GLOSSARY.md:207`、`:212`、`:217` → `:208`、`:213`、`:218` | 市场行为、都要有……、例图 |
| `feedback-atom-concept/spec.md:231` | `:176` → `:177` | member box |
| `feedback-atom-concept/spec.md:238` | `:212`、`:217` → `:213`、`:218` | 同上 |
| `.claude/skills/annotation-round/references/reading-feedback.md:58` | `:146` → `:145` | mapping（原来落在正文行） |

留下的 1 处：`feedback-atom-concept/spec.md:688` 指 `path2/GLOSSARY.md:34`，是上一份 spec「上线时同步改」清单里要改的那句正文所在行（派发词条第二行），已做完的记录，不动。

词头数（`glossary-headword-count.txt`）：`path2/GLOSSARY.md` 55、`path2_web/GLOSSARY.md` 32，和 spec 写的一致。
