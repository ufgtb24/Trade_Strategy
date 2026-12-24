"""会话账本(mapping.yaml 的会话段 session):只存现在的值。annotation-round 的会话写账本只经本模块,skill 脚本
`ledger.py`、`freeze.py` 是它的命令行外壳。

为什么这样存
------------
往后一句句追加的账本,他改了口,旧话还留在同一行里,会话读到的是全部历史,得自己分哪句还算数(spec §2.1)。这里
每处每件事只留一个现在的值:被换掉的旧值不留在现行记录里,要找回去 git(账本随 app 进 git)、标注的批次、每轮开头
存下的 mapping 原样(§2.8)。账本分两半存,谁说的一眼分得开(§2.6):会话定的(skill 自己的东西)在 by_session 下
(标识符沿用他 11-18 认过的 by_session「会话定的」),他在对话里说的、由 skill 记下的在 user 下。他说「这个 pattern
该怎样」的话不进账本,只住在定义里(§2.2 第 1 住处)。

新格式的形状(format: 2)
------------------------
    session:
      format: 2
      snapshot: {seen: {pc: 323, upc: 21}, samples: [s-pc-33, …], at: '2026-12-11'}   # 定格写,形状同旧格式
      by_session:                               # 会话定的:skill 自己的东西,不是他的话
        conditions:                             # app 里现在有的每条条件一个现在的值,键是 where(node、node.where、node.cut)
          plateau.no_dump:
            from: [f-pc-90, f-pc-94]            # 由哪些反馈、样本推出(可空)
            reads:                              # 读定义的哪一句:pattern 定义的原句,或特征定义的一条
            - {pattern: 冲高后几天之内把阶跃涨幅吃掉大半}
            - {feature: w-pc-115, item: 有一种就算 1, use: block, mark: 3f2a1c}   # mark:记下时那一条字的指纹(可省;retranslate.py 拿它比现在的字)
            segment: [new_plat]                 # 读哪一段(node)
            lines: [f-pc-94/1]                  # 从哪几行推出(<记录编号>/<行号>)
            sources: [w-pc-115]                 # 出自哪几个特征
            cuts: [c-pc-3]                      # 对着哪几份切法记录
            threshold: {value: '0.7', by: [s-pc-44]}   # 门槛,及由哪几个样本定
            why: 一句理由
            at: '2026-12-12T08:00:00Z'
        readings:                               # skill 对他某一行话取的读法:<记录编号>/<行号> → 读法
          f-pc-72/1: {mark: '738854', text: …, at: …}     # mark 是记下时那一行字的指纹(note_lines.line_mark)
        days:                                   # skill 判的逐天:反馈编号 → 日期 → 还带 / 不带毛病
          f-pc-113: {'2025-06-02': {value: upheld, at: …}}
        overruled:                              # skill 判过、被他在对话里亲口换掉的那几天(原样留着,by 是他那句的时刻)
          f-pc-92: {'2025-05-08': {value: upheld, at: …, by: '2026-11-17T10:02:00Z'}}
        tags: {f-pc-74: hindsight}              # 原因标签(还在买的反馈为什么还红着;取值 mapping.SESSION_TAGS)
        removed: {plateau.big_wait: '2026-12-24T04:34:53Z'}   # 这一轮拿掉的条件(where)、读法(<记录编号>/<行号>)各是什么时候拿掉的
      user:                                     # 他在对话里说的,由 skill 记下
        places:                                 # 只管一处的值:每处每件事一个现在的值,带原话、记到秒
          days f-pc-92 2025-05-08: {value: cleared, quote: …, at: '2026-11-17T09:30:00Z'}
        todos:                                  # 他定的做法和待办
        - {id: t-1, what: …, quote: …, when: next, at: …}
        - {id: t-2, what: …, quote: 先放着, when: next, at: …, question: q-pc-3, feedback: [f-pc-92]}

- 各块都可省,空块不写;format 必有,只认 2(更新的写法这份代码报问题、不误读);
- 时刻一律 UTC、到秒(`YYYY-MM-DDTHH:MM:SSZ`):他在对话里说这句话的时刻(会话开轮时补记以前说的,给的是他说的时刻,
  不是记账的时刻);从旧账本转来的值只到天(`YYYY-MM-DD`,比先后时当那天 0 点),找不到哪天的为空(比先后时当最早);
- 他的原话必有;只有从旧账本转来、当时没存原话的值(时刻只到天或为空的)可以为空,迁移时补;
- removed 只记拿掉的时刻、不记原来的值:交还前的检查要分得出「先拿掉、后就后果出题」和「题摆着没答就拿掉」
  (backlog.touched)。同一处又记上时去掉;定格新一轮时整块清掉。node 改名不记进来(不留改名链);
- 待办可另带两项,说明它管的是哪里(交还时「每条还在买的反馈都有去处」「点了先放着的题进了待办」照它们认,
  path2_web/annotation/backlog.py):question 是它从哪道题来(他在那道题上点了「先放着」),feedback 是它管哪几条
  反馈(编号的数组);另可带 single_task(cut):它是要单独一轮做的改切法(他在切法题里选了改切法),
  开头判断照它定「下一轮只做这件事」(round_checks.pending_cuts);旧账本的待实施改切法行(where 是 <node>.cut)转来
  时带 cut;
- 键都按固定次序写(条件、读法、逐天、标签、一处的值按键排,待办按编号),同样的内容写出的字节一样。

一处的值(user.places)
----------------------
键是「种类 + 对象」,中间用一个空格(PLACE_KINDS):
    days <反馈编号> <日期>                  某天算不算这条反馈的错:upheld(还算)/ cleared(不算)
    cut <股票> <node> <日期>                某处切到哪:值写 <起>~<止>(日期,可只写一头);日期是那一段里的某一天
    segment <反馈编号>[/<行号>]             某条反馈(的某一行)说的是哪段:值是 node 名
    counts <反馈编号>                       这条反馈还作不作数:no(不再作数)/ yes(还作数,撤回);原因标签 redefined
                                            只在它现在是 no 时作数(tags_now),撤回时连标签一并拿掉
    escalation <反馈编号>                   这条反馈的升级题怎么答过:accept / hindsight / retranslate / mark(去图上标,
                                            另带 charts);每条反馈一个现在的答法(spec §2.7),记的时候拒组名;旧账本
                                            转来的按组名记的照读(round_checks._answers 把它算给组里每条)
    answer <题号>                           他在对话里答页面上的某道题:值是那道题的选项(该不该买的题是 yes / no /
                                            drop / later,答 no 的另带 scope、other;选择题是选项键 a / b / c 或
                                            drop / later),页面上也答了的取时刻晚的
    sample <股票> <日期>                    他在对话里对这一整天下的判断(「这天就该买」「这天整个不该买」):pos(正样本)
                                            / neg(负样本),和页面上放的样本同样算数(见下面「对话里的整天判断」);pattern
                                            是这份 mapping 的 pattern
每个值:{value, quote(他的原话), at(他说的时刻), 种类另带的几项},另可带 features:这句话挂在哪几个特征下(特征
编号的数组,可省)。只在会话判了挂哪时写(他的话里没有特征名、原话和这一处的对象里都认不出说的是哪个特征,spec
§2.4):下次在那个特征下比新话时找得到它(path2_web/annotation/attach.py)。同一处再记、没给 features 时沿用原来
那个值的 features(挂哪是这一处的事,不随换一句话丢掉)。种类与各自的对象、值、另带的几项都在 PLACE_KINDS、
PLACE_VALUES(取值固定的那几种)与 _check_value 里。

取晚的(spec §2.2、D17)
----------------------
同一处页面上也有值时(页面写进标注的回答,questions.answers 读出),按两边各自记下的墙钟时刻取晚的,两台机器的钟差
不另处理;时刻一样取页面的(他亲手点的)。页面上的回答按题号对到 `answer <题号>` 这一处(page_values);他在页面上
对某一天说的「还算 / 不算」(答逐天题,或在反馈面板上把 skill 判的那天改判:回答记录 upheld / cleared,自带反馈编号
与日期,store.py「回答记录」末段)另对到 `days <反馈编号> <日期>` 这一处,同一天页面上有几条的取晚的;别的种类页面上
没有写法。会话记下对话里的值、这一处页面上已有值时,say 返回的说明里写明盖掉的是哪个,或者页面上的更晚、仍以页面
为准,会话照这句告诉他。账本里同一处也按他说的时刻取晚的:补记一句比账本里那句早说的话,不盖它(说明里写明)。
skill 判的逐天和他说的分开存,读的时候他说的盖 skill 判的、skill 判的不盖他的:记他说的某天时,同一天 skill 判的
那条从 by_session.days 拿掉,原样挪进 by_session.overruled(带上他那句的时刻 by);他说过的那天(对话里或页面上)
skill 不再判。页面写不了账本,他在页面上改判之后 by_session.days 里那条还在,读的时候按他说的算(skill_days 照存的
给出,反馈的判法 match.feedback_check 里他说的先于 skill 判的)。两种改判都留着 skill 原来判的,他改掉了 skill 判的
哪几天数得出来(path2_web/annotation/skill_days.py 的 count)。反馈状态只拿他说的(user_verdicts),skill 判的不进。

规则一:记成他说的逐天值要有依据(spec §2.6)
--------------------------------------------
记成「用户说的」某几天算不算(`days <反馈编号> <日期>`),必须是他对这几天说的:say 记 days 那几处时要给依据
(DayEvidence)——
- 他打的字(messages,总要给):他自己打的那几条消息全文(会话侧命令从对话记录里取,path2_web/annotation/verbatim.py
  的 WORDS:他点选的选项标签、会话自己的话都不算),原话要逐字落在其中一条里;
- 再看这几天由什么点到:给了他在会话里答的那道逐天题(question),题问的就是这条反馈的这一天(他答题的话不必再写
  日子);没给题,含原话的那条消息要点到这几天(日期写成 2025-05-08、05-08、5/8、5月8日 都认,「05-08→05-09」
  「05-08～05-12」这样连着写的认作那一段里的每一天;原话里的「这两天」靠同一条消息里点名的日子撑着)。
给不出、对不上的拒写:他对读法或别的事的回答,带不带原话,都推不成对某几天的判断,只能记成 skill 判的(judge)。
拦:他在一道读法题里点了「按当初点的阶跃来读」,会话据此推出两天「还算」——点的是选项、消息里也没点这两天,拒;
放:他回一条点名这两天的消息说「这两天不算」,记成他说的,同一天 skill 判的那条换掉。
页面上他对某一天点的不过这一关:他点的就是那一天,自带反馈编号与日期。从旧账本转来的逐天值也不过(没有依据可查;
迁移时照逐项清单核)。
对整天的判断(`sample <股票> <日期>`)照同样的写法核:原话逐字落在他打的字里;给了题的,题要是贴着这只股票这一天的
「该不该买」题或粒度题(SAMPLE_QUESTION_TYPES;他答读法等别的题的话推不成对整天的判断),没给题的,含原话的那条消息
要点到这一天。核的只是「这句是他对这一天说的」;这句是
对整天下判断、还是只担保一个特征(粒度),由会话照 annotation-round 的说一句话落到哪判,这里不判。

对话里的整天判断(sample;spec §2.3 最后一条、D13)
------------------------------------------------
他在对话里对一整天下的判断记成 `sample <股票> <日期>`,和页面上他放的样本(标注里这个 pattern 的样本)同样算数:对照
(样本与买点比)、反馈状态的正样本日都算它。和页面上的样本是同一处(同一 pattern、同一只股票、同一天),照「取晚的」:
两边都有值时才比:页面一侧的时刻取页面上这一天的判断最后一次变的时刻(放了、改了正负、挪进挪出这一天或这个 pattern、
删了;只改成员框、note 不算;读结果的 sample_judged。同一天还剩别的页面样本时,删掉或挪走其中一张也算页面这一侧
在这天最后动过)。页面一侧不比账本里那句早(时刻一样也取页面的),就以页面为准、这句不另算;
账本里那句更晚,就以它为准,同一天页面上那几张(covers)不再算——它们照旧在标注里,是他的东西,会话不动,页面上画淡。
页面上这天的样本删了、挪走了,页面这一侧就没有值,账本里那句照算(同 days:页面上的回答撤掉,账本那句照算)。页面上
这天正以一张和他这句一样的样本为准,say 不记,并拿掉账本里同一天更早的那句(说明里写明),一天不留两份,页面那张以后
删了也不会翻出那句旧话。取数的入口:said_samples(现在作数的对话样本,连同它盖掉的页面样本)、
merge_samples(把它们并进页面样本的 {编号: 样本} 字典、拿掉被盖掉的;对照、反馈状态都从这里取)、page_sample_values
(页面上各天的样本,给 say 写明盖掉了哪张)。对话样本的编号就是一处的键(`sample <股票> <日期>`),不占标注的编号。

写(只写新格式;事务式)
---------------------
会话段是文件最后一个顶层键,整段由本模块按上面的次序重新写出,段以外的字节一个不动:
1. 读原文件,找到 `session:` 那一行(要顶格、单独一行、是最后一个顶层键;段里不能有注释,重写会丢掉它);
2. 算出新的会话段,整段写出,接在原文件 `session:` 之前那部分后面(还没有会话段时加在文件末尾,末尾缺换行就补一个);
3. 写进同一目录的临时文件,读回来校验:会话段以外读出来和写之前一样、会话段仍是最后一个顶层键、会话段读出来就是
   要写的值、形状检查没问题;给了 app 模块时 mapping._read_one 读临时文件,mapping 的问题和写之前一样、会话段没有
   问题。换上去之前再核一次原文件没被别人改过。任何一步不过就不落盘,原文件逐字不变。
- 旧格式的账本(会话段没有 format 键)上不写新格式的值:迁移在上线那一步做(spec §8,`owned`),不在哪次记账时悄悄
  转换。拒写,原文件不动。只有两样例外:定格写快照(快照那一块两种格式一样,旧格式上只换那一块,见 write_snapshot),
  和 write_session(replace_legacy=True)(迁移在副本上整段换成新格式时用)。
- 还没有会话段时,第一次写出的就是新格式。

旧格式照读
----------
旧账本(path2_web/annotation/ledger_legacy.py 读的那种:snapshot / conditions / tags / verdicts 四块)读时在内存里转成
新形状(convert_legacy),文件一个字不动。转法是机械的:按固定句的种类、开头词分,不为哪个 pattern 写特例:
- 快照、原因标签照搬;逐天判断(verdicts)搬成 `days` 的值,原话与时刻取账本里点到那一天、记同一边的「两轮之间用户
  说」那句(取最晚的;时刻只到天),找不到的(当时逐天题的回答在清单里)原话与时刻为空;
- 升级题、同意不再作数这两种固定句搬成 `escalation`、`counts` 的值(同一处取后写的那句);
- 开头词表示条件在 app 里的行(from_definition / from_choice / by_session / unmeasured / for_tuning,where 不是 none)
  搬成一条条件:from 照搬,引特征条目、出自特征、对着切法记录、读哪一段搬进 reads / sources / cuts / segment / lines,
  node 改名照最后的名字换掉(不留改名链);同一个 where 几行的并成一条;
- 读法搬成会话定的读法(同一行取后写的);
- 开头词是 pending 的行搬成一条待办(原话取这一行最后一句带原话的两轮之间的话,做什么取那句原话以外的字);
  where 是 <node>.cut 的另带 single_task: cut;
- 旧反馈换新写法那一批不搬(已落进标注);
- 其余各句:带他的话的(有「…」、或写着用户定 / 用户同意 / 用户说这类,或是来源于他的开头词那一行的第一句)一律进
  「待迁移」那一组——它们多半说的是这个 pattern 该怎样,属于定义,由迁移起草进定义;分不清的也放进去,宁多不少。
  逐天那句的原话里也可能有讲道理的半句,同样进一份。不当现行的值用;
- 剩下的是 skill 自己的话:注记(作废、重标、已实施、更正等)和自由文字写的译法、门槛。哪句是现在的值机械上分不出,
  一律不当现行的值用、不搬进条件(去处 skill_note);迁移照逐句清单定每条条件现在的译法与门槛。
转换另给逐句的去处清单(Conversion.sentences):每一句去了哪、为什么,迁移与核对照它出逐项清单。

公开的东西
----------
- 读:read_session(会话段原样 → Ledger,旧格式在内存里转好)、load(文件)、format_of、shape_problems、
  shape_problem_bi(mapping 的会话段检查用);convert_legacy、Conversion、Sentence;
- 取晚的:Value、page_values(标注的读结果 → 页面上各处的值)、now(账本 + 页面 → 每处现在的值)、user_verdicts
  (每处现在的值 → 反馈状态要的 {反馈编号: {upheld, cleared}})、tags、status_inputs(后端反馈状态与 /mappings 用:
  原因标签与取晚之后的逐天判断)、skill_days(skill 判的逐天 {反馈编号: {upheld, cleared}},照存的给);
- 题答没答:answer_of(每处现在的值 → 一道题现在的作答:answer <题号>,逐天题另认那一天的 days)、question_answers
  (账本 + 页面 → 每道题现在的作答;交还前的检查、会话侧列没答的与读回已答的、GET /questions 都照它);
- 规则一:DayEvidence、names_day(一段字点没点到某一天);
- 对话里的整天判断:said_samples、merge_samples、is_said、page_sample_values(见上一节);
- 写(都返回一段给会话看的说明;已经是这个值就不写文件,说明里写明):say / unsay(一处的值;days、sample 要给依据,见「规则一」)、add_todo /
  remove_todo、set_condition / remove_condition、rename_node、set_reading / remove_reading、judge / unjudge(skill
  判的逐天)、set_tag / remove_tag、write_snapshot、write_session;
- 定格:before_path、later_rounds、write_round_snapshot、snapshot_problem、freeze_round。
全部写入函数的第一个参数是 mapping 文件路径(显式传,不查注册表);mod 是这个 app 的模块(给了才做 _read_one 那一项
校验,命令行总是给)。拒写一律 LedgerError(ValueError),消息是给会话看的一句中文:写明为什么、怎么办。
"""
from __future__ import annotations

