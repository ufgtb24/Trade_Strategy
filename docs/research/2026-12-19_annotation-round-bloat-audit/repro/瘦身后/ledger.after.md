# 记账

第 4 步记账时读；两轮之间记他说的话、开轮先补记没记的话时也照它。账本是 `path2_apps/<app>/mapping.yaml` 顶层的 `session`，随 app 进 git。页面读它给反馈挂原因标签、按他说的逐天判断定颜色；下一轮读它知道他现在怎么说、skill 现在怎么译。

账本每处每件事只留一个现在的值：他改了口，旧话从账本里拿掉，不往后追加。被换掉的旧值不留在账本里：要找回，去 git 里账本提交过的版本、标注的批次、每轮开头存下的 `<R>.mapping-before.yaml`。只在他说「这条不对、改回去」时去找。

## 只经 ledger.py 读写

```bash
uv run python .claude/skills/annotation-round/scripts/ledger.py <P> <子命令> ...
```

各子命令的参数见 `ledger.py <P> <子命令> --help`。你只给内容（哪一处、什么值、他的原话、他说的时刻）；格式、次序、校验由它做，写后读回核对，过不了就不落盘。

- 打印写了什么、盖掉了什么：记好了。说「已经是这个值、没改」的，也算记好了（中断后重记时会遇到）。
- 「没写：<原因>」：文件一个字没动。照原因改输入重跑。
- 读：`show` 列出账本里现在的每一样；他说的每一处同时和页面上的作答取晚的，标出取的是对话里的还是页面上的。

### 手修：脚本无从下手时

只有这几种情况手改 `mapping.yaml`，只改到脚本下得了手为止，不顺手改内容：手改账本最容易把他的话、你的记录改坏，又没有脚本的读回核对兜着（他 2026-11-18 定的唯一例外）。

- 读不出：改到读得出；
- 会话段不是文件最后一个顶层键：把整个 `session` 段原样挪到文件末尾；
- 会话段里有注释：脚本每次整段重写会话段，注释会丢，挪到会话段外面。

改完重跑原来那条命令；是开头判断让修的，重跑开头判断，结论不再是「先修」才往下：没重跑就往下走，修坏的地方要到下一次写账本才暴露。

## 两半：skill 的和他说的分开存

账本分两半：`by_session`（会话定的）下是你自己的东西（条件怎么译、读法、你判的逐天、原因标签），`user` 下是他在对话里说、由你记下的（只管一处的值、待办）。你的推断不记进 `user`，他的话不记进 `by_session`。他说「这个 pattern 该怎样」的话不进账本，只住在定义里（[between-rounds.md](between-rounds.md) 第 4、5 节）。

## 他说的：一处的值

每处每件事一个现在的值，带他的原话、记到秒：

```bash
uv run python .claude/skills/annotation-round/scripts/ledger.py <P> say <种类> <对象…> --value <值> --quote "<他的原话>" [--at <他说的时刻>]
    # 种类是 days、sample 时另给凭据：--transcript <对话记录>（他说这句原话的那条消息在里面，点名了这几天）；他是在会话里答页面上那道题的，再加 --question <题号>（days 是问这一天的逐天题、sample 是贴着这一天的该不该买题或 granularity 题；消息就不必写日子）
```

| 他说的 | 种类与对象 | 值 |
|---|---|---|
| 某几天算不算这条反馈的错 | `days <反馈编号> <日期>…`（几天同一个值，一次记；带凭据，见下面「某几天算不算」） | `upheld`（还算）/ `cleared`（不算） |
| 某处切到哪（他不愿去页面上拨的） | `cut <股票> <node> <日期>`（日期是那一段里的某一天） | `<起>~<止>`，可只写一头 |
| 某条反馈（的某一行）说的是哪段 | `segment <反馈编号>[/<行号>]` | node 名 |
| 某条反馈还作不作数 | `counts <反馈编号>` | `no`（不再作数）/ `yes`（还作数，撤回） |
| 某条反馈的升级题怎么答 | `escalation <反馈编号>…`（每条反馈一个现在的答法；题问的是一组的，他答一次就把组里每条反馈都写上，一次记） | `accept` / `hindsight` / `retranslate` / `mark`（去图上标，另给 `--charts`） |
| 对整天下的判断（「这天就该买」「这天整个不该买」，[sentence-landing.md](sentence-landing.md) 第 6 节） | `sample <股票> <日期>…`（几天同一个值，一次记；带凭据，同「某几天算不算」） | `pos`（这天就该买）/ `neg`（这天整个不该买） |
| 在会话里答页面上还摆着的某道题 | `answer <题号>` | 那道题的选项（该不该买的题：`yes` / `no` / `drop` / `later`，答 `no` 另给 `--scope point\|family`、`--other`；选择题：他选的选项键 `a` / `b` / `c`，或 `drop` / `later`；逐天题只收 `drop` / `later`，他说这天还算 / 不算记成 `days`、`--question` 给这道题） |

