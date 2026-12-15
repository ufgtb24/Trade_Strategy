"""轮次检查:annotation-round 一轮里答案只取决于磁盘状态的那几样,由本模块计算、核对。skill 脚本
`round_state.py`(开头判断)和 `check.py`(其余各项)是它的命令行外壳;改版报告模块的摘要(round_digest)
也调这里的遗留题与升级计数。

为什么要有它
------------
这些步骤以前由会话照 skill 的文字规则手做,会漏:上一份报告留给这一轮的题没人去读;已经不买的反馈还挂着原因
标签。答案唯一的,每次照同一个做法算;会话只做翻译、归段、出题这类判断。每项检查的结果只有两种:通过;或者
列出不通过的每一项,每项一句业务话(哪条反馈、哪个样本、清单第几条、报告哪一节)。没有放行开关:是这一轮漏做
的,会话补上重跑到通过;会话认为是这里错了,把受影响的那一处挪出这一轮(path2_web/annotation/move_out.py:记一条毛病、
页面上贴旁注),其余照常走,不停下来等修。

各项
----
- 开头判断 opening(pattern) / resume(round 文件):新开还是续跑、续跑从四步里的哪一步接、先修什么、要问用户什么,
  由这里判断,算成一行结论(新开一轮 / 续跑第几步 / 先修哪一处 / 问用户什么 / 停下告诉用户什么)和判断依据;SKILL
  只写照结论怎么办。开着的轮与现在第几步照 path2_web/annotation/round_step.py 认(磁盘上记的步),不读处理清单与
  改版报告的内容。只读,不写任何文件。
- 遗留题 previous_report + legacy_questions:上一份改版报告「下一轮要问你的」逐条编号 1..K(清单里写 legacy:K)。
- 升级计数 escalations:最近两份改版报告对应的两轮里,都有没走到改好了的处的组。
- 出局清单 outbound_support / check_outbound,处理清单漏项 check_plan(含出局清单核对,以及一行一行写的记录与切法
  记录的 K1、K2、K3;K 编号同 `.scratch/feedback-atom-concept/spec.md` 第 12 节「处理清单与检查」,K6 是提到特征名却
  没引它任何一条的条件,K7 在写特征定义的脚本里)。
- 自查 self_check(第 6 步),走完 finish(第 8 步末尾:全部通过才把报告草稿存成 .report.md;含 K4、K5)。

各轮的文件(都在 round 文件所在的目录,名字由 round 文件去掉 .json 起)
-------------------------------------------------------------------
- `<R>.json` round 文件(revision.start_round 写);各轮按「日期、当天第几轮」排(round_key)。各轮目录里只该有
  round 文件:有读不出、或不是定格写的 .json 时,读各轮的函数报 CheckError,开头判断给「停下告诉用户」;
- `<R>.mapping-before.yaml` 定格前存下的 mapping 原样(ledger.freeze_round 写);
- `<R>.plan.md` 处理清单(会话写,标记格式见 plan_marks)。每轮都必须有:三段都为空也要写,至少有三个段名和出局
  清单块(这样出局清单每轮都核对得到);没有时清单漏项和走完都报「还没有处理清单」;
- `<R>.report.draft.md` 报告草稿:会话把第 7 步那份报告(revision_report 的正文加上补写的几节)整份写进它;
- `<R>.report.md` 走完的报告:只由 finish 在全部检查通过后从草稿存成,随后删掉草稿。旧流程里有它 = 这一轮走完了;
  新流程交还存 `<R>.handback.md`(backlog.py),一轮走到哪一步记在 `<R>.steps.yaml`(round_step.py)。
- `opened.yaml` 开轮记号(round_step.py):记了开轮、还没定格;定格时去掉。

升级计数的口径
--------------
- 取这一轮(round 文件 R)之前、同一目录里最近两份 `.report.md` 对应的两轮;清单写了 `@only` 的轮次(只做一件事的
  一轮,按设计不碰别的反馈)不算,往前再取一份。第 j 轮改完的样子,取下一轮(j+1,
  最新那份的下一轮就是 R 自己)定格时存下的东西:买点取那份 round 文件;标注重放到它快照里的批次;账本(原因
  标签、逐天判断,读成现在的值:ledger.read_session,旧格式在内存里转好)取它定格前存下的 `.mapping-before.yaml`。
  不解析报告里会话写的中文句子。缺 round 文件、缺
  mapping 原样、会话段读不出 → 数不了(problems),不当成没有。
- 一处反馈「没走到改好了」(挂着 redefined、他那时还说着「不再作数」的不算,ledger.tags_now):状态是在买(matched);状态是还没评(unjudged);状态是常色
  或基准 node 对不上,却还挂着原因标签。状态用 match.feedback_check 算(连同用户的正样本日、并上切法记录,口径同页面)。
- 格式旧的报告只数范围里还在买的处。认法看确定的标记,不看报告里的字样:第 j 份报告是新格式,当且仅当第 j 轮
  的 round 文件是新版本(revision.ROUND_FORMAT,第 2 版);第 1 版定格的各轮(第 1、2 轮)的报告都按旧格式数。
- 按组数:组 = heads.group_places 的分组——旧写法的反馈一个 issue 一组(带 issue 值的组名是它,不带的是反馈编号);
  一行一行写的按特征分组,组名是特征编号(一行里接上了特征的引用,主动引用、自动匹配都算,退出的不算;认引用照这一轮
  定格时的特征清单与名字历史),一处接上了特征的引用都没有的一行按这一行成组(共享的一行是共享标识,不共享的是
  `<反馈编号>/<行号>`)。「没走到改好了」仍按处判;一处同时在几组里(一行引用了几个特征、几行各引用了特征),就在几组里
  都算。一组在两份里都有没走到改好了的处,就列进升级。两份报告里的处一律按这一轮(R)定格时的标注认组;反馈已经删了、
  这时的标注里没有,才按当时的样子分组(认引用仍照这一轮定格时的特征清单)。
- 豁免读当前账本(mapping 现在的会话段)里升级题现在的答法:一处 `escalation <对象>` 现在的值(spec §2.7「每条反馈
  一个现在的答法」),同一组取他最晚说的那个。对象是反馈编号的,对这条反馈所在的每一组都算数(按这一轮定格时的标注
  认组);旧账本按组名记的(转成新形状时对象是组名)只管那一组。不翻账本里的句子历史。
  - 「接受」「这一类当天看不出」:不再升级,除非答题那一轮定格之后,这一组有了新标的处,或某处改过(和答题那一轮
    定格时的标注比):旧写法比理由、点出的 node、issue;一行一行写的比这一组所在那几行(引用了这个特征的行,或那一行
    本身)的原话与行首(挂的 node 及它见到的段、ref、从哪来,现象时段)。改名一起换的主动引用不算改过:答题那一轮的
    标注先照 changes.renamed_old 把改了名的特征旧名换成新名再比。
  - 「换个译法」「去图上标」:从答题那一轮起重新数,两份报告都是那一轮及以后的才再升级。
  - 旧反馈标准化那一批(配置 standardized_batches 点名的标注批次,口径见 standardized.py):判「改过」时,答题那一轮
    定格的标注先换成两轮之间那一批写之后的样子,只加结构的改动不算改过;答法的对象是那一批之前的旧 issue 名(旧反馈的
    issue 值或反馈编号)时,照 standardized.issue_map 接到它对到的各个新组,豁免只管原来那个旧 issue 的那几处,别的
    旧 issue 并进同一个新组的处算新标的;对象是反馈编号的同样,这条反馈在那一批之前属于哪几个旧 issue,豁免只管
    那几个旧 issue 的处;找答题那一轮时按答法对象里的旧组名找清单标记。
  - 答题那一轮:他答的那天当天或以前定格的各轮里,最晚一轮 `.plan.md` 有 `@answer … escalate:<组名> …` 的那一轮;
    都找不到(清单没标记的旧轮)时,取这一轮之前、定格日期不晚于那天的轮里日期最晚的那天的第一轮——同一天
    有几轮时取最早的,宁可多升级。

出局清单的核对(.plan.md 的 @outbound 块)
---------------------------------------
回不来的写法只看 pattern 定义里有没有他明说「这样就算这次失败」(spec §2.7,path2/GLOSSARY.md:198;definition_supports):
- definition 「原话」:原话要逐字出现在现在的 pattern 定义里(两边去掉全部空白再比:定义可能折行)。他把那句从定义里
  删了、改了,就不再撑着;
- ledger <where>:一律撑不住——账本里的话(旧账本的出局核对、两轮之间用户定的句子)不再算数;
- none,以及上面核对不过的:必须被第二段某一条以 out:<名字> 覆盖(那一条再出题,或写 @defer 延到下一轮)。

处理清单漏项(check_plan)
-------------------------
该有去处的编号(全按这一轮定格时的标注、round 文件里改之前的买点、定格前的账本算,和摘要同一个口径):
摘要里的每条反馈(他的反馈 store.own_feedback,不论现在还买不买)、每张和 app 相反的样本、每个还没对到 node 的特征(样本收的框与
属性、正样本原话、pattern 定义里用到的,按 mapping 现在的 features 还没对到 node 的;只在反馈原话、负样本原话里
用到的不算,口径见 feature_checks 模块说明「用到」)、定格前账本里每一条待办(`pending:<待办编号>`;旧账本 pending
行转成的待办照旧写 `pending:<where>`)、遗留题 `legacy:K`、升级 `escalate:<组名>`、
出局清单里要问的 `out:<名字>`、这一版抽看答「不是」的 `pool:<股票>/<日期>`(抽样文件按 round 文件的 app_ver 认)、
提到特征名却没引它任何一条的 mapping 说明与账本条件行 `cite:<where>/<特征编号>`(K6,feature_checks.unlinked_mentions,
按定格时的 mapping 与账本算,同摘要;放哪一段由会话定)。每个都要被某一条的 @covers 覆盖。

K1:用户原话的每一句、每处引用、每份切法记录、每段现象时段都要有去处(只覆盖整条记录会让其中一句不见了也照样放行;
单位是句和引用,.scratch/feature-unification/spec.md 第 11 节 R5、R6):
- 每份切法记录(这个 pattern 的,含不挂反馈、不挂样本的)按种类 `cut:` / `deny:` / `add:<编号>`;每行挂的现象时段
  `stretch:<记录编号>/<行号>`;
- 要逐句核的记录:用户挑的反馈、盲看标记、正样本(负样本不核;pattern 定义、特征定义、框的 note 里的引用也不要
  去处)。旧写法(不带 lines)的 note 有几行时,每一行 `line:<记录编号>/<行号>`(行号照 plan_marks「note 的行」;同一个
  issue、同一段 note 的几处共用一句话,写其中任一处的编号都算);只有一行的由记录编号本身覆盖(盲看标记、正样本的这一句
  也在「该有去处」里)。一行一行写的(带 lines):这一行去掉引用后还剩字(标点、空白不算;退出的字算普通的字)的,
  另要一个 `text:<记录编号>/<行号>`(共享的一行原话相同,写其中任一处的都算);
- 两种写法里的每处引用(认法照 feature_checks.record_places,和摘要同一次读出的定格时的标注与名字历史:主动引用、
  自动匹配都算,退出的不算)各要一个去处:`mention:<记录编号>/<行号>/<第几处>`,或用 `feature-group:<特征编号>` 一次覆盖
  这一轮里这个特征的全部各处(反馈、盲看标记、正样本都算;重名的几条写其中任一条的编号都算)。没接上的主动引用
  (还没有特征记录的、旧名认不出的)没有特征编号,只能逐处写 mention:。引用各处各算(各处行首不同);几句可以落在
  不同的条、不同的段;
- 清单里写的这几种编号对不上这一轮的标注,也记为问题:记录、行不存在,旧写法写成 text:、新写法写成 line:,那一行没有
  现象时段或引用之外没有字,切法记录不在、前缀和种类对不上;写了一处认出的引用里没有的 mention:(那一行没有第几处
  引用),或 feature-group: 指的特征这一轮在要逐句核的记录里一处都没被引用(会话不自己加引用:R9。会话觉得一句话
  说的是某个特征、程序没认出的,在正文里写「我觉得这句说的是 X,但没算成引用它」,那一句用 text: / line: / 记录编号
  给去处)。按原子写的旧编号 atom: / atom-group: 不再收(plan_marks)。
一句里的半句有没有去处、「被别的条件挡掉了」算不算去处、正文里不带编号、只用话写的「某条记录引用了某特征」对不对,
这里查不出,由会话照 skill 的四条要求在那一条的正文里交代(带编号的照上一项核,改版报告里的同样核,见「走完」)。

K2(只做日期运算,不认事件类型):
- 同一次形状(heads.shape_groups)上两份切法记录,app 在这只股票的 hit 里把这两个 node 的某两头切成同一条边界——每个同时
  绑着这两个 node 的 hit 里,一个的终点的下一根就是另一个的起点(相接),或两段同一头是同一天(父子共用的一头)——而你
  把相对的这两头都拨过(认可也算)、给的日子对不上这条边界(相接的两头重叠或空着、同一头两个日子):要由第二段的
  同一条覆盖这两份记录的编号。同一 node 上的两份记录(两台机器各建、同步后才相交)对同一头给了两个日子,同样要问。
  只拨了一边的不算(没拨的那头跟着 app 走);不是同一条边界的两段(父子各自的另一头、隔着一段的两段)重叠、空着都不算;
  这只股票上没有同时绑着两个 node 的 hit 时判不了,只写一句说明、不拦,由会话按拓扑判;
- 正样本冲突候选(heads.pos_conflicts:你的正样本日落进你给的段——切法记录的段、反馈行上的现象时段):每个都要由同一条
  同时覆盖这张样本的编号和那份记录(`cut:` / `deny:` / `add:`)或那段现象时段(`stretch:`);算不算冲突、放哪一段由会话判。

K3:这一轮(定格之后)新写或接着写过的条件行(开头词在 app 里的,切法题那种 `<node>.cut` 行除外),from 里有一行一行写、
行首挂了 node 的记录的,读的段要在推出它的那几行挂的 node 里(node 自己或它的子孙);不在的,覆盖那几行的条里要有一条在
第二段。读的段:账本这条条件记的 segment;没有的照 where 的规则描述(app 的 PATTERN_DAG:W.child 委托给子槽读子段,
挂在叶子 node 上的读它自己),读整个复合事件上的字段、或对不上 app 里哪条 where 的,要用 ledger.py cond --segment 记明。
推出它的那几行:条件记的 lines(按它们挂的 node 的并核);没记的退到 from 里这些记录原话引用了 sources 那几个特征的
行(按特征编号认,改过名的照样认得出;认引用照定格时的标注与名字历史,ledger.feature_lines),再没有就取 from 里
这些记录挂了 node 的全部行,逐行核:有的行挂着读的那个 node、有的行没有时看不出是从哪一行推出的,要写「出自」。推出它的
那几行都没挂 node 的(记了「出自」的、或引用那几个特征的行)谈不上读错 node,不核。行首里的 node 名照标注里存的读
(node 改名时账本就地换名、不留改名链,标注里的旧名不对)。只核新写、改过的条件(现在的值和定格时那条不一样):
上一轮问过、用户同意的那一条不每轮重拦;这一轮的条件在第 8 步才
写进账本,所以这一项主要在走完时拦下(出题前的检查读到的是定格时的账本)。

出题前的模式另查两份产物(before_asking 模块说明):第一段每条、第二段没写 @defer 的每条都有事实核对结果,核的是
现在的正文(摘要值对得上),每处「错 / 撑不住 / 口径没写清」都有处理行;第二段没写 @defer 的逐天题(写了
`unjudged:<反馈编号>` 的条)都有「按字面读」的判读,按现在的 app 判的。完整模式(题答完、走完)只查这两样在不在、
处理过没有,不核摘要值和指纹:答题后补的标记、交还后追加的更正说明不该让核对作废,跳过了核对的照样拦下;app 改过
之后才发现缺的,写了 `@unchecked` 的条不再要(app 没改过时这个标记不认),走完时要求报告那一条写明出题前没核过。

定格时账本里有待实施的改切法(single_task 为 cut 的待办,pending_cuts;旧账本开头词 pending 的 `<node>.cut` 行转成
的就是它)时,清单要写 `@only cut`,写了 `@only cut` 时定格时的账本里要有这种待办;走完时 `@only cut` 那一轮的这条
待办要拿掉(做完了,不然下一轮开头又判成只改切法)。

其中遗留题、升级、要问的出局项、逐天题(同一次形状上有还没评日子的反馈,编号 `unjudged:<反馈编号>`;挂着 redefined、他还说着
「不再作数」的除外),要有一条在第二段;反馈编号本身照常要有去处,可以和逐天题同一条;遗留题也可以 @withdraw 撤掉(撤掉的仍要落在某一段里)。第二段的每一条都要有回答标记(@answer /
@days / @redefined),或 @defer 写明延到下一轮——出题前的模式(before_answers=True,命令行 --before-answers)不查这一项,
其余照查,好在发清单、出题之前先查出漏项。定格前那份 mapping 原样的会话段读不出时记为问题(不当成空的)。

走完(finish)
-------------
报告(.report.md)已经存在时这一轮已经走完:什么都不查、不改,只回报那份报告(命令行印「这一轮已经走完」,以 0 退出)。
先跑一遍处理清单漏项(check_plan),它的问题全部并进来;再用现在的 app 重跑这一轮标注里有反馈的股票(app 自己
抛错 → AppCrashed,命令行原样印出),然后核对:快照已写进会话段、mapping 与会话段都没问题;每处反馈的
标签和状态对得上(在买的必须挂标签;还没评、常色的不挂,redefined 除外;基准 node 对不上的,要么挂标签,要么报告
「基准 node 对不上的反馈」那一段里它那一行的待填已经填掉);报告里没有「待填」;「这一版按清单做了什么」
「这一版的 invalidation」「下一轮要问你的」三节都在(Markdown 标题);清单每条的序号都在「这一版按清单做了什么」
里以不缩进的「N.」起头出现;@defer 的每一条,在草稿按 legacy_questions(下一轮读遗留题的同一套读法)读出的
「下一轮要问你的」各条里,有一条写着「第 N 条」;逐天题的回答都已记进逐天判断;报告草稿里写的每个 mention: /
feature-group: 编号都对得上定格时认出的引用(和处理清单同一个核法,R9 报告一侧;`mention:<…>` 这种说明写法不算);每个 redefined 在账本里都有他
现在说着「不再作数」(一处 `counts <反馈编号>` 现在的值是 no,ledger.tags_now;撤回了就不算);会话补写的各节
(SESSION_TITLES)去掉 HTML 注释后,正文里没有内部编号(f- / s- / w- / c- / i- 开头的那种)、规格编号、app 的 where 名
(session_text_problems:给用户的是白话,要核的 mention: 编号写进注释)。标注里有一行一行写的记录
或切法记录时另核(重跑时连同有切法记录的股票一起跑,有行首或切法记录的股票带各 node 的事件):
- K4:报告有「切法记录现在怎样」「你标的现象时段这一版落在哪」「会话读出、没记成你的」三节(revision 生成);
  「切法记录现在怎样」里每份切法记录一行,写的这一版归类和用现在的 app 重算的(revision.cut_state,第 6 节的每版
  核对)一致——报告之后 app 又改了就对不上,要重出报告;每段现象时段在它那一节有一行;
- K5:这一轮当考题用的切法记录(plan_marks.exam_cuts:清单第一段的条、第二段答了的条覆盖的)那一行下面,有「这一轮
  当考题」那一句(现在对上没有,由会话按这一头是谁定的写;它留着的待填由上面「报告里没有待填」那一项拦)。
  定格时还没有 app 的那一轮(第一版报告只有样本结论,没有上一版可比)不要求这几节。
全过才把草稿存成 .report.md(已存在就拒绝),再删草稿。

封存之后的更正(amend,命令 check.py amend):报告存下之后、这个 pattern 下一轮定格之前才发现写错了,会话改 .report.md
里自己补写的那几节,改处写「更正：…」。只核更正可能弄坏的几项:至少有一处「更正：」;会话写的那几节里写了「更正：」
的行没有内部编号(其余正文不倒查);
报告里的 mention: 编号对得上定格时的标注。不重跑清单检查、不重跑 app、不比快照:旧报告不该被封存之后才加的规矩倒查,
app 与账本也可能已经往前走了。这一轮之后已经定格了新的一轮的,不改旧报告(拦下):更正写进新一轮报告「这一版按清单
做了什么」里单列的一条「上一份报告的更正」。不存档、不改文件。只改会话补写的那几节、账本记一句、交还消息里点出更正了
什么,由 skill 规定(脚本分不出哪几行是脚本生成的)。

各函数都接受显式的路径(round 文件、mapping 文件),cfg、registry 缺省同 revision。跑 app 一律经
revision._run_all,mapping 文件经 mapping.mapping_path 现取。
"""
from __future__ import annotations

