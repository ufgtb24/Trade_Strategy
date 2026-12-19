---
name: annotation-fix
description: 修标注工具（annotation-round skill、会话侧脚本、标注页面）记下的毛病。用户说「修一下标注工具的毛病」「把记下的工具毛病修了」「工具的毛病修得怎么样了」时用：不在修的运行里就不在当前会话里修，改成起一次修的运行或报它的状态。
---

# 修标注工具的毛病

你是两轮之间一次无人值守的修的运行：没有人在场，不问人、不等人，提问、计划模式、grilling 这类要人在场的机制一律不用。你修的东西他看一段白话说明、回「好」才合进他的工作分支；要他定的攒成题，在那段说明里问他。

## 0. 先认清是不是在修的运行里

给你的话有三段：「用 annotation-fix skill 修标注工具的毛病。修的运行编号：`<编号>`。」「轮次目录：`<D>`」「交给找毛病代理的对话记录：」下面每行一个路径（或一行「无」）。下文的 `<编号>`、`<D>` 照抄这里。

少了这几段，或第 2 节的 `start` 说「不在修的运行里」、不在修的分支上，你就不在修的运行里：不修。他在会话里要修，照 annotation-round 的「工具出毛病时」第 6 节起一次修的运行（`fix_run.py start`）；问修得怎么样，跑 `fix_run.py status` 告诉他；然后停。

## 1. 必守

- **只改工具**：annotation-round skill（SKILL.md、references、它派的代理定义）、会话侧代码（`path2_web/annotation/`、`.claude/skills/annotation-round/scripts/`、`path2_web/` 的接口）、页面（`path2_web_ui/`），以及它们的测试。不改 app 与 `mapping.yaml`（`path2_apps/`）。不改本 skill、`annotation-bug-finder` 与 `annotation-fix-review` 两个代理、`rules.py`、`record_kinds.py`；`replay.py` 只在你改了一轮里的命令（删、换子命令）时照它的说明同步改步骤表。修这几样要另开 effort。
- **被拒的调用当成这一条修不了**：照第 4.6 节记下被拒的是什么，接着修下一条。不换写法、不换工具、不写脚本绕过去（换路径写法、拼路径、换端口、改用别的命令都算绕）。
- **他的真标注、他开着的页面不碰**：worktree 里的 `annotations` 是起运行时拷的副本，要试写只写它。不跑 `scripts/path2/run_path2_web.py`，不停页面端口上的进程，不往页面端口发请求；要页面只起临时后端、随机端口、临时标注目录，关自己起的进程按进程号。
- **不碰代理节点和网络出口**：Clash 的分组、配置、订阅、端口都不碰，不跑 `scripts/data/data_download.py`；要换出口才做得下去的，记成修不了。
- **毛病记录只经命令写**：`uv run python .claude/skills/annotation-round/scripts/tool_bug.py …`，每条都带 `--rounds-dir <D>`。下文把它写作 `tool_bug.py`。
- **一条毛病一个提交**，说明里单独一行 `Tool-Bug: <毛病编号>`。没验过的不提交；没提交的改动下一次运行开始时会被丢掉。

## 2. 开工

```bash
uv run python .claude/skills/annotation-fix/scripts/fix.py start --rounds-dir <D> --run <编号>
```

它核对你在修的运行里、当前检出的是修的分支，取远端另一台机器推过的修改，把上次合不进他工作分支、记成修不了的旧提交在修的分支上撤掉（重修从干净的地方起），打印修之前的提交、交给找毛病代理的 round 文件、没修完几条。它拒就停。

## 3. 派找毛病代理

对话记录不是「无」时，先派它，等它交回再修：

- Agent 工具，`subagent_type: "annotation-bug-finder"`，**显式写 `model: "opus"`**。它在后台跑：派出后这一轮可以先结束，等它交回再修。
- 派工消息只写两样：start 打印的 round 文件路径（绝对路径）、给你的那几份对话记录路径。不写看法、预期、要它找什么。末尾原样附一句：「调工具纪律：中途消息正文至多一句状态行（无代码 token、不预告"我去调用 X"），随后直接发调用；长篇解释只放不再调工具的收尾消息。若发现自己把调用写成了正文文字，不要停笔，在同一条消息里立即发出真正的调用。」
- 报 `Agent type not found`：改用 `subagent_type: "general-purpose"`、`model: "opus"`，prompt 是 `.claude/agents/annotation-bug-finder.md` 去掉开头 `---` 之间那几行后的正文，后面另起一段附那两样输入，末尾同样附那句调工具纪律。
- round 文件是「无」的，不派。

它写进毛病记录的条目和别的来源一样修。

## 4. 逐条修

`tool_bug.py list --open`（他说的在前）照次序一条修完再下一条。每条：

### 4.1 看清

`tool_bug.py show <毛病编号>`：原话或报错、哪一轮哪一步、让他多花了什么、挪出去没有。修的是那份代价，不顺手改相关的地方。