- **原话照抄**：`--quote` 是他这句话的原字，不改写、不概括；他附了截图的，先一句话说从截图读成哪只、哪几天。
- **时刻是他说的时刻**：`--at` 缺省是现在；开轮补记两轮之间说的话，给他说那句话的时刻（UTC，到秒，取对话记录里那条消息的时间）。同一处按他说的时刻取晚的：页面上的作答、账本里已记的那句比这句晚，就仍以它为准，这句不盖它。
- **当场告诉他盖掉了什么**：打印里写着换掉了账本里哪个、盖掉了页面上哪个，或「页面上的更晚，现在仍以页面为准」。照它一句话告诉他（「这句我记成盖掉了你 11-17 说的 X」「你在页面上 12-14 点的『不是』比这句晚，以页面为准」），他说不对就改回。
- **某几天算不算只记他对这几天说的**：他答的那道题问的就是这几天，或他的原话点到这几天（原话里的「这两天」指他那条消息里点名的日子，也算点到）。他对读法或别的事的回答推不出对某几天的判断，那是你判的（下面「你判的逐天」）。`say days` 照这条核凭据：`--transcript` 里他打的字要逐字找得到 `--quote`；给了 `--question` 的，那道题要问的就是这一天，没给的，含原话的那条消息要写出每一天（`05-08`、`5/8`、`5月8日` 都认，`05-08→05-12` 这样的范围认里面每一天）；他在选择框里点的选项不算他的消息。拒写时打印的就是缺哪样：别换凭据硬记，那是你判的，照「你判的逐天」记。记他说的某天时，同一天你判的那条一并拿掉：他亲口判的为准（命令把它挪到一边留着，交还时数得出他改了你判的哪几天）。
- **还作不作数只记他的原话**：先问他、他说了才记（他 2026-11-18 定），`--quote` 必给。他改主意撤回就记 `yes`（或 `unsay` 拿掉），挂着的 `redefined` 一并拿掉，这条反馈照旧算红。原因标签挂 `redefined` 要他现在说着 `no`；读的时候也只认现在的：他没说着 `no`，标签单挂着不作数。
- **记错了要改回**：`unsay <种类> <对象…>` 拿掉那一处。

## 他说的：待办

他定的做法里，放不进定义、也不是某一处的值的（下一轮直接做什么、先放着、某处先别改等下一轮问）记成待办：

```bash
uv run python .claude/skills/annotation-round/scripts/ledger.py <P> todo add --what "<做什么，你的话>" --quote "<他的原话>" --when <什么时候做> [--at <他说的时刻>] [--question <题号>] [--feedback <反馈编号>…] [--single-task cut]
uv run python .claude/skills/annotation-round/scripts/ledger.py <P> todo rm <编号>
```

- `--when`：`next`（下一轮开头做）/ `"round <YYYY-MM-DD-n>"`（那一轮做）/ `"after <等哪件事做完>"`（如派发口径那题等改切法做完）。没有「以后再说」：说不出什么时候做的，问他。
- 他在页面上（或对话里）答「先放着」：记一条待办，`--quote` 是他附的那句（没附就写「先放着」），`--when` 照那道题等的事写，`--question` 写那道题；管的是某几条反馈的，`--feedback` 写上——交还前的检查按这两项认「先放着的进了待办」「这条反馈有待办」。
- 他在切法题里选了改切法：记一条待办、带 `--single-task cut`，`--question` 写那道切法题。下一轮的开头判断照它定「新开一轮只做这件事」（[other-rounds.md](other-rounds.md)）。他的切法本身存在页面上的切法记录里，不抄进待办。
- 做完了，或他改了主意，`todo rm` 拿掉；交还时说这一轮做了哪几条。

## 你自己的

### 条件

app 里每条条件一个现在的值，记你怎么把它译出来：

```bash
uv run python .claude/skills/annotation-round/scripts/ledger.py <P> cond <where> [--from ID…] [--reads-pattern "<pattern 定义原句>"]… \
    [--reads-feature <特征> --item "有一种就算 1" --use block|require]… [--segment NODE…] [--lines <记录编号>/<行号>…] \
    [--sources <特征>…] [--cuts <切法记录编号>…] [--threshold <门槛> [--by <样本编号>…]] [--why "<一句理由>"] [--round <R>]
```

