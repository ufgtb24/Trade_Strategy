"""题与回答:annotation-round 摆到页面上答题那一块里的题,和用户在页面上点的回答怎么读回来。

题放在哪(只经会话侧脚本写,后端只读投影给页面)
------------------------------------------------
- 轮次目录 `<轮次目录>/<pattern>/questions/` 下一题一个文件 `<YYYY-MM-DD>-<题号>.json`(日期是摆题那天的本机日期)。
  轮次目录(缺省 outputs/annotation_rounds,后端的配置键 rounds_dir)随 Syncthing 在两台机器间同步、不进 git,
  两台都看得到。题按 pattern 存、不挂在某一轮的 round 文件里:题跨轮常驻,没答的一直摆着,换一轮照旧在;
  哪一轮摆的记在 round 里。
- 放子目录而不放在 `<pattern>/` 这一层:那一层的 `*.json` 是 round 文件,读各轮的代码按它扫。文件名以日期打头,
  重放(.claude/skills/annotation-round/scripts/replay.py)照「子目录里日期不晚于那一轮的文件」把它们拷进副本。
- 题号 `q-<机器名>-<n>`:n 接在这个 pattern 里这台机器已有的最大号之后;两台机器同步前各自摆题,号带机器名不会撞。
  新题先写隐藏的临时文件,再硬链接成正式名;正式名已存在(同一台机器同时摆两题)就换下一个号,绝不覆盖。
- 页面、会话、重放共用这个格式(spec「agent 默认」D15,接口):改它要先问用户。

一道题的字段
    各题型共有        {schema, id, pattern, type, created, machine, rank, round?, text?}
    buy(该不该买)另有 {symbol, date, unannotated, about?, recommendation?}
    选择题另有        {topic, options, recommendation, symbol?, date?, items?, words?, app?},text 必有
    draft(起草题)另有 {topic, parts, transcripts?}
    day(逐天题)另有   {symbol, date, feedback, marked, lines, features?}
- schema:格式版本(SCHEMA;选择题是 CHOICE_SCHEMA,没更新的那台认不出、会说先更新,不会悄悄读错);type:题型,buy、一种选择题(见下面「选择题」)、draft 或 day,以后的题型往 TYPES 里加,
  并加它自己的字段;
- created:摆题时刻(UTC,到秒);machine:摆题的机器;rank:要紧程度,1 最要紧,页面按 (rank, created, 题号) 排,
  前几道摆开、其余折起(挡着别的事的、会动他东西的、碰到他正样本的给小的数,逐天题给大的);
- round:哪一轮摆的(round 文件名去掉 .json,如 2026-12-14-1),两轮之间摆的不带;text:题干补一句(可选,比如
  「新一版在这天新买了」),不写工具哪次改过;
- buy:问 symbol 这只股票 date 这天该不该买,date 是 app 的一个买点日(页面打开 compare、当前日竖线停在这天)。
  unannotated 为真表示这是他没标过的买点(从没标过的股票里抽的):不带推荐(防推荐等于替他在自己的话里挑一句),
  题面只给哪只、哪天、那一根;about 是题问的那个毛病(可选,一句白话,如「阶跃放量够不够」),带了它页面上多一个
  「不是这个毛病、是别的毛病」(other);recommendation 是推荐的答法 yes / no(可选,没标过的买点不许带)。
- 选择题:skill 遇到要他定的事(他原话两种读法、盖不盖、粒度、挂哪个特征、上限那层意思等,spec §4.1、§4.2 列的
  那些),出成一道一点就答的题。各种选择题字段相同、页面画法相同,type 只说这道题从哪来(读的人按它分来源):
    reading       读法:他原话有两种读法、结果不同,或原话没说到眼前这种情形,问「该怎样」
    supersession  盖掉 X / 两句都留:分不清他的新话是改口、补充还是例外
    granularity   粒度:分不清他这句是只说一个特征在这里算,还是对整天下判断
    placement     挂哪个特征:话里没特征名、拿不准挂哪,或一个现有特征都对不上(挂 pattern 还是新起一个)
    cap           上限那层意思:会话定的数值上限要不要「过了这个数,这一次就不再买」(问意思,不问数)
    collision     和他的正样本相撞:新条件或会话定的上限挡掉了他的正样本
    orphan        还在买、却什么都没做的反馈:这一轮没改、没题、没待办、没挪出去
    escalation    连着两轮改了还在买的反馈,问他差在哪
    deferral      同一处第二次被挪出这一轮(不挪第三次,改成问他)
    chat          会话里当场问过他、他没答的
  topic:一句「关于哪件事」(如「你 11-17 说的『上方有前高』」);text:题干(必有);options:两三个选项,每个是一句
  白话,键按先后是 a、b、c(store.OPTION_KEYS);recommendation:推荐的那个选项的键(必有,spec §4.1「其余推荐项放
  第一」;页面上它排第一、标 rec);symbol、date:贴着的那张图(两个都带或都不带;带了页面上点开落到那张图的 compare、
  当前日竖线停在那天,不带就只答不落图)。选择题没有「不是这个毛病」(other):那是「该不该买」的题专有的。
  题面分格(他 2026-12-22 定:不混成一大段,找什么知道去哪一格),页面自上而下是:哪类题、topic、几条事实、app、text、选项。
  · 事实一条一格,各在一边(role,ITEM_ROLES):asked 是要他判的,compare 是拿来比的例子(他标的相反),against 是和它对不上的
    另一处说法。有 compare 或 against 的,页面在两边中间隔一行 VS。items 是引着股票或标注的(他改过哪条就标过时),words 是
    不带股票的 {role, quote, source, said}(他的原话、出处、说的日子)或 {role, text}(会话写的一句事实);字段、过时与收走怎么
    算见 path2_web/annotation/question_refs.py;
  · app:app 现在怎样,与为什么分不开(带 items 的必有);text:只有最后那一句问话。两样里提到几条时写 {asked}、{compare}、
    {against},显示时换成股票名、过时的不列(question_refs.filled、页面 annotate/questions.ts 的 filledText);
  · 哪类题不存:有两边的页面照两边算(annotate/questions.ts 的 kindText),会话不用选,也就选不错;只有一边的照 type 写。
  早先摆的(schema 为 1)没有这几格,题干是一整段字,照原样摆。
- 起草题(draft):会话照他的原话起草的定义改动,他点「好」才经写定义脚本写进定义(spec §2.5;path2_web/annotation/
  draft.py)。topic:一句关于哪件事(如「你 12-14 说的『阶跃涨得特别猛的先站几天』写进定义」);parts:一处或几处
  (同一次谈话里的几处合成一道题),每处改一个 pattern 定义或一个特征定义,形状见 draft.py「一处(part)存成什么」:
  新句、被换掉的旧句、每处出处原话与标出的会话加的字都在里面;transcripts:摆题时核对话出处用的对话记录(本机路径),
  写的时候再拿它们核一遍。没有图、没有选项:页面上答「好 / 不好」(approve / reject,推荐 approve,排第一),
  可附一句话;不好的,会话照他附的话重新起草再摆一道。
- 逐天题(day,一天一道;页面上同一条反馈没答的几天并成一道、一次答完,见 page_key):同一次形状上新挪出来的买点日(app 这一版在买、他没标、也没逐天说过),skill 拿他标的那天比着判不出
  这天还带不带他说的毛病时,问他(spec §3.4)。字段由 skill 的逐天材料脚本照标注备齐(path2_web/annotation/skill_days.py),
  会话只挑问哪天:symbol、date 是问的那一天(页面打开 compare、当前日竖线停在这天);feedback 是问的哪条反馈(编号);
  marked 是他标的那几天 [start, end](这条反馈摆题时的起止);lines 是这条反馈他的原话,一行一个 {body, nodes?,
  stretch?}——nodes 是这一行挂的阶段(node 名的数组),stretch 是这一行标的现象时段({start, end},或标到买点当天的
  {start, to_day: true});旧写法的反馈是一行 note、nodes 是点出的 node;features 是原话引到的特征 [{id, name,
  definition}](定义是摆题时的原文,没引到就不带)。不带推荐(spec §4.1:读不出的日子问的是他自己看图的判断,推荐等于
  替他挑),带了的不摆。答法:upheld(这天还带着这个毛病,还算这条的错)/ cleared(不带,不算)/ drop / later;
  upheld / cleared 由页面写成一条回答记录,自带反馈编号与日期(store.py「回答记录」末段)。
- 读的时候(read):格式版本比这份代码新、题型这份代码不认识、字段不对的文件逐个报进 problems,不妨碍读其余题:
  另一台机器的新代码摆了新题型,这台旧代码不会把它当成认识的题读错。

回答存在哪(页面写进标注,会话只读)
----------------------------------
页面上点的回答经 path2_web/annotation/store.py 写进标注(格式见那里「题带出的作答」「回答记录」;spec「agent 默认」
D14,接口):
- 答「是 / 不是」(yes / no):一条反馈这种记录,source 为 asked、question 为题号、answer 为 pos / neg;答「不是」的
  target 是他点的 point(这一天)或 family(这一族),附的一句是 note,点了「不是这个毛病、是别的」的带 other;
  这条在侧栏里显示成反馈,他能照常改;
- 选择题点了一个选项:一条回答记录(kind reply),value 为 choice、option 为那个选项的键(a / b / c),附的一句是
  note;读回(answers)时带上题里那个选项的原文(option_text),「他点的那个选项」以它为准;
- 起草题点了「好 / 不好」:一条回答记录(kind reply),value 为 approve / reject,附的一句是 note;写定义脚本只认
  approve;
- 逐天题点了 upheld / cleared:一条回答记录(kind reply),value 就是它,另带 feedback、date(问的那条反馈、那一天),
  附的一句是 note;他在反馈面板上把 skill 判的那天改判,也是这种回答记录,但 question 为 null——不是哪道题的作答,
  answers 跳过它(怎么读成他说的逐天判断见 path2_web/annotation/ledger.py 的 page_values);
- 「不问了 / 先放着」(drop / later):一条回答记录(kind reply),value 为 drop / later,附的一句是 note;
- 贴在页面上的说明上点的「不对」也是回答记录(value 为 wrong,question 是说明编号 x-…,path2_web/annotation/remarks.py),
  不是哪道题的作答:answers 跳过它;
- 时刻与机器名不另存,取写它的那条操作(revs 里的引用 `<机器名>-<时刻>-<序号>#<第几条>`):时刻是那一批的时间戳
  (写入时取当前时刻与目录里已有最晚时刻 +1 毫秒中较晚的,正常就是墙钟),读回时截到秒。他后来在侧栏里改了那条
  反馈,时刻就是最后一次改的时刻:比先后(spec §2.2「取晚的」)要的正是他最后一次说的;
- 一道题只留一个现在的作答(store 的 question_answered);两台机器同步前各答一次的,answers 取时刻晚的那条,
  另一条列在 also 里。

题的结束(他答了之外的几种;只经会话侧脚本写,依据由写的人先核好)
------------------------------------------------------------------
一道题只在这几种情况下结束(spec §4.2;skill 不凭自己的判断关题):他答了(上面的作答,或会话在对话里替他记下的
回答,见 ledger.py「一处的值」answer);他点「不问了 / 先放着」;他后来的话盖掉了这道题问的那句;逐天题问的那天
这一版不再买(脚本算)。后两种,以及换图,在题目录里写一条结束记录:
- 文件 `<轮次目录>/<pattern>/questions/<YYYY-MM-DD>-<题号>.<机器名>.end.json`(日期是写的那天的本机日期,重放照日期
  拷;机器名是写的那台,两台同一天结束同一道题也不撞成同一个文件):题文件摆下后不改,结束只另写一条;同一道题有几条
  结束记录的取最早的。读题(read)时有结束记录的题不再算还摆着
  (Reading.questions 里没有它,页面和会话命令都看不到),挪进 Reading.ended。还没更新代码的那台机器把这种文件报成
  读不出(文件名不是「日期-题号.json」),题照旧摆着:报错,不悄悄读错。
- 字段 {schema, question, pattern, kind, at, machine, round?} 加各种自己的:
    superseded  他后来的话盖掉了这道题问的那句:quote 他的原话、said 他说那句话的日子,原话在哪恰好带一个——record
                (标注里那条记录的编号)或 locations(对话记录里逐字找到的位置,verbatim.check_quote 的结果);
    unbought    逐天题(type 在 DAY_TYPES:问某一天还带不带他说的毛病)那天这一版不再买:symbol、date 是题问的那天,
                round 是哪一轮改版后不再买;只由脚本照现在的 app 重跑的买点写,会话不手写。该不该买的题(buy)
                不在其中:那天不再买时题照留、照换图办(spec §4.2「其余题」);
    outdated    题引的标注他后来改了,问的事不在了(question_refs.py「题还摆不摆」):refs 是题问到的几条标注的编号。分了条的题、逐天题
                定格时由脚本写(backlog.close_outdated,round 是那一轮;在那之前页面只是不摆,他改回来题就回来);没分条的
                由会话写、脚本核(backlog.outdate);
    replaced    换图:题举的图这一版变了,换成看得出差别的图(或照旧那张图、注明这一版这里已不买)另摆一道接替它,by
                是接替它的题号(要先摆好、晚于它摆、同一题型;该不该买的题是同一只股票、同一个 about,别的题引着同样
                几条标注的同样几句原话、topic 里「」引的字也都还在,或 topic 一字不差:topic、app 现状里写着旧版
                买不买的,照这一版改写);他那句话的两种读法照旧要他定,题没有因此消失;
    settled     它接替的旧题撤下时他正写着,后来在旧题上答了,这道问的也就定下了:on 是他答的那道旧题的题号(定没定下由
                会话判,对不对得上由 not_settled 核)。以旧题为准:读题时 on 那道不再算结束,连同他的回答回到页面上,照样
                改得了、撤得回;回答不抄成这道的。
  at 是写的时刻(UTC,到秒),machine 是写的机器,round 是哪一轮写的。
- 格式与题文件同属页面、会话、重放共用的接口(D15),只做加法。

给读的人的取法
- read(rounds_dir, pattern=None):读题(一个 pattern 或全部),返回 Reading(questions 是还摆着的题,按 pattern、rank、
  created、题号排;ended 是已结束的题与它的结束记录;problems 是读不出的文件);
- answers(read_result, questions=None):每道题页面上的作答 {(pattern, 题号): Answer};read_result 是
  store.read_annotations 的结果;给了 questions(read 读出的题)时,选择题的作答带上选项原文;
- current_answers(read_result, session, pattern, questions):每道题现在的作答,页面上的与会话在对话里替他记下的(账本)
  取晚的(列没答的、读回已答的用它);answer_from_value(题, 一处的值):账本或页面上一处的值读成 Answer;
- earlier_answers(writes, session, pattern, questions, now):改过答案的题先前答的是什么(他在页面上随时能改答案);
- on_page(几道题):在页面上是几道(同一条反馈的几天逐天题并成一道),对他说几道时按它数;
- unanswered(questions, answers):还没答的题;其中要他判的几条全过时的,页面上收走了(question_refs.waiting 分开);
- find(rounds_dir, 题号):按题号找一道题;unapproved(read_result, 题):起草题还不能照着写的原因(他点了「好」为 None);draft_part:写定义脚本
  要写的那一处(起草题里改这个定义的,且他点了「好」);
- place(rounds_dir, pattern, question, machine=..., factcheck=...):摆一道题(只给会话侧脚本用),返回写下的题;不合格 →
  Refused。会话写的题(FACTCHECKED:该不该买的题与选择题)摆之前要有核过这一道的事实核对结果
  (path2_web/annotation/factcheck.py);check(pattern, question) 只核字段,写稿之前用;checked_content(question) 是稿里
  存的那一份(补上缺省的 type);
- end_question(rounds_dir, pattern, 题号, kind, fields, machine=...):给一道还摆着的题写结束记录(只给会话侧脚本用,
  path2_web/annotation/backlog.py 先核依据);不合格 → Refused。
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Mapping, Optional

from path2_web.annotation import draft
from path2_web.annotation import factcheck as FC
from path2_web.annotation.store import OPTION_KEYS, WRONG
from path2_web.config import MACHINE_PATTERN
from path2_web.data import TRAIN_END, check_symbol

SCHEMA = 1
CHOICE_SCHEMA = 3                              # 选择题:题面分了格
ASKED, COMPARE, AGAINST = "asked", "compare", "against"    # 一条在哪边:要他判的、拿来比的、和要他判的对不上的
ITEM_ROLES = (ASKED, COMPARE, AGAINST)
JUDGED = (ASKED, AGAINST)                      # 他的回答管得到的两边
PLACES = {r: f"{{{r}}}" for r in ITEM_ROLES}     # 问话、app 里代股票名的记号
_ITEM_KEYS = (("role", "symbol", "start", "end"), ("ref", "quote", "said", "text", "was"))
_WORD_KEYS = ({"role", "quote", "source", "said"}, {"role", "text"})
DIR_NAME = "questions"
SUFFIX = ".json"
CHOICE_TYPES = ("reading", "supersession", "granularity", "placement", "cap", "collision", "orphan", "escalation",
                "deferral", "chat")    # 选择题,字段相同、只是来源不同(模块说明「选择题」)
DRAFT = "draft"                                # 起草题(模块说明「起草题」)
DAY = "day"                                    # 逐天题(模块说明「逐天题」)
TYPES = ("buy",) + CHOICE_TYPES + (DRAFT, DAY)
# 摆之前要有事实核对结果的题型(path2_web/annotation/factcheck.py):会话写的该不该买的题与选择题。逐天题(材料由脚本照
# 标注备齐)、起草题(出处由规则二逐字核)不核
FACTCHECKED = ("buy",) + CHOICE_TYPES
BUY_ANSWERS = ("yes", "no")                    # 推荐的答法、回答的取值(该不该买)
MIN_OPTIONS = 2                                # 选择题两三个选项(最多 len(OPTION_KEYS) 个)
_COMMON_KEYS = (("schema", "id", "pattern", "type", "created", "machine", "rank"), ("round", "text"))
_CHOICE_KEYS = (("text", "topic", "options", "recommendation"), ("symbol", "date", "items", "words", "app"))    # text 在选择题里必有
_TYPE_KEYS = {"buy": (("symbol", "date", "unannotated"), ("about", "recommendation")),
              **{t: _CHOICE_KEYS for t in CHOICE_TYPES},
              DRAFT: (("topic", "parts"), ("transcripts",)),
              DAY: (("symbol", "date", "feedback", "marked", "lines"), ("features",))}
_ID_RE = re.compile(rf"q-({MACHINE_PATTERN})-([1-9]\d*)")
_FILE_RE = re.compile(rf"(\d{{4}}-\d{{2}}-\d{{2}})-(q-{MACHINE_PATTERN}-[1-9]\d*)\.json")
_DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")
_REF_RE = re.compile(rf"({MACHINE_PATTERN})-(\d{{8}}T\d{{6}})\.\d{{3}}Z-[1-9]\d*#\d+")

# 题的结束(模块说明「题的结束」)
END_SCHEMA = 1
END_SUFFIX = ".end.json"
SUPERSEDED, UNBOUGHT, OUTDATED, REPLACED, SETTLED = "superseded", "unbought", "outdated", "replaced", "settled"
END_KINDS = (SUPERSEDED, UNBOUGHT, OUTDATED, REPLACED, SETTLED)
DAY_TYPES: tuple = (DAY,)   # 逐天题(问某一天还带不带他说的毛病)的题型:那天这一版不再买时由脚本结束(unbought);
                            # 该不该买的题(buy)不算:那天不再买时照换图办
_END_COMMON = (("schema", "question", "pattern", "kind", "at", "machine"), ("round",))
_END_KEYS = {SUPERSEDED: (("quote", "said"), ("record", "locations")),
             UNBOUGHT: (("symbol", "date", "round"), ()),
             OUTDATED: (("refs",), ()),
             REPLACED: (("by",), ()),
             SETTLED: (("on",), ())}
_END_FILE_RE = re.compile(rf"(\d{{4}}-\d{{2}}-\d{{2}})-(q-{MACHINE_PATTERN}-[1-9]\d*)\.({MACHINE_PATTERN})\.end\.json")
_ROUND_RE = re.compile(r"\d{4}-\d{2}-\d{2}-[1-9]\d*")


class Refused(Exception):
    """不摆:reasons 是每一条原因。"""

    def __init__(self, reasons: list[str]):
        super().__init__(";".join(reasons))
        self.reasons = reasons


@dataclass
class Reading:
    """读一遍题:questions 是还摆着的(没有结束记录的)题,已排好;ended 是已结束的 [(题, 结束记录)],按结束时刻排
    (模块说明「题的结束」);unreadable 是读不出的文件 [(位置, 原因)],原因是逐字段的形状原话(只有中文)。"""
    questions: list[dict] = field(default_factory=list)
    unreadable: list[tuple[str, str]] = field(default_factory=list)
    ended: list[tuple[dict, dict]] = field(default_factory=list)

    # check: none — 列出读不出的题文件,不是规矩
    @property
    def problems(self) -> list[str]:
        """读不出的文件,每条「位置：原因」。"""
        return [f"{where}：{why}" for where, why in self.unreadable]


@dataclass(frozen=True)
class Answer:
    """一道题现在的作答。value:yes / no(题带出的作答)或 drop / later / choice / approve / reject / upheld / cleared(回答记录);record 是
    那条记录的编号;
    kind:feedback / reply / chat(会话在对话里替他记下的,账本里一处的值:record、machine 为空串,note 是他的原话,
    见 answer_from_value);scope:答 no 的范围 point / family(他后来拖成 range 的就是 range),其余为 None;
    other:答 no 时点了「不是这个毛病、是别的」;note:他附的一句(没附为 None);symbol、start、end:题带出的作答
    那条反馈的股票与起止;at:写它的时刻(UTC,到秒,如 2026-12-14T10:20:30Z);machine:写它的机器;also:同一道题
    另有的作答编号(两台机器同步前各答一次时才有);option:value 为 choice 时点的选项键(a / b / c),其余为 None;
    option_text:那个选项在题里的原文(answers 给了题、题里有这个选项时才有,否则为 None)。"""
    value: str
    record: str
    kind: str
    at: str
    machine: str
    note: Optional[str] = None
    scope: Optional[str] = None
    other: bool = False
    symbol: Optional[str] = None
    start: Optional[str] = None
    end: Optional[str] = None
    also: tuple = ()
    option: Optional[str] = None
    option_text: Optional[str] = None

    def to_dict(self) -> dict:
        """option、option_text 只在选择题的作答(value 为 choice)上出现:其余作答的形状和没有选择题时一样。"""
        out = {"value": self.value, "record": self.record, "kind": self.kind, "at": self.at, "machine": self.machine,
               "note": self.note, "scope": self.scope, "other": self.other, "symbol": self.symbol,
               "start": self.start, "end": self.end, "also": list(self.also)}
        if self.option is not None:
            out.update(option=self.option, option_text=self.option_text)
        return out


# ---------------------------------------------------------------- 位置

def question_dir(rounds_dir: Path, pattern: str) -> Path:
    """一个 pattern 的题目录。"""
    return Path(rounds_dir) / pattern / DIR_NAME


# ---------------------------------------------------------------- 写

def check(pattern: str, question: Mapping, *, machine: str = "pc") -> list[str]:
    """一道题摆得下去不(不看事实核对):字段不合格的每条原因,合格为 []。写稿之前先过这一道,免得核了一份摆不下去的。"""
    try:
        _entry(pattern, question, machine, dt.datetime.now(dt.timezone.utc).replace(microsecond=0))
    except Refused as e:
        return e.reasons
    return []


def checked_content(question: Mapping) -> dict:
    """事实核对核的那一份(稿里存的、算指纹用的):题自己的字段,缺 type 时补上缺省的 buy(同 place)。写稿与摆题都经它,
    两边指纹才对得上。"""
    return {"type": "buy", **question}


# check: verdict
def _entry(pattern: str, question: Mapping, machine: str, t: dt.datetime) -> dict:
    """要写下的那道题(编号留空);字段不合格 → Refused。"""
    if not isinstance(pattern, str) or not pattern or "/" in pattern or pattern.startswith((".", "_")):
        raise Refused([f"pattern 名不合格:{pattern!r}"])
    body = {"type": "buy", "rank": 1, **question}
    for key in ("schema", "id", "pattern", "created", "machine"):
        if key in question:
            raise Refused([f"{key} 由摆题的脚本填,不用给"])
    kind = body.pop("type")
    entry = {"schema": CHOICE_SCHEMA if kind in CHOICE_TYPES else SCHEMA, "id": "", "pattern": pattern, "type": kind,
             "created": t.strftime("%Y-%m-%dT%H:%M:%SZ"), "machine": machine, **body}
    reasons = problems(entry, check_id=False)
    if reasons:
        raise Refused(reasons)
    return entry


# check: verdict
def place(rounds_dir: Path, pattern: str, question: Mapping, *, machine: str,
          now: Optional[dt.datetime] = None, factcheck: Optional[list] = None) -> dict:
    """摆一道题:question 是这道题自己的字段(type 缺省 buy,选择题写它的来源;rank 缺省 1;round、text 与题型字段照
    模块说明),编号、created、machine、schema 由这里填。题型在 FACTCHECKED 里的,factcheck 要给核对过这道题的结果文件
    (path2_web/annotation/factcheck.py 的 gate:没有、对不上这一份、报了问题都拒)。返回写下的题;字段不合格、事实核对
    没过 → Refused(全部原因一起报,一个文件也不写)。"""
    if not re.fullmatch(MACHINE_PATTERN, machine or ""):
        raise ValueError(f"机器名不合格:{machine!r}")
    t = (now or dt.datetime.now(dt.timezone.utc)).astimezone(dt.timezone.utc).replace(microsecond=0)
    entry = _entry(pattern, question, machine, t)
    if entry["type"] in FACTCHECKED:
        why = FC.gate("question", pattern, checked_content(question), factcheck, where=FC.folder(rounds_dir, pattern))
        if why:
            raise Refused(why)
    folder = question_dir(rounds_dir, pattern)
    folder.mkdir(parents=True, exist_ok=True)
    day = (now or dt.datetime.now(dt.timezone.utc)).astimezone().date().isoformat()     # 本机日期
    n = 1 + max((int(m.group(2)) for f in folder.iterdir()
                 if (fm := _FILE_RE.fullmatch(f.name)) and (m := _ID_RE.fullmatch(fm.group(2)))
                 and m.group(1) == machine), default=0)
    for _ in range(1000):
        entry["id"] = f"q-{machine}-{n}"
        path = folder / f"{day}-{entry['id']}{SUFFIX}"
        tmp = folder / f".{path.name}.{os.getpid()}.tmp"
        tmp.write_text(json.dumps(_ordered(entry), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        try:
            os.link(tmp, path)
            return _ordered(entry)
        except FileExistsError:
            n += 1
        finally:
            tmp.unlink()
    raise RuntimeError("连着 1000 个题号都被占了")


# ---------------------------------------------------------------- 读

def read(rounds_dir: Path, pattern: Optional[str] = None) -> Reading:
    """读题:给了 pattern 只读它的,否则读轮次目录下每个 pattern 的(下划线、点打头的目录不是 pattern)。
    目录不存在就是一道也没有。"""
    out = Reading()
    ends: dict = {}
    root = Path(rounds_dir)
    if pattern is not None:
        dirs = [question_dir(root, pattern)]
    else:
        dirs = [d / DIR_NAME for d in sorted(root.iterdir()) if d.is_dir() and not d.name.startswith(("_", "."))] \
            if root.is_dir() else []
    for folder in dirs:
        if not folder.is_dir():
            continue
        for f in sorted(folder.iterdir()):
            if f.name.startswith(".") or not f.is_file():
                continue
            where = f"{folder.parent.name}/{DIR_NAME}/{f.name}"
            if _END_FILE_RE.fullmatch(f.name):
                _read_end(f, where, folder.parent.name, ends, out)
                continue
            m = _FILE_RE.fullmatch(f.name)
            if m is None:
                out.unreadable.append((where, "文件名不是「日期-题号.json」"))
                continue
            try:
                q = json.loads(f.read_text(encoding="utf-8"))
            except (OSError, ValueError) as e:
                out.unreadable.append((where, f"读不出（{e}）"))
                continue
            reasons = problems(q) if isinstance(q, dict) else ["不是对象"]
            if not reasons and (q["id"] != m.group(2) or q["pattern"] != folder.parent.name):
                reasons = ["文件名里的题号或所在的 pattern 目录与内容不一致"]
            if reasons:
                out.unreadable.append((where, '；'.join(reasons)))
            else:
                out.questions.append(_ordered(q))
    _split_ended(out, ends)
    out.questions.sort(key=lambda q: (q["pattern"], q["rank"], q["created"], _seq(q["id"])))
    return out


# check: verdict
def problems(q: Mapping, *, check_id: bool = True) -> list[str]:
    """一道题的字段合不合格(模块说明「一道题的字段」),返回问题描述(合格为空)。"""
    if q.get("schema") != SCHEMA and not (q.get("schema") == CHOICE_SCHEMA and q.get("type") in CHOICE_TYPES):
        return [f"格式版本是 {q.get('schema')!r},这份代码只认 {SCHEMA}、选择题的 {CHOICE_SCHEMA}(另一台机器的代码更新?先更新这台)"]
    if q.get("type") not in TYPES:
        return [f"题型 {q.get('type')!r} 这份代码不认识(只认 {' / '.join(TYPES)};另一台机器的代码更新?先更新这台)"]
    if q["type"] == DAY and "recommendation" in q:            # 他 2026-11-17 定
        return ["逐天题不带推荐:读不出的日子问的是他自己看图的判断,推荐等于替他挑"]
    required = _COMMON_KEYS[0] + _TYPE_KEYS[q["type"]][0]
    optional = _COMMON_KEYS[1] + _TYPE_KEYS[q["type"]][1]
    missing = [k for k in required if k not in q]
    extra = sorted(set(q) - set(required) - set(optional))
    if missing or extra:
        return [f"缺少 {missing},多出 {extra}"]
    out = []
    if check_id and not _ID_RE.fullmatch(q["id"] if isinstance(q["id"], str) else ""):
        out.append(f"题号应为 q-<机器名>-<序号>,实为 {q['id']!r}")
    if not isinstance(q["machine"], str) or not re.fullmatch(MACHINE_PATTERN, q["machine"]):
        out.append(f"machine 不合格:{q['machine']!r}")
    if not isinstance(q["created"], str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", q["created"]):
        out.append(f"created 应为 YYYY-MM-DDTHH:MM:SSZ,实为 {q['created']!r}")
    if not isinstance(q["rank"], int) or isinstance(q["rank"], bool) or q["rank"] < 1:
        out.append(f"rank 应为不小于 1 的整数,实为 {q['rank']!r}")
    for key in ("round", "text", "about", "topic", "app"):
        if key in q and not (isinstance(q[key], str) and q[key].strip()):
            out.append(f"{key} 应为非空字符串,没有就不带这个键")
    if q["type"] in CHOICE_TYPES:
        _choice_problems(q, out)
        return out
    if q["type"] == DRAFT:
        _draft_problems(q, out)
        return out
    _chart_problems(q, out)
    if q["type"] == DAY:
        _day_problems(q, out)
        return out
    # buy
    if not isinstance(q["unannotated"], bool):
        out.append("unannotated 应为 true / false")
    if "recommendation" in q:
        if q["recommendation"] not in BUY_ANSWERS:
            out.append(f"recommendation 应为 {' / '.join(BUY_ANSWERS)},实为 {q['recommendation']!r}")
        elif q["unannotated"] is True:                       # 他 2026-11-17 定
            out.append("他没标过的买点的题不带推荐(推荐等于替他挑)")
    return out


# check: verdict
def _chart_problems(q: Mapping, out: list) -> None:
    """贴着的那张图:symbol 的格式、date 的格式与不晚于训练段末日。"""
    try:
        check_symbol(q["symbol"])
    except (ValueError, TypeError) as e:
        out.append(str(e))
    d = q["date"]
    if not isinstance(d, str) or not _DATE_RE.fullmatch(d):
        out.append(f"date 应为 YYYY-MM-DD,实为 {d!r}")
    elif d > TRAIN_END:
        out.append(f"date {d} 晚于训练段末日 {TRAIN_END}")


# check: form
def _choice_problems(q: Mapping, out: list) -> None:
    """选择题自己的字段(模块说明「选择题」):两三个不重复的白话选项、推荐其中一个、图要么带全要么不带。"""
    opts = q["options"]
    if not (isinstance(opts, list) and MIN_OPTIONS <= len(opts) <= len(OPTION_KEYS)
            and all(isinstance(o, str) and o.strip() for o in opts)):
        out.append(f"options 应为 {MIN_OPTIONS}～{len(OPTION_KEYS)} 个非空字符串")
    elif len({o.strip() for o in opts}) < len(opts):
        out.append("options 里有两个一样的选项")
    else:
        keys = OPTION_KEYS[:len(opts)]
        if q["recommendation"] not in keys:
            out.append(f"recommendation 应为选项键 {' / '.join(keys)} 之一,实为 {q['recommendation']!r}")
    if ("symbol" in q) != ("date" in q):
        out.append("symbol 与 date 要么都带(贴着那张图),要么都不带")
    elif "symbol" in q:
        _chart_problems(q, out)
    if q["schema"] == SCHEMA:                    # 早先摆的:题干是一整段字
        if new := {"items", "words", "app"} & set(q):
            out.append(f"格式版本 {SCHEMA} 的选择题没有 {sorted(new)}")
        return
    if "items" in q:
        _item_problems(q["items"], out)
    if "words" in q:
        _word_problems(q["words"], out)
    if not out:
        _layout_problems(q, out)


# check: form
def _item_problems(items, out: list) -> None:
    """选择题的几条(question_refs.py「一条」):只查形状;引的标注在不在、是不是他的原话写稿时核过(question_refs.build)。"""
    if not (isinstance(items, list) and items and all(isinstance(x, dict) for x in items)):
        out.append("items 应为非空数组,每条是一个对象")
        return
    for i, x in enumerate(items, 1):
        if set(_ITEM_KEYS[0]) - set(x) or set(x) - set(_ITEM_KEYS[0]) - set(_ITEM_KEYS[1]):
            out.append(f"items 第 {i} 条的字段应为 {_ITEM_KEYS[0]},可带 {_ITEM_KEYS[1]}")
            continue
        for d in ("start", "end"):
            _chart_problems({"symbol": x["symbol"], "date": x[d]}, out)
        if x["role"] not in ITEM_ROLES or not (_is_date(x["start"]) and _is_date(x["end"]) and x["start"] <= x["end"]):
            out.append(f"items 第 {i} 条的 role 应为 {' / '.join(ITEM_ROLES)},起不晚于止")
        if ("ref" in x) != ("was" in x) or ("said" in x and not _is_date(x["said"])) \
                or not _strs([x[k] for k in ("ref", "quote", "text") if k in x]):
            out.append(f"items 第 {i} 条的 ref 与 was 要一起带,ref、quote、text 应为非空字符串,said 应为 YYYY-MM-DD")


# check: form
def _word_problems(words, out: list) -> None:
    """选择题里不带股票的几句:只查形状;原话找不找得到写稿时核过(question_refs.build)。"""
    if not (isinstance(words, list) and words and all(
            isinstance(x, dict) and set(x) in _WORD_KEYS and x["role"] in ITEM_ROLES and _strs([v for v in x.values()])
            and _is_date(x.get("said", TRAIN_END)) for x in words)):
        out.append("words 应为非空数组,每句是 {role, quote, source, said} 或 {role, text}")


# check: form
def _layout_problems(q: Mapping, out: list) -> None:
    """分格的题面:有要他判的一边、另一边只有一种;app 写了现状;text 只是一句问话,点明问的是哪几只、和哪几只比。"""
    items = q.get("items") or ()
    sides, stocks = {x["role"] for x in (*items, *(q.get("words") or ()))}, {x["role"] for x in items}
    if sides and (ASKED not in sides or len(sides) > 2):
        out.append(f"几条里至少一条是要他判的(role: {ASKED});另一边只有一种:拿来比的例子({COMPARE})或对不上的说法({AGAINST})")
    if items and "app" not in q:
        out.append("没写 app:这几处 app 现在买不买、为什么分不开")
    if "。" in q["text"] or "\n" in q["text"] or not q["text"].rstrip().endswith(("？", "?")):
        out.append("text 只写最后那一句问话,以「？」结尾:他说过什么写成条,app 现在怎样写进 app")
    must = {PLACES[r] for r in stocks if r != AGAINST}
    used = set(re.findall(r"\{[^{}]*\}", q["text"]))
    if not must <= used or (used | set(re.findall(r"\{[^{}]*\}", q.get("app", "")))) - {PLACES[r] for r in stocks}:
        out.append(f"问话里要写 {'、'.join(sorted(must)) or '（没有）'} 代股票名(页面换成那一边的股票名、去掉他改过的),"
                   "问话和 app 里不写这几条没有的花括号")
    if any(m in x for x in written_words({**q, "text": "", "app": ""}) for m in PLACES.values()):
        out.append(f"{'、'.join(PLACES.values())} 只在问话和 app 里换成股票名,topic、选项和几条事实里不写")


def _is_date(d) -> bool:
    """d 是不是 YYYY-MM-DD 写法的字符串(只看写法,不核是不是真日子)。"""
    return isinstance(d, str) and bool(_DATE_RE.fullmatch(d))


# check: form
def _day_problems(q: Mapping, out: list) -> None:
    """逐天题自己的字段(模块说明「逐天题」):只查形状。"""
    if not (isinstance(q["feedback"], str) and re.fullmatch(rf"f-{MACHINE_PATTERN}-[1-9]\d*", q["feedback"])):
        out.append(f"feedback 应为反馈编号 f-<机器名>-<序号>,实为 {q['feedback']!r}")
    m = q["marked"]
    if not (isinstance(m, list) and len(m) == 2 and all(_is_date(x) for x in m) and m[0] <= m[1]):
        out.append(f"marked 应为他标的那几天 [起, 止](YYYY-MM-DD,起不晚于止),实为 {m!r}")
    lines = q["lines"]
    if not isinstance(lines, list) or not lines:
        out.append("lines 应为非空数组(这条反馈他的原话,一行一个)")
    else:
        for i, ln in enumerate(lines, 1):
            ok = isinstance(ln, dict) and "body" in ln and not set(ln) - {"body", "nodes", "stretch"} \
                and isinstance(ln["body"], str) and ("nodes" not in ln or _strs(ln["nodes"], nonempty=True))
            st = ln.get("stretch") if isinstance(ln, dict) else None
            if ok and st is not None:
                ok = isinstance(st, dict) and _is_date(st.get("start")) and (
                    (set(st) == {"start", "end"} and _is_date(st["end"]) and st["start"] <= st["end"])
                    or (set(st) == {"start", "to_day"} and st["to_day"] is True))
            if not ok:
                out.append(f"lines 第 {i} 行应为 {{body, nodes?, stretch?}}(nodes 是 node 名的数组,stretch 是 "
                           "{start, end} 或 {start, to_day: true})")
    if "features" in q:
        fs = q["features"]
        if not (isinstance(fs, list) and fs and all(
                isinstance(f, dict) and set(f) == {"id", "name", "definition"}
                and all(isinstance(f[k], str) for k in ("id", "name", "definition")) and f["id"] and f["name"]
                for f in fs)):
            out.append("features 应为非空数组,每项 {id, name, definition};没引到特征就不带这个键")


def _strs(v, *, nonempty: bool = False) -> bool:
    """v 是不是全是非空字符串的列表(nonempty:列表本身也不空)。"""
    return isinstance(v, list) and (not nonempty or bool(v)) and all(isinstance(x, str) and x.strip() for x in v)


# check: form
def _draft_problems(q: Mapping, out: list) -> None:
    """起草题自己的字段(模块说明「起草题」、draft.py「一处(part)存成什么」):只查形状。"""
    if "transcripts" in q and not _strs(q["transcripts"], nonempty=True):
        out.append("transcripts 应为非空的对话记录路径列表,没有就不带这个键")
    parts = q["parts"]
    if not isinstance(parts, list) or not parts or not all(isinstance(p, dict) for p in parts):
        out.append("parts 应为非空数组,每处是一个对象")
        return
    required, optional = draft.PART_KEYS
    for i, p in enumerate(parts, 1):
        at = f"第 {i} 处"
        missing, extra = [k for k in required if k not in p], sorted(set(p) - set(required) - set(optional))
        if missing or extra:
            out.append(f"{at}缺少 {missing},多出 {extra}")
            continue
        if p["target"] not in draft.TARGETS:
            out.append(f"{at}的 target 应为 {' / '.join(draft.TARGETS)},实为 {p['target']!r}")
            continue
        if not (isinstance(p["name"], str) and p["name"].strip()):
            out.append(f"{at}的 name 应为非空字符串")
        if not isinstance(p["base"], str) or not (isinstance(p["definition"], str) and p["definition"].strip()):
            out.append(f"{at}的 base 应为字符串、definition 应为非空字符串")
        is_pattern = p["target"] == draft.PATTERN
        if is_pattern and "feature" in p:
            out.append(f"{at}改 pattern 定义,不带 feature")
        if not is_pattern and ("feature" not in p or not (p["feature"] is None or isinstance(p["feature"], str))):
            out.append(f"{at}改特征定义,feature 应为特征编号(新建为 null)")
        for key in ("sources", "added"):
            if key in p and (not is_pattern or not _strs(p[key])):
                out.append(f"{at}的 {key} 只在 pattern 定义上,是字符串列表")
        pieces = p["pieces"]
        if not isinstance(pieces, list) or not pieces:
            out.append(f"{at}的 pieces 应为非空数组")
            continue
        for k, piece in enumerate(pieces, 1):
            bad = not isinstance(piece, dict) or set(piece) - set(draft.PIECE_KEYS) \
                or not ({"old", "new"} & set(piece)) \
                or any(not (isinstance(piece[x], str) and piece[x]) for x in ("at", "old", "new") if x in piece) \
                or any(not _strs(piece[x]) for x in ("sources", "added") if x in piece)
            if bad:
                out.append(f"{at}第 {k} 条改动应为 {{at?, old?, new?, sources?, added?}},old、new 至少一个")


def written_words(q: Mapping) -> list[str]:
    """题面里会话写的字,一段一个(关于哪件事、题干、app 现在怎样、题问的毛病、选项、每一条的那句事实);引他的原话不在内。"""
    return [q[k] for k in ("topic", "app", "text", "about") if q.get(k)] + list(q.get("options") or ()) \
        + [x["text"] for x in (*(q.get("items") or ()), *(q.get("words") or ())) if x.get("text")]


def symbols_of(q: Mapping) -> set[str]:
    """题上的几只股票:贴着的那张图的,与分了条的每一条的。"""
    return {x["symbol"] for x in (q, *(q.get("items") or ())) if "symbol" in x}


def option_text(q: Mapping, key: Optional[str]) -> Optional[str]:
    """选择题 q 里键为 key 的那个选项的原文;q 不是选择题或没有这个选项为 None。"""
    if q.get("type") not in CHOICE_TYPES or key not in OPTION_KEYS:
        return None
    i = OPTION_KEYS.index(key)
    return q["options"][i] if i < len(q["options"]) else None


def answers(read_result: Mapping, questions: Optional[list] = None) -> dict:
    """每道题现在的作答 {(pattern, 题号): Answer}(模块说明「回答存在哪」)。read_result 是 store.read_annotations
    的结果(状态与 revs);一道题有几条作答时取时刻晚的,其余编号进 also。questions 是 read 读出的题:给了,选择题的
    作答带上题里那个选项的原文(option_text)。"""
    state, revs = read_result["state"], read_result["revs"]
    by_key = {(q["pattern"], q["id"]): q for q in questions or ()}
    found: dict = {}
    for chart in state["charts"]:
        for fb in chart.get("feedback", []):
            if fb["source"] != "asked":
                continue
            found.setdefault((fb["pattern"], fb["question"]), []).append(
                _asked_answer(fb, chart["symbol"], revs["feedback"][fb["id"]]))
    for r in state.get("replies", []):
        if r["value"] == WRONG or r["question"] is None:   # 说明上的「不对」、反馈面板上的改判,不是哪道题的作答
            continue
        key = (r["pattern"], r["question"])
        found.setdefault(key, []).append(_reply_answer(r, by_key.get(key, {}), revs["reply"][r["id"]]))
    out = {}
    for key, xs in found.items():
        xs.sort(key=lambda a: (a.at, a.record))
        last = xs[-1]
        out[key] = Answer(**{**last.__dict__, "also": tuple(a.record for a in xs[:-1])})
    return out


def _asked_answer(fb: Mapping, symbol: str, ref: str) -> Answer:
    """题带出的作答(一条反馈,在 symbol 这只股票上)读成 Answer;ref 是写它的那条修改。"""
    at, machine = written(ref)
    return Answer(value="yes" if fb["answer"] == "pos" else "no", record=fb["id"], kind="feedback", at=at,
                  machine=machine, note=fb.get("note") or None, scope=fb["target"] if fb["answer"] == "neg" else None,
                  other=fb.get("other") is True, symbol=symbol, start=fb["start"], end=fb["end"])


def _reply_answer(r: Mapping, q: Mapping, ref: str) -> Answer:
    """一条回答记录读成 Answer:q 是它答的那道题(没有给 {},选项原文就为 None);ref 是写它的那条修改。"""
    at, machine = written(ref)
    return Answer(value=r["value"], record=r["id"], kind="reply", at=at, machine=machine, note=r.get("note"),
                  option=r.get("option"), option_text=option_text(q, r.get("option")))


def current_answers(read_result: Mapping, session, pattern: str, questions: list) -> dict:
    """每道题现在的作答 {(pattern, 题号): Answer}:页面上的(answers)与会话在对话里替他记下的(账本 session,mapping
    会话段原样,两种格式都行;None、读不了 → 只看页面)取晚的,对法照 ledger.answer_of(逐天题另认他对那一天说的)。
    页面上那道题自己的作答照 answers() 原样给;其余照 answer_from_value 读成 Answer。questions 只给 pattern 的题。"""
    from path2_web.annotation import ledger as L
    page = answers(read_result, questions)
    by_key = {(q["pattern"], q["id"]): q for q in questions}
    out = {}
    for key, v in L.question_answers(session, read_result, pattern, questions).items():
        own = page.get(key)
        out[key] = own if own is not None and v.source == "page" and v.record == own.record \
            else answer_from_value(by_key[key], v)
    return out


def earlier_answers(writes: Mapping, session, pattern: str, questions: list, now: Mapping) -> dict:
    """改过答案的题先前答的是什么 {(pattern, 题号): [Answer, …]},按时刻先后;没改过的题不列。writes 是
    store.answer_writes 的结果,session 是 mapping 会话段原样(他在对话里答过、后来在页面上改掉的也算),questions 只给
    pattern 的题,now 是 current_answers 的结果。只看答的是什么(取值、选项、范围、别的毛病):只改附的话不算改答案;
    连着几次一样的取最后那次。"""
    from path2_web.annotation import ledger as L
    said = L.question_answers(session, None, pattern, questions)
    what = lambda a: (a.value, a.option, a.scope, a.other)   # noqa: E731
    out = {}
    for q in questions:
        key = (q["pattern"], q["id"])
        if key not in now:
            continue
        xs = [_asked_answer(v, v["symbol"], ref) if kind == "feedback" else _reply_answer(v, q, ref)
              for ref, kind, v in writes.get(key, ())]
        xs += [answer_from_value(q, said[key])] if key in said else []
        xs = sorted((a for a in xs if a.at <= now[key].at), key=lambda a: a.at)
        was = [a for a, then in zip(xs, [*xs[1:], now[key]]) if what(a) != what(then)]
        if was:
            out[key] = was
    return out


def answer_from_value(q: Mapping, v) -> Answer:
    """一处现在的值(ledger.Value,ledger.answer_of 对到这道题 q 上的)读成 Answer:会话在对话里替他记下的(kind chat)
    或他在反馈面板上改判那一天的(kind reply,record 是那条回答记录)。选择题记的是选项键,读成 choice 带上选项原文
    (逐天的值 upheld / cleared 不是选项键,照原样);答「不是」另带的 scope、other 照搬。"""
    extra = dict(v.extra)
    value, option = v.value, None
    if q.get("type") in CHOICE_TYPES and value in OPTION_KEYS:
        value, option = "choice", v.value
    return Answer(value=value, record=v.record or "", kind="chat" if v.source == "ledger" else "reply",
                  at=v.at or "", machine="", note=v.quote, scope=extra.get("scope"), other=extra.get("other") is True,
                  option=option, option_text=option_text(q, option) if option else None)


def said_in_chat(q: Mapping, v) -> dict:
    """他在对话里对题 q 的作答(ledger.Value)给页面看的几样 {value, at?, option?, scope?, other?, note?}:value 同 Answer
    (选择题点了选项的是 choice,键在 option),note 是账本里记的他的原话;没有的不带。"""
    a = answer_from_value(q, v)
    rest = {"at": a.at, "option": a.option, "scope": a.scope, "other": a.other, "note": a.note}
    return {"value": a.value, **{k: x for k, x in rest.items() if x}}


# check: verdict
def find(rounds_dir: Path, qid: str) -> dict:
    """按题号找一道题(各 pattern 的都找);找不到、读不出 → Refused。"""
    reading = read(rounds_dir)
    found = [q for q in reading.questions if q["id"] == qid]
    if found:
        return found[0]
    bad = [p for p in reading.problems if qid in p]
    raise Refused(bad or [f"轮次目录 {rounds_dir} 里没有题 {qid}"])


def unapproved(read_result: Mapping, q: Mapping) -> Optional[str]:
    """起草题 q 还不能照着写的原因:他点了「好」(approve)为 None,否则一句(还没答、点了不好、不问了、先放着)。"""
    if q.get("type") != DRAFT:
        return f"{q.get('id')} 不是起草题"
    a = answers(read_result, [dict(q)]).get((q["pattern"], q["id"]))
    if a is None:
        return f"起草题 {q['id']} 他还没答"
    if a.value != "approve":
        said = {"reject": "不好", "drop": "不问了", "later": "先放着"}.get(a.value, a.value)
        return f"起草题 {q['id']} 他点的是「{said}」" + (f"，附话「{a.note}」" if a.note else "")
    return None


# check: verdict
def draft_part(rounds_dir: Path, qid: str, read_result: Mapping, target: "draft.Target") -> tuple[dict, dict]:
    """写定义脚本要写的那一处:题号 qid 的起草题里改 target 的那一处,且他点了「好」。返回 (题, 那一处);题不在、不是
    起草题、没有这一处、他没点「好」 → Refused。"""
    q = find(rounds_dir, qid)
    if q["type"] != DRAFT:
        raise Refused([f"{qid} 不是起草题（是 {q['type']}）"])
    hits = [p for p in q["parts"] if draft.part_target(p).kind == target.kind and (
        p["name"] == target.name if target.kind == draft.PATTERN or target.feature is None
        else p.get("feature") == target.feature)]
    if not hits:
        raise Refused([f"起草题 {qid} 里没有改这个定义的一处（题里的：{'、'.join(p['name'] for p in q['parts'])}）"])
    why = unapproved(read_result, q)
    if why is not None:
        raise Refused([why])
    return q, hits[0]


def unanswered(questions: list[dict], answered: Mapping) -> list[dict]:
    """还没有作答的题(保持给的先后)。answered 是 answers() 的结果。"""
    return [q for q in questions if (q["pattern"], q["id"]) not in answered]


def page_key(q: Mapping) -> tuple:
    """一道题在页面上归在哪一行:逐天题一天一个文件,页面上同一条反馈的几天并成一道、一次答完(页面 annotate/questions.ts 的
    questionRows);别的题就是它自己。"""
    return (q["pattern"], DAY, q["feedback"]) if q["type"] == DAY else (q["pattern"], q["id"])


def on_page(rows: list) -> int:
    """这几道没答的题在页面上是几道(page_key)。对他说「几道」、估多久都按它数。"""
    return len({page_key(q) for q in rows})


def listed(rows: list) -> str:
    """几道题各是哪道、问的什么,写成一行(给会话认「有没有问这件事本身的」);逐天题只问某一天还带不带毛病,只报道数。"""
    out = []
    for q in rows:
        if q["type"] == DAY:
            continue
        where = f"{q['symbol']} {q['date']} " if "symbol" in q else ""
        what = f"「{q['topic']}」" if "topic" in q else "该不该买" + (f",问「{q['about']}」" if "about" in q else "")
        out.append(f"{q['id']}（{where}{what}{'，起草题' if q['type'] == DRAFT else ''}）")
    days = [q for q in rows if q["type"] == DAY]
    n = on_page(days)
    return "、".join(out + ([f"逐天题 {n} 道" + (f"（共 {len(days)} 天）" if len(days) > n else "")] if days else []))


# ---------------------------------------------------------------- 题的结束(他答了之外的几种)

# check: verdict
def end_question(rounds_dir: Path, pattern: str, qid: str, kind: str, fields: Mapping, *, machine: str,
                 now: Optional[dt.datetime] = None) -> dict:
    """给一道还摆着的题写结束记录(模块说明「题的结束」;只给会话侧脚本用,依据由调用方先核好):kind 是 END_KINDS
    之一,fields 是这一种自己的字段(round 可选、unbought 必带)。返回写下的记录;题不在、已经结束、字段不合格 →
    Refused(全部原因一起报,一个文件也不写)。"""
    if not re.fullmatch(MACHINE_PATTERN, machine or ""):
        raise ValueError(f"机器名不合格:{machine!r}")
    for key in _END_COMMON[0]:
        if key in fields:
            raise Refused([f"{key} 由写结束记录的脚本填,不用给"])
    reading = read(rounds_dir, pattern)
    live = {q["id"]: q for q in reading.questions}
    if qid not in live:
        done = [e for q, e in reading.ended if q["id"] == qid]
        raise Refused([f"题 {qid} 已经结束过({done[0]['kind']},{done[0]['at']})" if done
                       else f"pattern {pattern} 里没有还摆着的题 {qid}"])
    t = (now or dt.datetime.now(dt.timezone.utc)).astimezone(dt.timezone.utc).replace(microsecond=0)
    entry = {"schema": END_SCHEMA, "question": qid, "pattern": pattern, "kind": kind,
             "at": t.strftime("%Y-%m-%dT%H:%M:%SZ"), "machine": machine, **fields}
    reasons = end_problems(entry) or _end_fits(entry, live[qid], live)
    if reasons:
        raise Refused(reasons)
    folder = question_dir(rounds_dir, pattern)
    day = (now or dt.datetime.now(dt.timezone.utc)).astimezone().date().isoformat()     # 本机日期,同题文件
    path = folder / f"{day}-{qid}.{machine}{END_SUFFIX}"
    tmp = folder / f".{path.name}.{os.getpid()}.tmp"
    tmp.write_text(json.dumps(_end_ordered(entry), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    try:
        os.link(tmp, path)
    except FileExistsError:
        raise Refused([f"{path.name} 已存在:这道题今天已经写过结束记录"]) from None
    finally:
        tmp.unlink()
    return _end_ordered(entry)


# check: verdict
def end_problems(e: Mapping) -> list[str]:
    """一条结束记录的字段合不合格(只看它自己;它对的题对不对得上由 _end_fits 在写的时候核)。"""
    if e.get("schema") != END_SCHEMA:
        return [f"格式版本是 {e.get('schema')!r},这份代码只认 {END_SCHEMA}(另一台机器的代码更新?先更新这台)"]
    if e.get("kind") not in END_KINDS:
        return [f"结束方式 {e.get('kind')!r} 这份代码不认识(只认 {' / '.join(END_KINDS)})"]
    required = _END_COMMON[0] + _END_KEYS[e["kind"]][0]
    optional = _END_COMMON[1] + _END_KEYS[e["kind"]][1]
    missing = [k for k in required if k not in e]
    extra = sorted(set(e) - set(required) - set(optional))
    if missing or extra:
        return [f"缺少 {missing},多出 {extra}"]
    out = []
    if not isinstance(e["question"], str) or not _ID_RE.fullmatch(e["question"]):
        out.append(f"question 应为题号 q-<机器名>-<序号>,实为 {e['question']!r}")
    if not isinstance(e["machine"], str) or not re.fullmatch(MACHINE_PATTERN, e["machine"]):
        out.append(f"machine 不合格:{e['machine']!r}")
    if not isinstance(e["at"], str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", e["at"]):
        out.append(f"at 应为 YYYY-MM-DDTHH:MM:SSZ,实为 {e['at']!r}")
    if "round" in e and not (isinstance(e["round"], str) and _ROUND_RE.fullmatch(e["round"])):
        out.append(f"round 应为 round 文件名去掉 .json(YYYY-MM-DD-n),实为 {e['round']!r}")
    kind = e["kind"]
    if kind == SUPERSEDED:
        if not (isinstance(e["quote"], str) and e["quote"].strip()):
            out.append("quote(盖掉它的那句他的原话)应为非空字符串")
        if not isinstance(e["said"], str) or not _DATE_RE.fullmatch(e["said"]):
            out.append(f"said(他说那句话的日子)应为 YYYY-MM-DD,实为 {e['said']!r}")
        if ("record" in e) == ("locations" in e):
            out.append("原话在哪:record(标注里那条记录的编号)与 locations(对话记录里找到的位置)恰好带一个")
        elif "record" in e and not (isinstance(e["record"], str) and e["record"].strip()):
            out.append("record 应为非空字符串")
        elif "locations" in e and not (isinstance(e["locations"], list) and e["locations"]
                                       and all(isinstance(x, dict) for x in e["locations"])):
            out.append("locations 应为非空数组,每处一个对象")
    elif kind == UNBOUGHT:
        _chart_problems(e, out)
    elif kind == OUTDATED:
        if not _strs(e["refs"], nonempty=True):
            out.append("refs 应为非空的标注编号列表")
    else:
        key, what = ("by", "接替它的那道题") if kind == REPLACED else ("on", "他答的那道旧题")
        if not isinstance(e[key], str) or not _ID_RE.fullmatch(e[key]):
            out.append(f"{key} 应为{what}的题号,实为 {e[key]!r}")
    return out


def _end_fits(e: Mapping, q: Mapping, live: Mapping) -> list[str]:
    """结束记录和它对的题(q,还摆着)对不对得上:unbought 只给问某一天的题(DAY_TYPES)、股票与日子就是题问的那天;
    replaced 的接替题还摆着、同一个 pattern、不是它自己、问的同一件事(_same_matter)。"""
    if e["kind"] == UNBOUGHT:
        if q["type"] not in DAY_TYPES:
            return [f"题 {q['id']} 是 {q['type']},不是问某一天的题:这一版不再买那天时题照留,换图或照旧摆着"]
        if (e["symbol"], e["date"]) != (q["symbol"], q["date"]):
            return [f"题 {q['id']} 问的是 {q['symbol']} {q['date']},不是 {e['symbol']} {e['date']}"]
    if e["kind"] == REPLACED:
        if e["by"] == q["id"]:
            return ["接替它的不能是它自己"]
        if e["by"] not in live:
            return [f"接替它的题 {e['by']} 不在这个 pattern 还摆着的题里(先摆新题,再写这一条)"]
        return _same_matter(q, live[e["by"]])
    return []


def _same_matter(q: Mapping, by: Mapping) -> list[str]:
    """换图的接替题问的是不是同一件事:题型一样、晚于它摆;该不该买的题是同一只股票、问的同一个毛病(about),别的题
    要他判的那几条、那几句原话都还在(_asks_the_same),认不出引了哪条的(没分条的旧题)「关于哪件事」(topic)一字不差。没贴图的题(起草题、不带图的选择题)谈不上换图。防:随手拿一道别的题接替,等于会话
    自己关题。"""
    if "symbol" not in q or "symbol" not in by:
        return [f"题 {q['id']} 或接替它的 {by['id']} 没贴图:换图只给贴着图的题"]
    if by["type"] != q["type"]:
        return [f"接替它的题 {by['id']} 是 {by['type']},它是 {q['type']}:换图另摆的题型要一样"]
    if by["created"] < q["created"]:
        return [f"接替它的题 {by['id']} 比它摆得早:换图要另摆一道新的"]
    if q["type"] == "buy":
        if (by["symbol"], by.get("about")) != (q["symbol"], q.get("about")):
            return [f"该不该买的题换图只换日子:接替的题要是同一只股票({q['symbol']})、问同一个毛病"]
    elif by.get("topic") != q.get("topic") and not _asks_the_same(q, by):
        return [f"接替它的题问的要是同一件事:要他判的那几条标注、那几句原话都引上(「关于哪件事」里「」引的字也留着),或「关于哪件事」一字不差(原来是「{q.get('topic')}」)"]
    return []


def successor(reading: Reading, qid: str) -> Optional[str]:
    """撤下的题 qid 换成了哪道:顺着「换图」的结束记录找到还摆着的那道;没换、或换上的那道后来也不用问了,为 None。"""
    by = {q["id"]: e.get("by") for q, e in reading.ended}
    while qid in by:
        qid = by[qid]
    return qid


def not_settled(reading: Reading, on: str, qid: str, answered_at: str) -> Optional[str]:
    """他 answered_at 那一刻在撤下的旧题 on 上的回答,为什么说不了接替它、还摆着的 qid(没有原因为 None):qid 不是接替 on 的;
    旧题那时还没撤下、或 qid 是他答过以后才摆的(还有没定的才另摆);qid 多问了旧题没问的一天、一条。"""
    old, e = next(((q, e) for q, e in reading.ended if q["id"] == on), (None, None))
    new = next((q for q in reading.questions if q["id"] == qid), None)
    if old is None or new is None or successor(reading, on) != qid:
        return f"还摆着的 {qid} 不是接替撤下的 {on} 的那道"
    if answered_at < e["at"] or answered_at < new["created"]:
        return f"{qid} 是他在 {on} 上答过以后才摆的" if answered_at < new["created"] else f"他答 {on} 时它还没撤下"
    if "items" in new and "items" in old:
        more = _asks(new) - _asks(old)
    else:
        more = (new.get("symbol"), new.get("date")) != (old.get("symbol"), old.get("date"))
    return f"{qid} 问的有 {on} 没问的(另一天、另一条、另一句)" if more else None


def _asks_the_same(q: Mapping, by: Mapping) -> bool:
    """题面改写过的接替题 by 问的还是不是 q 那件事:q 要他判的几条都引着、同样的原话;q 的 topic 里「」引的字,by 的 topic 里
    都还在。只看引的原话不够:引整条标注的,那条里常写着几个毛病。topic 里没引字的认不出是哪个毛病,不算。"""
    asked, said = _asks(q), re.findall(r"「([^」]+)」", q.get("topic") or "")
    return bool(asked and said) and asked <= _asks(by) and all(f"「{x}」" in (by.get("topic") or "") for x in said)


def _asks(q: Mapping) -> set:
    """一道分了条的题要他判的几条(两边都算,JUDGED):(哪边, 哪条标注或哪张图或出处, 原话)。别的题为空。"""
    items = {(x["role"], x.get("ref") or (x["symbol"], x["start"], x["end"]), x.get("quote"))
             for x in q.get("items") or () if x["role"] in JUDGED}
    return items | {(x["role"], x.get("source"), x.get("quote") or x.get("text"))
                    for x in q.get("words") or () if x["role"] in JUDGED}


def _read_end(f: Path, where: str, pattern: str, ends: dict, out: Reading) -> None:
    """读一条结束记录,合格的按 (pattern, 题号) 收进 ends,读不出的报进 out.unreadable。"""
    try:
        e = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError) as err:
        out.unreadable.append((where, f"读不出（{err}）"))
        return
    reasons = end_problems(e) if isinstance(e, dict) else ["不是对象"]
    m = _END_FILE_RE.fullmatch(f.name)
    if not reasons and (e["question"] != m.group(2) or e["machine"] != m.group(3) or e["pattern"] != pattern):
        reasons = ["文件名里的题号、机器名或所在的 pattern 目录与内容不一致"]
    if reasons:
        out.unreadable.append((where, '；'.join(reasons)))
    else:
        ends.setdefault((pattern, e["question"]), []).append((where, _end_ordered(e)))


def _split_ended(out: Reading, ends: Mapping) -> None:
    """有结束记录的题从 out.questions 挪进 out.ended(几条结束记录取最早的);对不上任何读得出的题的结束记录报进
    unreadable(题文件读不出,或不在)。他在撤下的旧题上答了(settled 的 on),那一刻以前的结束记录不再算:旧题回到页面上。"""
    have = {(q["pattern"], q["id"]): q for q in out.questions}
    back: dict = {}
    for (pattern, _qid), es in ends.items():
        for _w, e in es:
            if e["kind"] == SETTLED:
                back[(pattern, e["on"])] = max(e["at"], back.get((pattern, e["on"]), ""))
    for key, es in sorted(ends.items()):
        q = have.get(key)
        es = [(w, e) for w, e in es if e["at"] > back.get(key, "")]
        if not es:
            continue
        if q is None:
            out.unreadable += [(where, f"结束记录对的题 {key[1]} 读不出或不在") for where, _e in es]
            continue
        out.ended.append((q, min((e for _w, e in es), key=lambda e: (e["at"], e["machine"]))))
    gone = {(q["pattern"], q["id"]) for q, _e in out.ended}
    out.questions = [q for q in out.questions if (q["pattern"], q["id"]) not in gone]
    out.ended.sort(key=lambda x: (x[1]["at"], x[0]["pattern"], _seq(x[0]["id"])))


def _end_ordered(e: Mapping) -> dict:
    """结束记录按固定键序拷一份。"""
    tk = _END_KEYS.get(e.get("kind"), ((), ()))
    keys = _END_COMMON[0] + _END_COMMON[1] + tk[0] + tk[1]
    return {k: e[k] for k in keys if k in e}


# ---------------------------------------------------------------- 修改引用

def written(ref: str) -> tuple[str, str]:
    """revs 里的引用 → (写它的时刻 UTC 到秒, 机器名)(remarks.py 读「不对」也用)。"""
    m = _REF_RE.fullmatch(ref)
    if m is None:
        raise ValueError(f"认不出的修改引用:{ref!r}")
    t = dt.datetime.strptime(m.group(2), "%Y%m%dT%H%M%S")
    return t.strftime("%Y-%m-%dT%H:%M:%SZ"), m.group(1)


# ---------------------------------------------------------------- 内部

def _seq(qid: str) -> tuple:
    m = _ID_RE.fullmatch(qid)
    return (int(m.group(2)), m.group(1)) if m else (0, qid)


def _ordered(q: Mapping) -> dict:
    """题按固定键序拷一份:共有的键在前,题型的键在后。"""
    keys = _COMMON_KEYS[0] + _COMMON_KEYS[1]
    tk = _TYPE_KEYS.get(q.get("type"), ((), ()))
    keys += tk[0] + tk[1]
    return {k: q[k] for k in keys if k in q}