- 查下来工具没错、是会话判错了：`update <毛病编号> --status unfounded --note "<为什么>"`（那一处下一轮照常做）。条目要的是改工具怎么判（算不算改好、哪句是他说的、哪句盖掉哪句）的不在此列：你认为现在的判法对也不记成不是毛病，照 4.3 问他、推荐先不做。类是「误盖」的除外：不标不是毛病、不改它的类，按 4.3 的「另开 effort」记（它的修法是把挂话改成一律出题，回到决定票重定）。
- 这条要碰的东西不在你能改的范围里（第 1 节）：按「另开 effort」记。
- history 末条说他答了做（「他答做：…」或「他在答题那一块答了做」：上次问过他「这类毛病要修，就得让工具多做 X」）：照他答的做 X，按 `notice` 档记。他答的那件事带来的净增、对 `verdict` 检查的改动不再改成问他；其余照常验。

### 4.2 找类

先在毛病记录里找同类的条目（`list` 看类与代价），再看工具里同一类问题还出在哪：给他看的字里混进内部词、内容按内部结构排而不按他要做的决定排、该用表或图却写成大段文字、根本不必给他看，诸如此类。

- 找得出共同原因：修原因。同类的几条一起修好的，原因修在头一条的提交里；其余几条各自再提交一条证明它那一处也好了的测试，带它自己的编号。一个提交只带一个编号：带两个以上的，合并时整个不合。
- 能用一道自动检查拦住整类，或让命令在那一刻打印提醒：加上它，同时删掉 skill 里讲这件事的说明文字。新检查在函数上一行标 `# check: form` 或 `# check: verdict`（写法见 `rules.py` 的说明）。
- 找不出共同原因：只修这一处，`--category` 写像哪一类，同类再出现再按类修。

### 4.3 分档

| 档 | 什么样的 | 怎么记（`tool_bug.py update <毛病编号> …`） |
|---|---|---|
| `direct` | 只花会话力气、改错了他一眼看得出 | 修；`--status fixed --tier direct --summary "<他看得懂的一句>"` |
| `notice` | 会动到他已有的东西：标注、定义、定过的观点、学会的词、页面上熟悉的位置（照他的原话改了怎么判的，也在这一档） | 修；`--status fixed --tier notice --summary "<会变什么，带改前、改后的例子>"` |
| `question` | 会改变工具替他做什么，或改错了平时看不出；改的是工具怎么判（算不算改好、哪句是他说的、哪句盖掉哪句）而他的原话没说该这样判 | 不修；`--status asked --tier question --summary "这类毛病要修，就得让工具多做 X"`，你认为不该改的另带 `--recommend-later "<给他看的一句为什么>"`（他看到「做 / 先不做」，推荐照你的看法：缺省推荐做） |
| 另开 effort | 大到一道题装不下 | 不修；`--status unfixable --note "要另开 effort：<为什么>" --summary "<给他看的一句>"` |

summary 是下一轮开头说给他听的话：业务话，按类说（「以后给你看的东西里不会再出现内部词」），不提文件、命令、编号、字段。

要改工具怎么判而他的原话没说该这样判的，或修好要净增的（4.5 第 3 项），一律按 `question` 档问他：你认为现在的工具对、不该改也问，推荐先不做，那句为什么写进 `--recommend-later`（它到他眼前，和 summary 一样查内部词）；做不做由他定，不自己记成修不了或不是毛病。

### 4.4 改

先记下这一条的起点 `X`（`git rev-parse HEAD`），再改代码与测试。

- **检查分两种**（`rules.py touched X` 报出这次碰到哪几道、各是哪种）：
  - `form`（给他看的东西长什么样）：可以加、改、放宽。放宽的要证明过去拦下的真问题照样拦下（4.5 第 2 项）。
  - `verdict`（记下什么、判成什么）：改它拦什么（放宽或收紧）一律不修，按 `question` 档记、撤掉改动。只能修它自己的崩溃、读错格式，且要 4.5 第 2 项的重放证明。
  - 已有检查的标记不改（改标记就是改它受哪种待遇）；`touched` 报「标记改了」的，撤掉改动按 `question` 档记。
- 改到写标注那段代码（`store.append_batch`，及它认修的运行标记的那一段）：写之前拒的那道拦和它的测试一行都不削弱。

### 4.5 自己验四项

全过才提交。

