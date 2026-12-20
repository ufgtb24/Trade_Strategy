# 给 annotation-fix 加 `disable-model-invocation: true` 会怎样（cc-mechanism，2026-12-19）

**结论：用户亲手打 `/annotation-fix` 稳，别的路都不稳，有三处要跟着改。** Claude Code 2.1.353、临时仓库、最便宜的模型；「N/M」是 M 次里几次。真实模型没试。

要跟着改的：

1. **现有的 `fix_run.py` 会失效。** 它用「用 annotation-fix skill 修……」这句话起 `claude -p`，加了开关后调不起。第一版本来就停用它，正好；以后若要自动起，提示词必须以 `/annotation-fix` 开头。
2. **用户说人话时，它不会提醒他去打命令。** 清单里没有这个 skill，会话多半自己翻仓库、自己去做。想让他说人话也走得通，得在 `annotation-round` 的说明或 `CLAUDE.md` 里写一句：「他要谈标注工具哪里不顺，告诉他打 `/annotation-fix`，不自己去读那份说明照做」。这句没试过。
3. **认维修对话、标注对话，统一改用第 5 节那条写法**，比我上次给的更准。

## 1. 用户亲手打

| 打法 | 结果 | 正文怎么收到 |
|---|---|---|
| `/名字` | 调得起，1/1 | `$ARGUMENTS` 是空的 |
| `/名字 一句话` | 调得起，4/4（`-p` 里 2 次，交互 2 次） | 正文写了 `$ARGUMENTS`：那句话原样填进去，引号、标点都在。没写：自动在正文末尾加一行 `ARGUMENTS: 那句话` |
| 句子中间带 `/名字`（「帮我跑一下 /名字 ……」） | **不稳**，3/4 | 这时由会话自己去调，系统放行。没成的那次它说「没有这个 skill」 |

坑：要放在开头打。命令菜单里照样列着，带 description，所以 description 是写给用户看的。

## 2. 用户说人话、点名

| 说法 | 调起 | 它怎么办 |
|---|---|---|
| 说 description 里写的那种话（浇花的例子） | 0/3 | 3 次都自己翻仓库、把 `SKILL.md` 读了出来。1 次直接照正文做了；1 次叫用户自己打 `/名字`；1 次提到它只能手动打，却又说「回『好』我就运行」，其实运行不了 |
| 点名「用某某 skill ……」 | 0/3 | 2 次想调、被系统拒绝，转告「请你自己打 `/名字`」；1 次说「这里没有这个 skill」 |
| 两份真说明放在一起（正文换成桩；`annotation-round` 用试改稿的说明），说「看看标注哪里不顺」「把记下的处理一下」「修一下标注工具」 | 0/9 | `annotation-round` 也没被误调起。8 次自己读了 `annotation-fix` 的正文；没有一次叫他去打命令，只有 1 次顺口提到它只能手动打。有 2 次自己翻资料、直接讲了几处不顺，没走 skill 的规矩 |
| 同上，「用 annotation-fix 看看标注哪里不顺」 | 0/3 | 3 次都不经 skill、自己读正文；2 次照正文字面回了话 |

系统拒绝时的原话：`Skill … cannot be used with Skill tool due to disable-model-invocation. Ask the user to run /… themselves … Do not replicate this skill's workflow by other means`。**只有它去调了、被拒了，才看得到这句**；它直接读文件就没人拦。

坑：临时仓库很小，那份文件一翻就到，真仓库里自己读到的比例可能低一些。

## 3. 别的 skill、脚本来调

| 起法 | 结果 |
|---|---|
| 另一个 skill 的正文写「调用某某 skill」 | 调不起，0/3，报上面那句拒绝，3 次都如实转告 |
| `claude -p "用某某 skill 做……"` | 调不起（第 2 节那些就是这样跑的） |
| `claude -p "/某某 ……"` | 调得起，3/3 |
| `claude --bg "/某某 ……"` | 调得起，1/1 |
| `claude --bg --resume <编号> --fork-session "/某某 ……"` | 调得起，1/1 |

所以第 14 节第 2 条「交还时自动开好」仍做得到，提示词以 `/annotation-fix` 开头就行。也就是说，这个开关拦的是会话自己起意，拦不住会话在 Bash 里这样起一个。

## 4. description 进不进清单

不进。查了会话开头附上的 skill 清单：加了开关的两个，名字和 description 都没有；没加的照常在。所以它不占每个对话的上下文，同时会话也不知道有它，第 2 节的毛病就是这么来的。

## 5. 记录里长什么样

亲手打的（`-p`、`--bg` 起的也一样），先后两行：

```
"type":"user" … "message":{"role":"user","content":"<command-message>cct-manual</command-message>\n<command-name>/cct-manual</command-name>\n<command-args>那句话</command-args>"}
"type":"user","isMeta":true … "text":"Base directory for this skill: …/.claude/skills/cct-manual\n\n正文……"
```

**用第二行认**：正文真的装进了对话才有它，不管是他打的、还是会话调的；被拒绝的、只是提到的、别处抄来的都不算。

```bash
# 维修对话
grep -lE '"text":"Base directory for this skill: [^"]*/skills/annotation-fix\\n' ~/.claude/projects/<本项目>/*.jsonl
# 标注对话
grep -lE '"text":"Base directory for this skill: [^"]*/skills/annotation-round\\n' ~/.claude/projects/<本项目>/*.jsonl
```

- 临时仓库里 8 段真装过的全认出，被拒绝的一段没认错。真项目里标注对话认出 7 段，和上次那条一致。
- 上次给的那条里 `"name":"Skill"…` 那一半，会把「想调、被拒绝」的也算进来。用在 annotation-round 上没事（它没加开关），用在 annotation-fix 上会认错。
- 认不出的：会话没经 skill、自己读 `SKILL.md` 照做的。
- 一段对话可能两样都有（先标注、后来在里面谈修），别拿「是维修对话」去排除它。
- 分叉、转后台出来的对话，会把原对话的这一行一起带过去，也会被认出来。

## 试验的副作用

这批便宜模型会话按本机默认权限跑，有几个翻到了真项目里。逐条查了它们跑过的命令，全是读，没有写；试验会话都已清掉。
