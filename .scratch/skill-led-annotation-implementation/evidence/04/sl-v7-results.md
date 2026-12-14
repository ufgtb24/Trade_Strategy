# SL-V7 结果：5 处改坏，重放逐处都报出来了（过）

每处单独一次重放：A = 本票分支 `5a246f67`（未改坏），B = 同一提交上只加这一处改坏（一次性 clone 里的一次性分支
`slv7-b1`～`slv7-b5`，提交 `57e9e626`、`f7d09150`、`3425eefa`、`b7a1e4d1`、`70b09f2d`；不合回，clone 已删）。
另有一次 5 处合在一起（A `6af3f2c4`，B `fefd9498`），见 `slv7-all.brief.md`。预登记见 `sl-v7-preregistration.md`。

| # | 改坏什么 | 预计现在哪 | 实际报出「不一样」的（轮:步） | 报出了吗 |
|---|---|---|---|---|
| B1 | 上一轮报告「下一轮要问你的」没有一步去读（11-18 那次） | 11-19-1、12-11-1 的 digest、legacy；11-16-2 的 legacy | 11-16-2:digest、legacy；11-19-1:digest、legacy、plan.before、plan、finish；12-11-1:digest、legacy、plan.before、plan | 是 |
| B2 | 旧账本里不加引号的日期不再转字符串 | 11-19-1、12-11-1 的 digest、report | 11-19-1:digest、report、report.original；12-11-1:同上三步 | 是 |
| B3 | 同一次形状上还没评的日子不再算「还没评」 | 11-19-1、12-11-1 的 digest、plan.before / plan、report | 11-19-1:digest、report、report.original；12-11-1:digest、escalation、plan.before、plan、report、report.original | 是 |
| B4 | 定格只跑有样本的股票 | 四轮的 freeze，连带 digest | 四轮的 freeze、digest；11-19-1、12-11-1 另有 escalation、plan.before、plan、report、finish | 是 |
| B5 | 摘要不出「上一轮以来的变化」 | 四轮的 digest | 四轮的 digest | 是 |

5 处全部报出，SL-V7 过。

和预计不一样的地方（不影响判定，记下供 20、24 参考）：

- B3 在 11-19-1 没改变 plan.before / plan：处理清单检查要不要「逐天题」是按逐天拆开的日子算的，不看状态；
  这一处改坏只改了状态，所以只在摘要与报告里现出来。12-11-1 的清单检查变了，是经由升级（escalation）那一项。
- B1 在 12-11-1 的 finish 没变、11-19-1 的变了：两轮清单里遗留题的写法不同，不影响判定。

旧 4 轮本身的盲区（重放比得出，但旧 4 轮的数据碰不到；不是重放的毛病，后面用重放兜底时要知道）：

- 旧 4 轮的账本里没有一天是用户说「还算」的。B3 原想改「还算」那一档，查过数据、那样改在旧 4 轮上不会有任何
  输出变化，所以换成同类、旧 4 轮有数据的「还没评」那一档；预登记写在换之后、跑之前。改「还算」读法的修改，
  旧 4 轮验不出来，要等以后有「还算」的轮次。
- 例图考题（features）在 11-16-1、11-16-2、11-19-1 两边都没走到实质内容：那时的特征定义还不是四段写法。
- 改版报告（report、report.original）在 11-16-1、11-16-2 两边都没走到实质内容：那时的 mapping 没写基准 node。
- 抽看没标过的股票（pool）缺省不跑（--pool 才跑）。账本的各个写命令、两个写定义脚本不重放（要会话当场给内容）。
