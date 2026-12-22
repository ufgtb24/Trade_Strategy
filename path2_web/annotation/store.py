"""标注存储:按机器追加批次文件,读的时候重放出当前状态。

为什么这样存
------------
标注是唯一靠用户手工做出来、丢了补不回的东西;pc 和 upc 两台机器都标,标注目录用 Syncthing 同步。所以:
- 每次保存只新增一个文件,从不修改或删除已有文件:两台同步时不会互相改坏;
- 文件名、对象编号都带机器名:两台各自新建不会撞名、撞号;
- 当前状态 = 把全部文件里的操作按(时间戳、机器名、序号)排好重放一遍:和文件的列举顺序无关,
  同一组文件在任何机器上重放出同一个状态。

批次文件
--------
文件名 `<机器名>-<时间戳>-<序号>.json`,例如 `pc-20261103T142530.123Z-7.json`:
- 机器名:配置的 machine(缺省取主机名,只许字母、数字、下划线,见 path2_web.config.machine_name);
- 时间戳:保存时刻的 UTC,精确到毫秒,定长,按字符串比就是先后。写入时取「当前时刻」与「目录里已有文件的
  最晚时间戳 + 1 毫秒」中较晚的那个:写的人看到过的修改一定排在它前面,两台机器的钟不准也不会把先后重放反;
- 序号:这台机器的第几个批次文件,接在本机已有的最大序号之后。

内容:
    {"schema": "path2_web.annotation/1",
     "data_fingerprint": <保存时本机训练段副本的指纹,读不到为 null>,
     "drafted"?: {"question": <起草题的题号>},
     "ops": [{"ts", "machine", "kind", "id", "base", "value"}, ...]}

drafted 只在会话代写定义的那一批上(见下「会话代写的批次」),页面写的批次从不带它。

每条操作(op)把一个对象改成新值:
- ts、machine:同文件名里的时间戳与机器名(每条操作自带,单拿出来也说得清是谁、什么时候改的);
- kind:feature(词)/ pattern / box(框)/ sample(样本)/ feedback(反馈)/ annotated_cut(切法记录)/
  reply(回答记录);
- id:对象编号。词、框、样本、反馈、切法记录、回答记录的编号是 `w-<机器名>-<n>`、`b-<机器名>-<n>`、
  `s-<机器名>-<n>`、`f-<机器名>-<n>`、`c-<机器名>-<n>`、`r-<机器名>-<n>`。n 取自计数器:这六种对象、两台机器共用
  一个序列,接在全部文件里用过的最大号之后,删掉的对象的号也不再用;编号带机器名,两台在同步前各自取号也不会撞。
  pattern 没有编号,用名字;
- base:写这条操作时看到的这个对象的最后一次修改,写成 `<那个文件名去掉 .json>#<第几条,从 0 起>`;新建为 null;
- value:改完后的整个对象;null 表示删除。

改名、合并与名字历史
--------------------
「改特征名」「合并」「拆回」都是新记的操作:改名 = 写一条 feature;合并 = 同一批里删掉被并的词,再改写涉及的记录;
拆回 = 再写一批把它们改回去(被删的词用原编号、base 取它被删的那次修改)。旧记录从不回头改,下面两样都只从批次里
读出来,不另存。读的时候认两种合并的形状(删掉一个词的那一批里):
- 按框:又把一些框从这个词改成别的词(当特征的改成别的词,当属性的键拿掉)。并进的词取第一个当特征改走的框的
  新特征,都是属性时取新加的属性键;
- 按引用:同一批改了的反馈、样本、pattern 定义里,写着这个词叫过的某个名字的原子少了、写着另一个词名字的原子
  多了(写着被并的词名字的原子换成留下那个的名字)。多出来的名字按这一批重放完时的词解,恰好一个词叫它才算。
  按框认出了就不再按引用认。
那一批只有这一条删除的(被并的词只在改不了的盲看标记里被引用,或合并的那台机器当时一处引用、一个框都看不到),
认不出并进了谁,和单独删掉一个词分不开。
- merges(还能拆回的合并):两种形状认出的都算,并且这个词从那以后没有再放回词表(放回过又删掉的,那次合并不再列)。
  每条带上被删的词、并进的词、那些框改前改后的值,以及同一批里原话少了写着它名字的原子的那几条反馈、样本、pattern
  (改前改后的值;没有就不带这一项),任何机器、刷新之后都能拆回:框改回去,原话里换掉的字换回来。
- name_history(名字历史){features, by_name}:
  · features:[{id, former_names, deleted?, survivor?}],改过名或已删的词,按词第一次出现的先后。former_names 是它
    以前叫过的名字,按第一次叫的先后、不重复:还在的词不含现在的名字,已删的是它叫过的全部名字。deleted 只存 true。
    survivor 只有被并掉的词带:删掉它的那一批认出了合并(两种形状都算),顺着连并几次跟到最后留下的、还在的那个词;
    它写回(拆回)之后那次合并不再算。认不出并进谁、跟到的词删掉了又认不出去向、或绕成环(两台机器同步前互相并)
    的,不带 survivor。全部词叫过的全部名字 = state.features 的 name 加这里的 former_names;
  · by_name:{旧名: [词编号…]},一个名字现在指向哪些词,原样就是认引用的规则要的名字历史(mentions.py 的 history;
    恰好指向一个才认、现在叫这个名字的词优先,都由规则判)。收还在的词改名前叫过的名字,编号按词的先后:一个名字
    先后被几个还在的词叫过,几个都列。已删的词叫过的名字整个不进(哪怕还在的词也叫过它):它现在指向谁说不准——
    合并的去向有认不出的,单独删掉的也分不出是不是认不出的合并——写着它的残留引用一律显示成没接上、不代认。

重放与冲突
----------
文件按(时间戳、机器名、序号)排序,文件内按操作先后,逐条把对象设成 value。某条操作的 base 不是这个对象
当时的最后一次修改,说明写它的人没看到那次修改(两台机器同步前各改了一次,或读过标注之后另一台的文件才同步到):
照样后改的那次生效,同时记一条冲突(conflicts),写明对象、两次修改各是哪台机器什么时候做的。冲突只由文件
决定,任何机器重放出的冲突都一样;每条冲突以后一次修改的引用 later.ref 为准,前后两次读到的是同一条。
base 指向的修改本机还没有(那个文件还没同步到)时,不算冲突、照样生效,记进 unsynced:同步完它就消失,
到时如果真有冲突会出现在 conflicts 里。unsynced 为空,说明每条修改依据的文件本机都有。

状态的形状(会话读的就是它)
--------------------------
    {machine, data_fingerprint,
     features: [{id, name, definition?, auto_match?, definition_exits?}],
     patterns: [{name, definition?, flags?, definition_lines?}],
     charts:   [{symbol,
                 boxes:   [{id, feature, start, end, attrs?, note?, detach?, attach?}],
                 samples: [{id, date, pattern, judgment, members[], members_edited?, note?, lines?, note_exits?}],
                 feedback?: [{id, pattern, app_id, app_ver, start, end, target, source, answer?,
                              note?, nodes?, dag?, issue?, family_start?, reference?, lines?, note_exits?}],
                 annotated_cuts?: [{id, pattern, app_id, app_ver, node, seen, start?, end?, deny?, add?,
                                    ref?, note?, sample_date?}]}],
     replies?: [{id, pattern, question, value, note?, option?}],
     drafted?: [{batch, question, kind, id, before, after}]}

- machine 是读的这台机器;data_fingerprint 是标注所依据的训练段副本指纹:全部批次记的都是同一个时取它,
  批次之间不一致或还没有批次时为 null。拿它和本机副本的指纹比,就知道标注和眼下读的 K 线是不是同一份;
- 日期一律是 YYYY-MM-DD 字符串,不存 K 线下标;框不存系统事件编号;
- feature 是特征编号,框还没起名时为 null;attrs 是特征编号 → true / false,键不在就是 null(没看过);
- pattern 为 null 表示 unsorted;members 是冻结后的成员框编号,读的人不用重算推断;
- patterns[].flags 的形状是 [{feature, mapping_row}],本模块只校验形状、不解释它;
- 回答记录不属于哪张图,在顶层 replies,按(pattern、题号、编号)排;一条都没有时不出这个键;反馈的 question、other
  两个键只在题带出的作答上(见「题带出的作答」);
- drafted 是会话代写的批次,按重放先后,一批都没有时不出这个键(见「会话代写的批次」);
- 这只股票没有反馈时不出 feedback 键、没有切法记录时不出 annotated_cuts 键(旧标注重放出的状态逐键不变);
  只有反馈或切法记录、没有框和样本的股票照样在 charts 里出一项(boxes、samples 为空数组);一张图里的键
  依次是 symbol、boxes、samples、feedback、annotated_cuts;
- 词、pattern 按第一次出现的先后排;charts 按代码排,框按(起点、终点、编号),样本按(样本日、编号),
  反馈按(start、end、编号),切法记录按(node、用户那段的起点、终点、编号;没有段的排这个 node 最前)。

反馈
----
用户在 compare 里对 app 已经买了的地方挑刺,一条反馈落成一段日期 [start, end]:
- pattern 是标注里的 pattern 名;app_id 是 app 模块名;app_ver 是记录时 app 的版本指纹,只记出处,本模块不解释;
- target:point(一天,start == end)/ family(一族 hit,另存这一族的起点 family_start ≤ start)/
  range(拖出来的一段);只有 family 带 family_start;
- reference(三种 target 都可以带,只有 picked、asked 能带):{node, spans},node 是写反馈时 mapping 声明的基准 node
  (非空字符串),spans 是写反馈时当天、这段日期或这一族在买的各 hit 的基准 event 起止 [[start, end], …](非空;
  每段 start ≤ end ≤ 训练段末日)。起止由页面算,本模块只查形状。判状态时拿当前 app 的基准 event 和它比有没有
  共用 K 线(path2_web/annotation/match.py)。保存时另有三条要看现有标注才查得了(只在保存时查,读文件时不查——
  旧的反馈没有它,读文件要照样读得出),只管 picked(题带出的作答 asked 同样适用):
  · 编号从没出现过的(新建的)必须带;
  · 改一条已有的、start、end、target 都没变(改 note、nodes、issue):原来带着的必须原样带着(不按当前版 app
    重算,挪了位置才认得出来);原来没有的照样存得进,也可以补上(补存走这条路);
  · 改了 start、end 或 target(拖竖带的边改起止,页面按当前这一版重取新范围里在买的 hit 的起止,旧值丢弃):
    必须带。
  删掉之后再写回同一个编号(撤销删除)不算修改,只查形状;
- source:picked(用户自己挑的)、asked(题带出的作答,见下一节)或盲看标记的来源 random / added / removed /
  tuned_added / tuned_removed(盲看标记和反馈共用这个 kind,现在只为「创建后不可改」能测)。picked 与 asked 是
  用户写的(EDITABLE_SOURCES:可改、可删,能带 reference、issue、行里的退出),其余是盲看标记;
- 反馈(picked)的内容是 note 加 nodes:note 是用户写的一句(这里买有什么不对),必须非空;nodes(node_id 数组,
  不重复,可以不带)说「问题落在这几个 node 上」,一个都不点表示不在某一个 node 上或说不清。不带 answer、
  不带 dag;
- 带 answer 的反馈(picked)是另一种合格的形状:answer 取 neg / off_pattern,可另带 dag(只存 true)。已有的
  批次文件里有这种记录,没更新的页面也这样存。它自己的规则——neg 必须写 note;off_pattern 必须点出 nodes 或
  dag 至少一样;带 dag 的必须写 note——读出来原样带着这两个键。
  answer、dag 在反馈上不表示任何意思:读的人不拿它们分类,界面改一条时去掉它们。
  **这套规则不能收紧**:读文件和保存用的是同一个取值校验,哪天把它判成不合格,含这种记录的批次文件就整个
  读不出;
- 盲看标记:answer 必有,取 pos / neg / off_pattern;target 只能是 point;neg、off_pattern 必须写 note(作答时
  看不见结构,不要求 nodes / dag);
- issue(可选,非空字符串,只有 picked、asked 能带):几处反馈共享同一份内容(pattern、note、nodes)时带同一个 issue 值;
  不带的自成一个只有一处的 issue。本模块不解释这个值的写法,只保证带同一个值的各处内容相同(保存时查,
  见 issue_diverged;answer、dag 不属于内容,各处不同、带不带 answer 混着都不算);要改就在一批里把各处一起改;
- 盲看标记(source 不是 picked、asked)创建后不能删、不能改:每条都和它第一次以盲看标记出现时的值比(lines 也在内)。

题带出的作答(source 为 asked)
------------------------------
会话在轮次目录里摆的「该不该买」的题(path2_web/annotation/questions.py),用户在页面上答「是 / 不是」,作答存成一条
反馈这种记录,source 为 asked:和他自己挑的(picked)分得开,不和他自己挑的日子混在一起。读的人按三类分:他的反馈
(own_feedback:picked,和答「不是」的那条,它在侧栏里显示成反馈、能照常改)、盲看标记(blind_mark)、答「是」的
作答(两样都不是;它拿来做什么还没定,读的人不把它当反馈,也不当盲看标记)。要「他自己挑的」时只认 picked。键:
- question(必有):题号(questions.py 的题的 id);pattern 是题的 pattern;
- answer(必有):pos(是:这天该买)/ neg(不是:这天不该买)。取值和盲看标记的 answer 同一套(那一格说的也是
  「这天该不该买」);yes / no 是题的选项名(questions.py),不进这个键;
- 答 pos 的:target 只能是 point(题问的那一天),只可另附一句 note;不带 nodes、issue、lines、note_exits、other;
- 答 neg 的:target 是用户点的 point(这一天)或 family(这一族,带 family_start);以后他照常改,可以拖成 range、
  挂行首、一行一行写、和别处共享,规则同 picked;
- note 可有可无(题一点就能答):不带就是没附话;带 lines 的照 lines 派生(可以是空串);
- other(只存 true,只跟 neg):「不是题里说的毛病、是别的毛病」,必须附话写是什么;题没说毛病时不出现;
- 不带 dag;reference 的三条保存规则同 picked(新建的必须带,页面只在当前 app 在那天买时让答「是 / 不是」)。
- 时刻与机器名不另存:就是写它的那条操作的 ts(到毫秒)与 machine,读的人从 revs 的引用取(questions.py)。

回答记录(reply)
----------------
题的其余作答各存成一条回答记录,不挂在哪张图上:{id, pattern, question, value, note?, option?}。value 取 drop(不问了)、
later(先放着)、choice(选择题点了一个选项,questions.py「选择题」)、approve / reject(起草题点了「好 / 不好」,
questions.py「起草题」)、wrong(贴在页面上的说明上点的「不对」,remarks.py);option 是点的那个选项的键(OPTION_KEYS
之一,题里第几个选项),只跟 choice、choice 必带;note 是他附的一句(可选,非空)。以后的题型往 REPLY_VALUES 里加取值。
value 为 wrong 的,question 是那条说明的编号(x-<机器名>-<n>,说明的「题号」),别的 value 的 question 不是这种编号:
「不对」不是哪道题的作答,读题的作答时跳过它(questions.answers)。
他对某一天说的「还算 / 不算」(spec §3.4、§7.1)也是回答记录:value 取 upheld(这天还带这条反馈说的毛病、还算它的错)
/ cleared(不带、不算),另带 feedback(反馈编号)与 date(那一天,YYYY-MM-DD),两样只跟这两个取值、这两个取值必带——
记录自带说的是哪条反馈哪一天,读的人不用回查题文件(题在轮次目录,同步先后不保证)。两个来路:答逐天题(questions.py
「逐天题」),question 是那道题的题号;在反馈面板上点 skill 判的那天改判,不是哪道题的作答,question 为 null(只有这
两个取值能为 null)。同一个 pattern 里同一条反馈的同一天只留一条(题带出的与改判的合起来算):本批动到的这种记录改完
以后有两条,整批拒收(day_said_twice);要换说法,同一批里删掉原来那条。两台机器同步前各说一次的,读的时候列在
violations 里,读的人取时刻晚的。
时刻、机器名同上取自操作。本模块只查形状,不对题文件(选项键是不是那道题有的、那道题是不是选择题由读的人对):题在
轮次目录、不在标注里,两个目录同步的先后也不保证。
一道题只留一个现在的作答(题带出的作答与回答记录合起来算):本批动到的作答所答的题改完以后有两条作答,整批拒收
(question_answered);要换答法,同一批里删掉原来那条。两台机器同步前各答一次的,读的时候列在 violations 里。
没用到这两样时,一个新键、新元素都不出现(读结果的 revs 也只在有回答记录时才多出 reply 一项),旧标注读出的结果
逐键不变;用到之后,旧版本的本模块读到 source 为 asked、kind 为 reply 的记录,整个目录报 AnnotationFileError
(不认识的取值),不会悄悄少读。value 为 choice 的回答记录同样:只认 drop / later 的版本读到它整个目录报错;
approve / reject 同样:只认 drop / later / choice 的版本读到它整个目录报错;wrong 同样:只认到 approve / reject 的
版本读到它整个目录报错;upheld / cleared 同样:只认到 wrong 的版本读到它整个目录报错(取值、多出的 feedback、date
都不认识)。

会话代写的批次(drafted)
------------------------
会话照他的原话起草定义的改动、摆成起草题,他在页面上点了「好」(approve)之后,由 annotation-round 的两个写定义脚本
写进来(path2_web/annotation/draft.py)。这样的一批在文件顶层带 {"drafted": {"question": <起草题的题号>}},读的人据此
把它和他自己在页面上的改动分开:「上一轮以来他改了什么」单列它、不算他的改动(changes.py),页面上的定义看得出哪几行
是会话起草他同意的(authorship.py)。防:会话写的话被下一轮当成他的新改动读回来。
- 只有一种形状:这一批恰好一条操作,改一个 pattern 或一个特征(kind pattern / feature),value 不为 null;题号写法同
  questions.py 的题号。别的形状保存与读取一律拒(bad_drafted)。页面写的批次不带(POST /annotations/batch 不收它),
  只有 append_batch 的 drafted 参数写得出它。
- 状态的 drafted 一批一项,按重放先后:{batch: 批次文件名去掉 .json, question: 题号, kind, id, before: 这一批写之前
  这个对象的值(新建为 None), after: 这一批写的值};值的形状同批次文件。
- 标记出现之前会话代写的批次没有标记;迁移时照账本与提交说明认出的,写进配置 drafted_legacy(批次文件名去掉 .json
  的列表),读的时候同样算进 drafted,question 为 None。认不出的照他写的算。配置里点名、却不是上面那种形状的批次
  (或本机还没有这个文件)不算:它不是写定义的那种批次,算进来会把别的改动标成会话写的。
- 没用到时不出任何新键,旧标注读出的结果逐键不变;用到之后,旧版本的本模块读到顶层多出的 drafted,整个目录报
  AnnotationFileError(顶层应为 {schema, data_fingerprint, ops}),点名那个批次文件,不会把会话写的读成他的。

一行一行的原话(lines,反馈、正样本、盲看标记都可以带)
-----------------------------------------------------
新写法:原话一行一行写,每行前面是行首(这一行说的是哪个 node、哪几天)。旧写法(一段 note + 点出的 nodes +
整段共享的顶层 issue,以及带 answer 的形状)是另一种合格的形状,校验见上一节「反馈」,不因 lines 变严。lines 是非空数组,每行
{body, nodes?, stretch?, issue?, from?}:
- body:原话,字串与标记交替的数组。元素只有三种——非空字串(不含换行;换行就是另起一行)、原子 {atom: 非空
  字串}(只带原子的字)、行里的退出 {exit: 非空字串, prior?: "atom"}(见下一节;盲看标记的行里没有它);相邻两个
  字串并成一个。不存字符偏移(JS 按 UTF-16、Python 按字符数,生僻字、emoji 会对不上)。可以是空数组(一行可以
  只挂行首不写字);
- nodes:行首挂的 node,非空数组,每项 {node, seen, ver, ref?, show?, seen_from?}:node 名(非空);seen 是见到的段,
  这个 node 在这一处的事件组各段起止 [[start, end], …](去重由页面做;没有事件时为空数组;它同时是这一项绑哪一组
  的身份);ver 是取见到的段时的 app 版本;ref 是这一组属于这一处存下的哪一段基准 event 起止 [start, end]
  (取不到时不带);show 只存 false(收起日期,只管显示,会话不读);seen_from 是见到的段从哪来:hit / candidate /
  old(空白、自己设日期时不带)。没动的那一头跟着 app 走,不存在这里;拨过、认可过的头存进切法记录;
- stretch:现象时段(「现象出在这几天」,对任何 node 怎么切都不表态),{start, end} 或 {start, to_day: true}
  (终点到当天)。正样本的行不带(依据在哪几天由成员框给);
- issue:共享标识,几处共享同一行原话时带同一个值;只有用户写的反馈(picked、asked)的行能带(正样本、盲看里挑
  整行是复制、不共享);
- from:挑来的那一处的记录编号(只记出处)。
带 lines 时:
- note 仍必有(正样本、盲看 pos 可以为空串即不带),由 lines 派生:各行原话去掉标记后依次连起来、行与行之间一个
  换行(lines_note);反馈的 nodes 是各行行首挂的 node 的并集,按第一次出现的先后(lines_nodes),只供显示。两者由
  页面写,这里按同一规则重算比对,对不上整批拒收(读文件时也一样:这是单条记录自己的形状);
- 「note 非空」这类要求按「至少一行有字」算;
- 不带顶层 issue(顶层 issue 只给旧形状);
- 共享的校验在行一级:本批动到的反馈的行上带的 issue,改完以后带同一个值的各行 body 必须相同(原因码沿用
  issue_diverged);所以「各处一起改」是在一批里把各处一起写。行首(nodes、stretch)、from 不属于共享内容。
  行上的 issue 和顶层 issue 各比各的。
只查形状(日期格式与先后、不晚于训练段末日、node 名非空、原话元素只有三种),不认事件类型。

退出、自动匹配开关、pattern 定义里的引用
------------------------------------------
原话里写到一个特征的一处叫引用,有三种状态:原子(用户亲手把字标成特征,即主动引用)、自动匹配(没标,字和某个
特征现在的名字一字不差;不存任何东西,读的人按名字现认)、退出(退回普通的字,不算)。这里只存退出、特征上的
自动匹配开关和 pattern 定义里的引用三样,不认名字、不判哪一处算哪个特征(那是认引用的规则)。
三样都是加法:没用到时一个新键、新元素都不出现,写出的批次旧版本的本模块照样读得出、读出同样的状态;用到之后,
旧版本读到不认识的键或元素,整个目录报 AnnotationFileError,不会悄悄少读一块。每样只有一种写法,和「没用」
等价的写法(开关写成开、空的退出清单、一处标记都没有的带引用行)一律拒收:多写一个无效键,就会把还没升级的
那台机器锁在外面。
- 行里的退出(反馈与样本的 lines,pattern 定义的 definition_lines):原话的元素 {exit: 字},字就是退出的那几个字;
  原来是原子的另带 prior: "atom"(恢复时变回原子),不带的原来是自动匹配(恢复时照认)。它和原子一样是 body 里的
  一个元素,改了旁边的字仍退着。退出的字照样算进这一行的字(note、definition 由它连出);带同一个共享标识的
  各行,退出也算共享内容(issue_diverged)。
- 文字之外的退出:有三种文字不能为退出改字——特征定义(条目写下不改字)、盲看标记(创建后不能改)、旧写法的
  note(没有 lines,没有地方放元素)——它们的退出另存一张清单,文字一个字不动:特征上的 definition_exits 对
  definition;反馈、样本上的 note_exits 对 note(盲看标记带 lines 时即各行连起来的那个)。清单非空,每项
  {line, line_nth, text, nth},不重复:文字按 \\n 拆成行,line 是那一行的全部字,line_nth 是它在一字不差的那几行里
  排第几(从 0 起,通常是 0),text 是退出的字,nth 是 text 在这一行里第几次出现(从 0 起;重叠的也数,"aaa" 里的
  "aa" 有 0、1 两处)。按行认、不存字符偏移:别的行增删改字不影响它(只有在它前面加一行一字不差的,才会挪到
  那一行上)。读的时候(exit_spans)对不上的(那一行不在了,或这一行里没有第 nth 处)跳过、不报错,那一行原样
  回来时又生效。保存与读文件只查一项自己说得通(text 在 line 里至少出现 nth + 1 次),不查它对不对得上文字:
  那会随别的合法修改变(会话重写定义删掉一条),放进读文件的校验会让整个目录读不出。
  note_exits 只给盲看标记和不带 lines 的反馈、样本;带 lines 的反馈(picked、asked)、样本的退出只存在行里,盲看标记
  的行里不能有行里的退出(它的退出只存在 note_exits)。盲看标记创建后不能改,只有 note_exits 可以增删
  (_blind_changes 不看它)。旧写法的 note:还存成旧写法时,改了字由页面重新对一遍清单再存;存成 lines 的那一次
  (挂了行首、标了原子),清单里的各处要换成行里的退出 {exit},note_exits 不再带(带 lines 的记录带它整批拒收)。
  框的 note 不存退出。
- 特征上的自动匹配开关(feature 的 auto_match):只存 false(这个特征的自动匹配关着),开着就不带这个键。
- pattern 定义里的引用(pattern 的 definition_lines):纯文字照旧存在 definition,一字不变;带引用的各行另存在
  definition_lines,形状 [{body}](body 同上,有原子与行里的退出,不挂行首)。definition 必须在,并且等于各行的字
  依次连起来、行与行之间一个换行(和 note 由 lines 派生同一个办法),对不上整批拒收;一处原子、退出都没有就
  不带这个键。definition 里有 \\r 的带不了引用(行里的字串不收 \\r)。
会写这些对象的地方(页面的 featureValue、feedbackValue、sampleValue 与写 pattern 的那处,会话代写的脚本)要原样
带上自己不改的新键:按已知键重新拼对象,一次保存就会把它们悄悄丢掉(会话代写特征定义的白名单见 feature_write)。

给读的人的取法(都只看传进来的一条记录,不读文件):
- auto_match(feature):这个特征的自动匹配开没开;
- definition_lines(pattern):pattern 定义的各行 [{body}],存了带引用的就是它,没存的由纯文字按 \\n 拆、每行一个字串;
- text_marks(kind, value):一条记录上那段文字(反馈、样本是 note,带 lines 的由它连出;pattern、特征是 definition;
  框是 note)和其中原子、退出的各处:{text, body, atoms, exits}。body 是同一段文字只带原子的写法(字串与
  {atom} 交替,退出摊回普通的字、相邻字串并起来,行与行之间是字串里的 \\n),和 exits 一起就是认引用的规则要的
  输入(只带原子的原话 + 退出的位置);atoms、exits 是 [start, end) 的 Python 字符下标(按码位数,不是 JS 的
  UTF-16),按起点排;退出把行里的和文字之外的合在一起;
- body_marks(body):一行原话的同上四样;exit_spans(text, exits):把一张文字之外的退出清单对到一段文字上。

切法记录(annotated_cut)
----------------------
用户对一个 node 在一次形状上的切法:拨过或认可过的头,或「这里根本不该有」(否认),或「这里该有一个」(补认)。
独立的一种记录,不绑反馈:删反馈不删它。键:
- 必有:id、symbol、pattern(标注里的 pattern 名)、app_id、app_ver(取见到的段时的 app 版本)、node、
  seen(见到的段 [[start, end], …],同行首挂的 node 的 seen);
- 可有:start、end(动过的那一头,绝对日期;认可的那一头也存在这里,是不是认可看它等不等于见到的段那一头,
  不另加字段;各段在那一头不同天时没有认可,heads.agrees);deny(否认,只存 true);add(补认,只存 true);ref(这次形状的基准 event 起止 [start, end],
  取不到时不带);note(可选的一句话,非空);sample_date(说这份补认的那个正样本的样本日,只跟 add 一起出现)。
- 三种写法:拨过或认可过的——seen 非空,start、end 至少一个;否认——seen 非空(否认的是哪一个 event),
  不带 start、end;补认——seen 为空数组(不绑事件组),start、end 都带或都不带,sample_date 可带可不带(不带的
  是旧形状,照收)。deny 与 add 互斥。日期一律不晚于训练段末日。
- 身份:同一只股票、同一个 app、同一个 node 上,用户那段(cut_span:动过的头取用户的,没动的头取见到的段;否认取
  见到的段)共用至少一根 K 线的就是同一份。只比日期,不随 app 版本变;本批动到的记录和另一份相交 → 整批拒收
  (annotated_cut_duplicate)。不带日期的补认没有段,不和谁相交。两台机器同步前各建一份、同步后才相交的,
  读的时候列在 violations 里,不改数据。
- 本模块只存、只查形状与身份;对上没有、差几根由每版核对与会话判。

保存时的校验
------------
一批操作整体通过才写文件,否则一条也不写,BatchRejected.reasons 列出全部原因(code、message 与它的两版
message_bi,以及涉及的 op 序号或样本、框编号):
- bad_op:形状不对。每种对象的必填键、可选键、取值类型;日期必须是真实日期且不晚于训练段末日 TRAIN_END;
  反馈的取值规则(上一节,含 reference 的三条保存规则);删除或基于一个从没出现过的对象;
- duplicate_op:一批里同一个对象出现了两次(多次修改要合成最后的值再送,否则后一条会和前一条记成冲突);
- bad_new_id:没出现过的词、框、样本、反馈编号不带本机机器名;
- id_taken:出现过的(含已删的)词、框、样本、反馈编号被当成新建(base 为 null)再用;
- 因果(防依据里混进样本日当天还看不到的东西):
  - member_crosses_sample_date:本批动到的样本,有成员框的终点晚于样本日;
  - box_crosses_sample_date:本批动到的框,改完后终点晚于以它为成员的某个样本的样本日;
  - member_missing:样本的成员框不在这只股票上(不存在或已删)。删掉仍是成员的框,要在同一批里把它从
    那个样本的成员里拿掉。
  不越界地改框起止、删样本、改词名、合并都照常放行。
- issue_diverged:本批动到的反馈带 issue 时,改完后带同一个 issue 值的各处,pattern、note、nodes、note_exits
  (不论顺序)有不一样的;或本批动到的反馈的行上带 issue 时,带同一个值的各行原话(连同原子、退出)有不一样的;
- blind_immutable:本批删掉了一条盲看标记,或把它改得和第一次出现时不一样(连 source 也算,防先改成 picked
  再改)。只放行 note_exits 的增删(文字之外的退出,见「退出、自动匹配开关……」);
- annotated_cut_duplicate:本批动到的切法记录和同一只股票、同一个 app、同一个 node 上的另一份,用户那段共用
  K 线(模块说明「切法记录」的身份);
- question_answered:本批动到的作答所答的题,改完以后有不止一条作答(模块说明「回答记录」);
- day_said_twice:本批动到的「还算 / 不算」(回答记录 upheld / cleared)说的那一天,改完以后同一条反馈的那一天有不止一条
  (模块说明「回答记录」末段);
- bad_drafted:带会话代写标记(append_batch 的 drafted)的一批不是那一种形状,或题号写法不对(模块说明「会话代写的
  批次」)。
两台机器各自合规的修改,合起来也可能让某个成员框越过样本日、让两份切法记录相交、让一道题有两条作答、让同一天有两条
「还算 / 不算」;同步来的修改也不经保存校验,可能删改了盲看标记。读的时候把这五种情况列在 violations 里,不改数据。

数据指纹
--------
每批记下保存时本机训练段副本的指纹(path2_web.snapshot_fingerprint.read_fingerprint,配置键 view_dataset_dir)。
读的时候和本机的比:有任何一批不同,或本机读不到指纹,fingerprint.consistent 为 false;状态照常返回,不拦。
本模块不读行情。

怎么用
------
- 读(会话、GET /annotations 用的是同一个函数):`read_annotations(cfg)`,cfg 是 path2_web.config.load_config()
  的结果。返回 {state, conflicts, unsynced, violations, fingerprint, merges, name_history, revs, next_seq,
  ignored_files, machines, sample_judged};会话只要状态时取 `read_annotations(load_config())["state"]`。会话不写标注文件，例外有两个，都是 annotation-round
  在他对起草题点了「好」之后经 append_batch 写、带 drafted 标记（不论开没开着一轮）：pattern 定义（该 skill 的
  scripts/write_definition.py）；特征定义，或新建一个只带名字和定义的特征（scripts/write_feature_definition.py，
  核对与白名单见 feature_write.py）。
- 一个批次改了什么(写之前、之后的值):`batch_changes(cfg, stem)`(会话认旧反馈标准化那一批时用)。
- 会话定格:machines 是 {机器名: {through: n}},n 是这台机器从 1 起连续到齐的最大批次序号(Syncthing 不按
  顺序拉文件,中间缺号时停在缺口前)。会话每轮开头记下 {机器名: n},下一轮用
  `read_annotations(cfg, as_of={机器名: n})` 读出当时的状态,和现在的求差。as_of 按机器 + 序号截批次(不按
  文件名、不按时刻):只重放序号 ≤ as_of.get(机器名, 0) 的批次。缺口之后已经到了的批次会被截掉,下一轮当成
  新的再报一次:只多报、不漏报。例外:同一台机器同一序号的两个文件(两个后端进程同时写同一目录时才会出现)
  若先后到达,定格之后才到的那个序号不超过定格值,会被 as_of 包进去,下一轮不报。
- 写(POST /annotations/batch 调它):`append_batch(cfg, ops)`,ops 是 [{kind, id, base, value}]。
  base 取读结果的 revs[kind][id](没有就是 null);新对象的编号用读结果的 next_seq 依次往上取。会话代写定义另带
  `drafted=<起草题的题号>`(见「会话代写的批次」)。
- 标注目录不存在时读写都报 AnnotationDirMissing,不自动创建:worktree 里少了指向主目录的软链时,
  自动建目录会把标注写进随 worktree 一起删掉的地方。
- 文件名合格、内容读不懂的批次文件报 AnnotationFileError 并指出是哪个文件,整个读取失败:跳过它会让
  状态缺一块,之后的修改又以缺了的状态为依据。文件名不合格的非隐藏文件不参与重放,列在 ignored_files 里。
- 每次读都把全部文件重放一遍。
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import threading
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from path2_web.config import MACHINE_PATTERN, annotation_dir, machine_name, view_dataset_dir
from path2_web.data import TRAIN_END, check_symbol
from path2_web.snapshot_fingerprint import read_fingerprint
from path2_web.tip_text import bi

SCHEMA = "path2_web.annotation/1"
KINDS = ("feature", "pattern", "box", "sample", "feedback", "annotated_cut", "reply")
_ADDED_KINDS = ("reply",)          # 后加的 kind:没用到时读结果里不出它的键(revs),旧标注读出的结果逐键不变
JUDGMENTS = ("pos", "neg")
FEEDBACK_TARGETS = ("point", "family", "range")
FEEDBACK_SOURCES = ("picked", "asked", "random", "added", "removed", "tuned_added", "tuned_removed")
EDITABLE_SOURCES = ("picked", "asked")                 # 可改、可删、能带 reference / issue / 行里退出;其余是盲看标记
FEEDBACK_ANSWERS = ("neg", "off_pattern")              # source = picked 且带 answer 的反馈(模块说明「反馈」)
ASKED_ANSWERS = ("pos", "neg")                         # source = asked:题问的那天该买(pos)/ 不该买(neg)
BLIND_ANSWERS = ("pos", "neg", "off_pattern")          # 其余 source(盲看标记)
WRONG = "wrong"                                         # 贴在页面上的说明上点的「不对」(remarks.py)
DAY_REPLIES = ("upheld", "cleared")                     # 他对某一天说的还算 / 不算(模块说明「回答记录」末段)
REPLY_VALUES = ("drop", "later", "choice", "approve", "reject", WRONG, *DAY_REPLIES)   # 回答记录(reply)的 value
_REMARK_ID_RE = re.compile(rf"x-{MACHINE_PATTERN}-[1-9]\d*")           # 贴在页面上的说明的编号(remarks.py)
DRAFTED_KINDS = ("pattern", "feature")                 # 会话代写的批次只改这两种(模块说明「会话代写的批次」)
OPTION_KEYS = ("a", "b", "c")                          # 选择题的选项键:题里第 1、2、3 个选项(questions.py「选择题」)
SEEN_FROM = ("hit", "candidate", "old")                # 行首挂的 node 见到的段从哪来(模块说明「一行一行的原话」)

# 每种对象:(必填键, 可选键);两者连起来就是状态里的键序(symbol 只在文件里,状态里按它分到 charts)
# 退出、自动匹配开关、pattern 定义里的引用(模块说明那一节)的键都排在各自可选键的最后:旧记录的键序不变
_VALUE_KEYS = {
    "feature": (("id", "name"), ("definition", "auto_match", "definition_exits")),
    "pattern": (("name",), ("definition", "flags", "definition_lines")),
    "box": (("id", "symbol", "feature", "start", "end"), ("attrs", "note", "detach", "attach")),
    "sample": (("id", "symbol", "date", "pattern", "judgment", "members"),
               ("members_edited", "note", "lines", "note_exits")),
    # answer 排在可选键的第一个:带 answer 的记录重放出来键序不变;lines 排在旧键之后,旧记录的键序不变
    # question、other 只给 source 为 asked 的(模块说明「题带出的作答」),排在最后:旧记录的键序不变
    "feedback": (("id", "symbol", "pattern", "app_id", "app_ver", "start", "end", "target", "source"),
                 ("answer", "note", "nodes", "dag", "issue", "family_start", "reference", "lines", "note_exits",
                  "question", "other")),
    "annotated_cut": (("id", "symbol", "pattern", "app_id", "app_ver", "node", "seen"),
                      ("start", "end", "deny", "add", "ref", "note", "sample_date")),
    "reply": (("id", "pattern", "question", "value"), ("note", "option", "feedback", "date")),   # 后加的排最后
}
_LINE_KEYS = (("body",), ("nodes", "stretch", "issue", "from"))                    # 一行:(必填键, 可选键)
_DEFINITION_LINE_KEYS = (("body",), ())                                            # pattern 定义的一行:不挂行首
_BLOCK_KEYS = (("node", "seen", "ver"), ("ref", "show", "seen_from"))               # 行首挂的一个 node
_EXIT_ITEM_KEYS = ("line", "line_nth", "text", "nth")                              # 文字之外的一处退出
_ID_LETTER = {"feature": "w", "box": "b", "sample": "s", "feedback": "f", "annotated_cut": "c",
              "reply": "r"}                                                  # 带机器名编号的对象
_ID_RE = re.compile(rf"([wbsfcr])-({MACHINE_PATTERN})-([1-9]\d*)")         # 字母与 _ID_LETTER 一致
# 挂在 charts 下的对象 → 所在的键;_CHART_ORDER 是一张图里各键的先后(不随重放先后变)
_CHART_KEY = {"box": "boxes", "sample": "samples", "feedback": "feedback", "annotated_cut": "annotated_cuts"}
_CHART_ORDER = ("symbol", "boxes", "samples", "feedback", "annotated_cuts")
_FILE_RE = re.compile(rf"({MACHINE_PATTERN})-(\d{{8}}T\d{{6}}\.\d{{3}}Z)-([1-9]\d*)\.json")
_QUESTION_RE = re.compile(rf"q-{MACHINE_PATTERN}-[1-9]\d*")                # 题号(questions.py 的写法)
_DOC_KEYS = ("schema", "data_fingerprint", "ops")                            # 批次文件顶层必有的键
_DRAFTED_KEY = "drafted"                                                     # 会话代写的批次另带的顶层键
_DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")
_OP_KEYS = ("kind", "id", "base", "value")                     # 界面送来的一条操作
_STORED_OP_KEYS = ("ts", "machine", *_OP_KEYS)                 # 文件里的一条操作

_write_lock = threading.Lock()     # 同一进程里两次保存不交错(读现状 → 校验 → 写文件)


class AnnotationDirMissing(FileNotFoundError):
    """标注目录不存在。"""


class AnnotationFileError(ValueError):
    """标注目录里有文件名合格、内容读不懂的批次文件。"""


class BatchRejected(ValueError):
    """一批操作没通过校验,一条也没写。reasons:[{code, message, message_bi, ...}],code 见模块说明「保存时的校验」;
    message 是一句中文,message_bi 是悬停说明的两版 {en, zh}(path2_web/tip_text.py,zh 即 message)。"""

    def __init__(self, reasons: list[dict]):
        self.reasons = reasons
        super().__init__("; ".join(r["message"] for r in reasons))


@dataclass(frozen=True)
class _Batch:
    """一个批次文件。stem 是文件名去掉 .json,也是操作引用 `<stem>#<i>` 的前缀;drafted 是会话代写那一批的起草题题号
    (模块说明「会话代写的批次」),别的批次为 None。"""
    stem: str
    machine: str
    ts: str
    seq: int
    data_fingerprint: str | None
    ops: tuple
    drafted: str | None = None


@dataclass
class _Replay:
    """重放的结果。values:(kind, id) → 当前值,None 为已删,键按第一次出现的先后;
    last:(kind, id) → 最后一次修改 {ref, machine, ts};conflicts、unsynced:按重放先后(模块说明「重放与冲突」)。"""
    values: dict = field(default_factory=dict)
    last: dict = field(default_factory=dict)
    conflicts: list = field(default_factory=list)
    unsynced: list = field(default_factory=list)
    merges: list = field(default_factory=list)          # 认出的合并,按重放先后(read_annotations 再筛还能拆回的)
    last_merge: dict = field(default_factory=dict)      # 词编号 → 最后一次合并掉它的那条(按框或按引用);写回就拿掉
    blind: dict = field(default_factory=dict)           # 盲看标记编号 → 它第一次以盲看标记(source 不是 picked)出现时的值
    names: dict = field(default_factory=dict)           # 词编号 → 它叫过的名字,按第一次叫它的先后、不重复
    merged_into: dict = field(default_factory=dict)     # 词编号 → 删掉它的那一批认出它并进了谁(按框或按引用);写回就拿掉
    drafted: list = field(default_factory=list)         # 会话代写的批次,按重放先后(模块说明「会话代写的批次」)
    sample_judged: dict = field(default_factory=dict)   # (pattern, 股票, 日期) → 页面上这一天的样本最后一次变的修改(_judge_place)


# ---------------------------------------------------------------- 读

def read_annotations(cfg: dict, *, as_of: dict[str, int] | None = None) -> dict:
    """重放标注目录里的全部批次文件,返回当前标注。会话和 GET /annotations 都经这一个函数读。

    as_of:{机器名: 序号},给了就只重放「这台机器的序号 ≤ as_of.get(机器名, 0)」的批次,读出会话定格那时的
    状态(模块说明「怎么用」);指向被截批次的 base 记进 unsynced,状态不受影响。conflicts、unsynced、
    violations、fingerprint、merges、revs、next_seq 都只反映截出的那部分(这时的 revs、next_seq 不能拿来写);
    ignored_files、machines 照全部文件算。

    返回 {state, conflicts, unsynced, violations, fingerprint, merges, name_history, revs, next_seq, ignored_files,
    machines, sample_judged}:
    - state:模块说明「状态的形状」;
    - conflicts:[{kind, id, base, later: {ref, machine, ts}, earlier: {ref, machine, ts}}],
      later 是没看到 earlier 就改了同一对象的那次修改(它生效);
    - unsynced:[{kind, id, base, ref}],ref 这条修改依据的 base 本机还没有(那个文件还没同步到);
    - violations:当前状态里越过样本日、或不在这只股票上的成员框(两台机器的修改合起来造成的),以及创建后
      被删或被改的盲看标记(同步来的修改不经保存校验),格式同 BatchRejected.reasons;
    - fingerprint:{local, local_error, local_error_bi, recorded: [{fingerprint, batches}], consistent}。local 是
      本机副本的指纹(读不到为 null,原因在 local_error,悬停说明的两版在 local_error_bi;读得到时两者都为 null);
      recorded 是各批记下的指纹及批数;有任何一批与本机不同,或本机读不到,consistent 为 false;
    - merges:[{ref, machine, ts, feature, into, boxes: [{id, before, after}], texts?: [{kind, id, before, after}]}],
      还能拆回的合并(模块说明「改名、合并与名字历史」):feature 是被删的词删之前的值,into 是并进的词,boxes 的
      before / after 是那些框在这一批改前、改后的值(带 symbol;按引用认出的合并可以没有框),texts 是同一批里原话少了
      写着被删的词名字的原子的反馈、样本(带 symbol)、pattern 改前改后的值(kind 是 feedback / sample / pattern,
      pattern 的 id 是名字;没有就不带),按重放先后排;
    - name_history:{features: [{id, former_names, deleted?, survivor?}], by_name: {旧名: [词编号…]}},同一节;
    - revs:{kind: {id: 最后一次修改的引用}},含已删的对象,写操作时取作 base;
    - next_seq:下一个可用的编号序号;
    - ignored_files:文件名不合格、没参与重放的非隐藏文件;
    - machines:{机器名: {through: n}},按机器名排,n 是这台机器从 1 起连续到齐的最大批次序号(_machines)。
    - sample_judged:[{pattern, symbol, date, ref}],页面上某个 pattern、某只股票、某一天的样本最后一次变的那条修改
      (放了、改了正负、挪进挪出这一天或这个 pattern、删了;只改成员框、note 不算),按 pattern、股票、日期排。
      他在对话里对整天下的判断和页面上同一天的样本取晚的时,页面一侧的时刻取它(path2_web/annotation/ledger.py
      「对话里的整天判断」;这一天页面上已经没有样本的,那边不看它)。

    标注目录不存在 → AnnotationDirMissing;批次文件读不懂 → AnnotationFileError;机器名不合格 → ValueError。
    """
    machine = machine_name(cfg)
    batches, ignored = _load_batches(annotation_dir(cfg))
    machines = _machines(batches)
    if as_of is not None:
        batches = [b for b in batches if b.seq <= as_of.get(b.machine, 0)]
    r = _replay(batches, legacy=_legacy_drafted(cfg))
    local, local_error = _local_fingerprint(cfg)      # 读不到时是原因的两版,原字段取中文版(即原话)
    counts: dict = {}
    for b in batches:
        counts[b.data_fingerprint] = counts.get(b.data_fingerprint, 0) + 1
    revs: dict = {kind: {} for kind in KINDS if kind not in _ADDED_KINDS}    # 后加的 kind 用到了才出键
    for (kind, oid), last in r.last.items():
        revs.setdefault(kind, {})[oid] = last["ref"]
    recorded = next(iter(counts)) if len(counts) == 1 else None
    return {
        "state": _state(r.values, machine, recorded, r.drafted),
        "conflicts": r.conflicts,
        "unsynced": r.unsynced,
        "violations": _causality(r.values, touched=None) + _blind_changes(r.blind, r.values, touched=None)
                      + _cut_duplicates(r.values, touched=None) + _answered_twice(r.values, touched=None)
                      + _day_said_twice(r.values, touched=None),
        "fingerprint": {
            "local": local,
            "local_error": local_error and local_error["zh"],
            "local_error_bi": local_error,
            "recorded": [{"fingerprint": fp, "batches": n}
                         for fp, n in sorted(counts.items(), key=lambda kv: (kv[0] is None, kv[0] or ""))],
            "consistent": local is not None and all(fp == local for fp in counts),
        },
        "merges": [m for m in r.merges if r.values.get(("feature", m["feature"]["id"])) is None
                   and m is r.last_merge.get(m["feature"]["id"])],
        "name_history": _name_history(r),
        "revs": revs,
        "sample_judged": [{"pattern": k[0], "symbol": k[1], "date": k[2], "ref": v["ref"]}
                          for k, v in sorted(r.sample_judged.items(), key=lambda kv: tuple(map(str, kv[0])))],
        "next_seq": _max_seq(r.values) + 1,
        "ignored_files": ignored,
        "machines": machines,
    }


def batch_changes(cfg: dict, stem: str) -> dict:
    """一个批次改了什么(会话认「旧反馈标准化那一批」时用:那一批写进去之前、之后各条记录的值)。

    stem 是批次文件名去掉 .json(读结果 revs 里引用的 `<stem>#<i>` 的前半)。按重放顺序把这一批之前的批次全部
    重放一遍,返回 {machine, seq, ops: [{kind, id, before, after}], drafted?}:machine、seq 是写它的机器和这台机器的第几批
    (和 as_of 比就知道某次定格包不包括它);before 是重放到这一批之前这个对象的值(新建为 None),after 是这一批写的
    值(删除为 None);值的形状同批次文件(带 symbol);drafted 只在会话代写的那一批上,是它的起草题题号。批次不在 →
    KeyError。只读,不写任何文件。"""
    batches, _ = _load_batches(annotation_dir(cfg))
    k = next((i for i, b in enumerate(batches) if b.stem == stem), None)
    if k is None:
        raise KeyError(f"标注目录里没有批次 {stem}")
    r = _replay(batches[:k])
    b = batches[k]
    out = {"machine": b.machine, "seq": b.seq,
           "ops": [{"kind": op["kind"], "id": op["id"], "before": r.values.get((op["kind"], op["id"])),
                    "after": op["value"]} for op in b.ops]}
    if b.drafted is not None:
        out["drafted"] = b.drafted
    return out


def answer_writes(cfg: dict) -> dict:
    """每道题先后写下过的作答(改过答案的也在内):{(pattern, 题号): [(修改引用, kind, 值), …]},按重放先后;值的形状同
    批次文件。删掉作答的修改不列;说明上的「不对」、反馈面板上的改判(question 为 None)不是哪道题的作答,不列。
    只读,不写任何文件。"""
    batches, _ = _load_batches(annotation_dir(cfg))
    out: dict = {}
    for b in batches:
        for i, op in enumerate(b.ops):
            v = op["value"]
            if v is None or not ((op["kind"] == "feedback" and v.get("source") == "asked")
                                 or (op["kind"] == "reply" and v["value"] != WRONG)):
                continue
            if v["question"] is not None:
                out.setdefault((v["pattern"], v["question"]), []).append((f"{b.stem}#{i}", op["kind"], v))
    return out


def record_history(cfg: dict, *, as_of: dict[str, int] | None = None) -> dict:
    """标注的历次修改 {records, cuts, renames},都按重放先后。records 是每条反馈、样本先后写成过什么 {编号: [(批次时间戳, 值), …]},
    cuts 同形、是切法记录;删掉的那次值为 None,值的形状同批次文件(带 symbol)。renames 是特征改名与合并
    [(批次时间戳, 原来的名字, 换成的名字)]:那一批里引用它的原话跟着换了字,不是他改了标注。as_of 同 read_annotations:只看
    定格那时有的批次。只读,不写任何文件。"""
    batches, _ = _load_batches(annotation_dir(cfg))
    if as_of is not None:
        batches = [b for b in batches if b.seq <= as_of.get(b.machine, 0)]
    out: dict = {"records": {}, "cuts": {}, "renames": []}
    where = {"feedback": out["records"], "sample": out["records"], "annotated_cut": out["cuts"]}
    names: dict = {}
    merged: dict = {}
    for m in _replay(batches).merges:
        merged.setdefault(m["ref"].rsplit("#", 1)[0], []).append(m)
    for b in batches:
        for op in b.ops:
            if op["kind"] in where:
                where[op["kind"]].setdefault(op["id"], []).append((b.ts, op["value"]))
            elif op["kind"] == "feature" and op["value"] is not None:
                old, new = names.get(op["id"]), op["value"]["name"]
                if old is not None and old != new:
                    out["renames"].append((b.ts, old, new))
                names[op["id"]] = new
        out["renames"] += [(b.ts, m["feature"]["name"], names[m["into"]]) for m in merged.get(b.stem, ()) if m["into"] in names]
    return out


def _machines(batches: list[_Batch]) -> dict:
    """{机器名: {"through": n}}:n 是这台机器的批次序号从 1 起连续到齐的最大值(缺 1 号时为 0),按机器名排。

    Syncthing 默认不按顺序拉文件,已到的最大序号之前可能还缺号,所以不取最大序号;同一台机器同一序号有两个
    文件(时间戳不同,两个后端进程同时写同一目录时才会出现)不影响连续判定。例外:这样的两个文件若先后到达,
    定格之后才到的那个序号不超过定格值,会被 as_of 包进去,下一轮不报。"""
    seqs: dict = {}
    for b in batches:
        seqs.setdefault(b.machine, set()).add(b.seq)
    out = {}
    for m in sorted(seqs):
        n = 0
        while n + 1 in seqs[m]:
            n += 1
        out[m] = {"through": n}
    return out


def _load_batches(adir: Path) -> tuple[list[_Batch], list[str]]:
    """读标注目录:返回(按重放顺序排好的批次, 文件名不合格的非隐藏文件名)。隐藏文件(写入中的临时文件、
    Syncthing 的 .stfolder 等)不看。"""
    if not adir.is_dir():
        raise AnnotationDirMissing(
            f"标注目录不存在: {adir}(主目录里应有这个目录;worktree 里它应是指向主目录的软链,见 .worktree-prep)")
    batches, ignored = [], []
    for name in _list_names(adir):
        if name.startswith("."):
            continue
        m = _FILE_RE.fullmatch(name)
        if m is None or not (adir / name).is_file():
            ignored.append(name)
            continue
        batches.append(_parse_batch(adir / name, m.group(1), m.group(2), int(m.group(3))))
    batches.sort(key=lambda b: (b.ts, b.machine, b.seq))
    return batches, sorted(ignored)


def _list_names(adir: Path) -> list[str]:
    """标注目录里的文件名(顺序随文件系统,重放不依赖它)。"""
    return os.listdir(adir)


def _parse_batch(path: Path, machine: str, ts: str, seq: int) -> _Batch:
    """读一个批次文件并校验:顶层形状、每条操作的 ts / machine 与文件名一致、操作与对象的形状。
    不合格 → AnnotationFileError(写明文件名与全部问题)。"""
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as e:
        raise AnnotationFileError(f"批次文件读不懂: {path.name}: {e}") from None
    problems = []
    keys = set(doc) - {_DRAFTED_KEY} if isinstance(doc, dict) else None
    if keys != set(_DOC_KEYS) or doc["schema"] != SCHEMA:
        problems.append(f"顶层应为 {{schema, data_fingerprint, ops}}(会话代写的另带 drafted),schema 为 {SCHEMA}")
    else:
        if doc["data_fingerprint"] is not None and not isinstance(doc["data_fingerprint"], str):
            problems.append("data_fingerprint 应为字符串或 null")
        if not isinstance(doc["ops"], list) or not doc["ops"]:
            problems.append("ops 应为非空数组")
        else:
            for i, op in enumerate(doc["ops"]):
                if not isinstance(op, dict) or set(op) != set(_STORED_OP_KEYS):
                    problems.append(f"第 {i} 条应为 {{{', '.join(_STORED_OP_KEYS)}}}")
                elif op["ts"] != ts or op["machine"] != machine:
                    problems.append(f"第 {i} 条的 ts / machine 与文件名不一致")
                else:
                    problems += [f"第 {i} 条: {p}" for p in _op_problems(op)]
            if _DRAFTED_KEY in doc and not problems:
                problems += _drafted_problems(doc[_DRAFTED_KEY], doc["ops"])
    if problems:
        raise AnnotationFileError(f"批次文件读不懂: {path.name}: " + "; ".join(problems))
    drafted = doc[_DRAFTED_KEY]["question"] if _DRAFTED_KEY in doc else None
    return _Batch(path.name[:-len(".json")], machine, ts, seq, doc["data_fingerprint"], tuple(doc["ops"]), drafted)


# check: verdict
def _drafted_problems(mark, ops) -> list[str]:
    """批次顶层的会话代写标记 {question: 题号} 与这一批的形状(模块说明「会话代写的批次」)。"""
    if not isinstance(mark, dict) or set(mark) != {"question"} or not isinstance(mark["question"], str) \
            or not _QUESTION_RE.fullmatch(mark["question"]):
        return [f"drafted 应为 {{question: 题号 q-<机器名>-<n>}},实为 {mark!r}"]
    return _drafted_shape_problems(ops)


def _replay(batches: list[_Batch], legacy: frozenset = frozenset()) -> _Replay:
    """按给定顺序(已按时间戳、机器名、序号排好)逐条重放,每条都生效。base 指向本机没有的修改 → 记 unsynced;
    否则 base 不是当时的最后一次修改 → 记冲突。

    base 若在本机,一定已经重放过:写它的那台机器当时有 base 所在的文件,时间戳排在那个文件之后。
    每一批重放完,顺带认出其中的合并(_note_merges);盲看标记第一次出现时的值记进 blind;会话代写的批次(带标记的,
    或 legacy 里点名、形状合格的那几批)记进 drafted。"""
    r = _Replay()
    present = {f"{b.stem}#{i}" for b in batches for i in range(len(b.ops))}
    for b in batches:
        before = {(op["kind"], op["id"]): r.values.get((op["kind"], op["id"])) for op in b.ops}
        for i, op in enumerate(b.ops):
            key = (op["kind"], op["id"])
            prev = r.last.get(key)
            this = {"ref": f"{b.stem}#{i}", "machine": b.machine, "ts": b.ts}
            if op["base"] is not None and op["base"] not in present:
                r.unsynced.append({"kind": key[0], "id": key[1], "base": op["base"], "ref": this["ref"]})
            elif op["base"] != (prev["ref"] if prev else None):
                r.conflicts.append({"kind": key[0], "id": key[1], "base": op["base"],
                                    "later": this, "earlier": prev})
            if key[0] == "sample":
                _judge_place(r, r.values.get(key), op["value"], this)
            r.values[key] = op["value"]
            r.last[key] = this
            if key[0] == "feedback" and op["value"] is not None and op["value"]["source"] not in EDITABLE_SOURCES:
                r.blind.setdefault(key[1], op["value"])
            if key[0] == "feature" and op["value"] is not None:
                names = r.names.setdefault(key[1], [])
                if op["value"]["name"] not in names:
                    names.append(op["value"]["name"])
                r.merged_into.pop(key[1], None)          # 写回(拆回)了:之前那次合并不再算,以后再删也不认回来
                r.last_merge.pop(key[1], None)
        _note_merges(r, b, before)
        if b.drafted is not None or (b.stem in legacy and not _drafted_shape_problems(b.ops)):
            op = b.ops[0]
            r.drafted.append({"batch": b.stem, "question": b.drafted, "kind": op["kind"], "id": op["id"],
                              "before": before[(op["kind"], op["id"])], "after": op["value"]})
    return r


def _judge_place(r: _Replay, old, new, this: dict) -> None:
    """一条样本修改动了哪几天的整天判断:放下、删掉、挪了日子或 pattern,新旧两处都算变了;只改正负,那一处算变了;
    只改成员框、note 等别的字段不算(read_annotations 的 sample_judged)。"""
    place = lambda v: (v.get("pattern"), v.get("symbol"), v.get("date")) if v is not None else None   # noqa: E731
    a, b = place(old), place(new)
    if a != b:
        for p in (a, b):
            if p is not None:
                r.sample_judged[p] = this
    elif b is not None and old.get("judgment") != new.get("judgment"):
        r.sample_judged[b] = this


def _legacy_drafted(cfg: dict) -> frozenset:
    """配置 drafted_legacy 点名的旧批次(标记出现之前会话代写的,模块说明「会话代写的批次」)。"""
    names = cfg.get("drafted_legacy") or ()
    if isinstance(names, str) or not all(isinstance(n, str) for n in names):
        raise ValueError(f"配置 drafted_legacy 应为批次文件名(去掉 .json)的列表,实为 {names!r}")
    return frozenset(names)


# check: verdict
def _drafted_shape_problems(ops) -> list[str]:
    """会话代写的批次的形状(模块说明「会话代写的批次」):恰好一条操作,改一个 pattern 或特征,value 不为 null。"""
    if len(ops) != 1:
        return [f"会话代写的批次只能有一条操作,这一批有 {len(ops)} 条"]
    op = ops[0]
    if op.get("kind") not in DRAFTED_KINDS:
        return [f"会话代写的批次只改 {' / '.join(DRAFTED_KINDS)},这一条是 {op.get('kind')!r}"]
    if op.get("value") is None:
        return ["会话代写的批次不删对象"]
    return []


def _note_merges(r: _Replay, b: _Batch, before: dict) -> None:
    """认出这一批里的合并:删掉一个词,同一批又把它的东西改指别的词(两种形状见模块说明「改名、合并与名字历史」)。
    before 是这一批每个对象改前的值。先按框认,认不出再按引用认(_merged_by_mentions)。两种认出的都进 merges
    (页面拆回用,带上这一批里换掉它名字的原话,_merged_texts)、记进 merged_into。"""
    owners = None                                       # 这一批重放完时:名字 → 叫这个名字的词编号(用到才算)
    for i, op in enumerate(b.ops):
        old = before[("feature", op["id"])] if op["kind"] == "feature" else None
        if op["value"] is not None or old is None:
            continue
        fid, boxes, into = op["id"], [], None
        for bop in b.ops:
            was, now = before[("box", bop["id"])] if bop["kind"] == "box" else None, bop["value"]
            if was is None or now is None:
                continue
            as_feature = was["feature"] == fid and now["feature"] != fid
            as_attr = fid in was.get("attrs", {}) and fid not in now.get("attrs", {})
            if not (as_feature or as_attr):
                continue
            boxes.append({"id": bop["id"], "before": was, "after": now})
            if into is None and as_feature:
                into = now["feature"]
        if into is None:
            into = next((k for x in boxes for k in x["after"].get("attrs", {}) if k not in x["before"].get("attrs", {})),
                        None)
        if not (boxes and into is not None):
            if owners is None:
                owners = {}
                for (kind, oid), v in r.values.items():
                    if kind == "feature" and v is not None:
                        owners.setdefault(v["name"], []).append(oid)
            into = _merged_by_mentions(b, before, r.names.get(fid, ()), owners)
        if into is not None:
            m = {"ref": f"{b.stem}#{i}", "machine": b.machine, "ts": b.ts, "feature": old, "into": into, "boxes": boxes}
            texts = _merged_texts(b, before, r.names.get(fid, ()))
            if texts:
                m["texts"] = texts
            r.merges.append(m)
            r.last_merge[fid] = m
            r.merged_into[fid] = into


def _lost_names(b: _Batch, before: dict, names):
    """这一批里改了的、原话少了写着 names 里某个名字的原子的各条记录(带文字的种类,见 _TEXT_KEYS),按这一批里的先后:
    逐条给出 (op, 改前的值, 各原子多出来的字数)。"""
    for op in b.ops:
        was, now = before[(op["kind"], op["id"])], op["value"]
        if op["kind"] not in _TEXT_KEYS or was is None or now is None:
            continue
        old, new = _atom_counts(op["kind"], was), _atom_counts(op["kind"], now)
        if any(n in old - new for n in names):
            yield op, was, new - old


def _merged_by_mentions(b: _Batch, before: dict, names, owners: dict) -> str | None:
    """按引用认合并:同一批改了的记录里,有原话少了写着被删的词叫过的名字(names)的原子、又多了写着别的词名字的
    原子。多出来的名字按这一批重放完时的词解(owners:名字 → 词编号);对到的词恰好一个才算,不止一个(重名,或换成
    了几个不同的词)就不认。返回并进的词编号,认不出为 None。"""
    targets: list = []
    for _op, _was, gained in _lost_names(b, before, names):
        targets += [t for n in gained for t in owners.get(n, ()) if t not in targets]
    return targets[0] if len(targets) == 1 else None


def _merged_texts(b: _Batch, before: dict, names) -> list[dict]:
    """这一批里原话少了写着被删的词叫过的名字(names)的原子的那几条反馈、样本、pattern:[{kind, id, before, after}],
    改前改后的值(反馈、样本带 symbol),按这一批里的先后。拆回时照它把换掉的字换回来。"""
    return [{"kind": op["kind"], "id": op["id"], "before": was, "after": op["value"]}
            for op, was, _gained in _lost_names(b, before, names) if op["kind"] in ("feedback", "sample", "pattern")]


def _atom_counts(kind: str, v: dict) -> Counter:
    """一条记录上那段文字(text_marks)里,各原子的字出现几次。"""
    m = text_marks(kind, v)
    return Counter(m["text"][start:end] for start, end in m["atoms"])


def _name_history(r: _Replay) -> dict:
    """名字历史(模块说明「改名、合并与名字历史」):{features, by_name}。按词第一次出现的先后,两台机器读出一样。"""
    features, by_name = [], {}
    for (kind, fid), v in r.values.items():
        if kind != "feature" or fid not in r.names:
            continue
        former = [n for n in r.names[fid] if v is None or n != v["name"]]
        if not former:
            continue
        entry = {"id": fid, "former_names": former}
        if v is None:
            entry["deleted"] = True
            survivor = _merge_end(r, fid)
            if survivor is not None:
                entry["survivor"] = survivor
        features.append(entry)
    unsure = {n for e in features if e.get("deleted") for n in e["former_names"]}    # 已删的词叫过的名字
    for e in features:
        if not e.get("deleted"):
            for n in e["former_names"]:
                if n not in unsure:
                    by_name.setdefault(n, []).append(e["id"])
    return {"features": features, "by_name": by_name}


def _merge_end(r: _Replay, fid: str) -> str | None:
    """被并掉的词最后留下的是哪个词:顺着 merged_into 跟到第一个还在的词。跟到一个删掉了、又没认出并进谁的词,
    或绕回走过的词(两台机器同步前各并一次,同步来的不经保存校验)→ None。"""
    seen = {fid}
    cur = r.merged_into.get(fid)
    while cur is not None and r.values.get(("feature", cur)) is None:
        if cur in seen:
            return None
        seen.add(cur)
        cur = r.merged_into.get(cur)
    return cur


def _state(values: dict, machine: str, data_fingerprint: str | None, drafted: list = ()) -> dict:
    """把重放出的对象排成「状态的形状」(模块说明)。框、样本、反馈、切法记录按 kind 分到各自的键;
    feedback、annotated_cuts 键只在这只股票有这种对象时才加;一张图里各键的先后固定(_CHART_ORDER)。
    回答记录不属于哪张图,放在顶层 replies(有才加这个键),按(pattern、题号、编号)排;会话代写的批次 drafted 同样
    有才加,按重放先后。"""
    features, patterns, replies, charts = [], [], [], {}
    for (kind, _), v in values.items():
        if v is None:
            continue
        if kind == "feature":
            features.append(_ordered(kind, v))
        elif kind == "pattern":
            patterns.append(_ordered(kind, v))
        elif kind == "reply":
            replies.append(_ordered(kind, v))
        else:
            chart = charts.setdefault(v["symbol"], {"symbol": v["symbol"], "boxes": [], "samples": []})
            chart.setdefault(_CHART_KEY[kind], []).append(_ordered(kind, v))
    for chart in charts.values():
        chart["boxes"].sort(key=lambda b: (b["start"], b["end"], b["id"]))
        chart["samples"].sort(key=lambda s: (s["date"], s["id"]))
        if "feedback" in chart:
            chart["feedback"].sort(key=lambda f: (f["start"], f["end"], f["id"]))
        if "annotated_cuts" in chart:
            chart["annotated_cuts"].sort(key=_cut_order)
    out = {"machine": machine, "data_fingerprint": data_fingerprint,
           "features": features, "patterns": patterns,
           "charts": [{k: charts[s][k] for k in _CHART_ORDER if k in charts[s]} for s in sorted(charts)]}
    if replies:
        out["replies"] = sorted(replies, key=lambda x: (x["pattern"], x["question"] or "", _seq_key(x["id"])))
    if drafted:
        out["drafted"] = list(drafted)
    return out


def _seq_key(oid: str) -> tuple:
    """带机器名的编号按(序号、机器名)排:同一序列里先取的号在前。"""
    m = _ID_RE.fullmatch(oid)
    return (int(m.group(3)), m.group(2)) if m else (0, oid)


def _cut_order(c: dict) -> tuple:
    """一张图里切法记录的先后:按 node,再按用户那段(cut_span;没有段的排在这个 node 最前),再按编号。"""
    lo, hi = cut_span(c) or ("", "")
    return c["node"], lo, hi, c["id"]


def _ordered(kind: str, v: dict) -> dict:
    """对象按固定键序拷一份,去掉 symbol(状态里按它分到 charts)。"""
    required, optional = _VALUE_KEYS[kind]
    return {k: v[k] for k in (*required, *optional) if k in v and k != "symbol"}


def _max_seq(values: dict) -> int:
    """全部文件里用过的最大编号序号(两台机器、含已删的对象),没有为 0。"""
    return max((int(_ID_RE.fullmatch(oid).group(3)) for kind, oid in values if kind in _ID_LETTER), default=0)


def _local_fingerprint(cfg: dict) -> tuple[str | None, dict | None]:
    """本机训练段副本的指纹:(指纹, None),读不到时 (None, 原因的两版 bi)。副本目录取配置的 view_dataset_dir。
    原因的中文版即原来的原话(读结果的 local_error);异常的原文是数据,两版相同。"""
    if not cfg.get("view_dataset_dir"):
        return None, bi("view_dataset_dir is not set in the config", "配置里没有 view_dataset_dir")
    try:
        return read_fingerprint(view_dataset_dir(cfg)), None
    except (OSError, ValueError) as e:      # 没有清单(ManifestMissing)、读不了、格式不对
        return None, bi(str(e), str(e))


# ---------------------------------------------------------------- 写

# check: verdict
def append_batch(cfg: dict, ops, *, now: dt.datetime | None = None, drafted: str | None = None) -> str:
    """校验一批操作 [{kind, id, base, value}],通过就在标注目录里新写一个批次文件,返回它的文件名。

    now:保存时刻(带时区),缺省取当前 UTC 时刻;测试用它模拟两台机器的钟。
    drafted:会话代写定义时给起草题的题号,这一批带上会话代写的标记(模块说明「会话代写的批次」;形状不对整批拒收,
    code bad_drafted);页面保存不给。
    没通过 → BatchRejected(一条也不写);标注目录不存在 → AnnotationDirMissing;机器名不合格 → ValueError。
    """
    adir = annotation_dir(cfg)
    machine = machine_name(cfg)
    reasons = _envelope_reasons(ops)
    if not reasons and drafted is not None:
        reasons = [_reason("bad_drafted", f"session-drafted batch: {p}", f"会话代写的批次:{p}")
                   for p in _drafted_problems({"question": drafted}, ops)]
    if reasons:
        raise BatchRejected(reasons)
    fingerprint, _ = _local_fingerprint(cfg)
    with _write_lock:
        batches, _ = _load_batches(adir)
        r = _replay(batches)
        reasons = _batch_reasons(r, ops, machine)
        if reasons:
            raise BatchRejected(reasons)
        ts = _next_ts(now or dt.datetime.now(dt.timezone.utc), batches)
        seq = 1 + max((b.seq for b in batches if b.machine == machine), default=0)
        name = f"{machine}-{ts}-{seq}.json"
        doc = {"schema": SCHEMA, "data_fingerprint": fingerprint,
               **({_DRAFTED_KEY: {"question": drafted}} if drafted is not None else {}),
               "ops": [{"ts": ts, "machine": machine, **{k: op[k] for k in _OP_KEYS}} for op in ops]}
        _write_new(adir / name, json.dumps(doc, ensure_ascii=False, indent=1) + "\n")
    return name


def _reason(code: str, en: str, zh: str, **context) -> dict:
    """一条拒绝原因:{code, message, message_bi, 涉及的 op 序号或样本、框编号}。message 是中文版(即 zh),
    message_bi 是悬停说明的两版(path2_web/tip_text.py)。"""
    return {"code": code, "message": zh, "message_bi": bi(en, zh), **context}


def _envelope_reasons(ops) -> list[dict]:
    """不看现有标注就能查的:每条操作与对象的形状、一批里有没有重复对象。"""
    if not isinstance(ops, list) or not ops:
        return [_reason("bad_op", "ops should be a non-empty array", "ops 应为非空数组")]
    out, seen = [], set()
    for i, op in enumerate(ops):
        if not isinstance(op, dict) or set(op) != set(_OP_KEYS):
            out.append(_reason("bad_op", f"op {i} should be {{kind, id, base, value}}",
                               f"第 {i} 条应为 {{kind, id, base, value}}", op=i))
            continue
        problems = _op_problems(op)
        # p 是逐字段的形状问题(_op_problems 写的中文原话),两版里都原样带着
        out += [_reason("bad_op", f"op {i}: {p}", f"第 {i} 条：{p}", op=i) for p in problems]
        if not problems:
            key = (op["kind"], op["id"])
            if key in seen:
                out.append(_reason("duplicate_op", f"op {i}: {key[0]} {key[1]} appears more than once in this batch",
                                   f"第 {i} 条：{key[0]} {key[1]} 在这一批里出现了不止一次", op=i))
            seen.add(key)
    return out


def _batch_reasons(r: _Replay, ops: list[dict], machine: str) -> list[dict]:
    """对照现有标注查的:编号、删除与 base 的对象是否存在,改完以后的因果,以及盲看标记有没有被删改。"""
    out = []
    for i, op in enumerate(ops):
        kind, oid = op["kind"], op["id"]
        if (kind, oid) in r.values:
            if op["base"] is None and kind in _ID_LETTER:
                out.append(_reason("id_taken", f"op {i}: id {oid} is already used; take ids for new objects from next_seq",
                                   f"第 {i} 条：编号 {oid} 已经用过，新建对象请按 next_seq 取号", op=i))
        elif op["value"] is None or op["base"] is not None:
            out.append(_reason("bad_op", f"op {i}: {kind} {oid} never existed, so it cannot be deleted or edited",
                               f"第 {i} 条：{kind} {oid} 从没出现过，不能删除或基于它修改", op=i))
        elif kind in _ID_LETTER and _ID_RE.fullmatch(oid).group(2) != machine:
            out.append(_reason("bad_new_id", f"op {i}: the new {oid} does not carry this machine's name {machine}",
                               f"第 {i} 条：新建的 {oid} 不带本机机器名 {machine}", op=i))
    after = {**r.values, **{(op["kind"], op["id"]): op["value"] for op in ops}}
    fb_touched = {op["id"] for op in ops if op["kind"] == "feedback"}
    cut_touched = {op["id"] for op in ops if op["kind"] == "annotated_cut"}
    answer_touched = {(op["kind"], op["id"]) for op in ops if op["kind"] in ("feedback", "reply")}
    return out + _reference_save_rules(r, ops) + _causality(after, touched={(op["kind"], op["id"]) for op in ops}) \
        + _issue_diverged(after, fb_touched) + _line_issue_diverged(after, fb_touched) \
        + _blind_changes(r.blind, after, touched=fb_touched) + _cut_duplicates(after, touched=cut_touched) \
        + _answered_twice(after, answer_touched) + _day_said_twice(after, answer_touched)


_RANGE_KEYS = ("start", "end", "target")     # 这三样有一样变了,就是改了起止(拖竖带的边)


def own_feedback(v: dict) -> bool:
    """这条反馈这种记录算不算用户的反馈(侧栏列它、判它在当前 app 下的状态):他自己挑的(picked),和题带出的作答里
    答「不是」的(asked、answer 为 neg)。盲看标记、答「是」的作答不算。"""
    return v.get("source") == "picked" or (v.get("source") == "asked" and v.get("answer") == "neg")


def blind_mark(v: dict) -> bool:
    """这条反馈这种记录是不是盲看标记(source 不是 picked、asked;创建后不能删、不能改)。题带出的作答不是。"""
    return v.get("source") not in EDITABLE_SOURCES


def answer_records(values: dict) -> dict:
    """每道题现有的作答:{(pattern, 题号): [(kind, 编号), …]}。作答是题带出的作答(反馈、source 为 asked)与回答记录
    (reply);values 是 (kind, 编号) → 值(None 为已删,不算)。"""
    out: dict = {}
    for (kind, oid), v in values.items():
        if not isinstance(v, dict):
            continue
        if (kind == "feedback" and v.get("source") == "asked") or kind == "reply":
            if _nonempty(v.get("pattern")) and _nonempty(v.get("question")):
                out.setdefault((v["pattern"], v["question"]), []).append((kind, oid))
    return out


def _answered_twice(values: dict, touched: set) -> list[dict]:
    """一道题只有一个现在的作答(模块说明「回答记录」):本批动到的作答所答的题,改完以后不能有两条作答。要换答法,
    同一批里把原来那条删掉。两台机器同步前各答一次的,读的时候列在 violations 里(touched 为 None 时查全部)。"""
    out = []
    for (pattern, qid), recs in sorted(answer_records(values).items()):
        if len(recs) < 2 or (touched is not None and not any(r in touched for r in recs)):
            continue
        ids = ", ".join(oid for _, oid in sorted(recs, key=lambda r: r[1]))
        out.append(_reason("question_answered",
                           f"question {qid} of {pattern} has more than one answer ({ids}): a question keeps one answer; "
                           "to change it, delete the old one in the same batch",
                           f"{pattern} 的题 {qid} 有不止一条作答（{ids}）：一道题只留一个作答，要换答法就在同一批里删掉原来那条",
                           question=qid, pattern=pattern))
    return out


def day_replies(values: dict) -> dict:
    """他对某一天说的「还算 / 不算」(回答记录 upheld / cleared,模块说明「回答记录」末段):{(pattern, 反馈编号, 日期):
    [编号, …]};values 是 (kind, 编号) → 值(None 为已删,不算)。"""
    out: dict = {}
    for (kind, oid), v in values.items():
        if kind == "reply" and isinstance(v, dict) and v.get("value") in DAY_REPLIES:
            out.setdefault((v.get("pattern"), v.get("feedback"), v.get("date")), []).append(oid)
    return out


def _day_said_twice(values: dict, touched: set | None) -> list[dict]:
    """同一条反馈的同一天只留一条「还算 / 不算」(模块说明「回答记录」末段):本批动到的这种记录改完以后同一天不能有
    两条;要换说法,同一批里删掉原来那条。touched 为 None 时查全部(读的时候报 violations)。"""
    out = []
    for (pattern, fid, day), ids in sorted(day_replies(values).items(), key=lambda kv: tuple(map(str, kv[0]))):
        if len(ids) < 2 or (touched is not None and not any(("reply", i) in touched for i in ids)):
            continue
        listed = ", ".join(sorted(ids))
        out.append(_reason("day_said_twice",
                           f"{fid} {day} of {pattern} is said more than once ({listed}): a day keeps one upheld / cleared; "
                           "to change it, delete the old one in the same batch",
                           f"{pattern} 的 {fid} {day} 有不止一条「还算 / 不算」（{listed}）：同一天只留一条，要换说法就在同一批里"
                           "删掉原来那条", pattern=pattern, feedback=fid, date=day))
    return out


def _reference_save_rules(r: _Replay, ops: list[dict]) -> list[dict]:
    """反馈(picked,以及题带出的作答 asked)的 reference 三条保存规则(模块说明「反馈」):新建(编号从没出现过)的
    必须带;起止没变的修改,原来带着的必须原样带着、原来没有的照样存得进;改了起止的必须带(页面按当前版重取)。
    删掉之后的写回不查。"""
    out = []
    for i, op in enumerate(ops):
        v = op["value"]
        if op["kind"] != "feedback" or not isinstance(v, dict) or v.get("source") not in EDITABLE_SOURCES:
            continue
        key = ("feedback", op["id"])
        if key not in r.values:
            if "reference" not in v:
                out.append(_reason("bad_op", f"op {i}: the new feedback {op['id']} must carry reference (the 基准 event 起止 "
                                             "of the hits buying on that day, in that range or in that family)",
                                   f"第 {i} 条：新建的 feedback {op['id']} 必须带 reference（当天、这段日期或"
                                   "这一族在买的 hit 的基准 event 起止）", op=i))
            continue
        old = r.values[key]
        if not isinstance(old, dict):
            continue
        if any(v.get(k) != old.get(k) for k in _RANGE_KEYS):
            if "reference" not in v:
                out.append(_reason("bad_op", f"op {i}: feedback {op['id']} changed its start or end, so it must carry "
                                             "reference re-taken under the current version (the 基准 event 起止 of the hits "
                                             "buying in the new range)",
                                   f"第 {i} 条：feedback {op['id']} 改了起止，必须带按当前版重取的 reference"
                                   "（新范围里在买的 hit 的基准 event 起止）", op=i))
        elif "reference" in old and v.get("reference") != old["reference"]:
            out.append(_reason("bad_op", f"op {i}: the reference of feedback {op['id']} cannot be changed or removed once "
                                         "written (to change it, drag an edge of the feedback's band to change its start "
                                         "or end; it is re-taken under the current version)",
                               f"第 {i} 条：feedback {op['id']} 的 reference 写下后不能改、不能去掉"
                               "（要换就拖竖带的边改起止，按当前版重取）", op=i))
    return out


def _issue_content(v: dict) -> tuple:
    """一条反馈里属于 issue 的内容(pattern、note、nodes、note_exits):带同一个 issue 值的各处,这个元组必须相同。
    nodes、note_exits 不论顺序(退出算内容:同一段字,退掉的各处也一样);answer、dag 不属于 issue 内容,各处不同
    也不算。"""
    nodes = v.get("nodes", [])
    exits = v.get("note_exits", [])
    return (v.get("pattern"), v.get("note"),
            tuple(sorted(map(str, nodes))) if isinstance(nodes, list) else repr(nodes),
            tuple(sorted(map(_exit_key, exits))) if isinstance(exits, list) else repr(exits))


def _issue_diverged(values: dict, touched: set) -> list[dict]:
    """带同一个 issue 值的各处反馈内容必须相同:只查本批动到的反馈所带的 issue,每个 issue 至多报一条。"""
    issues = {v["issue"] for (kind, oid), v in values.items()
              if kind == "feedback" and oid in touched and isinstance(v, dict) and _nonempty(v.get("issue"))}
    out = []
    for issue in sorted(issues):
        members = sorted((oid, v) for (kind, oid), v in values.items()
                         if kind == "feedback" and isinstance(v, dict) and v.get("issue") == issue)
        first_id, first = members[0]
        differ = [oid for oid, v in members[1:] if _issue_content(v) != _issue_content(first)]
        if differ:
            out.append(_reason("issue_diverged",
                               f"every place of issue {issue} should have the same content (pattern, note, nodes): "
                               f"{', '.join(differ)} differ from {first_id}",
                               f"issue {issue} 的各处内容应相同（pattern、note、nodes）："
                               f"{', '.join(differ)} 与 {first_id} 不一样",
                               issue=issue))
    return out


def _line_issue_diverged(values: dict, touched: set) -> list[dict]:
    """共享的一行(lines 里带同一个 issue 值的各行)原话连同原子、退出必须相同:只查本批动到的反馈的行上带的 issue,
    每个 issue 至多报一条。行首(nodes、stretch)和 from 不属于共享内容,各处各管各的。
    行上的 issue 和旧形状的顶层 issue 各比各的(_issue_diverged)。"""
    issues = {line["issue"] for (kind, oid), v in values.items()
              if kind == "feedback" and oid in touched and isinstance(v, dict)
              for line in v.get("lines", []) if "issue" in line}
    out = []
    for issue in sorted(issues):
        members = sorted(((oid, i, line["body"]) for (kind, oid), v in values.items()
                          if kind == "feedback" and isinstance(v, dict)
                          for i, line in enumerate(v.get("lines", [])) if line.get("issue") == issue),
                         key=lambda m: (m[0], m[1]))
        first_id, first_i, first_body = members[0]
        differ = [(oid, i) for oid, i, body in members[1:] if body != first_body]
        if differ:
            out.append(_reason("issue_diverged",
                               f"the shared line {issue} should have the same words (主动引用 and exits included) everywhere: "
                               f"{', '.join(f'{oid} line {i + 1}' for oid, i in differ)} differ from "
                               f"{first_id} line {first_i + 1}",
                               f"共享的一行 {issue} 各处原话（连同主动引用、退出）应相同："
                               f"{', '.join(f'{oid} 第 {i + 1} 行' for oid, i in differ)} 与 {first_id} 第 {first_i + 1} 行不一样",
                               issue=issue))
    return out


def _cut_duplicates(values: dict, touched: set | None) -> list[dict]:
    """切法记录的身份:同一只股票、同一个 app、同一个 node 上,用户那段(cut_span)共用至少一根 K 线的是同一份,
    只能存一份。只比日期字符串(端点都是交易日,闭区间相交就共用一根 K 线),不看 app 版本。没有段的(不带日期
    的补认)不和谁相交。

    touched 为 None 时查全部(读的时候报 violations:两台机器各自新建、同步后才相交的);否则只报至少有一份是
    本批动到的那几对。每对报一条:cut 是本批动到的那份(都动到或读的时候取编号小的),other 是另一份。"""
    groups: dict = {}
    for (kind, oid), v in sorted(values.items(), key=lambda kv: kv[0][1]):
        if kind != "annotated_cut" or v is None:
            continue
        span = cut_span(v)
        if span is not None:
            groups.setdefault((v["symbol"], v["app_id"], v["node"]), []).append((oid, span))
    out = []
    for (symbol, app_id, node), cuts in groups.items():
        for i, (a, (alo, ahi)) in enumerate(cuts):
            for b, (blo, bhi) in cuts[i + 1:]:
                if alo > bhi or blo > ahi:
                    continue
                if touched is not None and a not in touched and b not in touched:
                    continue
                pair = [(a, alo, ahi), (b, blo, bhi)]
                if touched is not None and a not in touched:
                    pair.reverse()
                (cut, clo, chi), (other, olo, ohi) = pair
                out.append(_reason("annotated_cut_duplicate",
                                   f"切法记录 {cut} and {other} are on the same app ({app_id}) and the same node ({node}) "
                                   f"of {symbol}, and the user's spans {clo}～{chi} and {olo}～{ohi} share bars: one shape "
                                   "keeps only one 切法记录 per node; edit the existing one instead",
                                   f"切法记录 {cut} 与 {other} 在 {symbol} 同一个 app（{app_id}）、同一个 node（{node}）上，"
                                   f"用户那段 {clo}～{chi} 与 {olo}～{ohi} 共用 K 线：同一次形状同一 node 只存一份，"
                                   "要改就改已有的那份", cut=cut, other=other))
    return out


_BLIND_FREE_KEYS = ("note_exits",)      # 盲看标记创建后仍可增删的键:文字之外的退出(文字本身不动)


def _blind_changes(first: dict, values: dict, touched: set | None) -> list[dict]:
    """盲看标记创建后不能删、不能改:和它第一次以盲看标记出现时的值(first,_Replay.blind)比,
    被删或任何字段不同(含 source、多出或少了键)都算;只有 _BLIND_FREE_KEYS(note_exits)不比。

    和第一次出现时比、不和当前值比:同步来的修改已经改过它时,只许改回原样,不能接着改(也堵住先改成 picked
    再改)。
    touched 为 None 时查全部(读的时候报 violations);否则只查本批动到的反馈编号。"""
    out = []
    for fid, first_value in first.items():
        if touched is not None and fid not in touched:
            continue
        now = values.get(("feedback", fid))
        was = {k: x for k, x in first_value.items() if k not in _BLIND_FREE_KEYS}
        where = f"盲看标记 {fid}（{was['symbol']} {was['start']}）"
        where_en = f"blind mark {fid} ({was['symbol']} {was['start']})"
        if now is None:
            out.append(_reason("blind_immutable", f"{where_en} cannot be deleted once created; it was deleted here",
                               f"{where}创建后不能删，这里被删了", feedback=fid))
            continue
        now = {k: x for k, x in now.items() if k not in _BLIND_FREE_KEYS}
        if now != was:
            changed = ", ".join(sorted(k for k in set(was) | set(now) if k not in was or k not in now or was[k] != now[k]))
            out.append(_reason("blind_immutable", f"{where_en} cannot be changed once created; changed here: {changed}",
                               f"{where}创建后不能改，这里改了 {changed}", feedback=fid))
    return out


def _causality(values: dict, touched: set | None) -> list[dict]:
    """成员框的因果:每个成员框都在样本这只股票上,且终点不晚于样本日。

    touched 为 None 时查全部样本(读的时候报 violations);否则只查本批动到的样本,以及成员里有本批动到的框
    的样本——别处已有的问题不拦这一批。"""
    out = []
    for (kind, sid), s in values.items():
        if kind != "sample" or s is None:
            continue
        if touched is not None and ("sample", sid) not in touched \
                and not any(("box", bid) in touched for bid in s["members"]):
            continue
        for bid in s["members"]:
            box = values.get(("box", bid))
            if box is None or box["symbol"] != s["symbol"]:
                out.append(_reason("member_missing",
                                   f"member box {bid} of sample {sid} ({s['symbol']} {s['date']}) is not on this symbol "
                                   "(missing or deleted)",
                                   f"sample {sid}（{s['symbol']} {s['date']}）的 member box {bid} 不在这只股票上（不存在或已删）",
                                   sample=sid, box=bid))
            elif box["end"] > s["date"]:
                if touched is not None and ("box", bid) in touched:
                    out.append(_reason("box_crosses_sample_date",
                                       f"box {bid} changed to {box['start']}～{box['end']} crosses the sample date "
                                       f"{s['date']} of sample {sid}, which has it as a member box",
                                       f"框 {bid} 改成 {box['start']}～{box['end']}，跨过了以它为 member box 的 "
                                       f"sample {sid} 的 sample date {s['date']}", sample=sid, box=bid))
                else:
                    out.append(_reason("member_crosses_sample_date",
                                       f"member box {bid} of sample {sid} ends on {box['end']}, after the sample date "
                                       f"{s['date']}",
                                       f"sample {sid} 的 member box {bid} 终点 {box['end']} 晚于 sample date {s['date']}",
                                       sample=sid, box=bid))
    return out


def _next_ts(now: dt.datetime, batches: list[_Batch]) -> str:
    """这一批的时间戳:当前时刻(取到毫秒)与「已有文件最晚时间戳 + 1 毫秒」中较晚的那个。"""
    t = now.astimezone(dt.timezone.utc)
    t = t.replace(microsecond=t.microsecond // 1000 * 1000)
    if batches:
        t = max(t, _parse_ts(max(b.ts for b in batches)) + dt.timedelta(milliseconds=1))
    return t.strftime("%Y%m%dT%H%M%S") + f".{t.microsecond // 1000:03d}Z"


def _parse_ts(ts: str) -> dt.datetime:
    """`YYYYMMDDTHHMMSS.mmmZ` → 带 UTC 时区的时刻。"""
    t = dt.datetime.strptime(ts[:15], "%Y%m%dT%H%M%S").replace(tzinfo=dt.timezone.utc)
    return t.replace(microsecond=int(ts[16:19]) * 1000)


def _write_new(path: Path, text: str) -> None:
    """写一个新文件:先写隐藏的临时文件,再硬链接成正式名(正式名已存在 → FileExistsError,绝不覆盖),
    最后删掉临时文件。读的人看不到写了一半的文件。"""
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(text, encoding="utf-8")
    try:
        os.link(tmp, path)
    finally:
        tmp.unlink()


# ---------------------------------------------------------------- 形状校验

# check: verdict
def _op_problems(op: dict) -> list[str]:
    """一条操作的 kind / id / base / value 是否合格,返回问题描述(合格为空)。不看现有标注。"""
    kind, oid, base, value = op["kind"], op["id"], op["base"], op["value"]
    if kind not in KINDS:
        return [f"kind 应为 {' / '.join(KINDS)} 之一,实为 {kind!r}"]
    if not _nonempty(oid):
        return [f"id 应为非空字符串,实为 {oid!r}"]
    out = []
    if kind in _ID_LETTER:
        m = _ID_RE.fullmatch(oid)
        if m is None or m.group(1) != _ID_LETTER[kind]:
            out.append(f"{kind} 的编号应为 {_ID_LETTER[kind]}-<机器名>-<序号>,实为 {oid!r}")
    if base is not None and not _nonempty(base):
        out.append(f"base 应为修改引用或 null,实为 {base!r}")
    if value is not None:
        out += _value_problems(kind, oid, value) if isinstance(value, dict) else ["value 应为对象或 null"]
    return out


# check: verdict
def _value_problems(kind: str, oid: str, v: dict) -> list[str]:
    """一个对象的值是否合格:键齐全、没有多余的键、各字段类型与取值。返回问题描述(合格为空)。"""
    required, optional = _VALUE_KEYS[kind]
    missing = [k for k in required if k not in v]
    extra = sorted(set(v) - set(required) - set(optional))
    if missing or extra:
        return [f"{kind} {oid}: 缺少 {missing},多出 {extra}"]
    out = []

    def bad(msg: str) -> None:
        out.append(f"{kind} {oid}: {msg}")

    if v["name" if kind == "pattern" else "id"] != oid:
        bad("值里的编号(pattern 是名字)与 id 不一致")
    for key in ("definition", "note"):
        if key in v and not isinstance(v[key], str):
            bad(f"{key} 应为字符串")
    if kind == "feature":
        if not _nonempty(v["name"]):
            bad("name 应为非空字符串")
        if "auto_match" in v and v["auto_match"] is not False:
            bad("auto_match 只存 false(这个特征的自动匹配关着),开着就不带这个键")
        if "definition_exits" in v:
            if "definition" not in v:
                bad("带 definition_exits 时必有 definition(退出对的是定义里的字)")
            _exit_items_problems(v["definition_exits"], "definition_exits", bad)
    elif kind == "pattern":
        flags = v.get("flags", [])
        if not isinstance(flags, list) or not all(
                isinstance(f, dict) and set(f) == {"feature", "mapping_row"} and _nonempty(f["feature"])
                for f in flags):
            bad("flags 应为 [{feature, mapping_row}]")
        if "definition_lines" in v:
            _definition_lines_problems(v, bad)
    elif kind == "box":
        _check_symbol(v["symbol"], bad)
        if v["feature"] is not None and not _nonempty(v["feature"]):
            bad("feature 应为特征编号或 null")
        start_ok = _check_date("start", v["start"], bad)
        end_ok = _check_date("end", v["end"], bad)
        if start_ok and end_ok and v["start"] > v["end"]:
            bad(f"start {v['start']} 晚于 end {v['end']}")
        attrs = v.get("attrs", {})
        if not isinstance(attrs, dict) or not all(_nonempty(k) and isinstance(x, bool) for k, x in attrs.items()):
            bad("attrs 应为 {特征编号: true / false}")
        if "detach" in v and v["detach"] is not True:
            bad("detach 只能是 true")
        if "attach" in v and (not _nonempty(v["attach"]) or v["attach"] == oid):
            bad("attach 应为另一个框的编号")
        if "detach" in v and "attach" in v:
            bad("detach 与 attach 互斥")
    elif kind == "feedback":
        _feedback_problems(v, bad)
    elif kind == "annotated_cut":
        _cut_problems(v, bad)
    elif kind == "reply":
        if not _nonempty(v["pattern"]):
            bad("pattern 应为非空字符串")
        if not _nonempty(v["question"]) and not (v["question"] is None and v["value"] in DAY_REPLIES):
            bad("question 应为非空字符串(只有 upheld / cleared 的可以为 null:反馈面板上改判的,不是哪道题的作答)")
        if v["value"] in DAY_REPLIES:
            if not _nonempty(v.get("feedback")) or not _ID_RE.fullmatch(v["feedback"]) or v["feedback"][0] != "f":
                bad(f"value 为 {v['value']} 的必带 feedback(反馈编号 f-<机器名>-<序号>),实为 {v.get('feedback')!r}")
            if "date" not in v:
                bad(f"value 为 {v['value']} 的必带 date(那一天)")
            else:
                _check_date("date", v["date"], bad)
        elif "feedback" in v or "date" in v:
            bad(f"只有 value 为 {' / '.join(DAY_REPLIES)} 的才带 feedback、date")
        if v["value"] not in REPLY_VALUES:
            bad(f"value 应为 {' / '.join(REPLY_VALUES)} 之一,实为 {v['value']!r}")
        elif v["value"] == "choice":
            if v.get("option") not in OPTION_KEYS:
                bad(f"value 为 choice 的必带 option({' / '.join(OPTION_KEYS)} 之一),实为 {v.get('option')!r}")
        elif "option" in v:
            bad("只有 value 为 choice 的才带 option")
        if _nonempty(v["question"]) and (v["value"] == WRONG) != bool(_REMARK_ID_RE.fullmatch(v["question"])):
            bad("value 为 wrong 的 question 是说明的编号 x-<机器名>-<序号>,别的 value 的不是")
        if "note" in v and not _nonempty(v["note"]):
            bad("note 应为非空字符串,没附话就不带这个键")
    else:  # sample
        _check_symbol(v["symbol"], bad)
        _check_date("date", v["date"], bad)
        if v["pattern"] is not None and not _nonempty(v["pattern"]):
            bad("pattern 应为 pattern 名或 null(unsorted)")
        if v["judgment"] not in JUDGMENTS:
            bad(f"judgment 应为 {' / '.join(JUDGMENTS)}")
        members = v["members"]
        if not isinstance(members, list) or not all(_nonempty(b) for b in members) \
                or len(set(members)) != len(members):
            bad("members 应为不重复的框编号数组")
        if "members_edited" in v and not isinstance(v["members_edited"], bool):
            bad("members_edited 应为 true / false")
        if "lines" in v and _lines_problems(v["lines"], bad, allow_exit=True):
            _derived_note_problem(v, bad)
        if "note_exits" in v:
            _note_exits_problems(v, bad, blind=False)
    return out


# check: verdict
def _feedback_problems(v: dict, bad) -> None:
    """反馈(和盲看标记)的字段取值(模块说明「反馈」),不合格经 bad 报问题。只看这一条记录本身。"""
    _check_symbol(v["symbol"], bad)
    for key in ("pattern", "app_id", "app_ver"):
        if not _nonempty(v[key]):
            bad(f"{key} 应为非空字符串")
    start_ok = _check_date("start", v["start"], bad)
    end_ok = _check_date("end", v["end"], bad)
    span_ok = start_ok and end_ok
    if span_ok and v["start"] > v["end"]:
        bad(f"start {v['start']} 晚于 end {v['end']}")
    target, source, answer = v["target"], v["source"], v.get("answer")
    own = source in EDITABLE_SOURCES                               # 用户写的(picked、asked);其余是盲看标记
    plain = source == "picked" and "answer" not in v        # 不带 answer 的反馈(界面写出的形状)
    if target not in FEEDBACK_TARGETS:
        bad(f"target 应为 {' / '.join(FEEDBACK_TARGETS)} 之一,实为 {target!r}")
    if source not in FEEDBACK_SOURCES:
        bad(f"source 应为 {' / '.join(FEEDBACK_SOURCES)} 之一,实为 {source!r}")
    if target == "point" and span_ok and v["start"] != v["end"]:
        bad("target 为 point 时 start 与 end 应是同一天")
    if target == "family":
        if "family_start" not in v:
            bad("target 为 family 时必有 family_start")
        elif _check_date("family_start", v["family_start"], bad) and start_ok and v["family_start"] > v["start"]:
            bad(f"family_start {v['family_start']} 晚于 start {v['start']}")
    elif "family_start" in v:
        bad("只有 target 为 family 时才有 family_start")
    if "reference" in v:
        if not own:
            bad("盲看标记不能带 reference")
        else:
            _reference_problems(v["reference"], bad)
    nodes = v.get("nodes", [])
    if not isinstance(nodes, list) or not all(_nonempty(s) for s in nodes) \
            or len(set(nodes)) != len(nodes):
        bad("nodes 应为不重复的 node_id 数组")
    has_note = _nonempty(v.get("note"))
    if "note_exits" in v:
        _note_exits_problems(v, bad, blind=not own)
    if "lines" in v:
        if "issue" in v:
            bad("带 lines 的反馈不带顶层 issue(共享标识挂在行上;顶层 issue 只给旧形状)")
        if _lines_problems(v["lines"], bad, allow_stretch=True, allow_issue=own, allow_exit=own):
            _derived_note_problem(v, bad)
            if v.get("nodes", []) != lines_nodes(v["lines"]):
                bad(f"nodes 应为各行行首挂的 node 的并集(按第一次出现的先后),由 lines 算出是 {lines_nodes(v['lines'])}")
            has_note = has_note and any(_line_text(line) for line in v["lines"])     # 整条至少一行有字
    if plain:
        if "dag" in v:
            bad("不带 answer 的反馈不该有 dag(问题不在某个 node 上就不点 node,由 note 说)")
    elif "dag" in v and v["dag"] is not True:
        bad("dag 只存 true,没点就不带这个键")
    elif v.get("dag") is True and not has_note:
        bad("带 dag 时 note 不能为空")
    if "issue" in v:
        if not _nonempty(v["issue"]):
            bad("issue 应为非空字符串,不共享就不带这个键")
        elif not own:
            bad("盲看标记不能带 issue")
    if source != "asked":
        for key in ("question", "other"):
            if key in v:
                bad(f"只有题带出的作答(source 为 asked)才带 {key}")
    if plain:
        if not has_note:
            bad("反馈的 note 不能为空")
    elif source == "asked":                 # 题带出的作答(模块说明「题带出的作答」)
        _asked_problems(v, has_note, bad)
    elif source == "picked":                # 带 answer 的反馈(旧形状):规则不变
        if answer not in FEEDBACK_ANSWERS:
            bad(f"反馈的 answer 应为 {' / '.join(FEEDBACK_ANSWERS)} 之一,实为 {answer!r}")
        elif answer == "neg" and not has_note:
            bad("answer 为 neg 时 note 不能为空")
        elif answer == "off_pattern" and v.get("dag") is not True and not (isinstance(nodes, list) and nodes):
            bad("answer 为 off_pattern 时 nodes 与 dag 至少点一样")
    elif source in FEEDBACK_SOURCES:        # 盲看标记
        if target != "point":
            bad("盲看标记的 target 只能是 point")
        if "answer" not in v:
            bad("盲看标记必有 answer")
        elif answer not in BLIND_ANSWERS:
            bad(f"盲看标记的 answer 应为 {' / '.join(BLIND_ANSWERS)} 之一,实为 {answer!r}")
        elif answer != "pos" and not has_note:
            bad(f"盲看标记 answer 为 {answer} 时 note 不能为空")


# check: verdict
def _asked_problems(v: dict, has_note: bool, bad) -> None:
    """题带出的作答(source 为 asked)自己的规则(模块说明「题带出的作答」):必有题号 question 与 answer(pos / neg);
    答 pos 的只是一天(point),只可附一句 note;答 neg 的照反馈一样能挂行首、一行一行写、共享;other 只存 true、
    只跟 neg,且必须附话;note 不带就是没附话(带 lines 的照 lines 派生,可以是空串)。不带 dag。"""
    if not _nonempty(v.get("question")):
        bad("题带出的作答必有 question(题号,非空字符串)")
    answer = v.get("answer")
    if answer not in ASKED_ANSWERS:
        bad(f"题带出的作答的 answer 应为 {' / '.join(ASKED_ANSWERS)} 之一,实为 {answer!r}")
    if "dag" in v:
        bad("题带出的作答不带 dag")
    if "note" in v and "lines" not in v and not _nonempty(v["note"]):
        bad("note 应为非空字符串,没附话就不带这个键")
    if answer == "pos":
        if v["target"] != "point":
            bad("答「是」的只是题问的那一天,target 只能是 point")
        extra = [k for k in ("nodes", "issue", "lines", "note_exits", "other") if k in v]
        if extra:
            bad(f"答「是」的只附一句 note,不带 {', '.join(extra)}")
    if "other" in v:
        if v["other"] is not True:
            bad("other 只存 true,不是「别的毛病」就不带这个键")
        elif answer != "neg":
            bad("other 只跟答「不是」的(answer 为 neg)")
        elif not has_note:
            bad("答「不是这个毛病、是别的」时必须附一句写是什么")


# check: verdict
def _reference_problems(ref, bad) -> None:
    """反馈的 reference 的形状:{node: 非空字符串, spans: 非空的 [[start, end], …],每段 start ≤ end ≤ 训练段末日}。"""
    if not isinstance(ref, dict) or set(ref) != {"node", "spans"}:
        bad("reference 应为 {node, spans}")
        return
    if not _nonempty(ref["node"]):
        bad("reference.node 应为非空字符串(基准 node 的 node_id)")
    spans = ref["spans"]
    if not isinstance(spans, list) or not spans:
        bad("reference.spans 应为非空数组 [[start, end], …]")
        return
    for sp in spans:
        _check_pair("reference.spans", sp, bad)


def _check_pair(key: str, sp, bad) -> bool:
    """一段日期 [start, end]:两个日期都合格(_check_date)且 start ≤ end。合格返回 True,否则经 bad 报问题。"""
    if not isinstance(sp, list) or len(sp) != 2:
        bad(f"{key} 的每一段应为 [start, end],实为 {sp!r}")
        return False
    start_ok = _check_date(key, sp[0], bad)
    end_ok = _check_date(key, sp[1], bad)
    if start_ok and end_ok and sp[0] > sp[1]:
        bad(f"{key} 的一段 start {sp[0]} 晚于 end {sp[1]}")
        return False
    return start_ok and end_ok


def _check_pairs(key: str, spans, bad) -> None:
    """几段日期 [[start, end], …](可以是空数组),每段照 _check_pair;不合格经 bad 报问题。"""
    if not isinstance(spans, list):
        bad(f"{key} 应为数组 [[start, end], …]")
        return
    for sp in spans:
        _check_pair(key, sp, bad)


# ---------------------------------------------------------------- 一行一行的原话(lines)

def _element_text(e) -> str:
    """原话的一个元素的字:字串照抄,原子、行里的退出取它的字。"""
    if isinstance(e, str):
        return e
    return e["atom"] if "atom" in e else e["exit"]


def _line_text(line: dict) -> str:
    """一行原话去掉标记后的字:字串照抄,原子、行里的退出取它的字,依次连起来。"""
    return "".join(_element_text(e) for e in line["body"])


def lines_note(lines: list[dict]) -> str:
    """由 lines 派生的 note:各行原话(_line_text)依次连起来,行与行之间一个换行;不 trim、不归一化。
    前端 annotate/model.ts 的 linesNote 是同一规则,存的时候两边必须一致(否则整批拒收)。"""
    return "\n".join(_line_text(line) for line in lines)


def lines_nodes(lines: list[dict]) -> list[str]:
    """由 lines 派生的 nodes(只供显示):各行行首挂的 node 名,按第一次出现的先后(逐行、行内逐个)去重。
    前端 annotate/model.ts 的 linesNodes 是同一规则。"""
    out: list[str] = []
    for line in lines:
        for block in line.get("nodes", []):
            if block["node"] not in out:
                out.append(block["node"])
    return out


# check: verdict
def _derived_note_problem(v: dict, bad) -> None:
    """带 lines 的记录:note(不带时当空串)必须等于由 lines 派生的(lines_note)。"""
    if v.get("note", "") != lines_note(v["lines"]):
        bad(f"note 应等于各行原话依次连起来(行与行之间换行),由 lines 算出是 {lines_note(v['lines'])!r}")


# check: verdict
def _key_problem(obj: dict, keys: tuple, where: str) -> str | None:
    """一个对象的键:keys 是(必填键, 可选键);缺了必填的或多出别的键时返回问题描述,否则 None。"""
    required, optional = keys
    missing = [k for k in required if k not in obj]
    extra = sorted(set(obj) - set(required) - set(optional))
    return f"{where}: 缺少 {missing},多出 {extra}" if missing or extra else None


# check: verdict
def _lines_problems(lines, bad, *, allow_exit: bool, allow_stretch: bool = False, allow_issue: bool = False,
                    key: str = "lines", line_keys: tuple = _LINE_KEYS) -> bool:
    """lines 的形状(模块说明「一行一行的原话」),不合格经 bad 报问题;合格返回 True(这时才能派生 note、nodes)。
    allow_exit:原话里能不能有行里的退出(盲看标记不能,它的退出存在 note_exits);allow_stretch:这种记录的行能不能
    挂现象时段(只有正样本不能);allow_issue:行上能不能带共享标识 issue(只有 picked、asked 的反馈能)。key、line_keys:
    报问题时叫它什么、一行有哪些键(pattern 的 definition_lines 只有 body)。只查形状:日期格式与先后、node 名非空、
    原话元素只有三种;不认事件类型。"""
    if not isinstance(lines, list) or not lines:
        bad(f"{key} 应为非空数组(一行一项)")
        return False
    ok = True

    def b(msg: str) -> None:
        nonlocal ok
        ok = False
        bad(msg)

    for n, line in enumerate(lines, start=1):
        where = f"{key} 第 {n} 行"
        if not isinstance(line, dict):
            b(f"{where} 应为对象")
            continue
        problem = _key_problem(line, line_keys, where)
        if problem:
            b(problem)
            continue
        _body_problems(line["body"], f"{where}的 body", b, allow_exit=allow_exit)
        if "nodes" in line:
            blocks = line["nodes"]
            if not isinstance(blocks, list) or not blocks:
                b(f"{where}的 nodes 应为非空数组(不挂 node 就不带这个键)")
            else:
                for block in blocks:
                    _block_problems(block, f"{where}行首挂的 node", b)
        if "stretch" in line:
            if not allow_stretch:
                b(f"{where}: 正样本的行不挂现象时段(依据在哪几天由成员框给)")
            else:
                _stretch_problems(line["stretch"], f"{where}的 stretch", b)
        if "issue" in line:
            if not allow_issue:
                b(f"{where}: 只有用户自己挑的反馈的行能带 issue(正样本、盲看里挑整行是复制、不共享)")
            elif not _nonempty(line["issue"]):
                b(f"{where}的 issue 应为非空字符串,不共享就不带这个键")
        if "from" in line and not _nonempty(line["from"]):
            b(f"{where}的 from 应为挑来的那一处的记录编号(非空字符串)")
    return ok


# check: verdict
def _body_problems(body, where: str, bad, *, allow_exit: bool) -> None:
    """一行原话:元素只有三种——非空字串(不含换行)、原子 {atom: 非空字串}、行里的退出 {exit: 非空字串,
    prior?: "atom"}(字都不含换行;allow_exit 为假时没有退出);相邻两个字串应并成一个。可以是空数组(一行可以
    只挂行首不写字)。"""
    if not isinstance(body, list):
        bad(f"{where} 应为数组(字串与原子、退出交替)")
        return
    prev_str = False
    for e in body:
        if isinstance(e, str):
            if e == "" or "\n" in e or "\r" in e:
                bad(f"{where} 的字串应非空、不含换行(换行就是另起一行),实为 {e!r}")
            elif prev_str:
                bad(f"{where} 里相邻两个字串应并成一个")
            prev_str = True
            continue
        prev_str = False
        if isinstance(e, dict) and "exit" in e:
            if not allow_exit:
                bad(f"{where}: 盲看标记的原话里不能有行里的退出(它的退出存在 note_exits,原话一个字不动),"
                    f"实为 {e!r}")
            elif not set(e) <= {"exit", "prior"} or not _one_line(e["exit"]) or e.get("prior", "atom") != "atom":
                bad(f"{where} 的退出应为 {{exit: 非空字串}} 或 {{exit: 非空字串, prior: \"atom\"}}"
                    f"(原来是原子的才带 prior),实为 {e!r}")
            continue
        if not isinstance(e, dict) or set(e) != {"atom"} or not _one_line(e["atom"]):
            bad(f"{where} 的元素只能是字串、原子 {{atom: 非空字串}}"
                + (" 或退出 {exit: 非空字串}" if allow_exit else "") + f",实为 {e!r}")


def _one_line(s) -> bool:
    """非空字符串,不含换行(\\n、\\r)。"""
    return _nonempty(s) and "\n" not in s and "\r" not in s


# check: verdict
def _block_problems(block, where: str, bad) -> None:
    """行首挂的一个 node:{node, seen, ver, ref?, show?, seen_from?}(模块说明「一行一行的原话」)。"""
    if not isinstance(block, dict):
        bad(f"{where} 应为对象")
        return
    problem = _key_problem(block, _BLOCK_KEYS, where)
    if problem:
        bad(problem)
        return
    if not _nonempty(block["node"]):
        bad(f"{where}的 node 应为非空字符串")
    _check_pairs(f"{where}的 seen", block["seen"], bad)
    if not _nonempty(block["ver"]):
        bad(f"{where}的 ver 应为非空字符串(取见到的段时的 app 版本)")
    if "ref" in block:
        _check_pair(f"{where}的 ref", block["ref"], bad)
    if "show" in block and block["show"] is not False:
        bad(f"{where}的 show 只存 false(收起日期),显示时不带这个键")
    if "seen_from" in block and block["seen_from"] not in SEEN_FROM:
        bad(f"{where}的 seen_from 应为 {' / '.join(SEEN_FROM)} 之一,实为 {block['seen_from']!r}")


# check: verdict
def _stretch_problems(st, where: str, bad) -> None:
    """现象时段:{start, end}(start ≤ end),或 {start, to_day: true}(终点到当天);日期不晚于训练段末日。"""
    if not isinstance(st, dict) or set(st) not in ({"start", "end"}, {"start", "to_day"}):
        bad(f"{where} 应为 {{start, end}} 或 {{start, to_day: true}}")
        return
    if "to_day" in st:
        if st["to_day"] is not True:
            bad(f"{where}的 to_day 只存 true")
        _check_date(f"{where}.start", st["start"], bad)
    else:
        _check_pair(where, [st["start"], st["end"]], bad)


# ---------------------------------------------------------------- 退出、自动匹配开关、pattern 定义里的引用

# check: verdict
def _definition_lines_problems(v: dict, bad) -> None:
    """pattern 的 definition_lines(模块说明「退出、自动匹配开关、pattern 定义里的引用」):非空的 [{body}],body 有
    原子与行里的退出;至少一处原子或退出;definition 必须在,且等于各行的字依次连起来(lines_note)。"""
    lines = v["definition_lines"]
    if not _lines_problems(lines, bad, allow_exit=True, key="definition_lines", line_keys=_DEFINITION_LINE_KEYS):
        return
    if not any(isinstance(e, dict) for line in lines for e in line["body"]):
        bad("definition_lines 里一处原子、退出都没有:不带引用就不带这个键(纯文字只存在 definition)")
    derived = lines_note(lines)
    if v.get("definition") != derived:
        bad(f"definition 应等于 definition_lines 各行的字依次连起来(行与行之间换行),由它算出是 {derived!r}")


# check: verdict
def _note_exits_problems(v: dict, bad, *, blind: bool) -> None:
    """反馈、样本的 note_exits(文字之外的退出,对 note):只给盲看标记(blind)和不带 lines 的记录;必有 note;
    清单本身照 _exit_items_problems。"""
    if "lines" in v and not blind:
        bad("带 lines 的记录不带 note_exits:退出存在行里(原话的元素 {exit}),随字移动")
    if not _nonempty(v.get("note")):
        bad("带 note_exits 时 note 不能为空(退出对的是 note 里的字)")
    _exit_items_problems(v["note_exits"], "note_exits", bad)


# check: verdict
def _exit_items_problems(items, key: str, bad) -> None:
    """一张文字之外的退出清单:非空数组,每项 {line, line_nth, text, nth} 不重复;line 是一行的全部字(不含 \\n),
    line_nth 是不小于 0 的整数,text 是退出的字(非空、不含换行),nth 是不小于 0 的整数,且 text 在 line 里至少出现
    nth + 1 次(这一项自己说得通)。不查它对不对得上那段文字(模块说明:会随别的合法修改变)。"""
    if not isinstance(items, list) or not items:
        bad(f"{key} 应为非空数组 [{{line, line_nth, text, nth}}],没有退出就不带这个键")
        return
    seen = set()
    for e in items:
        if not isinstance(e, dict) or set(e) != set(_EXIT_ITEM_KEYS):
            bad(f"{key} 的每一项应为 {{line, line_nth, text, nth}},实为 {e!r}")
            continue
        line, text = e["line"], e["text"]
        if not isinstance(line, str) or "\n" in line:
            bad(f"{key} 的 line 应为一行的全部字(字符串,不含换行),实为 {line!r}")
        elif not _one_line(text):
            bad(f"{key} 的 text 应为退出的字(非空、不含换行),实为 {text!r}")
        elif not all(_count(e[k]) for k in ("line_nth", "nth")):
            bad(f"{key} 的 line_nth、nth 应为不小于 0 的整数(从 0 起数),实为 {e['line_nth']!r}、{e['nth']!r}")
        else:
            found = len(_starts(line, text))
            if found <= e["nth"]:
                bad(f"{key} 的一项对不上它自己的那一行:{text!r} 在 {line!r} 里只出现 {found} 次,"
                    f"没有第 {e['nth']} 处(从 0 起)")
        if _exit_key(e) in seen:
            bad(f"{key} 里同一处退出出现了不止一次: {e!r}")
        seen.add(_exit_key(e))


def _count(x) -> bool:
    """不小于 0 的整数(不收 true / false)。"""
    return isinstance(x, int) and not isinstance(x, bool) and x >= 0


def _exit_key(e) -> str:
    """一项文字之外的退出的规范写法(比相同、去重用)。"""
    return json.dumps(e, sort_keys=True, ensure_ascii=False)


def _starts(line: str, text: str) -> list[int]:
    """text 在 line 里每一次出现的起点(从左到右,重叠的也算)。"""
    return [i for i in range(len(line) - len(text) + 1) if line.startswith(text, i)]


def auto_match(feature: dict) -> bool:
    """这个特征的自动匹配开没开(没有 auto_match 键就是开着;模块说明「退出、自动匹配开关……」)。"""
    return feature.get("auto_match", True) is not False


def definition_lines(pattern: dict) -> list[dict]:
    """pattern 定义的各行 [{body}]:存了带引用的(definition_lines)就是它;没存的由纯文字 definition 按 \\n 拆,每行
    一个字串(空行是空的 body);没有定义为 []。"""
    if "definition_lines" in pattern:
        return pattern["definition_lines"]
    text = pattern.get("definition")
    if text is None:
        return []
    return [{"body": [s] if s else []} for s in text.split("\n")]


def body_marks(body: list) -> dict:
    """一行原话的字和其中的标记:{text, body, atoms: [(start, end)], exits: [(start, end)]}。body 是只带原子的写法
    (行里的退出摊回普通的字、相邻字串并起来),atoms、exits 是这一行的字里 [start, end) 的 Python 字符下标
    (按码位数,不是 JS 的 UTF-16)。"""
    text, plain, atoms, exits = "", [], [], []
    for e in body:
        s = _element_text(e)
        if isinstance(e, dict) and "atom" in e:
            atoms.append((len(text), len(text) + len(s)))
            plain.append({"atom": s})
        else:
            if isinstance(e, dict):
                exits.append((len(text), len(text) + len(s)))
            _append_str(plain, s)
        text += s
    return {"text": text, "body": plain, "atoms": atoms, "exits": exits}


def exit_spans(text: str, exits: list[dict]) -> list[tuple[int, int]]:
    """一张文字之外的退出清单(note_exits、definition_exits)对到 text 上的各处 [start, end)(Python 字符下标),
    按起点排、不重复。text 按 \\n 拆成行;一项落在和它的 line 一字不差的第 line_nth 行(从 0 起)上,取 text 在这一行里
    第 nth 次出现的那一处;对不上的项跳过(模块说明「退出、自动匹配开关……」)。"""
    out, offset, seen = set(), 0, {}
    for line in text.split("\n"):
        k = seen[line] = seen.get(line, -1) + 1
        for e in exits:
            if e["line"] == line and e["line_nth"] == k:
                starts = _starts(line, e["text"])
                if e["nth"] < len(starts):
                    out.add((offset + starts[e["nth"]], offset + starts[e["nth"]] + len(e["text"])))
        offset += len(line) + 1
    return sorted(out)


# 每种记录上那段文字:(纯文字的键, 文字之外的退出清单的键;None 为不存)。带行的(反馈、样本的 lines,pattern 的
# definition_lines)由各行连出,原子与行里的退出取自各行
_TEXT_KEYS = {"feedback": ("note", "note_exits"), "sample": ("note", "note_exits"), "box": ("note", None),
              "feature": ("definition", "definition_exits"), "pattern": ("definition", None)}


def text_marks(kind: str, value: dict) -> dict:
    """一条记录(状态里的形状)上那段文字和其中的标记:{text, body, atoms, exits}(同 body_marks,对整段文字;行与行
    之间一个换行,body 里换行在字串里)。哪段文字见 _TEXT_KEYS:反馈、样本带 lines 时由各行连出,pattern 由
    definition_lines(没存就是纯文字)连出。退出把行里的和文字之外的合在一起;对不上的文字之外的退出不在内。"""
    text_key, outside_key = _TEXT_KEYS[kind]
    if kind == "pattern":
        lines = definition_lines(value)
    elif kind in ("feedback", "sample") and "lines" in value:
        lines = value["lines"]
    else:
        text = value.get(text_key) or ""
        lines = [{"body": [s] if s else []} for s in text.split("\n")]
    text, body, atoms, exits = "", [], [], []
    for i, line in enumerate(lines):
        if i:
            _append_str(body, "\n")
            text += "\n"
        m = body_marks(line["body"])
        atoms += [(len(text) + s, len(text) + e) for s, e in m["atoms"]]
        exits += [(len(text) + s, len(text) + e) for s, e in m["exits"]]
        for e in m["body"]:
            (_append_str(body, e) if isinstance(e, str) else body.append(e))
        text += m["text"]
    if outside_key and value.get(outside_key):
        exits = sorted(set(exits) | set(exit_spans(text, value[outside_key])))
    return {"text": text, "body": body, "atoms": atoms, "exits": exits}


def _append_str(body: list, s: str) -> None:
    """往只带原子的原话末尾接一段字:末尾已是字串就并进去(相邻字串并成一个)。"""
    if body and isinstance(body[-1], str):
        body[-1] += s
    elif s:
        body.append(s)


# ---------------------------------------------------------------- 切法记录(annotated_cut)

def cut_span(v: dict) -> tuple[str, str] | None:
    """一份切法记录里「用户那段」(start, end),身份(_cut_duplicates)和排序都按它:
    - 否认(deny):见到的段的外包络(最早的起点到最晚的终点);
    - 补认(add):带日期就是它的 start、end,不带为 None(没有段,不和谁相交);
    - 其余(拨过或认可过的):动过的那一头取用户的,没动的那一头取见到的段的外包络那一头(开口的一族各段这一头
      不同,取外包络)。
    只用于已通过形状校验的记录。前端 annotate/model.ts 的 cutSpan 是同一规则。"""
    seen = v["seen"]
    hull = (min(s for s, _ in seen), max(e for _, e in seen)) if seen else None
    if v.get("deny"):
        return hull
    if v.get("add"):
        return (v["start"], v["end"]) if "start" in v else None
    if hull is None:
        return None
    return v.get("start", hull[0]), v.get("end", hull[1])


# check: verdict
def _cut_problems(v: dict, bad) -> None:
    """切法记录的字段取值(模块说明「切法记录」),不合格经 bad 报问题。只看这一条记录本身;身份(相交的第二份)
    在保存时对照现有标注查(_cut_duplicates)。"""
    ok = True

    def b(msg: str) -> None:
        nonlocal ok
        ok = False
        bad(msg)

    _check_symbol(v["symbol"], b)
    for key in ("pattern", "app_id", "app_ver", "node"):
        if not _nonempty(v[key]):
            b(f"{key} 应为非空字符串")
    _check_pairs("seen", v["seen"], b)
    for key in ("start", "end"):
        if key in v:
            _check_date(key, v[key], b)
    if "ref" in v:
        _check_pair("ref", v["ref"], b)
    if "sample_date" in v:
        if "add" not in v:
            b("sample_date 只跟补认(add)一起出现:记的是说这份补认的那个正样本的样本日")
        _check_date("sample_date", v["sample_date"], b)
    if "note" in v and not _nonempty(v["note"]):
        b("note 应为非空字符串,没写就不带这个键")
    for key in ("deny", "add"):
        if key in v and v[key] is not True:
            b(f"{key} 只存 true")
    has_start, has_end, seen = "start" in v, "end" in v, v["seen"]
    if "deny" in v and "add" in v:
        b("deny 与 add 互斥")
    elif "deny" in v:
        if has_start or has_end:
            b("否认(deny)不带起止:否认只说「这里根本不该有」")
        if isinstance(seen, list) and not seen:
            b("否认(deny)要带见到的段(否认的是哪一个 event)")
    elif "add" in v:
        if isinstance(seen, list) and seen:
            b("补认(add)不绑事件组,seen 应为空数组")
        if has_start != has_end:
            b("补认(add)带日期时 start、end 都要带(一天的就 start == end)")
    else:
        if isinstance(seen, list) and not seen:
            b("拨过或认可过的切法记录要带见到的段(这一处没有这个 node 的事件时是补认 add)")
        if not (has_start or has_end):
            b("切法记录至少有动过的一头 start 或 end(都没动就不存;否认用 deny)")
    if ok:
        span = cut_span(v)
        if span is not None and span[0] > span[1]:
            b(f"用户那段 start {span[0]} 晚于 end {span[1]}")


def _nonempty(x) -> bool:
    """是非空字符串。"""
    return isinstance(x, str) and x != ""


def _check_symbol(symbol, bad) -> None:
    """代码名格式(path2_web.data.check_symbol,只查格式、不读行情);不合格经 bad 报问题。"""
    try:
        check_symbol(symbol)
    except ValueError as e:
        bad(str(e))


def _check_date(key: str, s, bad) -> bool:
    """日期:YYYY-MM-DD、真实存在、不晚于训练段末日。合格返回 True,否则经 bad 报问题。"""
    if not isinstance(s, str) or not _DATE_RE.fullmatch(s):
        bad(f"{key} 应为 YYYY-MM-DD,实为 {s!r}")
        return False
    try:
        dt.date.fromisoformat(s)
    except ValueError:
        bad(f"{key} 不是真实日期: {s}")
        return False
    if s > TRAIN_END:
        bad(f"{key} {s} 晚于训练段末日 {TRAIN_END}")
        return False
    return True
