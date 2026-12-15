"""标注:用户在主视图 annotate 模式里画的框、放的样本、起的词,以及读写它们的纯 Python 代码。

- store:标注存储。每次保存只新增一个批次文件,读的时候把全部机器的全部批次文件按固定顺序重放出当前状态;
  保存时校验因果(成员框不晚于样本日),读的时候报出两台机器的冲突与数据指纹不符。
  会话读标注、后端路由读写标注都只经它,它不依赖 FastAPI。
- membership:框套框归属、成员框推断、骨架、dup、成员链空槽的参照实现(纯计算)。任何另写的实现都要逐例通过
  同一组带答案的例子 tests/path2_web/fixtures/membership_examples.json;GAP、NEAR 的默认值只在这里设定。
- match:sample 与 hit 比较(match)的容差,只在这里设定;界面经 GET /annotations 读同一对值。
- changes:一个 pattern 的样本、成员框、定义,一行一行的原话与行首、切法记录在两份重放状态之间改了什么(会话求差与
  GET /annotations/changes 共用)。
- heads:一行一行的原话、行首、原子与切法记录在会话这一侧的事实(要多存各 node 事件的股票、行首挂的 node 对着哪份
  切法记录、原子组、原话里的日期、现象时段的落点、正样本冲突候选),只做日期与 K 线根数的运算;摘要(round_digest)
  的新几节由它算。
- revision:会话侧每轮的定格(start_round)与改版报告(revision_report),会话用 uv run python -c 调;
  一轮的顺序与禁忌写在它的模块说明里。
- ledger:会话账本(mapping.yaml 的会话段)的写入,只换被碰的那一小块、写后校验;九个开头词、固定句及其识别、
  一条命令的定格(freeze_round)也在这里。会话经 annotation-round skill 的 ledger.py、freeze.py 调它。
- plan_marks:处理清单 .plan.md 里标记的格式与解析(每条覆盖哪些编号——含一行一行写的记录的原子、原子之外的字、
  现象时段与切法记录的编号——、每题的回答、出局清单)。
- round_checks:一轮里答案只取决于磁盘状态的那几样——开头判断(新开 / 续跑从哪一步 / 先修什么 / 问用户什么)、
  遗留题、按组的升级计数、出局清单与处理清单的核对(含一行一行写的记录与切法记录的 K1～K3)、自查、走完(含报告里
  切法记录与现象时段几节的 K4、K5;全部通过才把报告草稿存成 .report.md)。会话经
  annotation-round skill 的 round_state.py、check.py 调它;摘要(round_digest)的遗留题、升级两节也出自它。
- round_step:一轮走到四步里的哪一步(定格进第 2 步,会话记出题完、答题完、改版完,交还回到第 1 步),也是「开着的轮」
  唯一的认法(合工具修改、挪出去、定格、开头判断都照它)。会话经 annotation-round skill 的 round_step.py 记步,页头
  「下一步」一格经 GET /progress 读。
- tool_bugs:毛病记录——标注工具本身的毛病,所有 pattern 共用一份,放在主目录轮次目录里随 Syncthing 同步;三种来源
  (他说的、挪出这一轮的、找毛病代理找出来的,后者过凭据关)、状态、「已生效」按分支上带编号的提交认。命令行外壳是
  annotation-round skill 的 tool_bug.py。
- move_out:挪出去——工具出毛病时把受影响的那一处挪出这一轮(记一条毛病、页面上贴旁注、认第二次改成问他一题),或
  这一轮提前结束;交还前的检查(backlog)核回来的那一处有没有着落。命令行外壳是 annotation-round skill 的 move_out.py。
- tool_fixes:修好的工具修改怎样生效、怎样撤——开轮时给他看的一小段说明、他回「好」后按毛病编号 cherry-pick 进主目录
  当前检出的分支(他说不要的不合)、他说不对的单条反向提交;只在没有开着的轮时合、撤,要碰的文件不干净就不合。命令行
  外壳是 annotation-round skill 的 tool_fixes.py。
- verbatim:在 cc 对话记录里逐字找用户的原话(只认他自己打的字)或工具输出里的报错,报找到的位置;毛病记录的
  凭据关用它。
"""