- `where`：改动落在 app 的哪里（`node.where 名`、`node`、`<node>.cut`）。条件只记 app 里现在有的；还没进 app 的候选不记成条件，要下一轮做的进待办。
- `--from`：这条条件由哪几条反馈、样本推出（各处的编号 `f-…` / `s-…`，不是 issue 名：写成 issue 名，下一轮读不出哪几处反馈已经有条件管着，等于没记）。
- 读定义的哪一句：照 pattern 定义的哪句写的，`--reads-pattern` 抄那句原文；照特征定义里的哪一条写的，`--reads-feature` 加 `--item`（段加编号，引口径再加「/ 口径 n」）、`--use`（`block` 这一条成立就不买，`require` 这一条成立才买）。几条就给几次，`--reads-feature`、`--item`、`--use` 按次序配对。特征、条目要在现在的定义里找得到；找不到的，先照 between-rounds.md 把那一条写进定义再记。账本连同那一条现在的字记一个指纹。
- **要重译**：条件出自的那句话后来变了——pattern 定义里那句改了或删了、特征定义里那一条的字改了或删了、读法那一行的字改了——摘要「要重译」一节逐条列出。照现在的字重译：app 跟着改的照常改，再用 `cond <where>`（或 `reading`）照现在的字重记一遍，这一条就不再列；那句删了、条件不该再有的，从 app 里去掉、`cond <where> --remove`。
- `--segment`、`--lines`：条件读哪个 node 的段、从他哪几行推出（行号从 1 起）。条件读整个复合事件（`path2/GLOSSARY.md:62`）上的字段时一定要记：读的是哪一段只有这一项说得出。
- `--sources`：这条条件出自哪几个特征；`--cuts`：对着哪几份切法记录。
- `--threshold`、`--by`：门槛和由哪几个样本定。怎么取照红线 7。
- 给了的项换掉那一项，没给的照旧；要从头记加 `--replace`。条件从 app 里去掉了，`cond <where> --remove`。轮次里记账时给 `--round <R>`，按定格时的标注核特征、切法记录和行。

### 读法

他原话的一行有几种读法时，你取最贴字面的那种，记在那一行上（[reading-feedback.md](reading-feedback.md) 第 4 节）；只当理由、不译成条件的半句同样记一笔：

```bash
uv run python .claude/skills/annotation-round/scripts/ledger.py <P> reading <记录编号>/<行号> --text "<你取的读法>" [--round <R>]
```

每行一个现在的读法，再记就换掉旧的。账本只记行号和那一行字的指纹，不抄原话；他后来改了那一行的字，指纹对不上，照现在的字重读、重记。读法是你的话，不记成他说的。

### 你判的逐天

同一次形状上新挪出来的买点日，你拿他标的那天比着判这天还带不带他说的毛病：派判读 agent、用 `days.py apply` 照它交回的记（[agents.md](agents.md) 逐天判读那段），不手记。下面两条只在那段说的拿掉某天时用：

```bash
uv run python .claude/skills/annotation-round/scripts/ledger.py <P> judge <反馈编号> <日期>… --value upheld|cleared [--why "<一句>"]
uv run python .claude/skills/annotation-round/scripts/ledger.py <P> unjudge <反馈编号> <日期>…
```

### 原因标签

这一轮改完还在买的反馈，各挂一个原因标签，页面上他看得见为什么还红着（他 2026-11-09 定）。按改完之后的状态挂：

```bash
uv run python .claude/skills/annotation-round/scripts/ledger.py <P> tag <反馈编号> <标签>
uv run python .claude/skills/annotation-round/scripts/ledger.py <P> untag <反馈编号>
```

| 标签 | 用在 |
|---|---|
| `for_tuning` | 条件已有，只差门槛 |
| `not_worth` | 量过不值得加 |
| `hindsight` | 当天看不出（事后才看得出） |
| `accepted` | 他说过这种可以买 |
| `redefined` | 他说这条不再作数（挂了它的不再算红；要他现在说着 `counts` 为 `no`，他撤回了就不作数） |
| `unhandled` | 还没处理，含他选了「先放着」的、这一版改了但还在买的 |

还在买的每一条都挂；不买了的去掉（`redefined` 除外：它说的是这条反馈本身，不随 app 变）。

### node 改名

改 app 时改了 node 名（writing-app.md 第 3 节第 8 条），账本里引旧名的地方一并换成新名，不留改名链：

```bash
uv run python .claude/skills/annotation-round/scripts/ledger.py <P> rename <旧名> <新名>
```

旧名还在 app 里的不是改名（是拆分或另起一个），命令拒写，照 line-heads.md 第 13 节按日期判、判不出再问。

标注里存的仍是旧名，不改；怎么读见 line-heads.md 第 13 节。

## 定格

定格脚本自己写快照。续跑补写快照、还没有 app 那一轮建好 app 之后，从 round 文件写：`ledger.py <P> snapshot <R>`（原样已经存过的不带 `--save-before`）。