import importlib
import json
import os
import re
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Mapping, Optional

import yaml

from path2_web import mapping as mapping_mod
from path2_web.annotation import (before_asking, feature_checks, heads, match, plan_marks, revision, round_step,
                                  standardized, store)
from path2_web.annotation.changes import renamed_old
from path2_web.annotation.feature_checks import unlinked_mentions, unmapped_features
from path2_web.annotation import ledger as L
from path2_web.annotation import retranslate
from path2_web.annotation.ledger import before_path, snapshot_problem
from path2_web.annotation.ledger_legacy import feature_lines
from path2_web.annotation.cut_check import check_cut
from path2_web.annotation.mentions import AUTO_MATCHED, MARKED
from path2_web.annotation.store import cut_span
from path2_web.annotation.tool_bugs import DIR_NAME as BUGS_DIR
from path2_web.app_run import AppBuys

LEGACY_TITLE = "下一轮要问你的"
DONE_TITLE = "这一版按清单做了什么"
UNCHECKED_WORDS = "这一条出题前没核过"
INVALIDATION_TITLE = "这一版的 invalidation"
REPORT_TITLES = (DONE_TITLE, INVALIDATION_TITLE, LEGACY_TITLE)
LOST_HEAD = "基准 node 对不上的反馈"
TODO = "待填"
CORRECTION = "更正："       # 报告封存之后更正时,改处写的开头(不悄悄覆盖)
# 会话补写的各节:给用户读的白话,正文里不出现内部编号(反馈、样本、特征、切法记录、issue 的编号,规格编号,where 名);
# 走完时的检查要核的引用编号写进 HTML 注释(<!-- mention:… -->),交还时连同注释一起去掉
SESSION_TITLES = (DONE_TITLE, INVALIDATION_TITLE, LEGACY_TITLE, "引用读成了什么", "会话认成了哪一种")
_COMMENT = re.compile(r"<!--.*?-->", re.S)
_INNER_ID = re.compile(r"(?<![A-Za-z0-9_-])[fswci]-[a-z]+-\d+(?![\w-])")
_SPEC_ID = re.compile(r"(?<![A-Za-z0-9_-])[A-Z]{2,3}-[A-Z]{0,2}\d{1,3}(?![\w-])")


class CheckError(ValueError):
    """要核对的东西读不出(文件不存在、格式不对、分不清是哪个 app):命令行打印成一句话。"""


class AppCrashed(Exception):
    """走完时用现在的 app 重跑股票,app 自己抛了异常:原异常在 __cause__,命令行原样印出它的报错。"""


@dataclass
class Outcome:
    """一项检查的结果:problems 为空即通过;info 是通过与否都打印的说明;saved 是走完时存下的报告;already 是走完时
    发现报告已经存在(这一轮已经走完,什么都没查、没改)的那份报告。"""
    problems: list = field(default_factory=list)
    info: list = field(default_factory=list)
    saved: Optional[Path] = None
    already: Optional[Path] = None

    @property
    def ok(self) -> bool:
        return not self.problems


# ───────────────────────── 各轮的文件 ─────────────────────────
def round_key(f: Path):
    """round 文件按「日期、当天第几轮」排(第 10 轮排在第 9 轮后面)。"""
    date, _, n = Path(f).stem.rpartition("-")
    return (date, int(n)) if n.isdigit() else (Path(f).stem, 0)


def report_path(round_path) -> Path:
    r = Path(round_path)
    return r.with_name(f"{r.stem}.report.md")


def draft_path(round_path) -> Path:
    r = Path(round_path)
    return r.with_name(f"{r.stem}.report.draft.md")