import contextlib
import copy
import datetime as dt
import io
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Mapping, Optional, Sequence

import yaml

from path2_web import mapping as mapping_mod
from path2_web.annotation import ledger_legacy as legacy
from path2_web.annotation.ledger_legacy import LedgerError
from path2_web.config import MACHINE_PATTERN
from path2_web.tip_text import bi

__all__ = ["LedgerError"]   # 其余公开名见模块说明

# ───────────────────────── 词表 ─────────────────────────
FORMAT = 2
UPHELD, CLEARED = mapping_mod.VERDICT_UPHELD, mapping_mod.VERDICT_CLEARED
DAY_VALUES = (UPHELD, CLEARED)
COUNTS_VALUES = ("no", "yes")                       # 不再作数 / 还作数(撤回)
ESCALATION_VALUES = ("accept", "hindsight", "retranslate", "mark")
SAMPLE_VALUES = ("pos", "neg")                      # 整天判断:正 / 负(同标注里样本的 judgment)
SCOPES = ("point", "family", "range")               # 答「不是」的范围(questions.Answer.scope)
ANSWER_REPLIES = ("drop", "later")                  # 每道题都能答的「不问了」「先放着」
CITE_USES = tuple(legacy.CITE_USES)                 # block / require
WHEN_NEXT = "next"                                  # 待办:下一轮开头做
TODO_KEYS = (("id", "what", "quote", "when", "at"), ("question", "feedback", "single_task"))   # 待办的键:必有的、可带的
SINGLE_TASKS = ("cut",)     # 待办可带的 single_task:只有改切法(切法题他选了改切法;开头判断据此给只改切法的一轮)
BY_SESSION_KEYS = ("conditions", "readings", "days", "overruled", "tags", "removed")
USER_KEYS = ("places", "todos")
SESSION_KEYS = ("format", "snapshot", "by_session", "user")
COND_KEYS = ("from", "reads", "segment", "lines", "sources", "cuts", "threshold", "why", "at")

_M = MACHINE_PATTERN
_FID = re.compile(rf"f-{_M}-\d+")
_OBJ = re.compile(rf"[fs]-{_M}-\d+")
_WID = re.compile(rf"w-{_M}-\d+")
_CID = re.compile(rf"c-{_M}-\d+")
_QID = re.compile(rf"q-{_M}-[1-9]\d*")
_TID = re.compile(r"t-([1-9]\d*)")
_LINE = re.compile(rf"([fs]-{_M}-\d+)/([1-9]\d*)")
_NODE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_WHERE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*")
_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
_AT = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z")
_TOKEN = re.compile(r"[a-z][a-z0-9_:-]*")
_GROUP = re.compile(r"\S+")
_MARK = re.compile(r"[0-9a-f]{6}")
_ROUND = re.compile(r"\d{4}-\d{2}-\d{2}-\d+")

# 一处的值:种类 → (对象的几段各是什么, 值的说明, 另带的几项)
PLACE_KINDS = {
    "days": (("反馈编号", "日期"), "upheld / cleared", ()),
    "cut": (("股票", "node", "日期"), "<起>~<止>(日期,可只写一头)", ()),
    "segment": (("反馈编号[/行号]",), "node 名", ()),
    "counts": (("反馈编号",), "no / yes", ()),
    "escalation": (("组名",), "accept / hindsight / retranslate / mark", ("charts",)),
    "answer": (("题号",), "那道题的选项", ("scope", "other")),
    "sample": (("股票", "日期"), "pos / neg", ()),
}
# 取值是固定几种的种类 → 那几种取值(_check_value 照它核;重放数空档时每种取值各算一种,path2_web/annotation/record_kinds.py)
PLACE_VALUES = {"days": DAY_VALUES, "counts": COUNTS_VALUES, "escalation": ESCALATION_VALUES, "sample": SAMPLE_VALUES}
PLACE_FEATURES = "features"                         # 一处的值都可带:会话判的这句话挂在哪几个特征下(模块说明)


# ───────────────────────── 小工具 ─────────────────────────
def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _plain(v):
    """读出的值转成只有 str / int / bool / list / dict 的样子(yaml 读出的日期转成字符串),用来比较。"""
    return json.loads(json.dumps(v, default=str, ensure_ascii=False))


