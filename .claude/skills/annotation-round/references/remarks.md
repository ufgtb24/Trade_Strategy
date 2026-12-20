# 读成 X 与给他看的字

第 4 步改版中写说明、发给他任何一段字之前读。说明贴在页面上它说的那道题、那条反馈、那张样本或那张图旁边，他在答题那一块里看得到，读错了点 `wrong`（不对）。存法与判法见 `path2_web/annotation/remarks.py` 的模块说明；你只经下面的命令写，不手写轮次目录里的说明文件（红线 9）。

```bash
P=.claude/skills/annotation-round/scripts/remarks.py
uv run python $P check <P> --round <R 去掉 .json> <贴在哪> --read X --change Y [碰到什么…]   # 改之前判
uv run python $P write <P> （参数同 check） --hold <稿>                                 # 改完、记好账再写成稿
uv run python $P remark <P> --round R <贴在哪> --text 那一句 --hold <稿>                 # 其余说明的稿
uv run python $P post <P> --from <稿> --factcheck <核对结果> …                            # 核过再贴（agents.md）
uv run python $P revoke-list <P>                                                         # 他点了不对的
uv run python $P revoke <P> <说明编号> --reply <他点的那条记录> | --quote <他的原话>
```

`<贴在哪>` 给一样：`--question 题号`（读的是他对那道题的回答）、`--feedback 反馈编号`（读的是他那条反馈的话）、`--sample 样本编号`、`--chart 股票 日期`；碰到什么的各项见 `check --help`。

## 「读成 X，所以改成 Y」

改之前不先给他看，读错靠这一句被他认出、撤回。所以写不写不由你判：每一处照他的话改 app、记读法、判日子之前，先跑 `check`。

- 判定后面打印着接着怎么做。判「改成题」的，不为绕开它改写 `--read` 或少报碰到的东西。
- **碰到什么照实报**，拿不准算不算碰到就报上：多报只是多写一句，少报会把读错藏起来。
- **怎么写**：`--read` 是你读成的那句，用他的词；`--change` 是所以改了什么，用「股票 + 日期」和他的词，说清会买的、不买的变化。一句一处：一个读法用到几处的，贴在他的话所在的那道题或那条反馈旁，其余几处用 `--stock` / `--other-feedback` 报上。

## 其余说明

skill 各份说明里要求「写进那张图旁的说明」的（两种对不上、辅证没够线、够线又有反证、两把尺子并排、例图考题对不上或判不了、第一次给切法的代价），用 `remark … --hold` 写成稿、核过再 `post`，贴在它说的那道题、反馈、样本或那张图旁。

## 他点了「不对」

开轮读齐输入时跑 `revoke-list`（SKILL.md 读齐输入那一步，和 [digest.md](digest.md) 同时）。每条照它列的「要改回去」改回：读法拿掉、条件改回、判下的日子拿掉；他那句话还有两种读法的，出一道读法题，不换一种读法直接再改。改完 `revoke --reply <他点的那条记录>`。他在会话里说某句说明读错了，同样改回，`revoke --quote <他的原话>`。

## 发给他的字查内部词

他看不懂内部词，漏到面前会被拉去追问机制。题面、说明、交还那几句由命令自己查；会话里成段的说明，发之前过一遍：

```bash
printf '%s' "要发的字" | uv run python .claude/skills/annotation-round/scripts/internal_words.py <P>
```

- 查到的改写成他的话，不硬塞引号绕过。
- 它拦错了（把正当的词当成内部词）：这一句先换个说法发出去，不停下；照 [tool-bugs.md](tool-bugs.md) 第 4 节记一条毛病（这一处没挪）。