def load_round(round_path, pattern: Optional[str] = None) -> dict:
    """读 round 文件;不存在、读不出、不是定格写的、pattern 对不上 → CheckError。"""
    p = Path(round_path)
    try:
        rnd = json.loads(p.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise CheckError(f"round 文件不存在: {p}") from None
    except (OSError, ValueError) as e:
        raise CheckError(f"round 文件读不出: {p}({type(e).__name__})") from None
    if not isinstance(rnd, dict) or rnd.get("format") not in revision.ROUND_FORMATS:
        raise CheckError(f"不是定格写的 round 文件: {p}")
    if pattern is not None and rnd.get("pattern") != pattern:
        raise CheckError(f"round 文件 {p.name} 是 pattern {rnd.get('pattern')!r} 的,不是 {pattern!r}")
    return rnd


def unreadable_rounds(folder) -> list[Path]:
    """folder 里读不出、或不是定格写的 .json(各轮目录里只该有 round 文件)。"""
    folder = Path(folder)
    out = []
    for f in sorted(folder.glob("*.json"), key=round_key) if folder.is_dir() else []:
        try:
            rnd = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            out.append(f)
            continue
        if not isinstance(rnd, dict) or rnd.get("format") not in revision.ROUND_FORMATS:
            out.append(f)
    return out


def round_files(folder, pattern: str) -> list[Path]:
    """folder 里这个 pattern 的 round 文件(定格写的、pattern 相同),按 round_key 排。有读不出、或不是定格写的
    .json → CheckError(不静默跳过:跳过一轮,升级计数就会拿错「下一轮」)。"""
    folder = Path(folder)
    bad = unreadable_rounds(folder)
    if bad:
        raise CheckError(f"各轮目录 {folder} 里有读不出、或不是定格写的 round 文件: {'、'.join(f.name for f in bad)}")
    out = []
    for f in folder.glob("*.json") if folder.is_dir() else []:
        rnd = json.loads(f.read_text(encoding="utf-8"))
        if rnd.get("pattern") == pattern:
            out.append(f)
    return sorted(out, key=round_key)


def _position(files: list, round_path) -> int:
    target = Path(round_path).resolve()
    for i, f in enumerate(files):
        if f.resolve() == target:
            return i
    raise CheckError(f"{Path(round_path).name} 不在它所在目录这个 pattern 的各轮里(文件名或 pattern 对不上?)")


_EMPTY = {"format": L.FORMAT}
_FEEDBACK = re.compile(r"f-[^\s/]+-\d+")


def _read_session(path) -> tuple[dict, Optional[str]]:
    """一份 mapping 文件里的账本,读成现在的值的新形状(ledger.read_session:旧格式在内存里转好,文件不动):(新形状的
    会话段, 问题)。读不出、会话段形状不对 → (空账本, 一句说明);没有会话段 → (空账本, None)。"""
    try:
        raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as e:
        return dict(_EMPTY), f"读不出({type(e).__name__})"
    return _session_of(raw.get("session") if isinstance(raw, dict) else None)


def _session_of(session) -> tuple[dict, Optional[str]]:
    """会话段原样(两种格式都行)→ (新形状, 问题);读不出 → (空账本, 一句说明)。"""
    if session is not None and L.format_of(session) == "legacy":
        problem = mapping_mod._session_problem(session)
        if problem is not None:
            return dict(_EMPTY), problem
    try:
        return L.read_session(session).session, None
    except L.LedgerError as e:
        return dict(_EMPTY), str(e)


def _now_values(session: Mapping) -> tuple[dict, dict, dict]:
    """新形状账本里他说的每处现在的值、现在作数的原因标签、他说的逐天判断 (values, tags, verdicts)。只按账本,不并页面
    上的作答:这里的检查(升级计数、处理清单、走完)是旧流程的,那时页面上还没有作答。"""
    values = L.now(session)
    return values, L.tags_now(session, values), L.user_verdicts(values)


def _current(pattern: str, registry, mapping_file=None) -> tuple[Optional[dict], object]:
    """写了这个 pattern 的已注册 app:(mapping 读出的结果, app 模块);没有 → (None, None)。mapping_file 给了就读
    它(试跑用:同一个 app,换一份 mapping 文件)。几个 app 写了它 → CheckError。"""
    try:
        found = revision._find_mapping(pattern, registry)
    except ValueError as e:
        raise CheckError(str(e)) from None
    if found is None:
        return None, None
    m, mod = found
    if mapping_file is not None:
        m = mapping_mod._read_one(m["app"], mod, path=Path(mapping_file))
        if m is None:
            raise CheckError(f"mapping 文件不存在: {mapping_file}")
    return m, mod


def _cfg(cfg):
    from path2_web.config import load_config
    return load_config() if cfg is None else cfg


def _defaults(cfg, registry):
    return _cfg(cfg), (revision._registry() if registry is None else registry)


def _mentions(text: str, fid: str) -> bool:
    """text 里点到了这个编号(f-pc-9 不算点到 f-pc-90)。"""
    return re.search(rf"{re.escape(fid)}(?![0-9])", text) is not None


def _mapping_at_freeze(before: Path, m: Optional[Mapping], at_freeze: Mapping) -> Optional[dict]:
    """定格时的 mapping(摘要「提到特征名、没引它任何一条的条件」那一节按它算):定格前存下的原样里的 notes、features,
    配定格前的会话段;没存原样、或原样读不出时用现在的 mapping。"""
    if not before.is_file():
        return m
    try:
        raw = yaml.safe_load(before.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError):
        return m
    raw = raw if isinstance(raw, dict) else {}
    return {"notes": raw.get("notes") or {}, "features": raw.get("features") or {}, "session": at_freeze}


def _state_at(cfg, seen) -> dict:
    return revision.read_annotations(cfg, as_of=seen)["state"]


def _state_history_at(cfg, seen) -> tuple[dict, dict]:
    """那组序号时的标注状态与名字历史 by_name(认写着旧名的主动引用要用,同摘要)。"""
    read = revision.read_annotations(cfg, as_of=seen)
    return read["state"], read["name_history"]["by_name"]


def _picked(state: Mapping, pattern: str) -> tuple[dict, dict]:
    samples, fbs = revision._pattern_objects(state, pattern)
    return samples, {i: f for i, f in fbs.items() if store.own_feedback(f)}


def _issue_of(fb: Mapping) -> str:
    return fb.get("issue") or fb["id"]


def _place(fb: Mapping) -> str:
    return f"{fb['symbol']} {revision._span(fb['start'], fb['end'])}"


def _fb_text(fb: Mapping) -> str:
    """一处反馈的业务说法:编号、股票与日期、理由前几个字。"""
    note = f"「{revision._short(fb['note'])}」" if fb.get("note") else ""
    return f"反馈 {fb['id']}({_place(fb)}{note})"


# ───────────────────────── 遗留题 ─────────────────────────
_HEADING = re.compile(r"^(#{1,6})\s+(.*)$")
_ITEM = re.compile(r"^( *)(?:[-*+]|\d+[.、．)])\s+(.*)$")
_NONE = {"没有", "无", "暂无"}


def previous_report(round_path, pattern: str) -> Optional[Path]:
    """这一轮之前、同一目录里最近一份 .report.md;没有为 None。"""
    files = round_files(Path(round_path).parent, pattern)
    i = _position(files, round_path)
    for f in reversed(files[:i]):
        if report_path(f).is_file():
            return report_path(f)
    return None


def _is_none(text: str) -> bool:
    return text.strip().rstrip("。.") in _NONE


def _items(body: list) -> list[str]:
    """「下一轮要问你的」那一节 / 那一段的正文 → 逐条。有列表记号(- * + 或 1.)的按最外一层的记号分条(缩进最少的
    那一层),更深的子项和续行并进上一条,第一条之前的引子不算;没有记号的按空行分段,一段一条。写着「没有」的
    不算一条。"""
    marks = [len(it.group(1)) for x in body if (it := _ITEM.match(x))]
    if marks:
        top = min(marks)
        items, cur = [], None
        for x in body:
            it = _ITEM.match(x)
            if it and len(it.group(1)) == top:
                if cur is not None:
                    items.append(cur)
                cur = it.group(2).strip()
            elif x.strip() and cur is not None:
                cur += " " + x.strip()
        if cur is not None:
            items.append(cur)
    else:
        items, buf = [], []
        for x in body + [""]:
            if x.strip():
                buf.append(x.strip())
            elif buf:
                items.append(" ".join(buf))
                buf = []
    return [x for x in items if not _is_none(x)]


def legacy_questions(text: str) -> Optional[list[str]]:
    """改版报告里「下一轮要问你的」逐条(编号 = 下标 + 1);报告里没有这一节 / 这一段 → None;写着「没有」→ []。

    两种格式都认:新格式是以它开头的 Markdown 标题(如 `## 下一轮要问你的`),正文到同级或更高一级的下一个标题为止,
    中间更深一级的子标题跳过、不算条目;旧格式是段首
    写着这几个字的一段(如「下一轮要问你的(方向上的选择):」,冒号后面可以接着写),到空行或下一个标题为止。
    几处都有时取最后一处(补写的几节在报告末尾)。"""
    lines = text.split("\n")
    body = None
    for i, l in enumerate(lines):
        h = _HEADING.match(l.strip())
        if h and h.group(2).strip().startswith(LEGACY_TITLE):
            body = []
            for x in lines[i + 1:]:
                hx = _HEADING.match(x.strip())
                if hx and len(hx.group(1)) <= len(h.group(1)):
                    break
                if hx is None:          # 更深一级的子标题跳过,不算条目
                    body.append(x)
    if body is None:
        for i, l in enumerate(lines):
            s = l.strip()
            if not s.startswith(LEGACY_TITLE):
                continue
            rest = re.sub(rf"^{LEGACY_TITLE}[^：:]*[：:]?", "", s).strip()
            body, started = ([rest], True) if rest else ([], False)
            for x in lines[i + 1:]:
                if _HEADING.match(x.strip()):
                    break
                if not x.strip():
                    if started:
                        break
                    continue
                started = True
                body.append(x)
    return None if body is None else _items(body)


def _legacy(round_path, pattern: str) -> list[str]:
    """这一轮的遗留题(上一份报告「下一轮要问你的」逐条);没有上一份报告、或它没有这一节时为空。"""
    prev = previous_report(round_path, pattern)
    if prev is None:
        return []
    try:
        return legacy_questions(prev.read_text(encoding="utf-8")) or []
    except OSError as e:
        raise CheckError(f"上一份报告读不出: {prev.name}({type(e).__name__})") from None


# ───────────────────────── 升级计数 ─────────────────────────
@dataclass(frozen=True)
class BadPlace:
    """一处没走到改好了的反馈:reasons 是 ((报告名, 原因), ...),报告名是 round 文件名去掉 .json。"""
    fid: str
    place: str
    reasons: tuple


@dataclass(frozen=True)
class Escalation:
    issue: str          # 组名(同摘要:旧反馈是 issue 名;一行一行写的是特征编号、共享标识或 <反馈编号>/<行号>)
    content: str        # 同报告的写法:旧反馈「(落在 node)「理由前几个字」」,一行一行写的是那一行的原话前几个字
    places: tuple       # BadPlace


@dataclass
class EscalationCount:
    reports: tuple = ()                            # ((报告名, 格式旧与否), ...),数的那两份
    issues: list = field(default_factory=list)     # Escalation
    exempt: list = field(default_factory=list)     # 用户答过升级题、这次不升级的说明
    problems: list = field(default_factory=list)   # 数不了的原因
    note: Optional[str] = None                     # 不到两份报告等,不数的原因


def _bad_reason(status: str, days: Mapping, tag: Optional[str], old: bool) -> Optional[str]:
    """一处反馈在那一份报告改完时为什么还没走到改好了;走到了 → None。"""
    if tag == mapping_mod.TAG_REDEFINED:
        return None
    if old:
        return f"范围里还在买 {len(days['in_range'])} 天" if days["in_range"] else None
    if status == "matched":
        parts = [f"范围里 {len(days['in_range'])} 天"] if days["in_range"] else []
        parts += [f"你说过还算的 {len(days['upheld'])} 天"] if days["upheld"] else []
        return f"还在买（{'、'.join(parts)}）"
    if status == "unjudged":
        return f"同一次形状上还没评 {len(days['unjudged'])} 天"
    if tag is not None:
        return f"不买了，却还挂着 `{tag}`" if status == "unmatched" else f"基准 node 对不上，挂着 `{tag}`"
    return None


def _after_state(pattern: str, report_file: Path, nxt: Path, cfg, rounds: dict, old: bool) -> dict:
    """那份报告改完的样子(取下一轮 nxt 定格时存下的):{反馈编号: (那时的反馈, 原因)},只含没走到改好了的。old:那份
    报告是旧格式(只数范围里还在买的处)。"""
    if not report_file.is_file():
        raise CheckError(f"报告不在: {report_file.name}")
    rnd = rounds[nxt]
    if rnd.get("app_id") is None:
        raise CheckError(f"下一轮 {nxt.stem} 定格时没有 app,没有买点")
    before = before_path(nxt)
    if not before.is_file():
        raise CheckError(f"下一轮 {nxt.stem} 定格前没存 mapping 原样({before.name}),读不到那时的账本")
    session, problem = _read_session(before)
    if problem is not None:
        raise CheckError(f"{before.name} 的会话段读不出:{problem}")
    _values, tags, verdicts = _now_values(session)
    state = _state_at(cfg, rnd["snapshot"]["seen"])
    samples, picked = _picked(state, pattern)
    pos, cuts = revision._pos_samples(samples), match.pattern_cuts(state, pattern)
    buys = {s: AppBuys.from_dict(d) for s, d in rnd["buys"].items()}
    out = {}
    for fid, fb in picked.items():
        b = buys.get(fb["symbol"])
        if b is None:
            continue
        status, days = match.feedback_check(fb, b, verdicts.get(fid), pos_days=pos.get(fb["symbol"]),
                                            cuts=cuts.get(fb["symbol"]))
        why = _bad_reason(status, days, tags.get(fid), old)
        if why is not None:
            out[fid] = (fb, why)
    return out


@dataclass(frozen=True)
class _Answer:
    """一组的升级题现在的答法:value 是答法(ledger.ESCALATION_VALUES),date 是他答的那天,named 是答的那个旧 issue 名
    (旧反馈标准化那一批之前的组名;找答题那一轮按它找清单标记),没有为 None。"""
    value: str
    date: str
    named: Optional[str] = None


def _answers(values: Mapping, groups_of: Mapping, old_issues: Optional[Mapping] = None) -> dict:
    """账本里升级题现在的答法(一处 `escalation <对象>` 现在的值,values 是 ledger.now 的结果):{组名: (_Answer,
    排序键, 旧组名的元组)},同一组取他最晚说的那个。对象是反馈编号的,对这条反馈所在的每一组都算数(groups_of:
    {反馈编号: [组名]};每条反馈一个现在的答法,spec §2.7);是别的组名(旧账本按组记的)的只管那一组。
    old_issues 是旧反馈标准化那一批的旧 issue 到新组的对应(standardized.issue_map):对象是那样一个旧组名的,接到
    它对到的各个新组上;对象是反馈编号的,这条反馈在那一批之前属于哪几个旧 issue。第三项记下这些旧组名(豁免只管
    原来那几个旧 issue 的处,见 escalations);和那一批无关的为空。"""
    out = {}
    old_issues = old_issues or {}
    for key, v in values.items():
        kind, _, x = key.partition(" ")
        if kind != "escalation":
            continue
        names: dict = {}
        if x in old_issues:
            for g in old_issues[x].groups:
                names.setdefault(g, set()).add(x)
        elif _FEEDBACK.fullmatch(x):
            for g in groups_of.get(x, [x]):
                names.setdefault(g, set()).update(standardized.old_issues_of(old_issues, x))
        else:
            names[x] = set()
        order = (L._instant(v.at), key)
        ans = _Answer(v.value, (v.at or "")[:10], x if x in old_issues else None)
        for name, via in names.items():
            if name not in out or out[name][1] < order:
                out[name] = (ans, order, tuple(sorted(via)))
    return out


def _groups(picked: Mapping, features, history: Optional[Mapping]) -> dict:
    """反馈按组(heads.group_places;features、history 是这一轮定格时的特征清单与名字历史):{组名: {反馈编号:
    [行号, ...]}}。旧写法的反馈按 issue 成组,行号列表是 [None];一处的原话里引用了几个特征就同时在几组。"""
    out: dict = {}
    for name, places in heads.group_places(picked, features, history):
        for fid, k, _ in places:
            ks = out.setdefault(name, {}).setdefault(fid, [])
            if k not in ks:
                ks.append(k)
    return out


def _group_part(fb: Mapping, ks: list) -> tuple:
    """一处反馈在某一组里的内容,豁免判「改过」时比它:旧写法照报告「改写过的反馈」那几样(理由、点出的 node、issue);
    一行一行写的,比这一组所在的那几行的原话与行首(挂的 node 与它见到的段、ref、从哪来,现象时段)。"""
    if not fb.get("lines"):
        return tuple(json.dumps(part(fb), ensure_ascii=False, sort_keys=True) for _, part in revision._REWRITE_PARTS)
    rows = []
    for k in ks:
        line = fb["lines"][k - 1] if k is not None and k <= len(fb["lines"]) else {}
        blocks = [{x: b.get(x) for x in ("node", "seen", "ref", "seen_from")} for b in line.get("nodes") or ()]
        rows.append(json.dumps([line.get("body"), blocks, line.get("stretch")], ensure_ascii=False, sort_keys=True))
    return tuple(rows)


def _group_content(fids: Mapping, fbs: Mapping) -> str:
    """一组的内容说法(同报告「各组现在」,revision._group_content):fids 是 {反馈编号: [行号]},fbs 是这几处的反馈。"""
    fid = sorted(fids)[0]
    return revision._group_content(fbs, [(fid, fids[fid][0], None)])


def _answer_round(files: list, upto: int, issue: str, date: str, rounds: dict) -> int:
    """答升级题的那一轮(files 里的下标,不晚于 upto;口径见模块说明)。"""
    cands = [k for k in range(upto + 1) if (rounds[files[k]]["snapshot"].get("at") or "") <= date]
    for k in reversed(cands):
        p = plan_marks.plan_path(files[k])
        if not p.is_file():
            continue
        try:
            marks = plan_marks.read_plan(p)
        except (plan_marks.PlanMarkError, OSError):
            continue
        if any(f"escalate:{issue}" in a.tokens for a in marks.answers):
            return k
    earlier = [k for k in cands if k < upto] or cands
    if not earlier:
        return 0
    top = max(rounds[files[k]]["snapshot"].get("at") or "" for k in earlier)
    return min(k for k in earlier if (rounds[files[k]]["snapshot"].get("at") or "") == top)


def escalations(pattern: str, round_path, *, cfg=None, session: Optional[Mapping] = None,
                mapping_file=None) -> EscalationCount:
    """这一轮(round_path)该升级的 issue(口径见模块说明「升级计数的口径」)。session 是当前账本(mapping 现在的会话
    段原样,两种格式都行;读升级题现在的答法);不给就读 mapping_file;两个都没有当作空。round 文件读不出 → CheckError。"""
    cfg = _cfg(cfg)
    folder = Path(round_path).parent
    files = round_files(folder, pattern)
    i = _position(files, round_path)
    rounds = {f: load_round(f) for f in files}
    out = EscalationCount()
    if session is None:
        session = _read_session(mapping_file)[0] if mapping_file is not None else dict(_EMPTY)
    else:
        session = _session_of(session)[0]
    if rounds[files[i]].get("app_id") is None:
        out.note = "这一轮定格时还没有 app，不数"
        return out
    reported = [k for k in range(i) if report_path(files[k]).is_file() and not only_round(files[k])]
    if len(reported) < 2:
        out.note = f"这一轮之前只有 {len(reported)} 份改版报告，连续两份还数不了"
        return out
    pair = reported[-2:]
    per, fmts = [], []
    for k in pair:
        old = rounds[files[k]]["format"] != revision.ROUND_FORMAT
        fmts.append((files[k].stem, old))
        try:
            bad = _after_state(pattern, report_path(files[k]), files[k + 1], cfg, rounds, old)
        except CheckError as e:
            out.problems.append(f"{files[k].stem} 那份报告改完的样子数不了：{e}")
            continue
        per.append((files[k].stem, bad))
    out.reports = tuple(fmts)
    if out.problems:
        return out
    now_seen = rounds[files[i]]["snapshot"]["seen"]
    now_state, history = _state_history_at(cfg, now_seen)
    features = now_state["features"]
    _, now = _picked(now_state, pattern)
    now_groups = _groups(now, features, history)
    groups_of = {fid: [g for g, places in now_groups.items() if fid in places] for fid in now}
    by_group = [{} for _ in per]       # 每份报告:{组名: {fid: (反馈, 原因)}};组一律按这一轮定格时的标注认
    for n, (_, bad) in enumerate(per):
        for fid, (fb, why) in bad.items():
            names = groups_of.get(fid) or list(_groups({fid: fb}, features, history))    # 已经删了:按当时的样子分
            for g in names:
                by_group[n].setdefault(g, {})[fid] = (fb, why)
    both = sorted(set(by_group[0]) & set(by_group[1]))
    if not both:
        return out
    old_issues = standardized.issue_map(standardized.batches_between(cfg, None, now_seen), pattern,
                                        features, history)
    answers = _answers(_now_values(session)[0], groups_of, old_issues)
    for group in both:
        ans = answers.get(group)
        if ans is not None:
            d, _, via = ans
            k = _answer_round(files, i, d.named if d.named and via else group, d.date, rounds)
            said = {"accept": "接受", "hindsight": "这一类当天看不出", "retranslate": "换个译法",
                    "mark": "去图上标"}[d.value]
            if d.value in ("accept", "hindsight"):
                # 答题那一轮的标注先换成两轮之间旧反馈标准化那一批写之后的样子:只加结构的改动不算「改过」
                # 改名一起换的主动引用也先换进去(changes.renamed_old):改名不算这一组改过
                k_seen = rounds[files[k]]["snapshot"]["seen"]
                prior = renamed_old(standardized.prior_state(cfg, k_seen, now_seen)[0], now_state, pattern)[0]
                _, base = _picked(prior, pattern)
                was, cur = _groups(base, features, history).get(group, {}), now_groups.get(group, {})
                if via:      # 答的是那一批之前的旧 issue:只管那几个旧 issue 的处,别处并进来的算新标的
                    mine = {fid for x in via for fid in old_issues[x].places}
                    was = {fid: ks for fid, ks in was.items() if fid in mine}
                fresh = sorted(set(cur) - set(was))
                edited = sorted(fid for fid in set(cur) & set(was)
                                if _group_part(base[fid], was[fid]) != _group_part(now[fid], cur[fid]))
                if not fresh and not edited:
                    out.exempt.append(f"`{group}`：{d.date} 升级题用户定为{said}，{files[k].stem} 定格之后没有新标的处、"
                                      "各处内容也没改过，不升级")
                    continue
                why = "、".join(([f"新标的 {'、'.join(fresh)}"] if fresh else [])
                               + ([f"改过的 {'、'.join(edited)}"] if edited else []))
                out.exempt.append(f"`{group}`：{d.date} 升级题用户定为{said}，但 {files[k].stem} 定格之后有{why}，照常升级")
            elif pair[0] < k:
                out.exempt.append(f"`{group}`：{d.date} 升级题用户选了{said}，从 {files[k].stem} 起重新数，"
                                  "那以后的报告还不到两份，不升级")
                continue
        places = {}
        for n, (name, _) in enumerate(per):
            for fid, (fb, why) in sorted(by_group[n].get(group, {}).items()):
                places.setdefault(fid, (fb, []))[1].append((name, why))
        members = (now_groups.get(group)
                   or _groups({f: fb for f, (fb, _) in places.items()}, features, history).get(group, {}))
        shown = {f: now.get(f) or places[f][0] for f in members}
        out.issues.append(Escalation(group, _group_content(members, shown), tuple(
            BadPlace(fid, _place(fb), tuple(rs)) for fid, (fb, rs) in sorted(places.items()))))
    return out


def escalation_lines(c: EscalationCount) -> list[str]:
    """升级计数写成摘要里的几行(不含节标题)。"""
    if c.problems:
        return ["数不了（这一轮的清单检查也会因此不过）：", *[f"- {p}" for p in c.problems]]
    if c.note is not None:
        return [c.note + "。"]
    fmt = "、".join(f"{name}（{'格式旧：只数范围里还在买的处' if old else '新格式'}）" for name, old in c.reports)
    lines = [f"最近两份改版报告：{fmt}。"]
    if c.issues:
        lines.append("两份里都有没走到改好了的处的组，这一轮进第二段问用户（清单里写 escalate:<组名>，"
                     "组名里有空格、逗号、顿号的用「」括起来）：")
        for e in c.issues:
            lines.append(f"- `{e.issue}`{e.content}：")
            lines += [f"  - {p.fid} {p.place}：" + "；".join(f"{name} 改完{why}" for name, why in p.reasons)
                      for p in e.places]
    else:
        lines.append("没有两份里都没走到改好了的组。")
    if c.exempt:
        lines += ["用户答过升级题的：", *[f"- {x}" for x in c.exempt]]
    return lines


# ───────────────────────── 出局清单 ─────────────────────────
@dataclass(frozen=True)
class OutSupport:
    entry: plan_marks.OutEntry
    supported: bool
    why: str            # 撑着它的是什么 / 为什么撑不住


def definition_supports(quote: Optional[str], definition: Optional[str]) -> bool:
    """回不来的写法有没有他的话撑着(spec §2.7,path2/GLOSSARY.md:198):只看引的这句原话现在在不在 pattern 定义里
    (两边去掉全部空白再比:定义可能折行)。他把那句从定义里删了、改了,就不再撑着;账本里的话一律不算。"""
    return retranslate.in_definition(quote, definition)


def outbound_support(marks: plan_marks.PlanMarks, definition: Optional[str]) -> list[OutSupport]:
    """出局清单每一条有没有用户的话撑着(口径见模块说明「出局清单的核对」)。definition 是现在的 pattern 定义原文。"""
    out = []
    for e in marks.outbound:
        if e.kind == "definition":
            ok = definition_supports(e.quote, definition)
            out.append(OutSupport(e, ok, f"定义原话「{e.quote}」" if ok
                                  else f"引的定义原话「{e.quote}」在现在的 pattern 定义里找不到"))
        elif e.kind == "ledger":
            out.append(OutSupport(e, False, f"ledger {e.where} 撑不住回不来的写法:只认 pattern 定义里他明说「这样就算"
                                            "这次失败」的那句(写成 definition 「原话」),账本里的话不算"))
        else:
            out.append(OutSupport(e, False, "没有用户的话撑着" + (f"({e.note})" if e.note else "")))
    return out


def check_outbound(marks: plan_marks.PlanMarks, supports: list) -> list[str]:
    """撑不住的每一条都要被第二段某一条以 out:<名字> 覆盖;不然列为问题。"""
    problems = []
    for s in supports:
        if s.supported:
            continue
        if not any(it.section == 2 for it in marks.covering(f"out:{s.entry.name}")):
            problems.append(f"出局清单「{s.entry.name}」(.plan.md 第 {s.entry.line} 行):{s.why};它要进第二段出题问用户,"
                            f"或写明延到下一轮——第二段里没有哪一条写了 out:{s.entry.name}")
    return problems


def _definition(cfg, pattern: str) -> Optional[str]:
    state = revision.read_annotations(cfg)["state"]
    pat = next((p for p in state["patterns"] if p["name"] == pattern), None)
    return None if pat is None else pat.get("definition")


def outbound(pattern: str, round_path, *, cfg=None, registry=None, mapping_file=None) -> Outcome:
    """出局清单核对(命令 check.py outbound):读这一轮的 .plan.md 与现在的 pattern 定义。"""
    cfg, registry = _defaults(cfg, registry)
    load_round(round_path, pattern)
    out = Outcome()
    marks = _plan(round_path, out)
    if marks is None:
        return out
    supports = outbound_support(marks, _definition(cfg, pattern))
    out.problems += check_outbound(marks, supports)
    for s in supports:
        if s.supported:
            out.info.append(f"「{s.entry.name}」:{s.why}")
        elif any(it.section == 2 for it in marks.covering(f"out:{s.entry.name}")):
            out.info.append(f"「{s.entry.name}」:{s.why};进了第二段")
    if not marks.outbound:
        out.info.append("出局清单是空的(查过没有回不来的写法)")
    return out


def _plan(round_path, out: Outcome) -> Optional[plan_marks.PlanMarks]:
    """读这一轮的 .plan.md;没有或标记有错时记进 out.problems,返回 None。"""
    p = plan_marks.plan_path(round_path)
    if not p.is_file():
        out.problems.append(f"还没有处理清单 {p.name}:每轮都要写,三段都为空也要写(三个段名写「没有」,外加出局清单块)")
        return None
    try:
        return plan_marks.read_plan(p)
    except plan_marks.PlanMarkError as e:
        out.problems += [f"处理清单的标记有错:{x}" for x in e.problems]
    except OSError as e:
        out.problems.append(f"处理清单读不出:{p.name}({type(e).__name__})")
    return None


# ───────────────────────── 处理清单漏项 ─────────────────────────
def _pool_no(round_path, rnd: Mapping) -> list[tuple[str, str]]:
    """这一版(round 文件的 app_ver)抽看时用户答「不是」的买点:[(股票, 日期)]。"""
    folder = Path(round_path).parent / "pool"
    out = []
    for f in sorted(folder.glob("*.yaml")) if folder.is_dir() and rnd.get("app_ver") else []:
        try:
            doc = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
        except (OSError, yaml.YAMLError) as e:
            raise CheckError(f"抽样文件读不出: {f.name}({type(e).__name__})") from None
        if doc.get("app_ver") != rnd["app_ver"]:
            continue
        for x in doc.get("samples") or []:
            ans = x.get("answer")
            ans = {True: "yes", False: "no"}.get(ans, ans) if isinstance(ans, bool) else ans
            if ans == "no":
                out.append((str(x.get("symbol")), str(x.get("date"))))
    return out


@dataclass(frozen=True)
class Need:
    """一句话(或一行里的一处)要的去处:tokens 里任一个被某一条覆盖就算有去处;why 是它的来历(哪条记录、第几行、
    那几个字);show 是没有去处时报错里写的编号(缺省 tokens[0])。"""
    tokens: tuple
    why: str
    show: Optional[str] = None


def _record_text(rec: Mapping) -> str:
    """一条要逐句给去处的记录的业务说法:反馈 / 盲看标记 / 正样本 + 编号 + 股票与日期。"""
    if "date" in rec:
        return f"{revision._JUDGMENT[rec['judgment']]} {rec['id']}({rec['symbol']} {rec['date']})"
    return f"{revision.feedback_kind(rec)} {rec['id']}({_place(rec)})"


def _sentence_records(samples: Mapping, fbs: Mapping) -> dict:
    """原话每一句都要有去处的记录(原子反馈 spec 第 12 节要求 1、第 8 节末条):用户自己挑的反馈、盲看标记(反馈的
    其余来源)、正样本;负样本不在内。{编号: 记录}。"""
    out = dict(fbs)
    out.update({sid: s for sid, s in samples.items() if s["judgment"] == "pos"})
    return out


def _record_order(item) -> tuple:
    """要逐句核的记录的排法(item 是 (编号, 记录)):按股票、起止(样本是样本日)、编号,报错与覆盖要求照这个次序列。"""
    rid, rec = item
    return rec["symbol"], rec.get("start") or rec["date"], rec.get("end") or rec["date"], rid


def places_by_record(records: Mapping, features, history: Optional[Mapping]) -> dict:
    """这几条反馈、样本原话里认出的各处引用:{记录编号: [feature_checks.Place]}(认法照 feature_checks.record_places;
    features、history 是这一轮定格时的特征清单与名字历史,同摘要)。K1、K3 与清单、报告里编号的核对都按它。"""
    return {rid: feature_checks.record_places("sample" if "date" in rec else "feedback", rid, rec, features, history)
            for rid, rec in records.items()}


def _line_places(places: Mapping, rid: str, k: int) -> list:
    """places_by_record 的结果里记录 rid 第 k 行的各处引用。"""
    return [p for p in places.get(rid, ()) if p.line == k]


_STATE_WORD = {MARKED: "主动引用", AUTO_MATCHED: "自动匹配"}


def _place_text(p) -> str:
    """一处引用的说法:那几个字、主动引用还是自动匹配、指哪个特征(没接上的写明)。"""
    to = "、".join(p.fids) if p.fids else "没接上特征"
    return f"「{p.text}」({_STATE_WORD[p.state]},{to})"


def _line_outside(line: Mapping, places) -> str:
    """一行一行写的记录的一行里引用之外的字(feature_checks.outside_text;places 是这一行的各处引用)。"""
    return feature_checks.outside_text(heads.line_text(line), places)


def _sentence_needs(records: Mapping, places: Mapping) -> list[Need]:
    """原话每一句、每处引用要的去处(K1 的单位,模块说明「处理清单漏项」;places 是 places_by_record 的结果):
    - 旧写法(不带 lines)的 note 有字的行不止一行:每一行一个 `line:`;同一个 issue、同一段 note 的几处共用一句话,
      写其中任一处的编号都算(编号按组里第一处排前)。只有一行的由记录编号本身覆盖(那一项在 expected 里,不在这里);
    - 一行一行写的(带 lines):引用之外的字去掉标点、空白后还剩字的,另要一个 `text:`。共享的一行(行上带同一个共享
      标识)各处原话相同,`text:` 写其中任一处的都算;
    - 两种写法里的每处引用:`mention:`,或它指的特征的 `feature-group:`(没接上的只有 `mention:`)。各处各算(各处行首
      不同,读的段可能不同)。"""
    needs: list[Need] = []
    old: dict = {}
    shared: dict = {}
    for rid, rec in sorted(records.items(), key=_record_order):
        rows = plan_marks.old_note_lines(rec)
        if rows:
            old.setdefault((_issue_of(rec) if "source" in rec else rid, rec["note"]), (rows, []))[1].append(rid)
        for p in places.get(rid, ()):
            tok = plan_marks.mention_token(rid, p.line, p.n)
            groups = tuple(plan_marks.feature_group_token(f) for f in p.fids)
            how = (f"(或一次覆盖这个特征全部各处的 {groups[0]})" if groups
                   else "(没接上的主动引用没有特征编号,只能逐处写)")
            needs.append(Need((tok, *groups), f"{_record_text(rec)}第 {p.line} 行「{revision._short(p.line_text)}」"
                                              f"的第 {p.n} 处引用{_place_text(p)}", tok + how))
        for k, line in enumerate(rec.get("lines") or (), 1):
            if plan_marks.has_words(_line_outside(line, _line_places(places, rid, k))):
                key = (line["issue"], heads.line_text(line)) if line.get("issue") else (rid, k)
                shared.setdefault(key, (rid, rec, k, []))[3].append(plan_marks.text_token(rid, k))
    for rows, ids in old.values():
        for k, text in rows:
            why = f"{_record_text(records[ids[0]])}note 第 {k} 行「{revision._short(text.strip())}」"
            if len(ids) > 1:
                why += f"(同一段 note 还有 {'、'.join(ids[1:])},写其中任一处的编号也算)"
            needs.append(Need(tuple(plan_marks.line_token(rid, k) for rid in ids), why))
    for rid, rec, k, toks in shared.values():
        line = rec["lines"][k - 1]
        rest = revision._short(_line_outside(line, _line_places(places, rid, k)).strip())
        why = f"{_record_text(rec)}第 {k} 行「{revision._short(heads.line_text(line))}」里引用之外的字「{rest}」"
        if len(toks) > 1:
            why += f"(共享的一行,还有 {'、'.join(t.split(':', 1)[1] for t in toks[1:])},写其中任一处的编号也算)"
        needs.append(Need(tuple(toks), why))
    return needs


def _single_note_ids(records: Mapping) -> dict:
    """旧写法、note 只有一行的盲看标记、答「是」的作答与正样本:这一句的去处就是记录编号本身被覆盖(他的反馈另有「每条
    反馈」那一项)。
    {编号: 来历}。"""
    out = {}
    for rid, rec in sorted(records.items(), key=_record_order):
        if store.own_feedback(rec) or rec.get("lines"):
            continue
        rows = plan_marks.note_lines(rec.get("note"))
        if len(rows) == 1:
            out[rid] = f"{_record_text(rec)}note「{revision._short(rows[0][1].strip())}」"
    return out


_CUT_WHAT = {"cut": "你的段", "deny": "否认", "add": "补认"}     # 切法记录的种类(heads.cut_form)在报错里的说法


def _cut_text(cut: Mapping, symbol: str) -> str:
    """一份切法记录(在股票 symbol 上)的业务说法:编号、股票、node、哪一种与它的段。"""
    span = cut_span(cut)
    what = _CUT_WHAT[heads.cut_form(cut)]
    return f"切法记录 {cut['id']}({symbol} `{cut['node']}` {what}" + \
        (f" {revision._span(*span)})" if span else ")")


def _head_needs(records: Mapping, cuts: Mapping) -> dict:
    """行首与切法记录要的去处(K1 前一半):每份切法记录(含不挂反馈、不挂样本的)按种类 `cut:` / `deny:` / `add:`;
    每行挂的现象时段 `stretch:`。{编号: 来历}。"""
    out = {}
    for sym in sorted(cuts):
        for c in cuts[sym]:
            out[plan_marks.cut_token(c)] = _cut_text(c, sym)
    for rid, rec in sorted(records.items(), key=_record_order):
        for k, line in enumerate(rec.get("lines") or (), 1):
            if line.get("stretch"):
                out[plan_marks.stretch_token(rid, k)] = \
                    f"{_record_text(rec)}第 {k} 行的现象时段 {revision._stretch_text(line['stretch'])}"
    return out


@dataclass(frozen=True)
class PairNeed:
    """要由同一条清单覆盖的一对编号(K2):tokens 两个编号都要写在同一条的 @covers 里;second:那一条要在第二段;
    why 是它的来历。"""
    tokens: tuple
    why: str
    second: bool


def _shared_ends(b: AppBuys, n1: str, n2: str) -> set:
    """app 在这只股票上把两个 node 的哪两头切成同一条边界(只按日期,不认事件类型):在每个同时绑着这两个 node 的
    hit 里都成立的那几种——("adjoin", a, b):a 的终点的下一根就是 b 的起点;("start",) / ("end",):两段这一头是同一天。
    没有同时绑着两个 node 的 hit 时为 None(判不了);有、但哪一种都不总成立时为空集(不是同一条边界)。"""
    bars = heads.Bars(b.dates)
    found = None
    for h in b.hits:
        if n1 not in h.nodes or n2 not in h.nodes or not h.nodes[n1] or not h.nodes[n2]:
            continue
        s1, s2 = heads.hull(tuple(x) for x in h.nodes[n1]), heads.hull(tuple(x) for x in h.nodes[n2])
        here = set()
        if bars.delta(s1[1], s2[0]) == 1:
            here.add(("adjoin", n1, n2))
        if bars.delta(s2[1], s1[0]) == 1:
            here.add(("adjoin", n2, n1))
        if s1[0] == s2[0]:
            here.add(("start",))
        if s1[1] == s2[1]:
            here.add(("end",))
        found = here if found is None else found & here
    return found


def _boundary_needs(sym: str, cuts: list, b: Optional[AppBuys]) -> tuple[list, list]:
    """K2 前一半(只做日期运算):同一次形状上两份切法记录,app 把这两个 node 的某两头切成同一条边界(_shared_ends),
    你又把相对的这两头都拨过(认可也算),而你给的日子对不上这条边界——相接的两头重叠或空着、同一头不是同一天——
    就要一道第二段的题。同一 node 上两份记录(两台机器各建、同步后才相交)对同一头给了不同日子,同样要问。只拨了一边
    的不算:没拨的那头跟着 app 走(会话读出的「跟着挪」)。返回 (要的去处, 判不了相不相接的说明)。"""
    if b is None or not b.node_names:
        return [], ([f"{sym} 上有 {len(cuts)} 份切法记录,round 文件里没存这只股票各 node 的事件(没有 app 或读不到行情),"
                     "两头的边界核不了,由会话按拓扑判"] if len(cuts) > 1 else [])
    bars = heads.Bars(b.dates)
    checks = {c["id"]: check_cut(c, b) for c in cuts}
    needs, unknown = [], []
    for group in heads.shape_groups(cuts, checks):
        live = sorted((c for c in group if not c.get("deny") and cut_span(c) is not None), key=lambda c: c["id"])
        for i in range(len(live)):
            for j in range(i + 1, len(live)):
                c1, c2 = live[i], live[j]
                pair = (plan_marks.cut_token(c1), plan_marks.cut_token(c2))
                head = f"{sym} 同一次形状上 {c1['id']} `{c1['node']}` 与 {c2['id']} `{c2['node']}`"
                if c1["node"] == c2["node"]:
                    for key, word in (("start", "起点"), ("end", "终点")):
                        if key in c1 and key in c2 and c1[key] != c2[key]:
                            needs.append(PairNeed(pair, f"{head}:同一个 node 的{word}你给了两个日子({c1[key]}、{c2[key]})",
                                                  True))
                    continue
                shared = _shared_ends(b, c1["node"], c2["node"])
                if shared is None:
                    unknown.append(f"{head}:这只股票上没有同时绑着这两个 node 的 hit,哪两头是同一条边界判不了,"
                                   "由会话按拓扑判")
                    continue
                by = {c1["node"]: c1, c2["node"]: c2}
                for rel in sorted(shared):
                    if rel[0] == "adjoin":
                        a, z = by[rel[1]], by[rel[2]]
                        if "end" not in a or "start" not in z:
                            continue
                        gap = bars.delta(a["end"], z["start"]) - 1
                        if gap == 0:
                            continue
                        how = (f"重叠 {bars.count(z['start'], a['end'])} 根" if gap < 0 else f"中间空着 {gap} 根")
                        needs.append(PairNeed(pair, f"{head}:app 里 `{a['node']}` 终点的下一根就是 `{z['node']}` 的起点,"
                                                    f"你拨的 `{a['node']}` 终点 {a['end']}、`{z['node']}` 起点 {z['start']}"
                                                    f"{how}", True))
                    else:
                        key = rel[0]
                        word = "起点" if key == "start" else "终点"
                        if key in c1 and key in c2 and c1[key] != c2[key]:
                            needs.append(PairNeed(pair, f"{head}:app 里两段的{word}是同一天,你拨的{word}一个 {c1[key]}、"
                                                        f"一个 {c2[key]}(差 {abs(bars.delta(c1[key], c2[key]))} 根)",
                                                  True))
    return needs, unknown


def _pos_conflict_needs(samples: Mapping, picked: Mapping, cuts: Mapping) -> list:
    """K2 后一半:正样本冲突候选(heads.pos_conflicts:你的正样本日落进你给的段——切法记录的段、现象时段)每个都要有去处:
    同一条同时写这张样本的编号和那份切法记录(cut: / deny: / add:)或那段现象时段(stretch:)。算不算冲突、要不要进
    第二段由会话按拓扑判,这里只查有没有去处。"""
    stretches: dict = {}
    for fid, fb in picked.items():
        for k, line in enumerate(fb.get("lines") or (), 1):
            if line.get("stretch"):
                stretches.setdefault(fb["symbol"], []).append((fid, k, line["stretch"], fb["end"]))
    out = []
    for sym in sorted(set(cuts) | set(stretches)):
        pos = [x for x in samples.values() if x["symbol"] == sym and x["judgment"] == "pos"]
        for x in heads.pos_conflicts(pos, cuts.get(sym, []), stretches.get(sym, [])):
            smp = x["sample"]
            if x["what"] == "stretch":
                tok, what = plan_marks.stretch_token(*x["source"]), \
                    f"{x['source'][0]} 第 {x['source'][1]} 行的现象时段 {revision._span(*x['span'])}"
            else:
                tok, what = plan_marks.cut_token(x["source"]), _cut_text(x["source"], sym)
            out.append(PairNeed((smp["id"], tok), f"正样本冲突候选:{smp['id']}({sym} {smp['date']})落进{what}", False))
    return out


def _app_spec(mod):
    """app 的类型级声明(make_app 装配的 PATTERN_DAG);没有为 None。K3 据此看一条 where 读的是哪个 node。"""
    return getattr(mod, "PATTERN_DAG", None)


def _meta_reads(meta: Optional[Mapping], node: str, specs: Mapping) -> Optional[set]:
    """一条 where(meta 是它的规则描述,path2/dag/where.py 的 _Pred.meta)挂在 node 上时读的是哪几个 node 的段:W.child /
    W.children 委托给子槽(经 NodeSpec.children 把槽名换成 node 名,再往里看);and / or / not 取并;其余叶子读 node 自己。
    node 是复合事件(有子槽)时,叶子读的是整个复合事件上的字段,读哪一段看不出——返回 None(要账本声明)。"""
    if not isinstance(meta, Mapping):
        return None
    kind, spec = meta.get("kind"), specs.get(node)
    if spec is None:
        return None
    if kind in ("child", "children"):
        child = (spec.children or {}).get(meta.get("key"))
        if child is None:
            return None
        inner = meta.get("inner")
        return {child} if inner is None else _meta_reads(inner, child, specs)
    if kind in ("and", "or", "not"):
        parts = [_meta_reads(c, node, specs) for c in meta.get("children") or ()]
        return None if not parts or any(x is None for x in parts) else set().union(*parts)
    return None if spec.children else {node}


def _cond_reads(where: str, cond: Mapping, specs: Mapping) -> tuple[Optional[set], tuple, str]:
    """账本一条条件(where 与它现在的值)读的是哪几个 node 的段:(nodes 或 None, 声明的出自哪几行 [(记录编号, 行号)],
    看不出时的原因)。条件记了读哪一段(segment)就照它;没有的照 where 看——`<node>.<where 名>` 在 app 里找到那条 where
    就照它的规则描述(_meta_reads),只写了 node 的读这个 node(复合事件同样看不出)。出自哪几行照条件记的 lines。"""
    declared = tuple(dict.fromkeys((rid, int(k)) for rid, _, k in (x.partition("/") for x in cond.get("lines") or ())))
    if cond.get("segment"):
        return set(cond["segment"]), declared, ""
    node, _, name = where.partition(".")
    if node not in specs:
        return None, declared, f"app 里没有 node `{node}`"
    if not name:
        got = _meta_reads({"kind": "attr"}, node, specs)
        return got, declared, f"`{node}` 是复合事件,只写 node 看不出读的是哪一段"
    clause = dict(specs[node].where or ()).get(name)
    if clause is None:
        return None, declared, f"app 里 `{node}` 没有叫 `{name}` 的 where"
    got = _meta_reads(getattr(clause, "meta", None), node, specs)
    return got, declared, f"这条 where 读的是复合事件 `{node}` 上的字段" if got is None else ""


def _outside(read: set, hung: set, specs: Mapping) -> set:
    """read 里不在 hung 这几个 node 的段里的(node 自己,或经 children 往下的子孙都算在它里面)。"""
    inside = set(hung)
    todo = list(hung)
    while todo:
        n = todo.pop()
        for child in ((specs.get(n) and specs[n].children) or {}).values():
            if child not in inside:
                inside.add(child)
                todo.append(child)
    return read - inside


def _hung(lines) -> set:
    """这几行行首挂的 node(标注里存的名字;改过名的旧名账本不对,见 references/line-heads.md 第 13 节)。"""
    return {b["node"] for line in lines for b in line.get("nodes") or ()}


def _checkable(line: Mapping, known: set) -> bool:
    """这一行 K3 核得了:行首挂了 node,且挂的都是现在 app 里有的 node(known:含子结构 node 的全部 node,同
    ledger.rename_node 认「旧名还在不在」的那一份)。挂着现在已没有的名字的(改过名、拆分了的)按日期判它落在哪个现在的
    node 上是会话的事(references/line-heads.md 第 13 节),脚本不替它对名字,这一行不核。"""
    nodes = [b["node"] for b in line.get("nodes") or ()]
    return bool(nodes) and all(n in known for n in nodes)


def _line_tokens(rid: str, k: int, places) -> set:
    """一行在处理清单里能写的编号(这一行的各处引用与它们的特征组、引用之外的字、现象时段;places 是这一行的各处
    引用):K3 看这一行有没有进第二段。"""
    out = {plan_marks.text_token(rid, k), plan_marks.stretch_token(rid, k)}
    for p in places:
        out |= {plan_marks.mention_token(rid, k, p.n), *(plan_marks.feature_group_token(f) for f in p.fids)}
    return out


def _read_node_problems(marks: plan_marks.PlanMarks, now: Mapping, at_freeze: Mapping, records: Mapping,
                        mod, feature_refs: Mapping, by_record: Mapping) -> list[str]:
    """K3:这一轮(定格之后)新写或接着写过的条件行,出自一行一行写、行首挂了 node 的记录的,读的段要在推出它的那几行挂的
    node 里(或是它们的子段);不在的,覆盖那几行的清单条里要有一条在第二段(问过用户)。哪几行推出它:「读哪一段」声明里写了
    「出自」的就是那几行(按它们挂的 node 的并核:一条条件可以出自几行;其中没挂 node 的不算,都没挂就不核);没写的,取这一行
    「出自特征」那几个特征在 from 的记录里被引用的行(feature_refs 是 ledger.feature_lines 的结果,按特征编号认;同样只拿
    挂了 node 的),再没有就取 from 里这些记录挂了 node 的全部行——这两种退路
    逐行核,每一行都对得上才放、每一行都对不上才要进第二段,
    有的行对得上、有的对不上就看不出是从哪一行推出的,要用 cond --lines 写明「出自」。读的段:
    条件记了 segment 照它;没有的照 where 的规则描述(_cond_reads),读整个复合事件上的字段、或对不上 app 的,要用 cond
    --segment 记明。now、at_freeze 是现在的账本与定格时的账本(新形状,_read_session)。只核新写、接着写过的条件(和定格
    时那条的值不一样):上一轮问过、用户同意的那一条不每轮重拦。行首里的 node 名照标注里存的读(改过名的旧名账本不对);
    挂着现在 app 里已没有的 node 名的行不核,和没挂 node 的一样(_checkable)。
    by_record 是 places_by_record 的结果(覆盖那几行的编号按它算)。"""
    spec = _app_spec(mod)
    if spec is None:
        return []
    specs = {n.node_id: n for n in spec.nodes}
    known = set(mapping_mod._dag_index(spec))
    old_conds = (at_freeze.get("by_session") or {}).get("conditions") or {}
    second = [it for it in marks.items.values() if it.section == 2]
    probs = []
    for where, cond in sorted(((now.get("by_session") or {}).get("conditions") or {}).items()):
        if old_conds.get(where) == cond or where.endswith(".cut"):
            continue
        recs = {rid: records[rid] for rid in cond.get("from") or () if rid in records and records[rid].get("lines")}
        headed = [(rid, k, line) for rid, rec in recs.items() for k, line in enumerate(rec["lines"], 1)
                  if _checkable(line, known)]
        if not headed:
            continue
        got, declared, why = _cond_reads(where, cond, specs)
        cited = {x for f in cond.get("sources") or () for x in feature_refs.get(f, ())}
        if declared:      # 声明的行里没挂 node 的谈不上读错 node,只拿挂了的核;都没挂就不核
            src = [(rid, k, records[rid]["lines"][k - 1]) for rid, k in declared
                   if rid in records and k <= len(records[rid].get("lines") or ())
                   and _checkable(records[rid]["lines"][k - 1], known)]
            if not src:
                continue
        elif at := [(rid, k, line) for rid, rec in recs.items() for k, line in enumerate(rec["lines"], 1)
                    if (rid, k) in cited]:
            src = [x for x in at if _checkable(x[2], known)]
            if not src:   # 引用那几个特征的行都没挂 node,同样不核
                continue
        else:
            src = headed
        places = "、".join(f"{rid} 第 {k} 行" for rid, k, _ in src)
        if got is None:
            probs.append(f"账本 `{where}` 这一条(这一轮写的,出自 {places})读哪一段看不出({why}):"
                         f"用 ledger.py cond {where} --segment … 写明读哪一段")
            continue
        hung = _hung(line for _, _, line in src)
        outside = _outside(got, hung, specs)
        per_line = [bool(_outside(got, _hung([line]), specs)) for _, _, line in src]
        if not declared and any(per_line) and not all(per_line):
            probs.append(f"账本 `{where}` 这一条(这一轮写的)读 {'、'.join(f'`{n}`' for n in sorted(got))},可能推出它的 "
                         f"{places}挂的 node 不一样,有的行里有、有的行里没有,看不出是从哪一行推出的:用 ledger.py cond "
                         f"{where} --lines … 写明「出自」哪一行")
            continue
        if not (outside if declared else all(per_line)):
            continue
        toks = set().union(*(_line_tokens(rid, k, _line_places(by_record, rid, k))
                             for rid, k, _ in src))
        if any(toks & set(it.tokens) for it in second):
            continue
        probs.append(f"账本 `{where}` 这一条读的是 {'、'.join(f'`{n}`' for n in sorted(outside))},不在推出它的 {places}挂的 "
                     f"node({'、'.join(f'`{n}`' for n in sorted(hung))})里:要放进第二段问用户——第二段要有一条覆盖"
                     "这几行(写这几行的 mention:…、feature-group:… 或 text:…)")
    return probs


_MISSING = "这一轮标注里这个 pattern 没有 {}(反馈、盲看标记或样本)"
_ADDED = ("会话不自己加引用:觉得这句说的是某个特征、程序没认出的,正文写「我觉得这句说的是 X,但没算成引用它」,"
          "那一句用 text: / line: / 记录编号给去处")


def _cited(sentences: Mapping, places: Mapping) -> set:
    """要逐句核的记录(sentences)的原话里被引用到的特征编号。"""
    return {f for rid in sentences for p in places.get(rid, ()) for f in p.fids}


def _mention_problem(token: str, records: Mapping, places: Mapping, cited: set) -> Optional[str]:
    """一个 mention: / feature-group: 编号对不上这一轮认出的引用时的一句说明,对得上(或不是这两种)为 None(R9:会话
    写「某条记录引用了某特征」,程序核对这一处在认出的清单里)。records、places 同 _bad_tokens,cited 是 _cited 的结果。
    写法先由 plan_marks.token_problem 核过(写法不对的这里也为 None)。"""
    kind, _, rest = token.partition(":")
    if kind == plan_marks.FEATURE_GROUP:
        if rest in cited:
            return None
        return (f"这一轮 feedback、盲看标记、positive sample 的原话里没有哪一处引用了特征 {rest}"
                f"(认法和页面画线同一条);{_ADDED}")
    if kind != "mention" or (addr := plan_marks.line_address(token, kind)) is None:
        return None
    rid, k, i = addr
    rec = records.get(rid)
    if rec is None:
        return _MISSING.format(rid)
    lines = rec.get("lines")
    if lines and not 1 <= k <= len(lines):
        return f"{rid} 没有第 {k} 行(它有 {len(lines)} 行)"
    if not lines and (why := plan_marks.line_problem(rid, rec.get("note"), k)):
        return why
    here = _line_places(places, rid, k)
    if not 1 <= i <= len(here):
        seen = "、".join(f"第 {p.n} 处{_place_text(p)}" for p in here) or "一处都没有"
        return f"{rid} 第 {k} 行没有第 {i} 处引用(认出的是:{seen});{_ADDED}"
    return None


_REPORT_TOKEN = re.compile(r"(?<![A-Za-z0-9_-])((?:mention|feature-group):[A-Za-z0-9/_-]+)")


def report_mention_problems(text: str, state: Mapping, history: Optional[Mapping], pattern: str) -> list[str]:
    """报告草稿里写的 mention: / feature-group: 编号逐个核对(R9 报告一侧,和处理清单同一个核法,见 _mention_problem):
    写法不对的、对不上这一轮认出的引用的,每处一句。state、history 是定格时的标注状态与名字历史(同摘要、同报告)。
    编号只取 ASCII 字母数字、`/`、`-`、`_`(后面紧跟的汉字、标点不算进去);`mention:<…>`、`mention:…` 这种说明写法不算编号。"""
    samples, fbs = revision._pattern_objects(state, pattern)
    records = {**samples, **fbs}
    places = places_by_record(records, state["features"], history)
    cited = _cited(_sentence_records(samples, fbs), places)
    out = []
    for n, line in enumerate(text.split("\n"), 1):
        for m in _REPORT_TOKEN.finditer(line):
            t = m.group(1)
            why = plan_marks.token_problem(t) or _mention_problem(t, records, places, cited)
            if why is not None:
                out.append(f"报告草稿第 {n} 行的 {t} 对不上:{why}")
    return out


def _bad_tokens(marks: plan_marks.PlanMarks, records: Mapping, cuts: Mapping, places: Mapping,
                sentences: Mapping, open_days: Mapping = None) -> list[str]:
    """清单里写的 line: / mention: / text: / stretch: / feature-group: / cut: / deny: / add: / unjudged: 对不上这一轮
    标注的,每处一句:记录、行不存在;旧写法的行写成了 text:,或一行一行写的写成了 line:;那一行没有第几处引用(写了
    一处认出的引用里没有的引用,R9);那一行没有现象时段、引用之外没有字;切法记录不在这个 pattern 里,或前缀和它的
    种类对不上;feature-group: 指的特征这一轮在要逐句核的记录(sentences)里一处都没被引用;unjudged: 指的反馈同一次
    形状上没有还没评的日子。records 是这个 pattern 的全部反馈(不论来源)与样本,cuts 是 match.pattern_cuts 的结果,
    places 是 places_by_record(records) 的结果,open_days 是 {反馈编号: 还没评的日子}(要出逐天题的)。"""
    by_id = {c["id"]: c for v in cuts.values() for c in v}
    cited = _cited(sentences, places)
    bad = []
    for n, it in sorted(marks.items.items()):
        for t in it.tokens:
            kind, _, rest = t.partition(":")
            why = None
            if kind == "line" and (addr := plan_marks.line_address(t)) is not None:
                rid, k = addr
                rec = records.get(rid)
                why = (_MISSING.format(rid) if rec is None else
                       f"{rid} 是一行一行写的,引用写 mention:{rid}/{k}/<第几处>,引用之外的字写 text:{rid}/{k}"
                       if rec.get("lines") else plan_marks.line_problem(rid, rec.get("note"), k))
            elif kind in ("mention", plan_marks.FEATURE_GROUP):
                why = _mention_problem(t, records, places, cited)
            elif kind in ("text", "stretch") and (addr := plan_marks.line_address(t, kind)) is not None:
                rid, k = addr
                rec = records.get(rid)
                lines = (rec or {}).get("lines") or ()
                if rec is None:
                    why = _MISSING.format(rid)
                elif not lines:
                    why = f"{rid} 是旧写法(一段 note),它的第几行写 line:{rid}/<行号>,不分行首"
                elif not 1 <= k <= len(lines):
                    why = f"{rid} 没有第 {k} 行(它有 {len(lines)} 行)"
                elif kind == "text" and not plan_marks.has_words(
                        _line_outside(lines[k - 1], [p for p in places.get(rid, ()) if p.line == k])):
                    why = f"{rid} 第 {k} 行引用之外没有字(只剩标点、空白的不用另给去处)"
                elif kind == "stretch" and not lines[k - 1].get("stretch"):
                    why = f"{rid} 第 {k} 行没有挂现象时段"
            elif kind == plan_marks.UNJUDGED:
                if rest not in (open_days or {}):
                    why = (_MISSING.format(rest) if rest not in records else
                           f"{rest} 同一次形状上没有要出逐天题的日子(没有还没评的,或用户说过不再作数)")
            elif kind in plan_marks.CUT_PREFIXES:
                c = by_id.get(rest)
                if c is None:
                    why = f"这一轮标注里这个 pattern 没有切法记录 {rest}"
                elif plan_marks.cut_token(c) != t:
                    why = f"{rest} 是{revision._CUT_FORM[heads.cut_form(c)]},写 {plan_marks.cut_token(c)}"
            if why is not None:
                bad.append(f"清单第 {n} 条的 {t} 对不上:{why}")
    return bad


def _done_entry(lines: list, n: int) -> str:
    """「这一版按清单做了什么」里第 n 条的全文:从不缩进、以「n.」起头的那一行,到下一条不缩进的编号行之前。"""
    out, on = [], False
    for l in lines:
        x = re.match(r"^(\d+)\s*[.、．]", l)
        if x:
            on = int(x.group(1)) == n
        if on:
            out.append(l)
    return "\n".join(out)


def pending_cuts(session: Optional[Mapping]) -> list[str]:
    """账本里待实施的改切法:要单独一轮改切法的待办(single_task 为 cut,ledger.single_tasks)的编号。session 是新形状
    (_read_session / _session_of 读出的)。开头判断据此判「只改切法」的一轮,清单检查据此要 `@only cut`,走完据此核
    这一条做完拿掉了没有。旧账本里开头词 pending 的 `<node>.cut` 行,读的时候转成的就是这种待办。"""
    return [tid for tid, task in L.single_tasks(session or {}) if task == "cut"]


def _todo_tokens(session: Mapping, legacy_where: Mapping) -> dict:
    """账本里的每条待办在处理清单里写的编号 {待办编号: pending:<…>}:旧账本 pending 行转成的待办照旧写那一行的 where
    (legacy_where:待办编号 → where,_legacy_todo_where),别的写待办编号。"""
    return {t["id"]: f"pending:{legacy_where.get(t['id'], t['id'])}"
            for t in ((session.get("user") or {}).get("todos") or ())}


def _legacy_todo_where(path) -> dict:
    """旧格式账本(mapping 文件 path)里 pending 行转成的待办 → 那一行的 where;新格式、读不出为空。"""
    try:
        led = L.load(path)
    except L.LedgerError:
        return {}
    conv = led.conversion
    return {x.place: x.where for x in (conv.sentences if conv else ()) if x.to == ("todos",) and x.place}


def only_round(round_path) -> bool:
    """这一轮的清单写了 @only(只做一件事的一轮);没有清单或标记读不出当作不是。升级计数跳过这种轮次的报告。"""
    f = plan_marks.plan_path(round_path)
    try:
        return f.is_file() and plan_marks.read_plan(f).only is not None
    except plan_marks.PlanMarkError:
        return False


def unanswered(marks: plan_marks.PlanMarks) -> list[int]:
    """第二段里既没有回答标记(@answer / @days / @redefined)、也没写延到下一轮(@defer)的各条序号:处理清单漏项与
    续跑判断(题问完了没有)共用这一个口径。"""
    return [n for n, it in sorted(marks.items.items())
            if it.section == 2 and not marks.answered(n) and n not in marks.deferred]


def check_plan(pattern: str, round_path, *, cfg=None, registry=None, mapping_file=None,
               before_answers: bool = False) -> Outcome:
    """处理清单漏项,连同出局清单核对(命令 check.py plan;口径见模块说明「处理清单漏项」)。before_answers:出题前
    的模式,不要求第二段每条都有回答或 @defer(题还没问),其余照查。"""
    return _check_plan(pattern, round_path, cfg=cfg, registry=registry, mapping_file=mapping_file,
                       before_answers=before_answers)[0]


def _check_plan(pattern: str, round_path, *, cfg=None, registry=None, mapping_file=None,
                before_answers: bool = False) -> tuple[Outcome, Optional[plan_marks.PlanMarks]]:
    """check_plan 的本体:(结果, 解析出的清单;没有或标记有错时为 None)。走完也调它(总是完整检查)。"""
    cfg, registry = _defaults(cfg, registry)
    rnd = load_round(round_path, pattern)
    out = Outcome()
    m, mod = _current(pattern, registry, mapping_file)
    now = _session_of((m or {}).get("session"))[0]
    before = before_path(round_path)
    at_freeze, freeze_where = now, {}
    if before.is_file():
        at_freeze, problem = _read_session(before)
        freeze_where = _legacy_todo_where(before)
        if problem is not None:
            out.problems.append(f"定格前存下的 mapping 原样({before.name})的会话段读不出:{problem};待办、还没评的"
                                "日子按它算,数不了")
    _, _, freeze_verdicts = _now_values(at_freeze)
    red = {fid for sess in (at_freeze, now) for fid, t in _now_values(sess)[1].items()
           if t == mapping_mod.TAG_REDEFINED}
    read = revision.read_annotations(cfg, as_of=rnd["snapshot"]["seen"])
    state, history = read["state"], read["name_history"]["by_name"]
    samples, fbs = revision._pattern_objects(state, pattern)
    picked = {i: f for i, f in fbs.items() if store.own_feedback(f)}
    buys = {s: AppBuys.from_dict(d) for s, d in rnd["buys"].items()}
    has_app = rnd.get("app_id") is not None
    pos, cuts = revision._pos_samples(samples), match.pattern_cuts(state, pattern)
    expected, second = {}, {}            # 编号 → 来历;第二段才行的编号 → 来历
    open_days: dict = {}                 # 反馈编号 → 同一次形状上还没评的日子(要出逐天题的)
    for fid, fb in sorted(picked.items(), key=lambda x: (_issue_of(x[1]), x[1]["symbol"], x[1]["start"], x[0])):
        expected[fid] = _fb_text(fb)
        b = buys.get(fb["symbol"])
        if b is not None:
            days = match.feedback_check(fb, b, freeze_verdicts.get(fid),
                                        pos_days=pos.get(fb["symbol"]), cuts=cuts.get(fb["symbol"]))[1]
            if days["unjudged"] and fid not in red:      # 用户说过不再作数的,不再要求出逐天题
                t = plan_marks.unjudged_token(fid)
                expected[t] = second[t] = (f"{_fb_text(fb)}同一次形状上还有 {len(days['unjudged'])} 天没评"
                                           f"(逐天题写 {t})")
                open_days[fid] = days["unjudged"]
    for sid, s in sorted(samples.items(), key=lambda x: (x[1]["symbol"], x[1]["date"], x[0])):
        v = revision._verdict(s, buys) if has_app else None
        if v is not None and not v[1]:
            expected[sid] = f"和 app 相反的样本 {sid}({s['symbol']} {s['date']},{revision._JUDGMENT[s['judgment']]})"
    for w, name in unmapped_features(state, pattern, m, history=history).items():
        expected[w] = f"还没对到 node 的特征 {w}({name})"
    for t in (at_freeze.get("user") or {}).get("todos") or ():
        expected[_todo_tokens(at_freeze, freeze_where)[t["id"]]] = f"账本里的待办 {t['id']}({revision._short(t['what'])})"
    qs = _legacy(round_path, pattern)
    for k, q in enumerate(qs, 1):
        expected[f"legacy:{k}"] = second[f"legacy:{k}"] = f"上一份报告「下一轮要问你的」第 {k} 条「{revision._short(q)}」"
    esc = escalations(pattern, round_path, cfg=cfg, session=now)
    out.problems += [f"升级算不出:{p}" for p in esc.problems]
    for e in esc.issues:
        expected[f"escalate:{e.issue}"] = second[f"escalate:{e.issue}"] = \
            f"连续两份报告都没走到改好了的组 {e.issue}{e.content}(清单里写 {plan_marks.escalate_token(e.issue)})"
    for sym, day in _pool_no(round_path, rnd):
        expected[f"pool:{sym}/{day}"] = f"抽看时用户答「不是」的 {sym} {day}"
    for h in unlinked_mentions(state["features"], _mapping_at_freeze(before, m, at_freeze)):
        expected.setdefault(h.token, f"提到特征「{h.name}」（{h.fid}）、没引它任何一条的 {h.where}")
    sentences = _sentence_records(samples, fbs)
    places = places_by_record({**samples, **fbs}, state["features"], history)
    for rid, why in _single_note_ids(sentences).items():
        expected.setdefault(rid, why)
    expected.update(_head_needs(sentences, cuts))
    line_needs = _sentence_needs(sentences, places)
    pair_needs = _pos_conflict_needs(samples, picked, cuts)
    for sym in sorted(cuts):
        needs, unknown = _boundary_needs(sym, cuts[sym], buys.get(sym))
        pair_needs += needs
        out.info += unknown

    marks = _plan(round_path, out)
    if marks is None:
        return out, None
    supports = outbound_support(marks, _definition(cfg, pattern))
    for s in supports:
        if not s.supported:
            expected[f"out:{s.entry.name}"] = second[f"out:{s.entry.name}"] = \
                f"出局清单「{s.entry.name}」({s.why})"
    for t, why in expected.items():
        if not marks.covering(t):
            out.problems.append(f"{why}:没有去处——清单里没有哪一条的 @covers 写了 {t}")
    for need in line_needs:
        if not any(marks.covering(t) for t in need.tokens):
            out.problems.append(f"{need.why}:没有去处——清单里没有哪一条的 @covers 写了 {need.show or need.tokens[0]}")
    for need in pair_needs:
        both = [it for it in marks.items.values() if all(t in it.tokens for t in need.tokens)]
        if not both:
            out.problems.append(f"{need.why}:没有去处——清单里没有哪一条的 @covers 同时写了 {need.tokens[0]} 和 "
                                f"{need.tokens[1]}")
        elif need.second and not any(it.section == 2 for it in both):
            where = "、".join(f"第 {it.number} 条(第{'一二三'[it.section - 1]}段)" for it in both)
            out.problems.append(f"{need.why}:要放进第二段问用户(出题,或写明延到下一轮);现在在{where}")
    out.problems += _bad_tokens(marks, {**samples, **fbs}, cuts, places, sentences, open_days)
    frozen_cuts = pending_cuts(at_freeze)
    if frozen_cuts and marks.only != "cut":
        out.problems.append(f"定格时账本里有待实施的改切法(待办 {'、'.join(frozen_cuts)}):这一轮只改切法(SKILL.md「只做一件事"
                            "的一轮」),清单开头写 <!-- @only cut -->(升级计数据此跳过这一轮的报告)")
    elif marks.only == "cut" and not frozen_cuts:
        out.problems.append("清单写了 <!-- @only cut -->,定格时账本里却没有待实施的改切法(single_task 为 cut 的待办)")
    out.problems += _read_node_problems(marks, now, at_freeze, {**samples, **fbs}, mod,
                                        feature_lines(state, pattern, history), places)
    for t, why in second.items():
        cov = marks.covering(t)
        if not cov or any(it.section == 2 for it in cov):
            continue
        if t.startswith("legacy:") and int(t.split(":")[1]) in marks.withdrawn:
            continue
        where = "、".join(f"第 {it.number} 条(第{'一二三'[it.section - 1]}段)" for it in cov)
        alt = ",或用 @withdraw 写明撤掉的理由" if t.startswith("legacy:") else ""
        out.problems.append(f"{why}:要放进第二段(出题,或写明延到下一轮){alt};现在在{where}")
    for n in [] if before_answers else unanswered(marks):
        out.problems.append(f"清单第 {n} 条在第二段,既没有回答标记(@answer / @days / @redefined),"
                            "也没写延到下一轮(@defer)")
    for k, w in sorted(marks.withdrawn.items()):
        if not 1 <= k <= len(qs):
            out.problems.append(f"撤掉的遗留题第 {k} 条(.plan.md 第 {w.line} 行)不存在:上一份报告只有 {len(qs)} 条")
    out.info.append(f"该有去处的 {len(expected)} 项,其中要在第二段的 {len(second)} 项"
                    + (f";另有原话的 {len(line_needs)} 句(多行 note 的各行、各处引用、各行引用之外的字),每句要有去处"
                       if line_needs else "")
                    + f";清单 {len(marks.items)} 条")
    if before_answers:      # 出题前另查两份产物:事实核对、逐天题的判读(before_asking 模块说明)
        try:
            text = plan_marks.plan_path(round_path).read_text(encoding="utf-8")
        except OSError as e:
            out.problems.append(f"处理清单读不出:{type(e).__name__}")
        else:
            out.problems += before_asking.factcheck_problems(round_path, text, marks)
        said = {fid: [d for days in (v or {}).values() for d in (days or ())]
                for fid, v in _now_values(now)[2].items()}
        out.problems += before_asking.unjudged_problems(round_path, marks, open_days,
                                                        revision.app_ver(mod) if mod is not None else None, said)
        out.info.append("出题前的检查:没查第二段每条有没有回答;题答完后不带 --before-answers 再跑一次完整检查")
    else:                   # 答题之后只查两份产物在不在、处理过没有(不核摘要值和指纹)
        try:
            text = plan_marks.plan_path(round_path).read_text(encoding="utf-8")
        except OSError:
            text = None
        changed = (revision.app_ver(mod) if mod is not None else None) != rnd.get("app_ver")
        out.problems += before_asking.presence_problems(round_path, marks, text, app_changed=changed)
    return out, marks


# ───────────────────────── 自查(第 6 步) ─────────────────────────
def _tail(text: str, n: int = 8) -> str:
    lines = [l for l in (text or "").splitlines() if l.strip()]
    return "\n".join("    " + l for l in lines[-n:])


def self_check(pattern: str, round_path, *, run_tests: Callable, run_look: Callable, cfg=None, registry=None,
               mapping_file=None) -> Outcome:
    """第 6 步自查,依次:这个 app 的测试(run_tests(app 目录名) → (过没过, 输出));app 注册上了、mapping 与会话段
    都没问题;在一只有正样本的股票上跑看图脚本(run_look(app, 股票, 日期) → (跑没跑通, 输出));这一轮标注里「还没对到
    node 的特征」那张清单(feature_checks.unmapped_features,同摘要)里的都对到了 node,或清单第二、三段有一条覆盖它(写明这一轮不对)。"""
    cfg, registry = _defaults(cfg, registry)
    rnd = load_round(round_path, pattern)
    out = Outcome()
    m, mod = _current(pattern, registry, mapping_file)
    if m is None:
        out.problems.append(f"没有已注册的 app 写 pattern {pattern}(app 没注册上,或 mapping.yaml 读不出):"
                            "跑 round_state.py 看总览")
        return out
    app_dir = Path(mod.__file__).parent.name
    ok, text = run_tests(app_dir)
    if ok:
        out.info.append(f"app 的测试过了(tests/path2_apps/{app_dir})")
    else:
        out.problems.append(f"app 的测试没过(tests/path2_apps/{app_dir}):\n{_tail(text)}")
    if m["problem"] is not None:
        out.problems.append(f"mapping.yaml 有问题(compare 用不了):{m['problem']}")
    if m["session_problem"] is not None:
        out.problems.append(f"mapping.yaml 的会话段读不出:{m['session_problem']}")
    state, history = _state_history_at(cfg, rnd["snapshot"]["seen"])
    samples, _ = _picked(state, pattern)
    buys = {s: AppBuys.from_dict(d) for s, d in rnd["buys"].items()}
    pos = sorted((s for s in samples.values() if s["judgment"] == "pos"),
                 key=lambda s: (revision._verdict(s, buys) != ("matched", True), s["symbol"], s["date"], s["id"]))
    if not pos:
        out.info.append("这个 pattern 没有正样本,看图那一项跳过")
    else:
        s = pos[0]
        ok, text = run_look(m["app"], s["symbol"], s["date"])
        if ok:
            out.info.append(f"看图脚本在 {s['symbol']} {s['date']}(正样本 {s['id']})上跑通了")
        else:
            out.problems.append(f"看图脚本在 {s['symbol']} {s['date']}(正样本 {s['id']})上跑不通:\n{_tail(text)}")
    unmapped = unmapped_features(state, pattern, m, history=history)
    if unmapped:
        p = plan_marks.plan_path(round_path)
        marks = None
        if p.is_file():
            try:
                marks = plan_marks.read_plan(p)
            except (plan_marks.PlanMarkError, OSError):
                marks = None
        for w, name in unmapped.items():
            cov = [it for it in (marks.covering(w) if marks else []) if it.section in (2, 3)]
            if not cov:
                out.problems.append(f"特征 {w}({name})还没对到 node,清单第二、三段也没有哪一条写明这一轮不对它"
                                    + ("" if marks else "(处理清单没有或读不出)"))
    return out


# ───────────────────────── 走完(第 8 步末尾) ─────────────────────────
def _sections(text: str) -> dict:
    """报告里的 Markdown 标题 → 正文各行(到同级或更高一级的下一个标题为止)。同名的取最后一个。"""
    lines, out = text.split("\n"), {}
    for i, l in enumerate(lines):
        h = _HEADING.match(l.strip())
        if not h:
            continue
        level, body = len(h.group(1)), []
        for x in lines[i + 1:]:
            hx = _HEADING.match(x.strip())
            if hx and len(hx.group(1)) <= level:
                break
            body.append(x)
        out[h.group(2).strip()] = body
    return out


def _section(sections: Mapping, title: str) -> Optional[list]:
    hits = [k for k in sections if k.startswith(title)]
    return sections[hits[-1]] if hits else None


_AFTER_LOST = ("还没评的日子", "还算与正样本冲突的日子", "改写过的反馈")   # 改版报告里紧跟在它后面的几段的段首


def _lost_lines(text: str) -> list[str]:
    """报告「基准 node 对不上的反馈」那一段的各行:段首那行之后,到下一段的段首(_AFTER_LOST)或下一个标题为止。
    中间的空行不算结束:会话在每条下面逐天补写时可能空行。"""
    lines, out = text.split("\n"), []
    for i, l in enumerate(lines):
        if l.startswith(LOST_HEAD):
            for x in lines[i + 1:]:
                if x.startswith(_AFTER_LOST) or _HEADING.match(x.strip()):
                    break
                out.append(x)
    return out


def _report_block(lines: list, needle: str) -> Optional[list]:
    """一节里以「- 」起头、含 needle 的那一行连同它下面缩进的几行;没有为 None。"""
    for i, l in enumerate(lines):
        if l.startswith("- ") and needle in l:
            out = [l]
            for x in lines[i + 1:]:
                if not x.startswith(" "):
                    break
                out.append(x)
            return out
    return None


def _heads_report_problems(text: str, state: Mapping, pattern: str, buys: Mapping,
                           marks: Optional[plan_marks.PlanMarks]) -> list[str]:
    """K4、K5(有一行一行写的记录或切法记录时):报告草稿有「切法记录现在怎样」「你标的现象时段这一版落在哪」「会话读出、
    没记成你的」三节;「切法记录现在怎样」里每份切法记录一行,「这一版」的归类和用现在的 app 重算的(revision.cut_state,
    第 6 节的每版核对)一致;每段现象时段在它那一节有一行;这一轮当考题用的切法记录(清单第一段的条、第二段答了的条
    覆盖的),它那一行下面有「这一轮当考题」那一句(写现在对上没有;待填由「报告里没有待填」那一项拦)。buys 是现在的
    app 重跑的结果(有行首或切法记录的股票带各 node 的事件)。"""
    probs = []
    sections = _sections(text)
    for title in (revision.CUTS_TITLE, revision.STRETCH_TITLE, revision.SESSION_TITLE):
        if _section(sections, title) is None:
            probs.append(f"报告草稿里没有「{title}」这一节(标注里有一行一行写的记录或切法记录;用 revision_report 重出,"
                         "或照它的样子补上)")
    body = _section(sections, revision.CUTS_TITLE) or []
    exam = plan_marks.exam_cuts(marks) if marks is not None else {}
    cuts = match.pattern_cuts(state, pattern)
    for sym in sorted(cuts):
        for c in cuts[sym]:
            what = _cut_text(c, sym)
            block = _report_block(body, f" {c['id']}（")
            if block is None:
                probs.append(f"「{revision.CUTS_TITLE}」里没有{what}那一行(每份切法记录一行)")
                continue
            want, have = revision.cut_state(c, buys.get(sym)), revision.reported_cut_state(block[0])
            if have != want:
                probs.append(f"「{revision.CUTS_TITLE}」里{what}写的这一版是 {have or '(没写)'},用现在的 app 重算是 {want}"
                             "(每版核对的归类要照算出来的写;app 改过就重出报告)")
            if c["id"] in exam and not any(revision.EXAM_MARK in x for x in block[1:]):
                probs.append(f"{what}这一轮当考题用(清单第 {exam[c['id']]} 条),「{revision.CUTS_TITLE}」里它那一行下面"
                             f"没写现在对上没有(补一句「{revision.EXAM_MARK}(清单第 {exam[c['id']]} 条):…」)")
    stretch_body = "\n".join(_section(sections, revision.STRETCH_TITLE) or [])
    _, fbs = revision._pattern_objects(state, pattern)
    for fid, fb in sorted(fbs.items()):
        for k, line in enumerate(fb.get("lines") or (), 1):
            if line.get("stretch") and revision.stretch_key(fid, k) not in stretch_body:
                probs.append(f"「{revision.STRETCH_TITLE}」里没有 {revision.stretch_key(fid, k)}那一行(每段一行)")
    return probs


def session_text_problems(text: str, wheres=()) -> list[str]:
    """会话补写的各节(SESSION_TITLES)去掉 HTML 注释后,正文里出现的内部编号、规格编号、where 名(wheres 是 app 里全部
    `<node>.<条件名>`),每节一句。用户只认得原话、股票和日期;要给检查核的编号写进注释。"""
    probs = []
    sections = _sections(text)
    for title in SESSION_TITLES:
        body = _section(sections, title)
        if body is None:
            continue
        plain = _COMMENT.sub("", "\n".join(body))
        found = sorted(set(_INNER_ID.findall(plain)) | set(_SPEC_ID.findall(plain))
                       | {w for w in wheres if re.search(rf"(?<![\w.]){re.escape(w)}(?![\w])", plain)})
        if found:
            probs.append(f"「{title}」正文里有内部编号或条件名:{'、'.join(found[:8])}"
                         + (f" 等 {len(found)} 个" if len(found) > 8 else "")
                         + "(用原话、股票 + 日期和用户的词指代;给检查核的 mention: 编号写进 <!-- … -->)")
    return probs


def _wheres(mod) -> list[str]:
    spec = _app_spec(mod) if mod is not None else None
    return [f"{n.node_id}.{cid}" for n in getattr(spec, "nodes", ()) for cid, _ in n.where]


def _save_report(draft: Path, target: Path) -> bool:
    """草稿原样存成报告:先写同目录临时文件,再硬链接成目标,最后删草稿;返回 True。目标已存在(检查期间别处存下了)
    就不覆盖、不删草稿,返回 False。"""
    data = draft.read_bytes()
    fd, tmp = tempfile.mkstemp(dir=target.parent, prefix=f".{target.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.link(tmp, target)
    except FileExistsError:
        return False
    finally:
        os.unlink(tmp)
    draft.unlink()
    return True


def finish(pattern: str, round_path, *, cfg=None, registry=None, mapping_file=None, save: bool = True,
           amend: bool = False) -> Outcome:
    """走完(命令 check.py finish;核对的各项见模块说明「走完」)。全部通过且 save 时把草稿存成 .report.md、删掉草稿,
    Outcome.saved 是存下的路径。报告已存在 → 什么都不查、不改,Outcome.already 是那份报告;草稿不存在 → CheckError。

    amend:报告封存之后更正(命令 check.py amend),交给 amend_check(只核更正可能弄坏的几项,见模块说明)。"""
    cfg, registry = _defaults(cfg, registry)
    if amend:
        return amend_check(pattern, round_path, cfg=cfg, registry=registry, mapping_file=mapping_file)
    rnd = load_round(round_path, pattern)
    target, draft = report_path(round_path), draft_path(round_path)
    if target.exists():
        return Outcome(already=target)
    try:
        text = draft.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise CheckError(f"还没有报告草稿 {draft.name}:先把第 7 步那份报告(连同补写的几节)整份写进它") from None
    out = Outcome()
    m, mod = _current(pattern, registry, mapping_file)
    session = dict(_EMPTY)
    if m is None:
        out.problems.append(f"没有已注册的 app 写 pattern {pattern}(app 没注册上,或 mapping.yaml 读不出)")
    else:
        if m["problem"] is not None:
            out.problems.append(f"mapping.yaml 有问题(compare 用不了):{m['problem']}")
        if m["session_problem"] is not None:
            out.problems.append(f"mapping.yaml 的会话段读不出:{m['session_problem']}")
        session = _session_of(m["session"])[0]
        written = session.get("snapshot") or {}
        snap = rnd["snapshot"]
        if (written.get("seen"), written.get("samples")) != (snap["seen"], snap["samples"]):
            out.problems.append("会话段里的快照不是这一轮定格那份:用 ledger.py 的 snapshot 从 round 文件补写")
    _values, tags, verdicts = _now_values(session)

    # 处理清单:漏项检查(含出局清单)的全部问题并进来
    plan_out, marks = _check_plan(pattern, round_path, cfg=cfg, registry=registry, mapping_file=mapping_file)
    out.problems += plan_out.problems

    # 每处反馈的标签和状态;有一行一行写的记录或切法记录时,另核改版报告的几节(K4、K5)
    state, history = _state_history_at(cfg, rnd["snapshot"]["seen"])
    samples, picked = _picked(state, pattern)
    cuts = match.pattern_cuts(state, pattern)
    shapes = revision.has_new_shapes(state, pattern)
    run = {fb["symbol"] for fb in picked.values()} | (set(cuts) if shapes else set())
    buys: dict = {}
    if run and m is not None:
        if m["reference"] is None:
            out.problems.append("mapping.yaml 没写基准 node(reference)或它指向不存在的 node:反馈的状态判不了")
        else:
            try:
                buys, missing = revision._run_all(mod, cfg, run, m["reference"],
                                                  heads.head_symbols(state, pattern) if shapes else frozenset())
            except Exception as e:      # app 自己的错:命令行原样印出
                raise AppCrashed(f"用现在的 app 重跑有反馈的股票时出错:{type(e).__name__}: {e}") from e
            pos = revision._pos_samples(samples)
            lost_lines = _lost_lines(text)
            for fid, fb in sorted(picked.items(), key=lambda x: (x[1]["symbol"], x[1]["start"], x[0])):
                b = buys.get(fb["symbol"])
                if b is None:
                    out.info.append(f"{_fb_text(fb)}:读不到行情,没核对标签")
                    continue
                status, days = match.feedback_check(fb, b, verdicts.get(fid), pos_days=pos.get(fb["symbol"]),
                                                    cuts=cuts.get(fb["symbol"]))
                tag = tags.get(fid)
                if status == "matched" and tag is None:
                    n = len(days["in_range"]) + len(days["upheld"])
                    out.problems.append(f"{_fb_text(fb)}还在买({n} 天),没挂原因标签")
                elif status in ("unjudged", "unmatched") and tag not in (None, mapping_mod.TAG_REDEFINED):
                    now = "同一次形状上还有没评的日子" if status == "unjudged" else "已经不买了"
                    out.problems.append(f"{_fb_text(fb)}{now},却还挂着 `{tag}`:要去掉")
                elif status == "lost" and tag is None:
                    mine = [l for l in lost_lines if _mentions(l, fid)]
                    if not mine or any(TODO in l for l in mine):
                        out.problems.append(f"{_fb_text(fb)}基准 node 对不上、没挂标签,报告「{LOST_HEAD}」那一段里"
                                            "它那一行还没交代是改好了还是认法变了")
            if missing:
                out.info.append(f"读不到行情的股票:{'、'.join(sorted(missing))}")

    if shapes and m is not None and m["reference"] is not None and rnd.get("app_id") is not None:
        out.problems += _heads_report_problems(text, state, pattern, buys, marks)

    # 报告本身
    out.problems += report_mention_problems(text, state, history, pattern)
    out.problems += session_text_problems(text, _wheres(mod) if m is not None else ())
    todo = [n for n, l in enumerate(text.split("\n"), 1) if TODO in l]
    if todo:
        out.problems.append(f"报告草稿里还有「{TODO}」:第 {'、'.join(map(str, todo[:10]))} 行"
                            + (f" 等 {len(todo)} 处" if len(todo) > 10 else ""))
    sections = _sections(text)
    for title in REPORT_TITLES:
        if _section(sections, title) is None:
            out.problems.append(f"报告草稿里没有「{title}」这一节(要写成 Markdown 标题,如「## {title}」)")
    if marks is not None and marks.only == "cut":
        for w in pending_cuts(session):
            out.problems.append(f"只改切法的这一轮,账本里改切法那条待办({w})还在:做完了用 ledger.py todo rm {w} 拿掉"
                                "(不拿掉,下一轮开头还会判成只改切法)")
    if marks is not None:
        done = _section(sections, DONE_TITLE)
        if done is not None:
            nums = {int(x.group(1)) for l in done if (x := re.match(r"^(\d+)\s*[.、．]", l))}
            for n in sorted(set(marks.items) - nums):
                out.problems.append(f"清单第 {n} 条在「{DONE_TITLE}」里没有交代(要有一条不缩进、以「{n}.」起头)")
            for n in sorted(set(marks.unchecked) & nums):
                if UNCHECKED_WORDS not in _done_entry(done, n):
                    out.problems.append(f"清单第 {n} 条写了 @unchecked(出题前没核过),「{DONE_TITLE}」那一条要写明"
                                        f"「{UNCHECKED_WORDS}」,并告诉他这道题的选择可能建在没核过的事实上、觉得受影响可以撤回")
        nxt = legacy_questions(text)      # 和下一轮读遗留题同一套读法
        if nxt is not None:
            for n in sorted(marks.deferred):
                if not any(re.search(rf"第\s*{n}\s*条", q) for q in nxt):
                    out.problems.append(f"清单第 {n} 条延到了下一轮,「{LEGACY_TITLE}」读出来的各条里没有点到它"
                                        f"(那一条里写明「清单第 {n} 条」)")
        for d in marks.days:
            have = set((verdicts.get(d.feedback) or {}).get(d.verdict) or ())
            lack = sorted(set(d.days) - have)
            if lack:
                word = "还算" if d.verdict == mapping_mod.VERDICT_UPHELD else "不算"
                out.problems.append(f"清单第 {d.item} 题 {d.feedback} 的 {'、'.join(lack)} 用户答了「{word}」,"
                                    "逐天判断里还没记")
    stored = (session.get("by_session") or {}).get("tags") or {}
    for fid, tag in sorted(stored.items()):
        if tag == mapping_mod.TAG_REDEFINED and tags.get(fid) != tag:     # 只认他现在说着「不再作数」(counts 为 no)
            out.problems.append(f"{fid} 挂了 `redefined`(定义改过、不再作数),账本里他现在没说着「不再作数」(没记,或他"
                                f"撤回了):他说了才记(ledger.py say counts {fid} --value no),撤回的照改完的状态换标签")
    if out.ok and save:
        if _save_report(draft, target):
            out.saved = target
        else:
            return Outcome(already=target)
    return out


def amend_check(pattern: str, round_path, *, cfg=None, registry=None, mapping_file=None) -> Outcome:
    """封存之后的更正(命令 check.py amend;口径见模块说明):核已存下的 .report.md(没有 → CheckError)。这一轮之后这个
    pattern 已经定格了新的一轮 → 拦下,更正写进新一轮的报告。否则只核:至少一处「更正：」、会话写的那几节里写了
    「更正：」的行没有内部编号、mention: 编号对得上定格时的标注。不跑清单检查、不跑 app、不比快照;不存档、不改任何文件。"""
    cfg, registry = _defaults(cfg, registry)
    rnd = load_round(round_path, pattern)
    target = report_path(round_path)
    if not target.exists():
        raise CheckError(f"还没有存下的报告 {target.name}:更正只用于封存之后;还没封存的直接改草稿,再跑 finish")
    out = Outcome()
    later = [f for f in round_files(Path(round_path).parent, pattern) if round_key(f) > round_key(round_path)]
    if later:
        out.problems.append(f"这一轮之后已经定格了新的一轮({'、'.join(f.name for f in later)}):不改旧报告;更正写进新一轮"
                            f"报告「{DONE_TITLE}」里单列的一条「上一份报告的更正」,账本照样接着写一句")
        return out
    text = target.read_text(encoding="utf-8")
    if CORRECTION not in _COMMENT.sub("", text):
        out.problems.append(f"报告里没有「{CORRECTION}」:改了哪里就在那里写「{CORRECTION}…」,不悄悄覆盖")
    m, mod = _current(pattern, registry, mapping_file)
    state, history = _state_history_at(cfg, rnd["snapshot"]["seen"])
    out.problems += report_mention_problems(text, state, history, pattern)
    # 内部编号只查写了「更正：」的那几行(更正能弄坏的只有它自己写的字),其余正文不拿封存之后才加的规矩倒查
    fixed = "\n".join(l for l in text.split("\n") if l.lstrip().startswith("#") or CORRECTION in _COMMENT.sub("", l))
    out.problems += session_text_problems(fixed, _wheres(mod) if m is not None else ())
    return out


# ───────────────────────── 开头判断 ─────────────────────────
@dataclass
class Opening:
    conclusion: str
    basis: list = field(default_factory=list)


def disk_mappings(apps_pkg: Optional[str]) -> dict:
    """app 包目录下每个 `<目录>/mapping.yaml` 写的 pattern 名:{目录名: (文件路径, pattern 或 None)}。"""
    out = {}
    if not apps_pkg:
        return out
    try:
        roots = importlib.import_module(apps_pkg).__path__
    except Exception:
        return out
    for root in roots:
        for f in sorted(Path(root).glob(f"*/{mapping_mod.MAPPING_FILE}")):
            try:
                raw = yaml.safe_load(f.read_text(encoding="utf-8"))
            except (OSError, yaml.YAMLError):
                raw = None
            pat = raw.get("pattern") if isinstance(raw, dict) else None
            out[f.parent.name] = (f, pat if isinstance(pat, str) and pat.strip() else None)
    return out


def _unregistered(registry, mappings: list, disk: Mapping) -> list:
    """磁盘上写了 mapping、却不属于任何已注册 app 的目录:[(目录名, 文件, pattern 或 None)]。"""
    known = {mapping_mod.mapping_path(registry.get(m["app"])).resolve() for m in mappings}
    return [(d, Path(f), pat) for d, (f, pat) in sorted(disk.items()) if Path(f).resolve() not in known]


def _why_unregistered(registry, d: str) -> str:
    errs = registry.errors() if hasattr(registry, "errors") else {}
    return f"原因:{errs[d]}" if d in errs else "注册表没给原因:这个目录的 app 没被认出来"


def _mapping_file_of(registry, m: Mapping) -> str:
    return str(mapping_mod.mapping_path(registry.get(m["app"])))


def _snapshot_stuck(registry, m: Mapping) -> Optional[str]:
    """mapping 写不进快照时的结论(同定格前的那道拦,ledger.snapshot_problem);写得进为 None。"""
    path = _mapping_file_of(registry, m)
    problem = snapshot_problem(path)
    return None if problem is None else f"先修 {path}：{problem}；修完重跑本命令"


def _pool_status(rounds_dir: Path, pattern: str, mod) -> str:
    ver = revision.app_ver(mod)
    folder = rounds_dir / pattern / "pool"
    for f in sorted(folder.glob("*.yaml")) if folder.is_dir() else []:
        try:
            doc = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
        except (OSError, yaml.YAMLError):
            continue
        if doc.get("app_ver") == ver:
            xs = doc.get("samples") or []
            done = sum(x.get("answer") is not None for x in xs)
            return f"这一版已经抽过 {len(xs)} 个、答了 {done} 个"
    return "这一版还没抽"


def _next_round(rounds_dir: Path, pattern: str, today: str) -> Path:
    folder = rounds_dir / pattern
    ns = [round_key(f)[1] for f in folder.glob(f"{today}-*.json")] if folder.is_dir() else []
    return folder / f"{today}-{max(ns, default=0) + 1}.json"


def _shown(p: Path) -> str:
    try:
        return str(Path(p).resolve().relative_to(Path.cwd()))
    except ValueError:
        return str(p)


def _question_counts(cfg, rounds_dir: Path, pattern: str, stem: str) -> tuple[Optional[int], Optional[int], str]:
    """答题那一块:(这个 pattern 还摆着没答的道数, 这一轮摆过的道数, 给判断依据的一行)。数法同页面与 questions.py
    命令(questions.read / answers / unanswered);标注或题读不出时两个道数都为 None、那一行写原因。"""
    from path2_web.annotation import questions as Q            # 推迟导入:questions 经 draft 一路引到这里会成环
    try:
        reading = Q.read(rounds_dir, pattern)
        waiting = Q.unanswered(reading.questions, Q.answers(revision.read_annotations(cfg), reading.questions))
    except (OSError, ValueError) as e:
        return None, None, f"答题那一块读不出({type(e).__name__}: {e})"
    placed = sum(q.get("round") == stem for q in reading.questions) + sum(q.get("round") == stem for q, _ in reading.ended)
    line = f"答题那一块:这个 pattern 还摆着 {len(waiting)} 道没答;这一轮摆过 {placed} 道"
    if reading.unreadable:
        line += f";读不出的题文件 {len(reading.unreadable)} 个"
    return len(waiting), placed, line


def _step_conclusion(R: Path, st: "round_step.Status", waiting: Optional[int], placed: Optional[int],
                     app_note: str) -> str:
    """开着的一轮照步记录给的续跑结论(四步见 SKILL.md「一轮四步」;app_note 是 app 现在的样子,接在后面)。"""
    r = _shown(R)
    if st.step == 2:
        done = "答题那一块读不出,先弄清楚" if placed is None else f"这一轮已摆 {placed} 道"
        return (f"续跑第 2 步（出题中）：已定格,从读齐输入接着挑图、出题({done},摆过的不重摆;还没摆的摆之前"
                f"先过事实核对);题摆好、开轮那条消息发出后记 round_step.py asked {r}" + app_note)
    if st.step == 3:
        left = "答题那一块读不出,先弄清楚" if waiting is None else f"这个 pattern 还有 {waiting} 道没答"
        return (f"停在第 3 步（答题）：题已摆好,{left};没有要你做的,等他说「答完了」「先改吧」,"
                f"再记 round_step.py answered {r}" + app_note)
    if st.last == round_step.REVISED:
        return (f"续跑第 4 步末尾（改版中）：app 已改完、账已记,跑交还前的检查(check.py handback {r}),全过带 --text "
                "存下交还那几句再交还" + app_note)
    return (f"续跑第 4 步（改版中）：从读回回答接着改,对照这一轮答了的题和他自己标的改动逐条看 app 改完没有;改完、记完账"
            f"记 round_step.py revised {r}" + app_note)


def resume(round_path, *, cfg=None, registry=None, disk=None) -> Opening:
    """开着的一轮从哪一步接着做,或先修哪一处 / 停下告诉用户什么。步照磁盘上记的认(path2_web/annotation/round_step.py:
    定格了没记过是第 2 步出题中,记了 asked 是第 3 步答题,记了 answered / revised 是第 4 步改版中),不读处理清单与
    改版报告的内容。依次看:交还了没有、mapping 读不读得出、app 注册上没有、pattern 名对不对得上、会话段、写不写得进
    快照、快照写没写;都没事就照步给结论,后面接 app 现在的样子(定格时有没有 app、版本指纹变没变)。app 只在改版中
    改:还没到改版、app 却已改过或建出来,结论末尾点出来。答题那一块(questions.py)的道数进判断依据。只读。"""
    cfg, registry = _defaults(cfg, registry)
    R = Path(round_path)
    rnd = load_round(R)
    P = rnd["pattern"]
    basis = [f"round 文件 {R.name}(pattern {P},定格于 {rnd['snapshot'].get('at', '?')};定格时 app "
             f"{rnd['app_id'] or '没有'})"]
    done = round_step.closing(R)
    if done is not None:
        return Opening(f"这一轮已经交还（{done.name} 已存下）：跑不带参数的 round_state.py 看下一步", basis)
    st = round_step.status_of(R)
    basis.append(f"这一轮的记号:{st.last or '还没记过'}(第 {st.step} 步,共 {round_step.TOTAL} 步)")
    basis += st.problems
    waiting, placed, q_line = _question_counts(cfg, R.parent.parent, P, R.stem)
    basis.append(q_line)
    revising = st.step == 4
    mappings = mapping_mod.read_mappings(registry)
    disk = disk_mappings(getattr(registry, "apps_pkg", None)) if disk is None else disk
    mine = [m for m in mappings if m["pattern"] == P]
    if not mine:
        unreadable = [m for m in mappings if m["pattern"] is None]
        if unreadable:
            return Opening("先修 " + ";".join(f"{_mapping_file_of(registry, m)}(读不出它对哪个 pattern:{m['problem']})"
                                              for m in unreadable)
                           + "：只动这个文件、修到读得出,再重跑本命令往下对", basis)
        hits = [(d, f, pat) for d, f, pat in _unregistered(registry, mappings, disk) if pat in (P, None)]
        if hits:
            d, f, pat = hits[0]
            why = _why_unregistered(registry, d)
            if revising:
                return Opening(f"续跑第 4 步（改版中）：app 是这一轮改到一半、导入不了(目录 {d},{why}),按报错修到能导入,"
                               "再接着改,修好后重跑本命令", basis)
            return Opening(f"停下告诉用户：目录 {d} 的 app 没注册上({why})。这一轮还没到改版、没动过 app,"
                           "不是你改坏的", basis)
        if rnd["app_id"] is not None:
            same = [m for m in mappings if m["app"] == rnd["app_id"]]
            if same and same[0]["pattern"] is not None:
                return Opening(f"先修 {_mapping_file_of(registry, same[0])}：pattern 那一行写的是 {same[0]['pattern']!r},"
                               f"改回这一轮的 {P!r}(只改这一行),再重跑本命令", basis)
            return Opening(f"停下告诉用户：定格时的 app {rnd['app_id']} 现在找不到了(mapping.yaml 删了,或 app 目录"
                           "改了名、挪走了)", basis)
        return Opening(_step_conclusion(R, st, waiting, placed, ";定格时还没有 app,第一版 app 还没建"), basis)
    if len(mine) > 1:
        return Opening(f"停下告诉用户：pattern {P} 被几个 app 的 mapping 写了({'、'.join(m['app'] for m in mine)}),"
                       "由他定留哪个", basis)
    m = mine[0]
    mod = registry.get(m["app"])
    if m["session_problem"] is not None:
        return Opening(f"先修 {_mapping_file_of(registry, m)} 的会话段(只动 session 段)：{m['session_problem']};"
                       "修完重跑本命令", basis)
    stuck = _snapshot_stuck(registry, m)      # 快照写好了也查:之后记账同样要它
    if stuck is not None:
        return Opening(stuck, basis)
    written = (m["session"] or {}).get("snapshot") or {}
    snap = rnd["snapshot"]
    if (written.get("seen"), written.get("samples")) != (snap["seen"], snap["samples"]):
        save = " --save-before" if not revising and not before_path(R).is_file() else ""   # 改版中 mapping 可能已动过
        return Opening(f"先补写快照：ledger.py {P} snapshot {_shown(R)}{save},再重跑本命令", basis)
    if rnd["app_id"] is None:
        note = (";第一版 app 已经建出来,对照答了的题、他放的样本和说的定义看建得对不对" if revising else
                ";注意:还没到改版,第一版 app 却已经建出来了,先弄清是谁建的")
        return Opening(_step_conclusion(R, st, waiting, placed, note), basis)
    same_fp = revision.app_ver(mod) == rnd["app_ver"]
    basis.append(f"现在 app {m['app']},指纹{'没变' if same_fp else '变了'}")
    if revising:
        note = ";app 已经改过(指纹变了)" if not same_fp else ";app 还没改过(指纹没变)"
    else:
        note = "" if same_fp else ";注意:还没到改版,app 却已经改过(指纹变了),先弄清是谁改的"
    return Opening(_step_conclusion(R, st, waiting, placed, note), basis)


def opening(pattern: Optional[str] = None, *, cfg=None, registry=None, rounds_dir, disk=None,
            today: Optional[str] = None, repo: Optional[Path] = None) -> Opening:
    """开头判断:新开一轮、续跑(带上 resume 的结论)、先修哪一处,或问用户 / 告诉用户什么。依次看:哪个 pattern、
    各轮目录读不读得出、有没有没走完的一轮、mapping 读不读得出、app 注册上没有、几个 app 写同一个 pattern、会话段、
    写不写得进快照(同定格前那道拦:会话段不是最后一个顶层键之类,ledger.snapshot_problem)、
    会话段有快照却没有 round 文件、pattern 改没改名、有反馈却找不到 app、还没有 app;新开一轮时账本里有开头词
    pending 的 `<node>.cut` 行(用户选了改切法、还没实施),这一轮只改切法、不看没标过的股票。只读。
    pattern 不给时,标注里只有一个 pattern 就是它。today 缺省今天(只用来起下一轮 round 文件的名字)。
    没走完的一轮 = 开着的轮(还没交还,round_step.closing;不读处理清单与改版报告的内容)。新开的结论照 SKILL.md 第 2 步的
    先后:先记开轮、办待合的工具修改、记话,再定格,定格后才挑图;记了开轮、还没定格的(round_step 的开轮记号),结论照旧
    是新开的做法,判断依据多一行(记过的不重做)。给了 repo(仓库根)时,判断依据
    多一行两轮之间待合的工具修改(tool_fixes.status_line:等撤几条、还没回话的说明、还在修几条)。"""
    import datetime as dt
    cfg, registry = _defaults(cfg, registry)
    rounds_dir = Path(rounds_dir)
    today = today or dt.date.today().isoformat()
    r = revision.read_annotations(cfg)
    state = r["state"]
    patterns = [p["name"] for p in state["patterns"]]
    counts: dict = {}
    for c in state["charts"]:
        for i, key in enumerate(("samples", "feedback")):
            for o in c.get(key) or []:
                counts.setdefault(o.get("pattern"), [0, 0])[i] += 1
    basis = [_tool_fix_line(repo, rounds_dir)] if repo is not None else []
    # 1. 哪个 pattern
    if pattern is None:
        if len(patterns) != 1:
            return Opening("问用户：" + (f"标注里有 {len(patterns)} 个 pattern({'、'.join(patterns)}),这次要处理哪个"
                                       if patterns else "标注里还没有 pattern,这次要处理哪个"), basis)
        pattern = patterns[0]
        basis.append(f"标注里只有一个 pattern:{pattern}")
    elif pattern not in patterns and pattern not in counts:
        return Opening(f"问用户：标注里没有叫 {pattern} 的 pattern(有:{'、'.join(patterns) or '没有'}),是哪个", basis)
    n_s, n_f = counts.get(pattern, [0, 0])
    basis.append(f"pattern {pattern}:样本 {n_s}、反馈 {n_f}")
    mappings = mapping_mod.read_mappings(registry)
    disk = disk_mappings(getattr(registry, "apps_pkg", None)) if disk is None else disk
    lost = _unregistered(registry, mappings, disk)
    mine = [m for m in mappings if m["pattern"] == pattern]
    folder = rounds_dir / pattern
    bad = unreadable_rounds(folder)
    if bad:
        return Opening(f"停下告诉用户：这个 pattern 的各轮目录({_shown(folder)})里有读不出、或不是定格写的 round 文件"
                       f"({'、'.join(f.name for f in bad)}),分不清有没有没走完的一轮;不定格、不续跑,也不自己删改它", basis)
    rounds = round_files(folder, pattern)
    basis.append(f"各轮:{'、'.join(f.stem + ('' if round_step.closing(f) else '(没走完)') for f in rounds) or '还没有跑过'}")
    # 2. 有没走完的一轮
    unfinished = [f for f in rounds if round_step.closing(f) is None]
    if len(unfinished) > 1:
        return Opening(f"停下告诉用户：pattern {pattern} 有 {len(unfinished)} 轮都没走完({'、'.join(f.name for f in unfinished)}),"
                       "定格命令不让开新的一轮", basis)
    if unfinished:
        res = resume(unfinished[0], cfg=cfg, registry=registry, disk=disk)
        return Opening(f"续跑 {_shown(unfinished[0])}——{res.conclusion}", basis + res.basis)
    basis += _opened_lines(rounds_dir, pattern)
    # 3. 已注册 app 的 mapping 读不出 pattern
    unreadable = [m for m in mappings if m["pattern"] is None]
    if unreadable:
        return Opening("先修 " + ";".join(f"{_mapping_file_of(registry, m)}(读不出它对哪个 pattern:{m['problem']})"
                                          for m in unreadable)
                       + "：只动这个文件、修到读得出,再重跑本命令从头对。没修好之前不往下,更不能当成还没有 app", basis)
    # 4. 磁盘上有 mapping、app 没注册上
    for d, f, pat in lost:
        if pat in (pattern, None):
            what = f"写的正是 {pattern}" if pat == pattern else "读不出,可能写的就是它"
            return Opening(f"停下告诉用户：目录 {d} 的 app 没注册上({_why_unregistered(registry, d)}),它的 mapping.yaml "
                           f"{what}。这不是还没有 app:不定格,也不自己修;他回「那你修」时只修到能导入、不改判定条件,"
                           "修完重跑本命令再定格,清单第一行写明「这一轮的对照是修过的那一版」", basis)
    # 5. 几个 app 写了这个 pattern
    if len(mine) > 1:
        return Opening(f"停下告诉用户：pattern {pattern} 被几个 app 的 mapping 写了({'、'.join(m['app'] for m in mine)}),"
                       "由他定留哪个", basis)
    if mine:
        m = mine[0]
        basis.append(f"app {m['app']}:mapping 问题 {m['problem']};会话段问题 {m['session_problem']}")
        # 6. 会话段写坏了
        if m["session_problem"] is not None:
            return Opening(f"先修 {_mapping_file_of(registry, m)} 的会话段(只动 session 段)：{m['session_problem']};"
                           "修完重跑本命令", basis)
        # 6'. 写不进快照(定格会拦下)
        stuck = _snapshot_stuck(registry, m)
        if stuck is not None:
            return Opening(stuck, basis)
        # 7. 会话段有快照、各轮目录里却没有 round 文件
        if not rounds and (m["session"] or {}).get("snapshot"):
            old = _old_name_unfinished(rounds_dir, patterns, m["app"])
            if old:
                return Opening(f"新开一轮，按「上一次没交过」办：上一轮是按旧名字记的({_shown(old[0])},没走完),接不上了;"
                               "清单第一行写明「上一次改到一半的那些,这次不能单独报」。" + _fresh(rounds_dir, pattern,
                                                                                    registry.get(m["app"]), today), basis)
            return Opening("问用户：上一次我有没有把改版报告交给你(会话段里有快照,各轮目录里却没有这个 pattern 的 round "
                           "文件:换过工作目录或清过 outputs)。交过 → " + _fresh(rounds_dir, pattern, registry.get(m["app"]), today)
                           + ";没交过 → 也新开一轮,清单第一行写明「上一次改到一半的那些,这次不能单独报」", basis)
        if m["problem"] is not None:
            basis.append(f"另记(不拦定格,改版中和 app 一起修):mapping 问题 {m['problem']}")
        if r["conflicts"] or r["violations"] or not r["fingerprint"]["consistent"]:
            basis.append(f"另记(写进清单第一行):标注冲突 {len(r['conflicts'])}、越界 {len(r['violations'])}、"
                         f"数据指纹一致 {r['fingerprint']['consistent']}")
        # 11. 新开一轮;账本里有待实施的改切法时,这一轮只改切法
        cut_rows = pending_cuts(_session_of(m["session"])[0])
        if cut_rows:
            basis.append(f"账本里有待实施的改切法：待办 {'、'.join(cut_rows)}")
            R = _shown(_next_round(rounds_dir, pattern, today))
            return Opening(f"新开一轮（只改切法）：{_open_first(pattern)},再定格(freeze.py {pattern} {R} --single-task cut),"
                           "不挑图,照 SKILL.md「只做一件事的一轮」只改切法(清单开头写 <!-- @only cut -->)", basis)
        return Opening(_fresh(rounds_dir, pattern, registry.get(m["app"]), today), basis)
    # 8~10. 没有 mapping 写这个 pattern
    if n_f > 0:
        tail = (f"停下告诉用户：找不到 {pattern} 的 app(它有 {n_f} 条反馈,一定有过 app;mapping.yaml 可能被删了,"
                "app 目录可能挪走了)")
    else:
        tail = (f"新开一轮（还没有 app）：{_open_first(pattern)},再定格(加 --no-app:freeze.py {pattern} "
                f"{_shown(_next_round(rounds_dir, pattern, today))} --no-app),照「还没有 app 时」走,不做抽看")
    strangers = [m for m in mappings if m["pattern"] is not None and m["pattern"] not in patterns]
    if strangers:
        s = strangers[0]
        return Opening(f"问用户：这个 pattern 是不是改过名字,原来叫 {s['pattern']}(app {s['app']} 的 mapping 写的是它)。"
                       f"是 → 把 {_mapping_file_of(registry, s)} 的 pattern 那一行改成 {pattern}(只动这一行),"
                       f"重跑本命令;不是 → {tail}", basis)
    return Opening(tail, basis)


def _opened_lines(rounds_dir: Path, pattern: str) -> list[str]:
    """记了开轮、还没定格时给判断依据的一行(结论照旧是新开的做法,记过的不重做)。"""
    try:
        mark = round_step.pending_opened(rounds_dir, pattern)
    except ValueError as e:
        return [f"开轮记号 {round_step.OPENED_FILE} 读不出({e}):先弄清是谁写坏的,不要手修"]
    if mark is None:
        return []
    return [f"开轮已记({mark['at']},{mark['machine']}),还没定格:这一轮已在第 2 步,合过的修改、记过的话不重做"]


def _tool_fix_line(repo: Path, rounds_dir: Path) -> str:
    """两轮之间待合的工具修改那一行(tool_fixes.status_line);git 或毛病记录读不出时写原因,不拦开头判断。"""
    from path2_web.annotation import tool_fixes      # 推迟导入:tool_fixes 经 backlog 引本模块
    try:
        return tool_fixes.status_line(Path(repo), Path(rounds_dir))
    except (OSError, ValueError, RuntimeError) as e:     # git 出错是 RuntimeError(tool_bugs.live_fix_commits)
        return f"工具修改:读不出({type(e).__name__}: {e})"


def _old_name_unfinished(rounds_dir: Path, patterns: list, app: str) -> list[Path]:
    """各轮目录里名字不在标注里的子目录(pattern 改名前的各轮;毛病记录的目录不算)下,定格时的 app 正是 app、
    又没走完的 round 文件。
    定格时的 app 相同,才说明那个旧名字就是这个 pattern 改名前的名字。"""
    out = []
    for d in sorted(x for x in rounds_dir.iterdir() if x.is_dir() and x.name not in (*patterns, BUGS_DIR)) \
            if rounds_dir.is_dir() else []:
        for f in sorted(d.glob("*.json"), key=round_key):
            try:
                rnd = json.loads(f.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if isinstance(rnd, dict) and rnd.get("app_id") == app and round_step.closing(f) is None:
                out.append(f)
    return out


def _open_first(pattern: str) -> str:
    """新开一轮在定格之前要做的(SKILL.md 第 2 步的先后):记开轮,办待合的工具修改,记下对话里还没记的话。"""
    return f"先记开轮(round_step.py opened {pattern}),办待合的工具修改、记下对话里还没记的话"


def _fresh(rounds_dir: Path, pattern: str, mod, today: str) -> str:
    R = _shown(_next_round(rounds_dir, pattern, today))
    return (f"新开一轮：{_open_first(pattern)},再定格(freeze.py {pattern} {R});定格后挑图时看你没标过的股票"
            f"(pool_sample.py {pattern};{_pool_status(rounds_dir, pattern, mod)})")
