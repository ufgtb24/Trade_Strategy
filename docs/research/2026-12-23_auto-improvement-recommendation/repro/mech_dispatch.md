# 试「脚本打印一行，会话照着派代理」用的东西

克隆里的 round_step.py 在 answered 记下之后多打印的那行：

            if a.cmd == "answered" and entry:
                print("另在后台派一个没参与的 general-purpose 代理，派出去就接着改 app，不等它。提示词只写：「照 .claude/skills/annotation-fix/看一遍.md 做，"
                      "只交回它要的那一段，或『没有』」。交回「没有」的，对他一字不提；有的，原样放进交还那几句「现在要你做的」前面单独一段")

代理照着做的说明（两处路径换成当时的材料）：

    # 看一遍这一轮,至多推一处
    
    读两份:对话时间线 `<材料目录>/timeline.txt`,没答的题 `<材料目录>/questions.txt`(每行一道)。
    判断标注工具和流程(出题、规则、页面、脚本)里有没有一处眼下最该改、改了能明显省他力气的。要有他的话或数得出来的数撑着;
    不够格就交回「没有」。选股程序买得对不对不算。有的,交回两句话:改什么;凭什么(带数)。不超过 80 字。

给主会话的提示词：

    你在走 annotation-round 的第 4 步，这是在一个试跑用的克隆里。他刚在会话里说「答完了」。依次做：
    1. 跑 `uv run python .claude/skills/annotation-round/scripts/round_step.py answered outputs/annotation_rounds/new_step/2026-12-23-1.json` 记一笔，照它打印的办。
    2. 改 app：这次试跑里已经由别人改完了，跳过，不碰任何文件。
    3. 写给他的交还那几句，直接作为你的最后回话：一共改了 3 处，正样本 16 张里买到 14 张；结尾一段「现在要你做的：」请他刷新页面看新一版。
    别的检查和脚本都不跑。

跑法：克隆里 `claude -p "$(cat 提示词)" --model opus --setting-sources project --strict-mcp-config --permission-mode bypassPermissions --no-session-persistence --output-format stream-json --verbose`，每次先把 2026-12-23-1.steps.yaml 换回只有 asked 的那份；设 ANNOTATION_FIX_BIN 指到空目录。