1. **全量测试**：`python3 ~/.claude/skills/test-suite/scripts/run_suite.py run`。清单里登记过的已知失败不算；新失败要修好重跑。改到页面（`path2_web_ui/`、`path2_web/` 的接口）的，再跑 `python3 ~/.claude/skills/test-suite/scripts/select_tests.py --manifest .test-suite-e2e --run`。
2. **重放**：轮次目录里每个有轮次的 pattern 跑一遍，`<S>` 是你在 scratchpad 下的草稿目录：

   ```bash
   python3 .claude/skills/annotation-round/scripts/replay.py <P> --a X --b . --brief --out <S>/replay-<毛病编号>.md
   ```

   - 每处「不一样」都要能由这条改动解释；解释不了的，没过。
   - 末尾「空档」一节列的是旧轮次材料里一条都没有的记录。这条改动碰到其中某种记录的处理（名字提示只作参考，自己对着改动看），重放报「一样」不算验过：另写一条带这种记录的构造测试，测什么写进 `<S>/verify-<毛病编号>.md`。
   - 修 `verdict` 检查的崩溃或读错：修之前的代码要在重放里确实重现了它（有一步「不一样」，由它解释），此外处处一样。重放各步都报「一样」（崩在重放不跑的代码上，或崩在还不在任何一轮副本里的记录上），或改动碰到空档：证明不成立，这一条修不了，构造测试补不了。
   - 放宽 `form` 检查：在重放留下的两份代码里（命令加 `--keep`，报告末尾写着临时目录，用完删掉）各跑一遍这道检查的命令，对象是过去交给他的字（`<D>/<P>/` 下各轮的 `.report.md`、`.handback.md`，题与说明的目录）：修之前拦下的，修之后除了这次要放过的那几个都还拦下。比的结果写进 `<S>/verify-<毛病编号>.md`。
   - 交给他看的字查内部词：summary，和改动里新加、改了的会原样到他眼前的字（脚本打印给他的句子、页面上的字）逐段 `printf '%s' "<那段字>" | uv run python .claude/skills/annotation-round/scripts/internal_words.py <P>`，查到就改写。
3. **数规则**：`uv run python .claude/skills/annotation-fix/scripts/rules.py compare X`。报「净增」的，先在同一类里删、并旧规矩抵掉；抵不掉的撤掉改动，按 `question` 档记（「这类毛病要修，就得让工具多做 X」）。报「没标分类的检查」的，补上标记。
4. **独立审查**：派 `annotation-fix-review`（Agent 工具，**显式 `model: "opus"`**；它在后台跑，这一轮可以先结束等它交回，交回之前不动 worktree：它看的是 worktree 现在的样子）。派工只给：毛病编号、`<D>`、起点 `X`、修的 worktree 的路径、重放结果文件的路径，和写了的话 `<S>/verify-<毛病编号>.md` 的路径；改到他看得见的字或页面的，另给成品和一句「他什么时候看到它」——页面用 `sh path2_web_ui/e2e/look/look.sh …` 截图存进 `<S>/`（步骤写法在它开头），打印给他的字存成文件。不给你的结论与理由。末尾原样附第 3 节那句调工具纪律。它报「结论：过」才算过；它另列的要他猜的地方，会让他读错的改措辞、再派一次审查，至多一次，还有的写进 summary。

### 4.6 没过、修不了

任一项没过，或被拒的调用让这一条做不下去：

```bash
git reset --hard X        # 只在修的 worktree 里:丢掉这一条的改动
uv run python .claude/skills/annotation-round/scripts/tool_bug.py update <毛病编号> --rounds-dir <D> \
    --status unfixable --note "<哪一项没过、为什么;被拒的写被拒的是什么>" --summary "<给他看的一句，含原因>"
```

这条之前已经修不了过一次（`show` 的 history 末条是 unfixable）：这次按大小改成 `question` 档（`--status asked`），或按「另开 effort」记。

同一条在这一次运行里只记一次 `unfixable`：history 里每多一条就算多一次修不了，连着两条就不再自动修。说明、summary 想好了再记。

### 4.7 提交、写回

```bash
git add -A && git commit -q -m "<改了什么>" -m "Tool-Bug: <毛病编号>"
```

再照 4.3 的档 `tool_bug.py update` 写状态、summary、档与类（`--category`）；写了 `<S>/verify-<毛病编号>.md` 的，把它的内容压成几句放进 `--note`（测什么、放宽前后各拦下几处），毛病记录里留得下。

## 5. 收尾

这一次有没有提交都照做。

1. 合进最新的工作分支：`uv run python .claude/skills/annotation-fix/scripts/fix.py sync --rounds-dir <D> --run <编号>`。
   - 报「要重验」：重跑全量测试，和每个 pattern 的重放（`--a <开工时打印的修之前的提交> --b .`）。不过的、解释不了的：这一次修好的提交逐个 `git revert --no-edit`，各条记成修不了（「合进最新的工作分支后没验过」），下一次运行重修。
   - 它撤掉、记成修不了的那几条（和他后来的改动冲突）不用再管；以 1 退出的，这一次修好的都照上一条撤掉、记成修不了。
2. 推到远端：`uv run python .claude/skills/annotation-fix/scripts/fix.py push --rounds-dir <D> --run <编号>`。推不上就算了，下一次运行再推。不开 PR。
3. 最后一条消息一句话：修好几条、改成问他几条、修不了几条（各写编号）、推上没有。