# check: verdict
def check_at(at) -> str:
    """时刻:UTC 到秒 `YYYY-MM-DDTHH:MM:SSZ`;也收带时区的 ISO 写法(换算成 UTC)。不带时区、只到天 → LedgerError。"""
    if not isinstance(at, str) or not at.strip():
        raise LedgerError("时刻要写成 YYYY-MM-DDTHH:MM:SSZ(UTC,到秒)")
    s = at.strip()
    if _AT.fullmatch(s):
        return s
    try:
        t = dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        raise LedgerError(f"时刻认不出: {at!r}(写成 YYYY-MM-DDTHH:MM:SSZ,UTC,到秒)") from None
    if t.tzinfo is None or not re.search(r"T\d{2}:\d{2}:\d{2}", s):
        raise LedgerError(f"时刻要带时区、到秒: {at!r}(写成 YYYY-MM-DDTHH:MM:SSZ)")
    return t.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _instant(at) -> dt.datetime:
    """比先后用的时刻:到秒的照写;只到天的当那天 0 点(UTC);没有的当最早。"""
    if isinstance(at, str) and _AT.fullmatch(at):
        return dt.datetime.strptime(at, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
    if isinstance(at, str) and _DATE.fullmatch(at):
        return dt.datetime.strptime(at, "%Y-%m-%d").replace(tzinfo=dt.timezone.utc)
    return dt.datetime.min.replace(tzinfo=dt.timezone.utc)


def _real_date(s) -> bool:
    if not isinstance(s, str) or not _DATE.fullmatch(s):
        return False
    try:
        dt.date.fromisoformat(s)
    except ValueError:
        return False
    return True


# check: verdict
def _text(text, what: str) -> str:
    """一段自由文字(原话、理由、读法、做什么):非空字符串。原样存,不改字。"""
    if not isinstance(text, str) or not text.strip():
        raise LedgerError(f"{what}要是一段非空的字")
    return text


# check: verdict
def _ids(ids, pat: re.Pattern, what: str) -> list:
    out = []
    for x in ids or ():
        if not isinstance(x, str) or not pat.fullmatch(x):
            raise LedgerError(f"{what}的写法不对: {x!r}")
        if x not in out:
            out.append(x)
    return out


# ───────────────────────── 一处的值:键 ─────────────────────────
# check: verdict
def place_key(kind: str, *target) -> str:
    """一处的键 `<种类> <对象…>`,对象的写法照 PLACE_KINDS 校验;不对 → LedgerError。"""
    if kind not in PLACE_KINDS:
        raise LedgerError(f"认不出的种类 {kind!r};有的是: {', '.join(PLACE_KINDS)}")
    parts = PLACE_KINDS[kind][0]
    if len(target) != len(parts):
        raise LedgerError(f"{kind} 的对象要写 {len(parts)} 段({' '.join(parts)}): {' '.join(map(str, target))!r}")
    t = [str(x) for x in target]
    if kind == "days":
        _ids([t[0]], _FID, "反馈编号")
        if not _real_date(t[1]):
            raise LedgerError(f"日期要写成 YYYY-MM-DD: {t[1]!r}")
    elif kind in ("cut", "sample"):
        from path2_web.data import check_symbol
        try:
            check_symbol(t[0])
        except ValueError:
            raise LedgerError(f"股票代码的写法不对: {t[0]!r}") from None
        if kind == "cut" and not _NODE.fullmatch(t[1]):
            raise LedgerError(f"node 名要是标识符写法: {t[1]!r}")
        if not _real_date(t[-1]):
            raise LedgerError(f"日期要写成 YYYY-MM-DD: {t[-1]!r}")
    elif kind == "segment":
        if not (_FID.fullmatch(t[0]) or (_LINE.fullmatch(t[0]) and t[0].startswith("f-"))):
            raise LedgerError(f"要写反馈编号,或 <反馈编号>/<行号>: {t[0]!r}")
    elif kind == "counts":
        _ids([t[0]], _FID, "反馈编号")
    elif kind == "escalation":
        if not _GROUP.fullmatch(t[0]):
            raise LedgerError(f"组名不能带空白: {t[0]!r}")
    elif kind == "answer":
        _ids([t[0]], _QID, "题号(q-<机器名>-<n>)")
    return " ".join([kind, *t])


# check: verdict
def parse_place(key) -> tuple:
    """一处的键 → (种类, 对象的几段);写法不对 → LedgerError。"""
    if not isinstance(key, str) or not key.strip():
        raise LedgerError(f"一处的键写法不对: {key!r}")
    kind, *target = key.split(" ")
    place_key(kind, *target)
    return kind, tuple(target)


# check: verdict
def _check_value(kind: str, value, extra: Mapping, question_type: Optional[str] = None) -> tuple:
    """一处的值和另带的几项合不合这个种类;返回 (值, 另带的几项 dict)。不合 → LedgerError。"""
    allowed = PLACE_KINDS[kind][2]
    bad = sorted(set(extra) - set(allowed))
    if bad:
        raise LedgerError(f"{kind} 不带这几项: {', '.join(bad)}")
    extra = {k: v for k, v in extra.items() if v is not None and v is not False}
    if kind == "days":
        if value not in PLACE_VALUES["days"]:
            raise LedgerError(f"days 的值只能是 upheld(还算)/ cleared(不算): {value!r}")
    elif kind == "cut":
        m = re.fullmatch(r"(\d{4}-\d{2}-\d{2})?~(\d{4}-\d{2}-\d{2})?", value or "")
        if m is None or not (m.group(1) or m.group(2)) or any(g and not _real_date(g) for g in m.groups()):
            raise LedgerError(f"cut 的值写成 <起>~<止>(日期,可只写一头,如 ~2022-08-01): {value!r}")
        if m.group(1) and m.group(2) and m.group(1) > m.group(2):
            raise LedgerError(f"cut 的起比止晚: {value!r}")
    elif kind == "segment":
        if not isinstance(value, str) or not _NODE.fullmatch(value):
            raise LedgerError(f"segment 的值是 node 名(标识符写法): {value!r}")
    elif kind == "counts":
        if value not in PLACE_VALUES["counts"]:
            raise LedgerError(f"counts 的值只能是 no(不再作数)/ yes(还作数): {value!r}")
    elif kind == "sample":
        if value not in PLACE_VALUES["sample"]:
            raise LedgerError(f"sample 的值只能是 pos(这天就该买)/ neg(这天整个不该买): {value!r}")
    elif kind == "escalation":
        if value not in PLACE_VALUES["escalation"]:
            raise LedgerError(f"escalation 的值只能是 {' / '.join(ESCALATION_VALUES)}: {value!r}")
        if "charts" in extra:
            _text(extra["charts"], "图")
        if value == "mark" and "charts" not in extra:
            raise LedgerError("去图上标(mark)要另给 charts:他说的是哪几张图")
    elif kind == "answer":
        if not isinstance(value, str) or not _TOKEN.fullmatch(value):
            raise LedgerError(f"answer 的值是那道题的一个选项(小写标识符): {value!r}")
        if question_type is not None:
            from path2_web.annotation.questions import BUY_ANSWERS, DAY
            from path2_web.annotation.store import OPTION_KEYS
            if question_type == DAY:            # 逐天题答 upheld / cleared 记在那一天(days),这里只收不问了 / 先放着
                if value not in ANSWER_REPLIES:
                    raise LedgerError(f"逐天题在这里只记 {' / '.join(ANSWER_REPLIES)};他说这天还算 / 不算,记成 days "
                                      f"<反馈编号> <日期>(--question 写这道题): {value!r}")
                return value, extra
            allowed = (*(BUY_ANSWERS if question_type == "buy" else OPTION_KEYS), *ANSWER_REPLIES)
            if value not in allowed:
                raise LedgerError(f"{'该不该买的题' if question_type == 'buy' else '选择题'}只能答 "
                                  f"{' / '.join(allowed)}: {value!r}")
        if ("scope" in extra or "other" in extra) and value != "no":
            raise LedgerError("scope、other 只跟答「不是」(no)")
        if "scope" in extra and extra["scope"] not in SCOPES:
            raise LedgerError(f"scope 只能是 {' / '.join(SCOPES)}: {extra['scope']!r}")
        if "other" in extra and extra["other"] is not True:
            raise LedgerError("other 只存 true")
    return value, extra


# ───────────────────────── 形状 ─────────────────────────
def format_of(session) -> Optional[object]:
    """会话段是哪种格式:None(没有会话段,或 session: 下面是空的)/ 'legacy'(没有 format 键的旧格式)/ 2 /
    别的(format 写了别的值,原样返回)。"""
    if session is None or session == {}:
        return None
    if isinstance(session, dict) and "format" in session:
        return session["format"]
    return "legacy"


def _p(out: list, en: str, zh: str) -> None:
    out.append((en, zh))


def _check_list(out, v, pat, where_en, where_zh) -> None:
    if not isinstance(v, list) or not all(isinstance(x, str) and pat.fullmatch(x) for x in v) or len(set(v)) != len(v):
        _p(out, f"{where_en} must be a list of distinct ids", f"{where_zh}要写成不重复的编号数组")


def _check_said(quote, at) -> None:
    """他说的值:原话必有;只有从旧账本转来、当时没存原话的(时刻只到天或为空)原话可以为空。"""
    if quote is None and (at is None or _real_date(at)):
        return
    _text(quote, "原话")


def _check_at(out, v, en, zh) -> None:
    """时刻:UTC 到秒,或从旧账本转来的只到天。"""
    if not (isinstance(v, str) and (_AT.fullmatch(v) or _real_date(v))):
        _p(out, f"{en}.at must be a UTC time YYYY-MM-DDTHH:MM:SSZ", f"{zh} 的 at 要写成 UTC 时刻 YYYY-MM-DDTHH:MM:SSZ")


# check: verdict
def shape_problems(session) -> list:
    """新格式会话段的形状问题,[(英文, 中文)](空 = 没问题)。只看形状与取值,不对着 app、标注查。"""
    out: list = []
    if not isinstance(session, dict):
        _p(out, "session must be a mapping", "session 要写成键值表")
        return out
    if session.get("format") != FORMAT:
        _p(out, f"session.format {session.get('format')!r} is not supported by this code (only {FORMAT})",
           f"session.format 是 {session.get('format')!r}，这份代码只认 {FORMAT}")
        return out
    extra = sorted(set(session) - set(SESSION_KEYS))
    if extra:
        _p(out, f"session has unknown keys: {', '.join(map(str, extra))}",
           f"session 里有认不出的键：{', '.join(map(str, extra))}")
    if session.get("snapshot") is not None:
        b = mapping_mod._session_problem_bi({"snapshot": session["snapshot"]})
        if b is not None:
            _p(out, b["en"], b["zh"])
    mine = session.get("by_session")
    if mine is not None:
        if not isinstance(mine, dict) or set(mine) - set(BY_SESSION_KEYS):
            _p(out, f"session.by_session must be a mapping with keys {' / '.join(BY_SESSION_KEYS)}",
               f"session.by_session 要写成键值表，键只能是 {' / '.join(BY_SESSION_KEYS)}")
        else:
            _by_session_problems(out, mine)
    user = session.get("user")
    if user is not None:
        if not isinstance(user, dict) or set(user) - set(USER_KEYS):
            _p(out, f"session.user must be a mapping with keys {' / '.join(USER_KEYS)}",
               f"session.user 要写成键值表，键只能是 {' / '.join(USER_KEYS)}")
        else:
            _user_problems(out, user)
    if not out:                    # 同一天他说的和 skill 判的不并存:记他说的时拿掉 skill 那条
        said = {tuple(k.split(" ")[1:]) for k in ((user or {}).get("places") or {}) if k.startswith("days ")}
        both = sorted(f"{f} {d}" for f, days in ((mine or {}).get("days") or {}).items() for d in days
                      if (f, d) in said)
        if both:
            _p(out, f"days judged by the skill and said by the user at once: {', '.join(both)}",
               f"同一天既有 skill 判的、又有他说的：{', '.join(both)}")
    return out


# check: verdict
def _by_session_problems(out: list, mine: Mapping) -> None:
    conds = mine.get("conditions")
    if conds is not None:
        if not isinstance(conds, dict):
            _p(out, "session.by_session.conditions must map where to a mapping", "session.by_session.conditions 要把 where 对到键值表")
        else:
            for w, c in conds.items():
                en, zh = f"session.by_session.conditions.{w}", f"session.by_session.conditions.{w}"
                if not isinstance(w, str) or not _WHERE.fullmatch(w) or w == "none":
                    _p(out, f"{en}: where must be node, node.where or node.cut", f"{zh}：where 要写成 node、node.where 或 node.cut")
                    continue
                if not isinstance(c, dict) or set(c) - set(COND_KEYS):
                    _p(out, f"{en} must be a mapping with keys {' / '.join(COND_KEYS)}",
                       f"{zh} 要写成键值表，键只能是 {' / '.join(COND_KEYS)}")
                    continue
                _cond_problems(out, c, en, zh)
    reads = mine.get("readings")
    if reads is not None:
        if not isinstance(reads, dict):
            _p(out, "session.by_session.readings must be a mapping", "session.by_session.readings 要写成键值表")
        else:
            for k, v in reads.items():
                en = f"session.by_session.readings.{k}"
                if not isinstance(k, str) or not _LINE.fullmatch(k):
                    _p(out, f"{en}: key must be <record>/<line>", f"{en}：键要写成 <记录编号>/<行号>")
                elif (not isinstance(v, dict) or set(v) != {"mark", "text", "at"} or not isinstance(v.get("mark"), str)
                      or not _MARK.fullmatch(v["mark"]) or not isinstance(v.get("text"), str) or not v["text"].strip()):
                    _p(out, f"{en} must be {{mark, text, at}}", f"{en} 要写成 {{mark, text, at}}")
                else:
                    _check_at(out, v["at"], en, en)
    for key, extra in (("days", ()), ("overruled", ("by",))):     # overruled 同 days 的形状,多一个 by(他那句的时刻)
        days = mine.get(key)
        if days is None:
            continue
        if not isinstance(days, dict):
            _p(out, f"session.by_session.{key} must map feedback ids to days",
               f"session.by_session.{key} 要把反馈编号对到日期")
            continue
        for f, ds in days.items():
            en = f"session.by_session.{key}.{f}"
            if not isinstance(f, str) or not _FID.fullmatch(f) or not isinstance(ds, dict) or not ds:
                _p(out, f"{en} must map dates to {{value, at}}", f"{en} 要把日期对到 {{value, at}}")
                continue
            for d, v in ds.items():
                if (not _real_date(d) or not isinstance(v, dict) or set(v) - {"value", "at", "why", *extra}
                        or not set(extra) <= set(v) or v.get("value") not in DAY_VALUES):
                    _p(out, f"{en}.{d} must be {{value: upheld|cleared, at{''.join(', ' + x for x in extra)}}}",
                       f"{en}.{d} 要写成 {{value: upheld|cleared, at{''.join('、' + x for x in extra)}}}")
                else:
                    _check_at(out, v.get("at"), f"{en}.{d}", f"{en}.{d}")
                    for x in extra:
                        _check_at(out, v.get(x), f"{en}.{d}.{x}", f"{en}.{d}.{x}")
    tags = mine.get("tags")
    if tags is not None:
        if (not isinstance(tags, dict) or not all(isinstance(k, str) and _FID.fullmatch(k) for k in tags)
                or not all(v in mapping_mod.SESSION_TAGS for v in tags.values())):
            _p(out, f"session.by_session.tags must map feedback ids to one of {', '.join(mapping_mod.SESSION_TAGS)}",
               f"session.by_session.tags 要把反馈编号对到 {', '.join(mapping_mod.SESSION_TAGS)} 之一")
    gone = mine.get("removed")
    if gone is not None:
        if (not isinstance(gone, dict)
                or not all(isinstance(k, str) and (_WHERE.fullmatch(k) or _LINE.fullmatch(k)) for k in gone)):
            _p(out, "session.by_session.removed must map where or <record>/<line> to a time",
               "session.by_session.removed 要把 where 或 <记录编号>/<行号> 对到时刻")
        else:
            for k, at in gone.items():
                _check_at(out, at, f"session.by_session.removed.{k}", f"session.by_session.removed.{k}")


# check: verdict
def _cond_problems(out: list, c: Mapping, en: str, zh: str) -> None:
    if "from" in c:
        _check_list(out, c["from"], _OBJ, f"{en}.from", f"{zh} 的 from ")
    for key, pat in (("segment", _NODE), ("lines", _LINE), ("sources", _WID), ("cuts", _CID)):
        if key in c:
            _check_list(out, c[key], pat, f"{en}.{key}", f"{zh} 的 {key} ")
    if "reads" in c:
        r = c["reads"]
        ok = isinstance(r, list) and all(
            isinstance(x, dict) and (
                (set(x) == {"pattern"} and isinstance(x["pattern"], str) and x["pattern"].strip())
                or (set(x) - {"mark"} == {"feature", "item", "use"} and isinstance(x["feature"], str)
                    and _WID.fullmatch(x["feature"]) and isinstance(x["item"], str) and x["item"].strip()
                    and x["use"] in CITE_USES and (isinstance(x.get("mark"), str) and _MARK.fullmatch(x["mark"])
                                                   if "mark" in x else True)))
            for x in r)
        if not ok:
            _p(out, f"{en}.reads must be a list of {{pattern}} or {{feature, item, use[, mark]}}",
               f"{zh} 的 reads 要写成 {{pattern}} 或 {{feature, item, use[, mark]}} 的数组")
    if "threshold" in c:
        t = c["threshold"]
        if (not isinstance(t, dict) or set(t) - {"value", "by"} or not isinstance(t.get("value"), str)
                or not t["value"].strip()):
            _p(out, f"{en}.threshold must be {{value, by}}", f"{zh} 的 threshold 要写成 {{value, by}}")
        elif "by" in t:
            _check_list(out, t["by"], _OBJ, f"{en}.threshold.by", f"{zh} 的 threshold.by ")
    if "why" in c and (not isinstance(c["why"], str) or not c["why"].strip()):
        _p(out, f"{en}.why must be a non-empty string", f"{zh} 的 why 要是非空的字")
    if "at" in c:
        _check_at(out, c["at"], en, zh)


# check: verdict
def _user_problems(out: list, user: Mapping) -> None:
    places = user.get("places")
    if places is not None:
        if not isinstance(places, dict):
            _p(out, "session.user.places must be a mapping", "session.user.places 要写成键值表")
        else:
            for k, v in places.items():
                en = f"session.user.places[{k}]"
                try:
                    kind, _t = parse_place(k)
                except LedgerError as e:
                    _p(out, f"{en}: bad key", f"{en}：{e}")
                    continue
                if not isinstance(v, dict) or not {"value", "quote", "at"} <= set(v):
                    _p(out, f"{en} must have value, quote and at", f"{en} 要有 value、quote、at")
                    continue
                try:
                    _check_value(kind, v["value"],
                                 {x: v[x] for x in v if x not in ("value", "quote", "at", PLACE_FEATURES)})
                    _check_said(v["quote"], v["at"])
                    if PLACE_FEATURES in v:
                        _place_features(v[PLACE_FEATURES])
                except LedgerError as e:
                    _p(out, f"{en}: bad value", f"{en}：{e}")
                    continue
                if v["at"] is not None:
                    _check_at(out, v["at"], en, en)
    todos = user.get("todos")
    if todos is not None:
        if not isinstance(todos, list):
            _p(out, "session.user.todos must be a list", "session.user.todos 要写成数组")
            return
        seen = set()
        for t in todos:
            if (not isinstance(t, dict) or not set(TODO_KEYS[0]) <= set(t) <= set(TODO_KEYS[0] + TODO_KEYS[1])
                    or not isinstance(t.get("id"), str) or not _TID.fullmatch(t["id"]) or t["id"] in seen):
                _p(out, "session.user.todos: each item must be {id, what, quote, when, at[, question, feedback, "
                        "single_task]} with a distinct id t-<n>",
                   "session.user.todos 每一条要写成 {id, what, quote, when, at[, question, feedback, single_task]}，"
                   "编号 t-<n> 不重复")
                continue
            seen.add(t["id"])
            try:
                _text(t["what"], "做什么")
                _check_said(t["quote"], t["at"])
                check_when(t["when"])
                _todo_links(t.get("question"), t.get("feedback"), t.get("single_task"))
            except LedgerError as e:
                _p(out, f"session.user.todos[{t['id']}]: bad item", f"session.user.todos[{t['id']}]：{e}")
                continue
            if t["at"] is not None:
                _check_at(out, t["at"], f"session.user.todos[{t['id']}]", f"session.user.todos[{t['id']}]")


# check: verdict
def _place_features(fids) -> list:
    """一处的值另带的 features:特征编号的数组,不空、不重复;写法不对 → LedgerError。"""
    if not isinstance(fids, list) or not fids or not all(isinstance(f, str) for f in fids) or len(set(fids)) != len(fids):
        raise LedgerError(f"features 要写成不重复的特征编号数组: {fids!r}")
    return _ids(fids, _WID, "features(特征 w-… 的编号)")


# check: verdict
def shape_problem_bi(session) -> Optional[dict]:
    """新格式会话段的形状问题(第一条,悬停两版 bi);没问题为 None。mapping 的会话段检查调它。"""
    ps = shape_problems(session)
    return bi(*ps[0]) if ps else None


# check: verdict
def _todo_links(question, feedback, single_task=None) -> dict:
    """待办可带的几项(模块说明「新格式的形状」):question 题号、feedback 反馈编号的数组(不空、不重复)、single_task
    这条待办要单独一轮做的那件事(SINGLE_TASKS)。返回要写进待办的那几项(没给的不出);写法不对 → LedgerError。"""
    out = {}
    if single_task is not None:
        if single_task not in SINGLE_TASKS:
            raise LedgerError(f"single_task 只能是 {' / '.join(SINGLE_TASKS)}: {single_task!r}")
        out["single_task"] = single_task
    if question is not None:
        if not isinstance(question, str) or not _QID.fullmatch(question):
            raise LedgerError(f"question 要写成题号 q-<机器名>-<序号>: {question!r}")
        out["question"] = question
    if feedback is not None:
        if not isinstance(feedback, list) or not feedback or not all(isinstance(f, str) for f in feedback):
            raise LedgerError(f"feedback 要写成反馈编号的数组: {feedback!r}")
        out["feedback"] = _ids(feedback, _FID, "feedback(反馈 f-… 的编号)")
    return out


# check: verdict
def check_when(when) -> str:
    """待办什么时候做:next(下一轮开头)/ round <round 名>(那一轮)/ after <一句白话>(等哪件事做完)。"""
    if not isinstance(when, str):
        raise LedgerError("什么时候做要写成 next / round <YYYY-MM-DD-n> / after <等哪件事做完>")
    if when == WHEN_NEXT or (when.startswith("round ") and _ROUND.fullmatch(when[6:])) or (
            when.startswith("after ") and when[6:].strip()):
        return when
    raise LedgerError(f"什么时候做要写成 next / round <YYYY-MM-DD-n> / after <等哪件事做完>: {when!r}")


# ───────────────────────── 读 ─────────────────────────
@dataclass(frozen=True)
class Sentence:
    """旧账本里一句话去了哪(convert_legacy 的逐句清单)。row:第几行条件(从 1 起);where、head:那一行的 where 与
    开头词;k:这一行的第几句(从 0 起);date:句首日期;text:这一句(第一句去掉开头词);to:去处(可以几个:places /
    todos / conditions / readings / applied / to_migrate / skill_note / superseded / dropped);place:搬成的那一处
    (条件的 where、一处的键、读法的键、待办编号);why:一句说明。"""
    row: int
    where: str
    head: str
    k: int
    date: Optional[str]
    text: str
    to: tuple
    why: str
    place: Optional[str] = None


@dataclass
class Conversion:
    """旧账本转成新形状的结果。session:新形状(只在内存里;从旧账本来的时刻只到天,找不到原话的为空);sentences:
    逐句的去处;to_migrate:待迁移那一组 [{row, where, head, from, date, text}](他的话,多半属于定义,不当现行值用);
    notes:别的说明(几行并成一条、逐天找不到原话等)。"""
    session: dict
    sentences: list = field(default_factory=list)
    to_migrate: list = field(default_factory=list)
    notes: list = field(default_factory=list)


@dataclass
class Ledger:
    """读出的账本:session 是新形状(旧格式已在内存里转好);legacy 为真表示文件是旧格式;conversion 是旧格式的转换
    结果(新格式为 None)。没有会话段时 session 是只有 format 的空账本。"""
    session: dict
    legacy: bool = False
    conversion: Optional[Conversion] = None

    @property
    def by_session(self) -> dict:
        """会话定的那一半(条件、读法、skill 判的逐天、原因标签);没有为空。"""
        return self.session.get("by_session") or {}

    @property
    def user(self) -> dict:
        """他说的那一半(一处的值、待办);没有为空。"""
        return self.session.get("user") or {}


# check: verdict
def read_session(session) -> Ledger:
    """会话段原样(yaml 读出的,可以是 None)→ Ledger。旧格式在内存里转成新形状(convert_legacy);新格式照读;
    format 是别的值、新格式形状不对 → LedgerError(不误读)。"""
    fmt = format_of(session)
    if fmt is None:
        return Ledger({"format": FORMAT})
    if fmt == "legacy":
        if not isinstance(session, dict):
            raise LedgerError("会话段读出来不是键值")
        conv = convert_legacy(session)
        return Ledger(conv.session, legacy=True, conversion=conv)
    ps = shape_problems(session)
    if ps:
        raise LedgerError(f"会话段读不了：{ps[0][1]}")
    return Ledger(_plain(session))


# check: verdict
def load(path) -> Ledger:
    """读一个 mapping 文件的账本(只读,文件不动);读不出 → LedgerError。"""
    p = Path(path)
    try:
        raw = yaml.safe_load(p.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as e:
        raise LedgerError(f"读不了 {p}: {type(e).__name__}") from None
    return read_session((raw or {}).get("session") if isinstance(raw, dict) else None)


def tags(session) -> dict:
    """原因标签 {反馈编号: 标签}(会话段原样,两种格式都行;读不了为空),redefined 只在他现在还说着「不再作数」时留着
    (tags_now;只看账本里的值,要和页面上的取晚的用 status_inputs)。"""
    try:
        led = read_session(session)
    except LedgerError:
        return {}
    return tags_now(led.session, now(led.session))


def tags_now(session: Mapping, values: Mapping) -> dict:
    """现在作数的原因标签 {反馈编号: 标签}:session 是新形状,values 是 now() 的结果。redefined 说的是「这条反馈不再
    作数」,它跟着一处 `counts <反馈编号>` 现在的值走(spec §2.7「还作不作数是一个现在的值,能撤回」):现在的值不是 no
    (他撤回了,或那一处被拿掉了)时这条反馈照常算,redefined 不留;别的标签照存的给。"""
    out = {}
    for fid, tag in ((session.get("by_session") or {}).get("tags") or {}).items():
        if tag == mapping_mod.TAG_REDEFINED and getattr(values.get(f"counts {fid}"), "value", None) != "no":
            continue
        out[fid] = tag
    return out


# ───────────────────────── 取晚的 ─────────────────────────
@dataclass(frozen=True)
class Value:
    """一处现在的值。source:ledger(他在对话里说的,账本记的)/ page(他在页面上答的);quote:他的原话(页面上是他
    附的一句,没附为 None);record:页面上那条作答的编号(账本的为 None);extra:种类另带的几项((键, 值) 的元组)。"""
    place: str
    value: str
    at: Optional[str]
    source: str
    quote: Optional[str] = None
    record: Optional[str] = None
    extra: tuple = ()

    def brief(self) -> str:
        """一句给他看的:哪边、什么时刻的什么值,带原话。"""
        where = "页面上" if self.source == "page" else "对话里"
        return f"{where} {self.at or '(时刻不明)'} 的 {self.value}" + (f"「{self.quote}」" if self.quote else "")


def page_values(read_result: Mapping, pattern: Optional[str] = None) -> dict:
    """页面上各处的值 {一处的键: Value}:read_result 是 store.read_annotations 的结果。页面上的作答按题号对到
    `answer <题号>`(questions.answers 读出:时刻、机器取写它的那条操作,两台机器各答一次的取晚的);值是作答的取值,
    选择题点了选项的(choice)取选项键 a / b / c。他对某一天说的「还算 / 不算」(回答记录 upheld / cleared,答逐天题的
    和在反馈面板上改判的)另对到 `days <反馈编号> <日期>`,同一天几条的取时刻晚的。给了 pattern 只要它的。"""
    from path2_web.annotation.questions import answers, written
    from path2_web.annotation.store import DAY_REPLIES
    out = {}
    for (pat, qid), a in answers(read_result).items():
        if pattern is not None and pat != pattern:
            continue
        extra = tuple(sorted({k: v for k, v in (("scope", a.scope), ("other", a.other or None)) if v}.items()))
        key = f"answer {qid}"
        value = a.option if a.value == "choice" and a.option else a.value
        out[key] = Value(key, value, a.at, "page", a.note, a.record, extra)
    for r in read_result["state"].get("replies", []):
        if r["value"] not in DAY_REPLIES or (pattern is not None and r["pattern"] != pattern):
            continue
        at, _machine = written(read_result["revs"]["reply"][r["id"]])
        key = f"days {r['feedback']} {r['date']}"
        old = out.get(key)
        if old is None or (_instant(at), r["id"]) >= (_instant(old.at), old.record):
            out[key] = Value(key, r["value"], at, "page", r.get("note"), r["id"])
    return out


def _ledger_values(session: Mapping) -> dict:
    out = {}
    for key, v in ((session.get("user") or {}).get("places") or {}).items():
        extra = tuple(sorted((k, x) for k, x in v.items() if k not in ("value", "quote", "at")))
        out[key] = Value(key, v["value"], v.get("at"), "ledger", v.get("quote"), None, extra)
    return out


def now(session: Mapping, page: Optional[Mapping] = None) -> dict:
    """每处现在的值 {一处的键: Value}:账本里他说的(session 是新形状,read_session 读出的)与页面上的(page_values)
    同一处都有时取时刻晚的,时刻一样取页面的。"""
    out = _ledger_values(session)
    for key, pv in (page or {}).items():
        lv = out.get(key)
        if lv is None or _instant(pv.at) >= _instant(lv.at):
            out[key] = pv
    return out


def answer_of(values: Mapping, q: Mapping) -> Optional[Value]:
    """一道题现在的作答(spec §4.2「他答了」):values 是 now() 的结果(或只有账本一边的值),q 是 questions.read 读出的
    一道题(至少有 id)。认 `answer <题号>`(页面上的作答,或会话在对话里替他记下的回答);逐天题另认 `days <反馈编号>
    <日期>`——他对题问的那一天说过还算 / 不算(页面上答的、改判的,对话里记下的),这道题就答过了。没答为 None。
    交还前的检查(backlog)、列没答的题与读回已答的题(会话侧 questions.py)、页面答题那一块(GET /questions 的
    chat_answers,经 question_answers)都照这一个判法。"""
    v = values.get(f"answer {q['id']}")
    if v is not None:
        return v
    from path2_web.annotation.questions import DAY_TYPES
    if q.get("type") in DAY_TYPES:
        return values.get(f"days {q['feedback']} {q['date']}")
    return None


def question_answers(session, read_result: Optional[Mapping], pattern: str, questions: Sequence[Mapping]) -> dict:
    """每道题现在的作答 {(pattern, 题号): Value}:页面上的(page_values)与账本里他在对话里说的取晚的(now),对法同
    answer_of。session 是 mapping 会话段原样(两种格式都行;为 None、读不了 → 只看页面);read_result 为 None → 只看
    账本(GET /questions 用:页面那一半由页面自己照标注判)。questions 只给 pattern 的题。"""
    try:
        led_session = read_session(session).session
    except LedgerError:
        led_session = {}
    values = now(led_session, page_values(read_result, pattern) if read_result is not None else {})
    out = {}
    for q in questions:
        v = answer_of(values, q)
        if v is not None:
            out[(q["pattern"], q["id"])] = v
    return out


def user_verdicts(values: Mapping) -> dict:
    """反馈状态要的逐天判断 {反馈编号: {upheld: [日期], cleared: [日期]}}(只有他说的;skill 判的不进):values 是
    now() 的结果。日期升序。"""
    out: dict = {}
    for key, v in values.items():
        kind, *t = key.split(" ")
        if kind != "days" or v.value not in DAY_VALUES:
            continue
        d = out.setdefault(t[0], {UPHELD: [], CLEARED: []})
        d[v.value].append(t[1])
    return {f: {k: sorted(ds) for k, ds in d.items()} for f, d in sorted(out.items())}


def to_migrate_words(led: "Ledger") -> list:
    """旧格式账本待迁移那一组里他的原话 [(日期或 None, 那一行的 where, 原话)](「」括着的,会话自己的字不算):他说这个
    pattern 该怎样的话,迁移进定义之前还住在账本里,算他现在的话。新格式的账本为 []。"""
    out = []
    for x in (led.conversion.to_migrate if led.conversion is not None else ()):
        text = f"{x['date']} {x['text']}" if x.get("date") else x["text"]
        out += [(x.get("date"), x["where"], d.quote) for d in legacy.decisions(text) if d.quote]
    return out


def _local_day(at) -> str:
    """他说话的时刻落在本机的哪一天(YYYY-MM-DD):到秒的 UTC 时刻换成本机日期(同对话出处的日期口径,feature_write);
    只到天的(旧账本转来的)照写的那天;没有为空串。"""
    at = str(at or "")
    if "T" not in at:
        return at[:10]
    try:
        return dt.datetime.fromisoformat(at.replace("Z", "+00:00")).astimezone().date().isoformat()
    except ValueError:
        return at[:10]


def user_quotes(led: "Ledger", date: str) -> list:
    """账本里他这一天说的原话(出处「账本 <pattern> <日期>「原话」」核对用,path2_web/annotation/feature_write.py):
    一处的值、待办里他说的时刻在这一天(本机日期,_local_day)的原话;旧格式的账本另加待迁移那一组里这一天的他的原话
    (to_migrate_words)。只看现在的值:被换掉的旧话不在里面。"""
    s = led.session
    out = [v["quote"] for v in ((s.get("user") or {}).get("places") or {}).values()
           if v.get("quote") and _local_day(v.get("at")) == date]
    out += [t["quote"] for t in ((s.get("user") or {}).get("todos") or ()) if t.get("quote")
            and _local_day(t.get("at")) == date]
    out += [q for d, _w, q in to_migrate_words(led) if d == date]
    return list(dict.fromkeys(out))


def single_tasks(session: Mapping) -> list:
    """要单独一轮做的待办 [(待办编号, 那件事)](session 是新形状):他定了下一轮只做这件事(如切法题选了改切法)的那几条
    待办。开头判断照它给「新开一轮(只改切法)」,做完 todo rm 拿掉。"""
    return [(t["id"], t["single_task"]) for t in ((session.get("user") or {}).get("todos") or [])
            if t.get("single_task")]


def skill_days(session) -> dict:
    """skill 判的逐天 {反馈编号: {upheld: [日期], cleared: [日期]}}(日期升序),照账本 by_session.days 存的给(session 是
    会话段原样,两种格式都行;读不了、旧格式没有的为空)。他后来在页面上改判了的那天这里照旧在:读的人让他说的先于它
    (match.feedback_check),数「他改掉了几天」时也要它。"""
    try:
        days = read_session(session).by_session.get("days") or {}
    except LedgerError:
        return {}
    out = {}
    for fid, ds in sorted(days.items()):
        d = {UPHELD: [], CLEARED: []}
        for day, v in sorted(ds.items()):
            d[v["value"]].append(day)
        out[fid] = d
    return out


def status_inputs(session, read_result: Optional[Mapping] = None, pattern: Optional[str] = None) -> tuple:
    """反馈状态要的两样 (原因标签, 他说的逐天判断):session 是 mapping 会话段原样(两种格式都行),read_result 给了
    就和页面上的值取晚的(page_values)。原因标签照 tags_now:redefined 跟着他现在还说不说「不再作数」。会话段读不了(写坏了、format 不认识)→ ({}, {})。"""
    try:
        led = read_session(session)
    except LedgerError:
        return {}, {}
    page = page_values(read_result, pattern) if read_result is not None else {}
    values = now(led.session, page)
    return tags_now(led.session, values), user_verdicts(values)


# ───────────────────────── 对话里的整天判断 ─────────────────────────
def _page_samples(read_result: Mapping, pattern: str) -> dict:
    """页面上这个 pattern 各天的整天判断 {`sample <股票> <日期>`: (时刻, [(样本编号, judgment)])},只列这天页面上现在有
    样本的:时刻是页面上这一天的判断最后一次变的那条修改(读结果的 sample_judged;没有这一项的读结果退回取这几张样本最后
    一次写的时刻,认不出的为 None、比先后时当最早);样本按编号排。"""
    from path2_web.annotation.questions import written

    def when(ref):
        try:
            return written(ref)[0] if ref else None
        except ValueError:
            return None
    out: dict = {}
    for c in read_result["state"]["charts"]:
        for s in c["samples"]:
            if s["pattern"] == pattern:
                out.setdefault(f"sample {c['symbol']} {s['date']}", []).append((s["id"], s["judgment"]))
    judged = {f"sample {j['symbol']} {j['date']}": when(j["ref"]) for j in read_result.get("sample_judged") or ()
              if j["pattern"] == pattern}
    revs = (read_result.get("revs") or {}).get("sample") or {}
    return {k: (judged[k] if k in judged else max((when(revs.get(sid)) for sid, _j in out[k]), key=_instant),
                sorted(out[k]))
            for k in sorted(out)}


def page_sample_values(read_result: Mapping, pattern: str) -> dict:
    """页面上各天的样本 {`sample <股票> <日期>`: Value}(source page,value 是 judgment,at 是这一天的判断最后一次变的
    时刻,record 是样本编号;同一天几张取编号最大的那张)。say 记 sample 时拿它写明
    盖掉了页面上哪张、或页面上的更晚;不并进 page_values(那份是页面上的作答,喂 now(),页面样本不是「他说的一处」)。"""
    return {key: Value(key, group[-1][1], at, "page", None, group[-1][0])
            for key, (at, group) in _page_samples(read_result, pattern).items()}


def said_samples(session, read_result: Optional[Mapping], pattern: str) -> list:
    """账本里对话记下、现在作数的整天判断(模块说明「对话里的整天判断」),按股票、日期:
    [{id, symbol, date, pattern, judgment, quote, at, covers}]。id 是一处的键;covers 是同一天被它盖掉的页面样本编号。
    页面上这一天现在有样本、判断不比它早的,以页面为准、不在里面。session 是 mapping 会话段原样(两种格式都行;
    读不了的为 [],旧格式没有这种值);read_result 是 store.read_annotations 的结果(要 state、sample_judged),给 None
    时不和页面比(标注读不出时),covers 为空。"""
    try:
        led = read_session(session)
    except LedgerError:
        return []
    page = _page_samples(read_result, pattern) if read_result is not None else {}
    out = []
    for key, v in sorted(((led.user.get("places") or {}).items())):
        kind, *t = key.split(" ")
        if kind != "sample":
            continue
        at, group = page.get(key, (None, []))
        if key in page and _instant(at) >= _instant(v.get("at")):
            continue
        out.append({"id": key, "symbol": t[0], "date": t[1], "pattern": pattern, "judgment": v["value"],
                    "quote": v.get("quote"), "at": v.get("at"), "covers": [sid for sid, _j in group]})
    return out


def is_said(sample_id: str) -> bool:
    """样本编号是不是对话样本的(一处的键 `sample <股票> <日期>`;页面样本的编号是 s-<机器名>-<n>)。"""
    return sample_id.startswith("sample ")


def merge_samples(samples: Mapping, session, read_result: Optional[Mapping], pattern: str) -> dict:
    """对照、反馈状态要的样本:samples 是页面上这个 pattern 的样本 {编号: 样本(带 symbol)}(revision._pattern_objects 那种),
    返回并进了现在作数的对话样本(said_samples,编号是一处的键,没有 members、note 等页面样本才有的字段)、拿掉了被
    更晚的对话值盖掉的页面样本的新字典。参数同 said_samples。"""
    said = said_samples(session, read_result, pattern)
    gone = {sid for s in said for sid in s["covers"]}
    out = {k: v for k, v in samples.items() if k not in gone}
    for s in said:
        out[s["id"]] = s
    return out


# ───────────────────────── 旧格式的转换 ─────────────────────────
_USER_WORDS = re.compile(r"用户(?!没|未)")
_USER_HEADS = ("from_choice", "unmeasured", "declined", "pending")
_TODO_MARK = "待下一轮实施"


def _legacy_sentences(state: str) -> list:
    """一行旧 state 拆成 [(日期或 None, 这一句)]:在原话以外的「；<日期> 」处切开;第一句去掉开头词。"""
    if not isinstance(state, str):
        return []
    masked = legacy._mask_quotes(state)
    cuts = [m.start() for m in re.finditer(r"；(?=\d{4}-\d{2}-\d{2} )", masked)]
    pieces, pos = [], 0
    for c in cuts:
        pieces.append(state[pos:c])
        pos = c + 1
    pieces.append(state[pos:])
    out = []
    for n, p in enumerate(pieces):
        if n == 0:
            p = re.sub(r"^\S+ (?=\d{4}-\d{2}-\d{2} )", "", p, count=1)
        m = re.match(r"(\d{4}-\d{2}-\d{2}) ", p)
        out.append((m.group(1), p[m.end():]) if m else (None, p))
    return out


def _user_ish(text: str, head: str, k: int) -> bool:
    """这一句里有没有他的话(宁多不少):有原话「…」,写着用户定 / 用户同意 / 用户说……,或是来源于他的开头词那一行的
    第一句。"""
    return "「" in text or bool(_USER_WORDS.search(text)) or (k == 0 and head in _USER_HEADS)


def _cur_where(where: str, renamed: Mapping) -> str:
    node, dot, rest = where.partition(".")
    return legacy.current_node(node, renamed) + (dot + rest if dot else "")


def convert_legacy(session: Mapping) -> Conversion:
    """旧格式会话段 → 新形状(只在内存里;转法见模块说明「旧格式照读」)。session 是 yaml 读出的旧会话段。"""
    renamed = legacy.renames(session)
    rows = [r for r in (session.get("conditions") or []) if isinstance(r, dict)]
    verdicts = session.get("verdicts") or {}
    conds: dict = {}
    readings: dict = {}
    places: dict = {}
    todos: list = []
    sentences: list = []
    to_migrate: list = []
    notes: list = []
    said: list = []          # (日期, Decision):给逐天判断找原话
    place_src: dict = {}     # 一处的键 → 写它的那句在 sentences 里的位置(后写的盖先写的)
    read_src: dict = {}

    for n, row in enumerate(rows, 1):
        where, ids, state = str(row.get("where")), list(row.get("from") or []), row.get("state")
        head = legacy.head_of(state)
        in_app = head in legacy.IN_APP_HEADS and where != "none"
        cw = _cur_where(where, renamed) if where != "none" else where
        cond = None
        if in_app:
            cond = conds.get(cw)
            if cond is None:
                cond = conds[cw] = {"from": []}
            else:
                notes.append(f"第 {n} 行 {where} 和前面同一个 where 的行并成一条条件")
        pieces = _legacy_sentences(state)
        if in_app and pieces and pieces[0][0] and "at" not in cond:
            cond["at"] = pieces[0][0]
        for k, (date, text) in enumerate(pieces):
            full = f"{date} {text}" if date else text
            to, why, place = [], [], None
            ds = legacy.decisions(full)
            cs, rs, srcs = legacy.cites(full), legacy.readings(full), legacy.feature_sources(full)
            crs, rds, rns, sts = legacy.cut_refs(full), legacy.reads(full), legacy.renames_in(full), \
                legacy.standardizations_in(full)
            for d in ds:
                if d.kind == "said":
                    said.append((d.date, d))
                    kept = d.value in DAY_VALUES and any(
                        day in {str(x) for x in ((verdicts.get(f) or {}).get(d.value) or [])}
                        for f in verdicts for day in _DATE.findall(d.charts or ""))
                    to += ["places" if kept else "superseded", "to_migrate"]
                    why.append(("逐天判断的原话" if kept else "这句记的逐天后来改了(逐天以 verdicts 为准)")
                               + ";原话里讲道理的半句另进待迁移")
                elif d.kind == "escalation":
                    keys = [f"escalation {d.ids[0]}"] if d.ids else [f"escalation {f}" for f in ids if _FID.fullmatch(f)]
                    for key in keys:
                        v = {"value": d.value, "quote": None, "at": d.date}
                        if d.charts:
                            v["charts"] = d.charts
                        _supersede(sentences, place_src, key)
                        places[key] = v
                        place_src[key] = len(sentences)
                    to.append("places")
                    place = "、".join(keys) or None
                    why.append("升级题的答法(同一组取后写的)")
                elif d.kind == "consent":
                    for f in d.ids:
                        key = f"counts {f}"
                        _supersede(sentences, place_src, key)
                        places[key] = {"value": "no", "quote": d.quote, "at": d.date}
                        place_src[key] = len(sentences)
                    to.append("places")
                    place = "、".join(f"counts {f}" for f in d.ids)
                    why.append("同意不再作数")
                else:      # outbound、between、cut:他定的做法,属于定义或待办
                    to.append("to_migrate")
                    why.append({"outbound": "出局核对的作答(回不来的写法只看定义)", "between": "两轮之间他定的话",
                                "cut": "切法题的作答"}[d.kind])
            if cs or srcs or crs or rds:
                if cond is not None:
                    for c in cs:
                        item = {"feature": c.fid, "item": c.part, "use": c.use}
                        if item not in cond.setdefault("reads", []):
                            cond["reads"].append(item)
                    for s in srcs:
                        if s.fid not in cond.setdefault("sources", []):
                            cond["sources"].append(s.fid)
                    for r in crs:
                        cond.setdefault("cuts", []).extend(c for c in r.ids if c not in cond.get("cuts", []))
                    for r in rds:
                        for node in r.nodes:
                            cur = legacy.current_node(node, renamed)
                            if cur not in cond.setdefault("segment", []):
                                cond["segment"].append(cur)
                        for rid, line in r.lines:
                            addr = f"{rid}/{line}"
                            if addr not in cond.setdefault("lines", []):
                                cond["lines"].append(addr)
                    to.append("conditions")
                    place = cw
                    why.append("条件读的哪一条 / 出自特征 / 对着切法记录 / 读哪一段")
                else:
                    to.append("skill_note")
                    why.append("记在不是 app 里条件的行上,没有条件可挂")
            for r in rs:
                key = f"{r.fid}/{r.line}"
                if key in read_src:
                    sentences[read_src[key]] = _with_to(sentences[read_src[key]], "superseded")
                readings[key] = {"mark": r.mark, "text": r.text, "at": r.date}
                read_src[key] = len(sentences)
                to.append("readings")
                place = key
                why.append("skill 的读法(同一行取后写的)")
            if rns:
                to.append("applied")
                why.append("node 改名:照最后的名字换掉,不留改名链")
            if sts:
                to.append("dropped")
                why.append("旧反馈换新写法那一批:已落进标注")
            if not to:
                if _user_ish(text, head, k):
                    to.append("to_migrate")
                    why.append("带他的话,多半属于定义")
                else:
                    to.append("skill_note")
                    why.append("skill 自己的话(注记,或自由文字写的译法、门槛):不当现行值用,迁移照它定现在的值")
            sentences.append(Sentence(n, where, head, k, date, text, tuple(dict.fromkeys(to)), ";".join(why), place))
            if "to_migrate" in to:
                to_migrate.append({"row": n, "where": where, "head": head, "from": ids, "date": date, "text": text})
        if in_app:
            cond["from"] = list(dict.fromkeys([*cond["from"], *ids]))
        if head == "pending":
            todos.append(_legacy_todo(len(todos) + 1, where, pieces))
            if cw.endswith(".cut"):      # 待实施的改切法:下一轮只改切法(旧开头判断认的就是这种行)
                todos[-1]["single_task"] = "cut"
            sentences.append(Sentence(n, where, head, -1, None, "(开头词 pending)", ("todos",),
                                      "待下一轮实施的行搬成一条待办", todos[-1]["id"]))

    for f, v in verdicts.items():
        for side in (UPHELD, CLEARED):
            for d in (v or {}).get(side) or []:
                day = str(d)
                hit = [(date, x) for date, x in said if x.value == side and x.charts and day in x.charts]
                date, x = max(hit, key=lambda h: h[0]) if hit else (None, None)
                places[f"days {f} {day}"] = {"value": side, "quote": x.quote if x else None, "at": date}
                if x is None:
                    notes.append(f"{f} {day} 的逐天判断在账本里找不到原话(当时逐天题的回答在清单里)")

    snap = session.get("snapshot")
    mine = {k: v for k, v in (("conditions", conds), ("readings", readings),
                               ("tags", dict(session.get("tags") or {}))) if v}
    user = {k: v for k, v in (("places", places), ("todos", todos)) if v}
    new = {"format": FORMAT}
    if snap is not None:
        new["snapshot"] = _plain(snap)
    if mine:
        new["by_session"] = mine
    if user:
        new["user"] = user
    return Conversion(_canon(new), sentences, to_migrate, notes)


def _with_to(s: Sentence, extra: str) -> Sentence:
    return Sentence(s.row, s.where, s.head, s.k, s.date, s.text, tuple(dict.fromkeys([*s.to, extra])), s.why, s.place)


def _supersede(sentences: list, src: dict, key: str) -> None:
    if key in src:
        sentences[src[key]] = _with_to(sentences[src[key]], "superseded")


def _legacy_todo(n: int, where: str, pieces: list) -> dict:
    """一行 pending 的旧条件 → 一条待办:原话取这一行最后一句带原话的两轮之间的话(带「待下一轮实施」的优先),做什么
    取那句原话以外的字。"""
    best = None
    for date, text in pieces:
        full = f"{date} {text}" if date else text
        for d in legacy.decisions(full):
            if d.kind in ("between", "said") and d.quote:
                if best is None or _TODO_MARK in text or _TODO_MARK not in best[1]:
                    best = (date, text, d)
    if best is None:
        date, text = pieces[-1] if pieces else (None, "")
        return {"id": f"t-{n}", "what": f"{where}：{text}", "quote": None, "when": WHEN_NEXT, "at": date}
    date, text, d = best
    rest = legacy._mask_quotes(text)
    rest = re.sub(r"「＿*」", "", rest).replace("＿", "")
    return {"id": f"t-{n}", "what": f"{where}：{rest}", "quote": d.quote, "when": WHEN_NEXT, "at": date}


# ───────────────────────── 写:版式与事务 ─────────────────────────
def _canon(session: Mapping) -> dict:
    """按固定次序排好的会话段(空块去掉)。"""
    s = _plain(session)
    out = {"format": s.get("format", FORMAT)}
    if s.get("snapshot") is not None:
        snap = s["snapshot"]
        out["snapshot"] = {k: snap[k] for k in ("seen", "samples", "at") if k in snap}
    mine = s.get("by_session") or {}
    sk = {}
    for key in BY_SESSION_KEYS:
        v = mine.get(key)
        if not v:
            continue
        if key == "conditions":
            sk[key] = {w: {k: c[k] for k in COND_KEYS if k in c and c[k] not in (None, [], "")}
                       for w, c in sorted(v.items())}
        elif key in ("days", "overruled"):
            sk[key] = {f: {d: v[f][d] for d in sorted(v[f])} for f in sorted(v) if v[f]}
        else:
            sk[key] = {k: v[k] for k in sorted(v)}
    if sk:
        out["by_session"] = sk
    user = s.get("user") or {}
    us = {}
    if user.get("places"):
        us["places"] = {k: user["places"][k] for k in sorted(user["places"])}
    if user.get("todos"):
        us["todos"] = sorted(user["todos"], key=lambda t: int(_TID.fullmatch(t["id"]).group(1))
                             if isinstance(t.get("id"), str) and _TID.fullmatch(t["id"]) else 0)
    if us:
        out["user"] = us
    return out


def _render(session: Mapping) -> str:
    """会话段写成的字。只剩标量(拿掉最后一处的值,只剩 format)时 yaml 会把整段写成一行的 {…},下次就读不进来
    (_open 要 `session:` 单独一行),所以那时整段按块状写。"""
    text = yaml.safe_dump({"session": session}, allow_unicode=True, sort_keys=False, default_flow_style=None,
                          width=10 ** 9)
    if not text.startswith("session:\n"):
        text = yaml.safe_dump({"session": session}, allow_unicode=True, sort_keys=False, default_flow_style=False,
                              width=10 ** 9)
    return text


@dataclass
class _Doc:
    path: Path
    data: bytes
    raw: dict
    session: object             # 会话段原样(没有为 None)
    fmt: object                 # format_of(session)
    prefix: str                 # session: 那一行之前的全部文本(还没有会话段时是整个文件,末尾补好换行)


_SESSION_LINE = re.compile(r"^session\s*:\s*(#.*)?$")


# check: verdict
def _open(path, *, need_new: bool = True) -> _Doc:
    """读 mapping 文件、找到会话段;不满足前提(模块说明「写」第 1 步)→ LedgerError。need_new:旧格式就拒写。"""
    path = Path(path)
    if not path.is_file():
        raise LedgerError(f"没有这个 mapping 文件: {path}")
    data = path.read_bytes()
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise LedgerError("mapping.yaml 不是 UTF-8 文本") from None
    try:
        raw = yaml.safe_load(text)
    except yaml.YAMLError as e:
        raise LedgerError(f"mapping.yaml 读不出({type(e).__name__}):先照 references/ledger.md「手修」修到读得出") from None
    if not isinstance(raw, dict):
        raise LedgerError("mapping.yaml 读出来不是键值(顶层应是 pattern、reference、features 这些键)")
    session = raw.get("session")
    fmt = format_of(session)
    if need_new and fmt == "legacy":
        raise LedgerError("账本还是旧格式(会话段没有 format),还没迁移:旧格式上不记新的值,迁移在上线那一步、他点过头"
                          "之后做。这不是工具的毛病:这一处先不记,告诉他账本还没迁移")
    if fmt not in (None, "legacy", FORMAT):
        raise LedgerError(f"会话段的 format 是 {fmt!r},这份代码只认 {FORMAT}:不写")
    lines = text.split("\n")
    tops = [i for i, l in enumerate(lines) if l and not l[0].isspace() and not l.startswith("#")
            and not l.startswith(("---", "..."))]
    sess_lines = [i for i in tops if re.match(r"^session\s*:", lines[i])]
    if "session" not in raw:
        if sess_lines:
            raise LedgerError("会话段的写法认不出(session 这个键要顶格、不加引号写成 session:)")
        prefix = text + ("\n" if text and not text.endswith("\n") else "")
        return _Doc(path, data, raw, None, None, prefix)
    if len(sess_lines) != 1:
        raise LedgerError("会话段的写法认不出(要恰好一行顶格的 session:)")
    s = sess_lines[0]
    if not _SESSION_LINE.match(lines[s]) and fmt not in (None, "legacy"):
        raise LedgerError("会话段要写成块状:session: 单独一行")
    if any(i > s for i in tops) or list(raw)[-1] != "session":
        raise LedgerError("会话段不是 mapping.yaml 最后一个顶层键:先把整个 session 段原样挪到文件末尾,再写")
    if fmt == FORMAT:
        at = legacy._first_comment(lines, s, len(lines))
        if at is not None:
            raise LedgerError(f"会话段第 {at + 1} 行有注释:会话段整段由脚本重写,注释会丢,先把它挪到会话段外面")
    prefix = "\n".join(lines[:s]) + ("\n" if s else "")
    return _Doc(path, data, raw, session, fmt, prefix)


# check: verdict
def _current(doc: _Doc) -> dict:
    """写之前的会话段(新形状,按固定次序);还没有会话段时是只有 format 的空账本。"""
    if doc.fmt is None:
        return {"format": FORMAT}
    if doc.fmt == "legacy":
        raise LedgerError("账本还是旧格式:不在旧格式上记新的值")
    ps = shape_problems(doc.session)
    if ps:
        raise LedgerError(f"会话段形状不对({ps[0][1]}):先照 references/ledger.md「手修」修好")
    return _canon(doc.session)


# check: verdict
def _commit(doc: _Doc, new: Mapping, what: str, mod=None) -> str:
    """把会话段整段换成 new(新格式),事务式(模块说明「写」)。返回 what。"""
    new = _canon(new)
    ps = shape_problems(new)
    if ps:
        raise LedgerError(f"要写的会话段形状不对,没写: {ps[0][1]}")
    text = doc.prefix + _render(new)
    before = mapping_mod._read_one(legacy._app_name(mod), mod, path=doc.path) if mod is not None else None
    rest = [(k, v) for k, v in doc.raw.items() if k != "session"]

    def check(tmp: Path, back: str) -> list:
        out = []
        if not back.startswith(doc.prefix):
            out.append("会话段以外的字变了")
        try:
            raw = yaml.safe_load(back)
        except yaml.YAMLError as e:
            return [f"写出来的文件读不出({type(e).__name__})"]
        if not isinstance(raw, dict) or list(raw)[-1] != "session":
            out.append("会话段不再是最后一个顶层键")
        elif [(k, v) for k, v in raw.items() if k != "session"] != rest:
            out.append("会话段以外的内容读出来变了")
        elif _plain(raw["session"]) != _plain(new):
            out.append("会话段读出来和要写的不一样")
        elif shape_problems(raw["session"]):
            out.append(f"会话段形状不对: {shape_problems(raw['session'])[0][1]}")
        if mod is not None and before is not None:
            after = mapping_mod._read_one(legacy._app_name(mod), mod, path=tmp)
            if after is None or after["problem"] != before["problem"]:
                out.append(f"mapping 的问题变了: 写之前 {before['problem']!r},写之后 {after and after['problem']!r}")
            if after is not None and after["session_problem"] is not None:
                out.append(f"会话段问题: {after['session_problem']}")
        if not out and doc.path.read_bytes() != doc.data:
            out.append("mapping.yaml 在写的过程中被别处改过;重跑这条命令")
        return out
    legacy._write_atomic(doc.path, text.encode("utf-8"), check)
    return what


def _same(a, b) -> bool:
    return _plain(a) == _plain(b)


# ───────────────────────── 规则一:逐天值的依据 ─────────────────────────
@dataclass(frozen=True)
class DayEvidence:
    """记成他说的逐天值的依据(模块说明「规则一」):messages 是他自己打的那几条消息全文(会话侧命令从对话记录里取,
    原话要逐字落在其中一条里,总要给);question 是他在会话里答的那道逐天题(questions.read 读出的一道题;给了就由
    题点到日子,消息不必写日子)。"""
    question: Optional[Mapping] = None
    messages: tuple = ()


_DAY_TOKEN = re.compile(r"(?<!\d)(?:(?P<y>\d{4})\s*(?P<ys>[-/.年])\s*)?(?P<m>\d{1,2})\s*(?P<s>[-/.月])\s*(?P<d>\d{1,2})"
                        r"(?:\s*[日号])?(?!\d)")
_RANGE_SEP = re.compile(r"\s*(?:→|->|～|~|至|到|—|–)\s*")


def _day_tokens(text: str, year: int) -> list:
    """一段字里写着的日子:[(起点, 终点, 日期)],没写年的取 year;认不成真实日子的(如 4.58 倍)不算。只写月日时
    「.」不认作分隔(免得把小数读成日子)。"""
    out = []
    for m in _DAY_TOKEN.finditer(text or ""):
        if m.group("y") is None and m.group("s") == ".":
            continue
        try:
            day = dt.date(int(m.group("y") or year), int(m.group("m")), int(m.group("d")))
        except ValueError:
            continue
        out.append((m.start(), m.end(), day))
    return out


def names_day(text: str, day: str) -> bool:
    """一段字点没点到 day(YYYY-MM-DD)这一天:写着这一天(带不带年都认:2025-05-08、05-08、5/8、5月8日),或落在连着写的
    一段里(两头之间是 →、～、~、至、到、—:「05-08→05-09」「05-08～05-12」)。没写年的照 day 的年读。"""
    d = dt.date.fromisoformat(day)
    toks = _day_tokens(text, d.year)
    if any(t[2] == d for t in toks):
        return True
    for (_a, e1, x), (s2, _b, y) in zip(toks, toks[1:]):
        if _RANGE_SEP.fullmatch(text[e1:s2]) and x <= d <= y:
            return True
    return False


# check: verdict
def _quote_hits(quote: str, evidence: Optional[DayEvidence], missing: str, tail: str) -> list:
    """规则一的前半(days、sample 共用):给了他打的字、原话逐字落在其中的那几条消息;没给 → LedgerError(missing + tail),
    找不到(或太短)→ LedgerError。"""
    from path2_web.annotation.verbatim import MIN_CHARS, squeeze
    if evidence is None or not evidence.messages:
        raise LedgerError(missing + tail)
    want = squeeze(quote)
    hits = [m for m in evidence.messages if want and want in squeeze(m)
            and (len(want) >= MIN_CHARS or want == squeeze(m))]
    if not hits:
        raise LedgerError(f"原话「{quote}」在给的他打的字里逐字找不到(或太短)" + tail)
    return hits


# check: verdict
def _days_named(hits: Sequence[str], days: Sequence[tuple], tail: str) -> None:
    """规则一的末段:含原话的那几条消息里要点到每一天(days 是 [(标签, 日期)],标签进报错)。"""
    miss = [f"{label} {d}" for label, d in days if not any(names_day(m, d) for m in hits)]
    if miss:
        raise LedgerError(f"他说这句原话的那条消息没点到 {'、'.join(miss)}" + tail)


# check: verdict
def _rule_one(days: Sequence[tuple], quote: str, evidence: Optional[DayEvidence]) -> None:
    """规则一(模块说明):days 是要记成他说的 [(反馈编号, 日期)];依据对不上 → LedgerError。"""
    from path2_web.annotation.questions import DAY
    tail = ";他对读法或别的事的回答推不成对某几天的判断,只能记成 skill 判的(judge)"
    named = "、".join(f"{f} {d}" for f, d in days)
    hits = _quote_hits(quote, evidence, f"记成他说的逐天值({named})要给依据:他说这句原话的对话记录(里面得有他打的字);"
                                        f"他是在会话里答一道逐天题的,再给那道题", tail)
    q = evidence.question
    if q is not None:
        bad = [f"{f} {d}" for f, d in days if (q.get("type"), q.get("feedback"), q.get("date")) != (DAY, f, d)]
        if bad:
            what = (f"问的是 {q.get('feedback')} {q.get('date')}" if q.get("type") == DAY
                    else f"是 {q.get('type')} 题,不是逐天题")
            raise LedgerError(f"题 {q.get('id')} {what},撑不起 {'、'.join(bad)}" + tail)
        return
    _days_named(hits, days, tail)


SAMPLE_QUESTION_TYPES = ("buy", "granularity")      # 撑得起对整天判断的题:该不该买、粒度(整天还是一个特征)


# check: verdict
def _rule_one_sample(days: Sequence[tuple], quote: str, evidence: Optional[DayEvidence]) -> None:
    """对整天的判断(sample)的依据,照规则一的写法(模块说明「规则一」末段):days 是 [(股票, 日期)];给了题的,题要是
    贴着这只股票这一天的该不该买题或粒度题;没给的,含原话的那条消息要点到这一天。依据对不上 → LedgerError。"""
    tail = ";说不出是他对这一天说的,就不记成他的整天判断(问他这天整个该不该买,或请他在页面上放样本)"
    named = "、".join(f"{s} {d}" for s, d in days)
    hits = _quote_hits(quote, evidence, f"记成他对整天的判断({named})要给依据:他说这句原话的对话记录(里面得有他打的字);"
                                        f"他是在会话里答一道贴着这天的题的,再给那道题", tail)
    q = evidence.question
    if q is not None:
        if q.get("type") not in SAMPLE_QUESTION_TYPES:
            raise LedgerError(f"题 {q.get('id')} 是 {q.get('type')} 题,不是该不该买题或粒度题,撑不起 {named}" + tail)
        bad = [f"{s} {d}" for s, d in days if (q.get("symbol"), q.get("date")) != (s, d)]
        if bad:
            raise LedgerError(f"题 {q.get('id')} 贴着的是 {q.get('symbol')} {q.get('date')},撑不起 {'、'.join(bad)}" + tail)
        return
    _days_named(hits, days, tail)


# ───────────────────────── 写:一处的值 ─────────────────────────
# check: verdict
def say(path, places: Sequence[str], value, quote, *, at: Optional[str] = None, extra: Optional[Mapping] = None,
        page: Optional[Mapping] = None, question_types: Optional[Mapping] = None,
        features: Optional[Sequence[str]] = None, evidence: Optional[DayEvidence] = None, mod=None) -> str:
    """记他在对话里说的、只管一处的值(places 几处同一个值、同一句原话,一次写入)。at:他说这句话的时刻(缺省现在;
    开轮补记以前说的,给他说的时刻)。page:页面上各处的值(page_values),给了就在说明里写明盖掉了页面上的哪个,或页面上
    的更晚、仍以页面为准。question_types:{题号: 题型},给了就按题型核 answer 的值。features:会话判的这句话挂在哪几个
    特征下(特征编号;模块说明「一处的值」),不给就沿用这一处原来那个值的(没有就不写)。evidence:记 days、sample 时的
    依据(模块说明「规则一」),对不上就一处都不写。记他说的某天时,同一天 skill 判的那条一并拿掉。记 sample 时 page 里
    另要页面上的样本(page_sample_values):这天正以页面上一张和这句一样的样本为准的,不记(一天不留两份);和页面上
    的不一样、这句更晚的,照记,说明里写明盖掉了哪张(模块说明「对话里的整天判断」)。"""
    doc = _open(path)
    cur = _current(doc)
    quote = _text(quote, "原话")
    at = _now() if at is None else check_at(at)
    attached = {PLACE_FEATURES: _place_features(list(features))} if features else {}
    keys = []
    for p in places:
        kind, target = parse_place(p)
        if kind == "escalation" and not _FID.fullmatch(target[0]):
            raise LedgerError(f"升级题的答法每条反馈一个(spec §2.7):对象写反馈编号,几条一起答就写几处,不写组名: "
                              f"{target[0]!r}")
        qt = (question_types or {}).get(target[0]) if kind == "answer" else None
        if kind == "answer" and question_types is not None and target[0] not in question_types:
            raise LedgerError(f"这个 pattern 的题里没有 {target[0]}")
        v, ex = _check_value(kind, value, dict(extra or {}), qt)
        keys.append((" ".join([kind, *target]), {"value": v, "quote": quote, "at": at, **ex, **attached}))
    if not keys:
        raise LedgerError("要给至少一处")
    said_days = [tuple(k.split(" ")[1:]) for k, _v in keys if k.startswith("days ")]
    if said_days:
        _rule_one(said_days, quote, evidence)
    said_samples = [tuple(k.split(" ")[1:]) for k, _v in keys if k.startswith("sample ")]
    if said_samples:
        _rule_one_sample(said_samples, quote, evidence)
    new = copy.deepcopy(cur)
    places_now = new.setdefault("user", {}).setdefault("places", {})
    days = new.setdefault("by_session", {}).setdefault("days", {})
    msgs = []
    for key, v in keys:
        old = places_now.get(key)
        if not attached and old is not None and PLACE_FEATURES in old:
            v = {**v, PLACE_FEATURES: old[PLACE_FEATURES]}
        pv = (page or {}).get(key)
        if (key.startswith("sample ") and pv is not None and pv.value == v["value"]
                and (old is None or _instant(pv.at) >= _instant(old.get("at")))):
            line = (f"{key}:页面上这天已有他 {pv.at or '(时刻不明)'} 放的 {pv.value} 样本 {pv.record},和这句一样,"
                    "以页面上的为准,不另记")
            if old is not None:            # 账本里同一天更早的那句已被页面上的盖掉:拿掉,免得页面上那张删了它又回来
                places_now.pop(key)
                line += f";账本里 {old.get('at')} 记的 {old.get('value')}「{old.get('quote')}」一并拿掉"
            msgs.append(line)
            continue
        if (old is not None and _same({k: x for k, x in old.items() if k != "at"}, {k: x for k, x in v.items() if k != "at"})
                and _instant(at) <= _instant(old.get("at"))):
            msgs.append(f"{key} 已经是 {v['value']}(原话一样),没改")
            continue
        if old is not None and _instant(at) < _instant(old.get("at")):
            msgs.append(f"{key}:账本里 {old.get('at')} 记的 {old.get('value')}「{old.get('quote')}」是他更晚说的,"
                        "仍以它为准,这句没记")
            continue
        places_now[key] = v
        line = f"记下 {key} = {v['value']}(他 {at} 说的)"
        if old is not None:
            line += f";换掉了账本里 {old.get('at')} 记的 {old.get('value')}「{old.get('quote')}」"
        kind, *t = key.split(" ")
        if kind == "days" and t[1] in days.get(t[0], {}):
            sv = days[t[0]].pop(t[1])
            if not days[t[0]]:
                days.pop(t[0])
            new["by_session"].setdefault("overruled", {}).setdefault(t[0], {})[t[1]] = {**sv, "by": at}
            line += f";同一天 skill 判的 {sv['value']} 拿掉了(他亲口判的为准;留进 overruled,数得出他改了哪天)"
        if kind == "counts" and v["value"] != "no":
            line += _drop_redefined(new, t[0])
        if pv is not None and kind == "sample":
            if _instant(at) > _instant(pv.at):
                line += (f";也盖掉了页面上他 {pv.at or '(时刻不明)'} 放的 {pv.value} 样本 {pv.record}(同一天以这句为准;"
                         "那张照旧在标注里,页面上画淡)")
            else:
                line += f";但页面上他 {pv.at} 放的 {pv.value} 样本 {pv.record} 不比这句早,现在仍以页面为准"
        elif pv is not None:
            if _instant(at) >= _instant(pv.at):
                line += f";也盖掉了{pv.brief()}"
            else:
                line += f";但{pv.brief()}比这句晚,现在仍以页面为准"
        msgs.append(line)
    if _same(_canon(new), cur):             # 一处都没记(空块不算改动):不写文件
        return ";".join(msgs)
    return _commit(doc, new, ";".join(msgs), mod)


def _drop_redefined(session: dict, fid: str) -> str:
    """他不再说这条反馈「不再作数」(撤回成 yes,或那一处被拿掉)时,一并拿掉它挂着的 redefined(就地改 session);返回
    接在说明后面的半句,没挂为空。读的时候 tags_now 也不认这样的 redefined,这里拿掉是让账本里存的和读出的一致。"""
    tags = (session.get("by_session") or {}).get("tags") or {}
    if tags.get(fid) != mapping_mod.TAG_REDEFINED:
        return ""
    tags.pop(fid)
    return f";{fid} 挂着的 redefined 一并拿掉了(它照常算了:照改完之后的状态重挂原因标签)"


def unsay(path, places: Sequence[str], *, mod=None) -> str:
    """拿掉账本里这几处他说的值(他改主意、或记错了要改回);没有的不算错,说明里写明。说明里带上拿掉的值、原话、
    时刻和挂的特征:要改回更早的那句,先拿掉,再照它重记。"""
    doc = _open(path)
    cur = _current(doc)
    new = copy.deepcopy(cur)
    have = (new.get("user") or {}).get("places") or {}
    gone, miss = [], []
    for p in places:
        kind, target = parse_place(p)
        key = " ".join([kind, *target])
        if key in have:
            v = have.pop(key)
            gone.append(f"{key}(原来 {v['value']}「{v.get('quote')}」,他 {v.get('at')} 说的"
                        + (f",挂在 {'、'.join(v[PLACE_FEATURES])}" if v.get(PLACE_FEATURES) else "") + ")"
                        + (_drop_redefined(new, target[0]) if kind == "counts" else ""))
        else:
            miss.append(key)
    msg = (f"拿掉了 {'、'.join(gone)}" if gone else "") + (f"{';' if gone else ''}账本里本来没有 {'、'.join(miss)}"
                                                         if miss else "")
    return _commit(doc, new, msg, mod) if gone else msg


# ───────────────────────── 写:待办 ─────────────────────────
def add_todo(path, what: str, quote: str, when: str, *, at: Optional[str] = None, question: Optional[str] = None,
             feedback: Optional[Sequence[str]] = None, single_task: Optional[str] = None, mod=None) -> str:
    """加一条待办:做什么(skill 的话)、他的原话、什么时候做(check_when)、他说这话的时刻(缺省现在);question 是它
    从哪道题来(他点了「先放着」的那道),feedback 是它管哪几条反馈,single_task 是它要单独一轮做的那件事(只有 cut 改切法:
    他在切法题里选了改切法、记成下一轮做的,开头判断照它给「新开一轮(只改切法)」;_todo_links)。同样
    的一条已经有了不重加。返回的说明里写编号。"""
    doc = _open(path)
    cur = _current(doc)
    item = {"what": _text(what, "做什么"), "quote": _text(quote, "原话"), "when": check_when(when),
            "at": _now() if at is None else check_at(at),
            **_todo_links(question, list(feedback) if feedback is not None else None, single_task)}
    todos = list((cur.get("user") or {}).get("todos") or [])
    links = ("question", "feedback", "single_task")
    for t in todos:
        if (t["what"], t["quote"], t["when"], *(t.get(k) for k in links)) == (
                item["what"], item["quote"], item["when"], *(item.get(k) for k in links)):
            return f"已经有这一条待办({t['id']}),没写"
    n = max((int(_TID.fullmatch(t["id"]).group(1)) for t in todos), default=0) + 1
    new = copy.deepcopy(cur)
    new.setdefault("user", {})["todos"] = [*todos, {"id": f"t-{n}", **item}]
    return _commit(doc, new, f"加了待办 t-{n}({item['when']}):{item['what']}", mod)


# check: verdict
def remove_todo(path, tid: str, *, mod=None) -> str:
    """拿掉一条待办(做完了,或他改了主意)。"""
    doc = _open(path)
    cur = _current(doc)
    todos = list((cur.get("user") or {}).get("todos") or [])
    left = [t for t in todos if t["id"] != tid]
    if len(left) == len(todos):
        raise LedgerError(f"没有待办 {tid};有的是: {'、'.join(t['id'] for t in todos) or '(没有)'}")
    new = copy.deepcopy(cur)
    new["user"]["todos"] = left
    return _commit(doc, new, f"拿掉了待办 {tid}", mod)


# ───────────────────────── 写:skill 自己的东西 ─────────────────────────
def _part(item) -> str:
    """特征定义里一条的规范写法「<段> <n>[ / 口径 <m>]」(写法不对 → LedgerError)。"""
    role, number, measure = legacy.parse_part(item)
    return f"{role} {number}" + (f" / 口径 {measure}" if measure is not None else "")


# check: verdict
def set_condition(path, where: str, *, from_ids: Optional[Sequence[str]] = None, reads: Optional[Sequence] = None,
                  segment: Optional[Sequence[str]] = None, lines: Optional[Sequence[str]] = None,
                  sources: Optional[Sequence[str]] = None, cuts: Optional[Sequence[str]] = None,
                  threshold: Optional[Mapping] = None, why: Optional[str] = None, replace: bool = False,
                  features: Optional[Sequence[Mapping]] = None, cut_records: Optional[Mapping] = None,
                  records: Optional[Mapping] = None, mod=None) -> str:
    """记或改一条条件现在的值(skill 的译法)。给了的项换掉那一项,没给的照旧(replace=True 从空的起)。
    reads 每项是 {pattern: 原句} 或 {feature, item, use}(features 给了就核特征、条目在现在的定义里找得到,并记下那一条
    字的指纹 mark:他后来改了那一条的字,retranslate.stale 据此报要重译);cuts 给了
    cut_records 就核是这个 pattern 的切法记录;lines 给了 records 就核那条记录有那一行;segment 给了 mod 就核是 app 现在
    的 node;sources 给了 features 就核特征在。"""
    if not isinstance(where, str) or not _WHERE.fullmatch(where) or where == "none":
        raise LedgerError(f"where 要写成 node、node.where 或 node.cut(标识符写法,不能是 none): {where!r}")
    doc = _open(path)
    cur = _current(doc)
    conds = (cur.get("by_session") or {}).get("conditions") or {}
    old = conds.get(where)
    c = {} if replace or old is None else copy.deepcopy(old)
    if from_ids is not None:
        c["from"] = _ids(from_ids, _OBJ, "from(反馈 f-… / 样本 s-… 的编号)")
    if reads is not None:
        rs = []
        for r in reads:
            if isinstance(r, Mapping) and set(r) == {"pattern"}:
                rs.append({"pattern": _text(r["pattern"], "定义原句")})
            elif isinstance(r, Mapping) and set(r) == {"feature", "item", "use"}:
                if r["use"] not in CITE_USES:
                    raise LedgerError(f"use 只能是 block(这一条成立就挡)/ require(这一条成立才过): {r['use']!r}")
                if features is not None:
                    from path2_web.annotation.retranslate import item_mark, item_text
                    fid, _name, part = legacy._feature_item(r["feature"], r["item"], features)
                    rs.append({"feature": fid, "item": part, "use": r["use"],
                               "mark": item_mark(item_text(features, fid, part) or "")})
                else:
                    fid, part = _ids([r["feature"]], _WID, "特征编号")[0], _part(r["item"])
                    rs.append({"feature": fid, "item": part, "use": r["use"]})
            else:
                raise LedgerError(f"reads 每项写成 {{pattern}} 或 {{feature, item, use}}: {r!r}")
        c["reads"] = rs
    if segment is not None:
        nodes = legacy._app_nodes(mod)
        seg = _ids(segment, _NODE, "node 名")
        if nodes is not None and set(seg) - nodes:
            raise LedgerError(f"app 现在没有这几个 node: {', '.join(sorted(set(seg) - nodes))}")
        c["segment"] = seg
    if lines is not None:
        ls = _ids(lines, _LINE, "行(<记录编号>/<行号>)")
        if records is not None:
            from path2_web.annotation.note_lines import line_problem
            for addr in ls:
                rid, k = addr.rsplit("/", 1)
                if rid not in records:
                    raise LedgerError(f"这个 pattern 的标注里没有 {rid}")
                problem = line_problem(rid, records[rid].get("note"), int(k))
                if problem is not None:
                    raise LedgerError(problem)
        c["lines"] = ls
    if sources is not None:
        if features is not None:
            c["sources"] = list(dict.fromkeys(legacy.find_feature(s, features)["id"] for s in sources))
        else:
            c["sources"] = _ids(sources, _WID, "特征编号(w-…)")
    if cuts is not None:
        cs = _ids(cuts, _CID, "切法记录编号(c-…)")
        if cut_records is not None and set(cs) - set(cut_records):
            raise LedgerError(f"这个 pattern 的标注里没有切法记录 {', '.join(sorted(set(cs) - set(cut_records)))}")
        c["cuts"] = cs
    if threshold is not None:
        t = {"value": _text(str(threshold.get("value", "")), "门槛")}
        if threshold.get("by"):
            t["by"] = _ids(threshold["by"], _OBJ, "门槛由哪几个样本定(s-…)")
        c["threshold"] = t
    if why is not None:
        c["why"] = _text(why, "理由")
    if old is not None and _same({k: v for k, v in c.items() if k != "at"}, {k: v for k, v in old.items() if k != "at"}):
        return f"条件 {where} 已经是这样,没写"
    c["at"] = _now()
    new = copy.deepcopy(cur)
    new.setdefault("by_session", {}).setdefault("conditions", {})[where] = c
    (new["by_session"].get("removed") or {}).pop(where, None)
    return _commit(doc, new, f"条件 {where} {'改了' if old is not None else '记下了'}", mod)


# check: verdict
def remove_condition(path, where: str, *, mod=None) -> str:
    """拿掉一条条件(app 里不再有它),记下什么时候拿掉的。"""
    doc = _open(path)
    cur = _current(doc)
    if where not in ((cur.get("by_session") or {}).get("conditions") or {}):
        raise LedgerError(f"账本里没有条件 {where}")
    new = copy.deepcopy(cur)
    new["by_session"]["conditions"].pop(where)
    new["by_session"].setdefault("removed", {})[where] = _now()
    return _commit(doc, new, f"拿掉了条件 {where}", mod)


# check: verdict
def rename_node(path, old: str, new_name: str, *, mod=None) -> str:
    """node 改名:账本里引旧名的地方一并换成新名(条件的 where 与 segment、一处的值里的 segment 与 cut),不留改名链。
    标注里的行首、切法记录是他的、不改,存的仍是写下时的名字:读的人按日期判它落在哪个现在的 node 上(line-heads.md
    第 13 节),代码不替它对名字。给了 mod 时新名要在 app 里、旧名不能还在(那是拆分或另起,不是改名)。"""
    for x in (old, new_name):
        if not isinstance(x, str) or not _NODE.fullmatch(x):
            raise LedgerError(f"node 名要是标识符写法: {x!r}")
    if old == new_name:
        raise LedgerError("旧名和新名一样")
    nodes = legacy._app_nodes(mod)
    if nodes is not None and (new_name not in nodes or old in nodes):
        raise LedgerError(f"app 里{'没有新名 ' + new_name if new_name not in nodes else '还有旧名 ' + old}:"
                          "这不是改名(是拆分或另起一个),不记")
    doc = _open(path)
    cur = _current(doc)
    new = copy.deepcopy(cur)
    changed = []
    conds = (new.get("by_session") or {}).get("conditions") or {}
    for w in list(conds):
        node, dot, rest = w.partition(".")
        c = conds[w]
        if "segment" in c and old in c["segment"]:
            c["segment"] = list(dict.fromkeys(new_name if s == old else s for s in c["segment"]))
            changed.append(f"条件 {w} 读的段")
        if node == old:
            nw = new_name + dot + rest
            if nw in conds:
                raise LedgerError(f"改名后条件 {nw} 已经有了,先把两条合成一条")
            conds[nw] = conds.pop(w)
            changed.append(f"条件 {w} → {nw}")
    places = (new.get("user") or {}).get("places") or {}
    for key in list(places):
        kind, *t = key.split(" ")
        if kind == "segment" and places[key]["value"] == old:
            places[key]["value"] = new_name
            changed.append(key)
        if kind == "cut" and t[1] == old:
            nk = " ".join([kind, t[0], new_name, t[2]])
            places[nk] = places.pop(key)
            changed.append(f"{key} → {nk}")
    if not changed:
        return f"账本里没有引 {old} 的地方,没写"
    return _commit(doc, new, f"node 改名 {old} → {new_name}:换了 {'、'.join(changed)}", mod)


# check: verdict
def set_reading(path, rid: str, line: int, text: str, *, records: Mapping, mod=None) -> str:
    """记 skill 对记录 rid(反馈或样本)的 note 第 line 行取的读法(每行一个现在的读法,换掉旧的)。records 是标注里
    这个 pattern 的反馈与样本 {编号: 记录}:那一行要有字;账本只记行号和那一行字的指纹,不抄原话。"""
    from path2_web.annotation.note_lines import line_mark, line_problem, note_lines
    _ids([rid], _OBJ, "记录编号")
    if isinstance(line, bool) or not isinstance(line, int) or line < 1:
        raise LedgerError(f"行号从 1 起: {line!r}")
    rec = records.get(rid)
    if rec is None:
        raise LedgerError(f"这个 pattern 的标注里没有 {rid}:读法要挂在他写下的某条反馈或样本的某一行上")
    problem = line_problem(rid, rec.get("note"), line)
    if problem is not None:
        raise LedgerError(problem)
    mark = line_mark(dict(note_lines(rec["note"]))[line])
    doc = _open(path)
    cur = _current(doc)
    key = f"{rid}/{line}"
    old = ((cur.get("by_session") or {}).get("readings") or {}).get(key)
    text = _text(text, "读法")
    if old is not None and (old["mark"], old["text"]) == (mark, text):
        return f"{key} 已经是这条读法,没写"
    new = copy.deepcopy(cur)
    new.setdefault("by_session", {}).setdefault("readings", {})[key] = {"mark": mark, "text": text, "at": _now()}
    (new["by_session"].get("removed") or {}).pop(key, None)
    return _commit(doc, new, f"{key} 的读法{'换了' if old else '记下了'}", mod)


# check: verdict
def remove_reading(path, rid_line: str, *, mod=None) -> str:
    """拿掉一行的读法(rid_line 写成 <记录编号>/<行号>),记下什么时候拿掉的;账本里没有就拒写。"""
    doc = _open(path)
    cur = _current(doc)
    if rid_line not in ((cur.get("by_session") or {}).get("readings") or {}):
        raise LedgerError(f"账本里没有 {rid_line} 的读法")
    new = copy.deepcopy(cur)
    new["by_session"]["readings"].pop(rid_line)
    new["by_session"].setdefault("removed", {})[rid_line] = _now()
    return _commit(doc, new, f"拿掉了 {rid_line} 的读法", mod)


# check: verdict
def judge(path, fid: str, days: Sequence[str], value: str, *, why: Optional[str] = None,
          page: Optional[Mapping] = None, mod=None) -> str:
    """记 skill 判的逐天:这几天还带(upheld)/ 不带(cleared)这条反馈说的毛病。他说过的那天不判(以他为准):对话里
    记下的(账本)和页面上点的(page 是 page_values 的结果,给了才查)都算。"""
    _ids([fid], _FID, "反馈编号")
    if value not in DAY_VALUES:
        raise LedgerError(f"只能判 upheld(还带)/ cleared(不带): {value!r}")
    if not days or not all(_real_date(d) for d in days):
        raise LedgerError(f"日期要写成 YYYY-MM-DD: {list(days)!r}")
    doc = _open(path)
    cur = _current(doc)
    said = [d for d in days if f"days {fid} {d}" in ((cur.get("user") or {}).get("places") or {})
            or f"days {fid} {d}" in (page or {})]
    if said:
        raise LedgerError(f"{fid} 的 {'、'.join(said)} 他亲口判过,以他为准,不记 skill 判的")
    new = copy.deepcopy(cur)
    mine = new.setdefault("by_session", {}).setdefault("days", {}).setdefault(fid, {})
    at = _now()
    changed = []
    for d in dict.fromkeys(days):
        v = {"value": value, "at": at, **({"why": _text(why, "理由")} if why is not None else {})}
        if mine.get(d, {}).get("value") != value or (why is not None and mine.get(d, {}).get("why") != why):
            mine[d] = v
            changed.append(d)
    if not changed:
        return f"{fid} 这几天 skill 已经判成 {value},没写"
    return _commit(doc, new, f"skill 判 {fid} 的 {'、'.join(changed)} 为 {value}", mod)


def unjudge(path, fid: str, days: Sequence[str], *, mod=None) -> str:
    """拿掉 skill 判的这几天(判错了、或要改判前先拿掉);没判过的不算错,说明里写明。"""
    doc = _open(path)
    cur = _current(doc)
    new = copy.deepcopy(cur)
    mine = ((new.get("by_session") or {}).get("days") or {}).get(fid) or {}
    gone = [d for d in days if mine.pop(d, None) is not None]
    if not gone:
        return f"skill 没判过 {fid} 的这几天,没写"
    if not mine:
        new["by_session"]["days"].pop(fid, None)
    return _commit(doc, new, f"拿掉了 skill 判的 {fid} {'、'.join(gone)}", mod)


# check: verdict
def set_tag(path, fid: str, tag: str, *, page: Optional[Mapping] = None, mod=None) -> str:
    """挂或换原因标签。redefined 要他现在说着这条「不再作数」(一处 `counts <反馈编号>` 现在的值是 no,page 给了就和
    页面上的取晚的)。"""
    _ids([fid], _FID, "反馈编号")
    if tag not in mapping_mod.SESSION_TAGS:
        raise LedgerError(f"标签 {tag!r} 不在六个之内,只能是: {', '.join(mapping_mod.SESSION_TAGS)}")
    doc = _open(path)
    cur = _current(doc)
    if tag == mapping_mod.TAG_REDEFINED:
        v = now(cur, page).get(f"counts {fid}")
        if v is None or v.value != "no":
            raise LedgerError(f"{fid} 没有他说「不再作数」的记录(或他已撤回):先照 ledger.md「他说的：一处的值」记下他的原话"
                              f"(say counts {fid} --value no),再挂 redefined")
    old = ((cur.get("by_session") or {}).get("tags") or {}).get(fid)
    if old == tag:
        return f"{fid} 已经挂着 {tag},没写"
    new = copy.deepcopy(cur)
    new.setdefault("by_session", {}).setdefault("tags", {})[fid] = tag
    return _commit(doc, new, f"{fid} 挂上 {tag}" + (f"(原来 {old})" if old else ""), mod)


def remove_tag(path, fid: str, *, mod=None) -> str:
    """去掉这条反馈的原因标签(不买了);本来没挂就不写文件。"""
    doc = _open(path)
    cur = _current(doc)
    if fid not in ((cur.get("by_session") or {}).get("tags") or {}):
        return f"{fid} 本来没挂标签,没写"
    new = copy.deepcopy(cur)
    old = new["by_session"]["tags"].pop(fid)
    return _commit(doc, new, f"{fid} 的标签 {old} 去掉了", mod)


def write_session(path, session: Mapping, *, replace_legacy: bool = False, mod=None) -> str:
    """整段写一个新格式的会话段(形状要对)。旧格式的文件只有 replace_legacy=True 才换(迁移在副本上用;真账本的迁移
    在上线那一步、他点过头之后)。"""
    doc = _open(path, need_new=not replace_legacy)
    new = _canon({**session, "format": FORMAT})
    if doc.fmt == FORMAT and _same(_canon(doc.session), new):
        return "会话段已经是这一份,没写"
    return _commit(doc, new, f"会话段整段写成新格式({path})", mod)


# ───────────────────────── 快照与定格 ─────────────────────────
# check: verdict
def write_snapshot(path, snapshot: Mapping, *, mod=None, new_round: bool = False) -> str:
    """写快照(定格用)。快照那一块两种格式形状一样:旧格式的账本只换 snapshot 那一块(ledger_legacy.write_snapshot,
    其余逐字不动,不转格式);新格式、还没有会话段的照新格式整段写;new_round(定格新一轮)时清掉上一轮的 removed,补写这一轮的快照时留着。snapshot = {seen, samples, at?}。"""
    snap = {k: snapshot[k] for k in ("seen", "samples", "at") if k in snapshot}
    if set(snapshot) - set(snap):
        raise LedgerError(f"快照只能有 seen、samples、at: {sorted(snapshot)}")
    b = mapping_mod._session_problem_bi({"snapshot": snap})
    if b is not None:
        raise LedgerError(f"快照形状不对: {b['zh']}")
    doc = _open(path, need_new=False)
    if doc.fmt == "legacy":
        return legacy.write_snapshot(path, snapshot, mod=mod)
    cur = _current(doc)
    if _same(cur.get("snapshot"), snap):
        return "快照已经是这一份,没写"
    new = {**cur, "snapshot": snap}
    if new_round and new.get("by_session"):
        new["by_session"] = {k: v for k, v in new["by_session"].items() if k != "removed"}
    return _commit(doc, new, f"快照已写进 {path}(会话段里只换了快照)", mod)


def before_path(round_path) -> Path:
    """定格前存下的 mapping 原样:<round 文件去掉 .json>.mapping-before.yaml。"""
    r = Path(round_path)
    return r.with_name(f"{r.stem}.mapping-before.yaml")


def _outside_snapshot(data: bytes) -> object:
    """去掉快照之后剩下的部分(核对「除快照外没变」用):旧格式照 ledger_legacy 按行去掉快照那一块;新格式、没有会话段
    的是 (会话段之前的文本, 去掉快照、format 与 removed(定格时清掉)的会话段)。"""
    text = data.decode("utf-8")
    raw = yaml.safe_load(text)
    sess = raw.get("session") if isinstance(raw, dict) else None
    if format_of(sess) == "legacy":
        return ("legacy", legacy._outside_snapshot(data))
    lines = text.split("\n")
    s = [i for i, l in enumerate(lines) if re.match(r"^session\s*:", l)]
    prefix = ("\n".join(lines[:s[0]]) if s else text).rstrip("\n")
    rest = {k: v for k, v in _plain(sess or {}).items() if k not in ("snapshot", "format")}
    rest["by_session"] = {k: v for k, v in (rest.get("by_session") or {}).items() if k != "removed"}
    return ("new", prefix, rest)


def _round_order(f: Path) -> tuple:
    """round 文件按「日期、当天第几轮」排(同 round_checks.round_key;本模块不引 round_checks)。"""
    date, _, n = Path(f).stem.rpartition("-")
    return (date, int(n)) if n.isdigit() else (Path(f).stem, 0)


def later_rounds(round_path) -> list[Path]:
    """同一个目录里、同一个 pattern、排在 round_path 之后的 round 文件(读不出的跳过)。"""
    r = Path(round_path)
    try:
        pattern = json.loads(r.read_text(encoding="utf-8")).get("pattern")
    except (OSError, ValueError):
        return []
    out = []
    for f in r.parent.glob("*.json"):
        if f == r or _round_order(f) <= _round_order(r):
            continue
        try:
            if json.loads(f.read_text(encoding="utf-8")).get("pattern") == pattern:
                out.append(f)
        except (OSError, ValueError):
            continue
    return sorted(out, key=_round_order)


# check: verdict
def write_round_snapshot(round_path, path, *, mod=None, save_before: bool = False) -> str:
    """把 round 文件里的快照写进 mapping(path),再核对除快照外没变;不过就用写之前的原样恢复,LedgerError。
    save_before=True 时先把写之前的原样存成 before_path(round_path)(已存在且内容不同就拒写;快照和上一轮的恰好一样、
    不用写时也存,重跑时不存)。round_path 之后这个
    pattern 已经定格了新的一轮时拒写:账本里的快照是最新那一轮的,补写旧轮次的会把它换回去。"""
    later = later_rounds(round_path)
    if later:
        raise LedgerError(f"{Path(round_path).name} 之后已经定格了新的一轮({'、'.join(f.name for f in later)}):"
                          "账本里的快照该是最新那一轮的,不补写旧轮次的快照")
    rnd = json.loads(Path(round_path).read_text(encoding="utf-8"))
    path = Path(path)
    data = path.read_bytes()
    raw = yaml.safe_load(data.decode("utf-8")) or {}
    before = before_path(round_path)
    same = _same(((raw.get("session") if isinstance(raw, dict) else None) or {}).get("snapshot"), rnd["snapshot"])
    # 快照已经是这一份时:是这一轮新定格、快照恰好和上一轮一样(同一天、标注没动;round 文件里 prev 就是这一份),照样
    # 存原样——每一轮都要有定格前的原样,比这一轮改了什么靠它;是重跑(快照已由这一轮写进去,prev 是上一轮的)则不存
    if save_before and (not same or _same(rnd.get("prev"), rnd["snapshot"])):
        try:
            with open(before, "xb") as f:
                f.write(data)
        except FileExistsError:
            if before.read_bytes() != data:
                raise LedgerError(f"{before} 已经存在、内容和现在的 mapping 不一样:不覆盖它(那是这一轮定格前的原样)。"
                                  "快照没写;把情况告诉用户") from None
    if same:
        return "快照已经是这一份,没写" + (f";写之前的原样存在 {before}" if save_before and before.exists() else "")
    msg = write_snapshot(path, rnd["snapshot"], mod=mod, new_round=save_before)
    after = path.read_bytes()
    problems = []
    try:
        if _outside_snapshot(data) != _outside_snapshot(after):
            problems.append("除快照那一块以外有改动")
        written = ((yaml.safe_load(after.decode("utf-8")) or {}).get("session") or {}).get("snapshot") or {}
        if not _same({k: written.get(k) for k in ("seen", "samples")}, {k: rnd["snapshot"].get(k)
                                                                         for k in ("seen", "samples")}):
            problems.append("会话段里的快照不是这个 round 文件里那份")
    except (LedgerError, yaml.YAMLError) as e:
        problems.append(str(e))
    if problems:
        legacy._write_atomic(path, data)
        raise LedgerError(f"写快照后核对没过({';'.join(problems)}),已用写之前的原样恢复 {path}")
    return msg + (f";写之前的原样存在 {before}" if save_before else "")


# check: verdict
def snapshot_problem(path) -> Optional[str]:
    """mapping 现在写不写得进快照(会话段是不是最后一个顶层键、写法认不认得出):写不进返回原因,写得进为 None。
    定格前(freeze_round)与开头判断、续跑(round_checks.opening / resume)都用它,两处口径一样。只读。"""
    try:
        doc = _open(path, need_new=False)
        if doc.fmt == "legacy":
            legacy._layout(doc.data)
    except LedgerError as e:
        return str(e)
    except OSError as e:
        return f"读不了 {path}: {e}"
    return None


# check: verdict
def freeze_round(pattern: str, round_path, *, no_app: bool = False, cfg=None, registry=None,
                 code_version=None, single_task: Optional[str] = None) -> tuple[dict, str]:
    """定格一条命令做完:先看 mapping 写不写得进快照(写不进就不定格)→ revision.start_round(它的各种拦截照旧;
    有 app 时连同开轮的积压数 backlog 一起写进 round 文件,path2_web/annotation/backlog.py)→ 存 mapping 原样到
    <round 文件去掉 .json>.mapping-before.yaml → 写快照 → 核对除快照外没变,不过就用原样恢复、LedgerError →
    给收走的题写结束记录(backlog.close_outdated),把连着涨的积压数、过期两轮的待办记成毛病。no_app=True(还没有 app)时只定格、不写 mapping。cfg 只决定读哪份
    标注与行情(改指标注副本时传 with_annotation_dir 换过的);mapping 照旧写这份代码里 app 的那份。code_version
    原样交给 start_round 写进 round 文件;single_task 是只做一件事的一轮做的那件事(backlog.SINGLE_TASKS:cut 只改切法、
    tuning 只调参),记进 backlog,交还前的检查据此认这一轮。返回 (round 文件内容,
    一段说明:到期的待办、上一轮挪出去回来的、各积压数、记了哪些毛病)。start_round 打印的「把下面这段写进
    mapping」那几行吞掉不印。"""
    from path2_web.annotation import backlog as backlog_mod
    from path2_web.annotation import revision
    from path2_web.config import load_config, machine_name
    if single_task is not None and single_task not in backlog_mod.SINGLE_TASKS:
        raise LedgerError(f"只做一件事的一轮只认 {' / '.join(backlog_mod.SINGLE_TASKS)},不认 {single_task!r}")
    cfg = load_config() if cfg is None else cfg
    registry = revision._registry() if registry is None else registry
    found = None if no_app else revision._find_mapping(pattern, registry)
    if found is not None:      # 写快照的前提不满足就先别定格:否则 round 文件写了、快照写不进去
        problem = snapshot_problem(mapping_mod.mapping_path(found[1]))
        if problem is not None:
            raise LedgerError(f"还没定格(没写 round 文件):mapping.yaml 现在写不进快照——{problem}")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rnd = revision.start_round(pattern, round_path, no_app=no_app, cfg=cfg, registry=registry,
                                   code_version=code_version,
                                   backlog=backlog_mod.opening_fn(pattern, round_path, cfg=cfg, registry=registry,
                                                                  single_task=single_task))
    notes = [l for l in buf.getvalue().splitlines() if l.startswith(("# round 文件", "# 注意"))]
    if rnd["app_id"] is None:
        notes.append("这个 pattern 还没有 app:只定格、没写 mapping。建好 app 和 mapping.yaml 后,用 ledger.py 的 "
                     "snapshot 把这一轮的快照写进去")
        return rnd, "\n".join(notes)
    mod = registry.get(rnd["app_id"])
    try:
        msg = write_round_snapshot(round_path, mapping_mod.mapping_path(mod), mod=mod, save_before=True)
    except LedgerError as e:
        raise LedgerError(f"round 文件 {round_path} 已经存下(这一轮已定格,不要再定格),但快照没写进 mapping: {e}。"
                          "修好原因后用 ledger.py 的 snapshot(不带 --save-before,原样已经存过)从这个 round 文件"
                          "补写快照") from None
    notes.append(msg)
    bl = rnd.get("backlog") or {}
    if bl.get("problem"):
        notes.append(f"开轮的积压数没数成:{bl['problem']}")
    else:
        todos = (load(mapping_mod.mapping_path(mod)).user.get("todos") or [])
        notes += backlog_mod.opening_lines(bl, todos)
        try:
            backlog_mod.close_outdated(round_path, bl, machine=machine_name(cfg))
        except (backlog_mod.Q.Refused, OSError) as e:
            notes.append(f"收走的题没写成结束记录(页面上照样收着,交还前的检查也不再等它):{e}")
        try:
            notes += backlog_mod.record_bugs(pattern, round_path, bl, machine=machine_name(cfg))
        except (backlog_mod.tool_bugs.Refused, OSError, ValueError) as e:
            notes.append(f"连着涨的积压数、过期的待办没记成毛病:{e}")
    return rnd, "\n".join(notes)
