# 票 28：skill 文字与交还前检查「必有去处」一项逐项对照

代码版本：`path2_web/annotation/backlog.py` 在本票分支上未改（`git diff 8a9db625 -- path2_web/` 为空）；文字版本：审查修改后的提交（见本文件所在提交；审前版本 f7e4f1ef）。

| 判法（backlog.py） | 代码位置 | SKILL.md 第 4 步第 7 条（:109） | questions.md 交还前检查表（:106） |
|---|---|---|---|
| 这一轮改了（账本 touched） | `_has_destination` :760 `fid in touches` | 这一轮改了 | 这一轮没改 |
| 牵涉它的题没答（任何题型） | :760 `covers(fb, q) for q in live` | 挂着没答的题 | 没有牵涉它的没答的题 |
| 有管它的待办 | :762 `t.get("feedback")` | 有待办 | 没有管它的待办 |
| 这一轮挪出去了 | :764 `MO.places_moved` | 被挪出去 | 没挪出去 |
| 升级题现在的答法为 accept / hindsight（第五种） | :766 `f.values["escalation <反馈>"]` in `STANDING`（:150） | 升级题他现在答的是接受或当天看不出 | 升级题他现在没答成接受或当天看不出（没答过的也在内） |
| 只做一件事的一轮整项不查 | :580 `if not f.rounds[-1].only_round` | 只做一件事的一轮这项不查（标 B、K） | （只做一件事的一轮这项不查）（标 B、K） |

第五种读的是账本里升级题现在的答法（`ledger.py escalation`），不是同名的原因标签（`hindsight` / `accepted`），所以两处都写「升级题他现在答的 / 现在没答成」。

同文件里另两处随之改写，免得和表打架：
- questions.md :41 `orphan` 题型「从哪来」原列四样，改成指向交还前的检查（「还在买的反馈没有去处」）。
- questions.md :118 原写「按设计不碰的反馈不要求有去处」，比代码窄（代码整项不查）；去处那半句并进表里那一行，这条只留「不算进连着两轮」（对 backlog.py 模块说明第 4 项）。

## 规则总量

```
$ uv run python .claude/skills/annotation-fix/scripts/rules.py compare 8a9db625   # 审前 f7e4f1ef 上，合调度分支之前
修之前:规则总量 82164 = skill 文字 81949 字 + 会拦人的检查 215 道(长什么样 10、判成什么 205;不算的 5)
修之后:规则总量 82163 = skill 文字 81948 字 + 会拦人的检查 215 道(长什么样 10、判成什么 205;不算的 5)
不增:总量 -1(字 -1,检查 +0 道)

$ uv run python .claude/skills/annotation-fix/scripts/rules.py compare 8a9db625   # 审查修改后，合调度分支之前
修之前:规则总量 82164 = skill 文字 81949 字 + 会拦人的检查 215 道(长什么样 10、判成什么 205;不算的 5)
修之后:规则总量 82160 = skill 文字 81945 字 + 会拦人的检查 215 道(长什么样 10、判成什么 205;不算的 5)
不增:总量 -4(字 -4,检查 +0 道)
```

## 票号残句

`grep -n "票 [0-9]" .claude/skills/annotation-round/SKILL.md` 在 f7e4f1ef 与审查修改后都为空（退出码 1）。
