"""积压与去处:题怎么结束、他的反馈交还时不悄悄挂着、没答的题与待办一轮轮涨了看得见(spec §4.2、§4.5、§4.6、§4.7)。
annotation-round 的会话侧命令 check.py handback(交还前的检查)、question_end.py(题的另两种结束)、freeze.py(开轮的
积压数)调这里。

为什么要有它
------------
旧流程靠处理清单「每句原话都有去处」和升级题兜着他的话;清单和报告去掉之后,题可能被会话觉得「不要紧了」就放掉,
他指出的毛病可能一轮轮挂着没人管(第 4 轮「回吐比例太大」连着两轮没改好)。这里把这几样做成只看磁盘的检查:会话
做判断、改 app,检查只核磁盘上记下的事对不对得上。检查分两种待遇(spec §5.7):下面「交还前的检查」各项都管
「记下什么、判成什么」,改它拦什么要问用户,不自动放宽;只修崩溃、读错格式。

谁的反馈
--------
他的反馈 = store.own_feedback(他自己挑的 picked,和题带出的作答里答「不是」的);盲看标记、答「是」的作答不算
(D14 的防:skill 挑来问的日子和他自己挑的混在一起——答「是」的作答说的是该买,没有要改的毛病)。他说过「不再作数」
(账本 counts <反馈> 现在的值是 no)的不算。取这一轮定格时的标注(此后他改的归下一轮)。

「还在买」= 用现在的 app 重跑,这条反馈的状态是朱红(match.feedback_status 为 matched、没挂「定义改过」,match.is_red);
逐天判断只用他说的(ledger.user_verdicts,页面与对话取晚的),正样本日与切法记录同页面;正样本日也算他在对话里对整天
下的正判断(ledger.merge_samples:定格时的账本与定格时的标注,同一天和页面样本取晚的)。

题对到哪一处
------------
一道题牵涉哪几条反馈(covers):分了条的题看他的回答管得到的两边(items 里 role 为 asked、against 的)——引着这条反馈编号
的,或没引编号、股票与日子和它的起止有重叠的;拿来比的(compare)不算。逐天题只牵涉它问的那条,且问的那天落在起止里。别的题
(该不该买的、没分条的旧题)看贴着的图(symbol + date)落不落在起止里。不带图也没分条的题不对到任何一处。
他改过的那一条不再算(Facts.covers):题问的是旧话,新话不能被它拦着、也不能拿它当去处。照这一轮定格时读到的标注算
(同「他的反馈」一个口径),此后他改的归下一轮。要他判的几条全过时的(question_refs.look 的 gone)不算还摆着:定格时
由脚本写结束记录(close_outdated;没分条的题不收走,全过时了、不用再问的由会话用 outdate 结束),这一轮新话才改得进 app、同一次形状上挪出来的日子才会重新判。

这一轮改了哪条反馈
------------------
看账本:定格前存下的 mapping 原样(<R>.mapping-before.yaml)与现在的 mapping 比,会话定的条件(by_session.conditions)
与读法(readings)里变了的(加、删、改,不算只改了时刻),它们 from 里的反馈、lines 里那几行所在的反馈、读法所在的
反馈,就是这一轮改了的(touched)。原因标签不算改:挂了「还没处理」也是什么都没做。app 改了却没记进账本的,检查认不出
它改过——账本里每条条件记 from 是 references/ledger.md 的规矩,这道检查顺带逼着它。

交还前的检查(check;拦下的每项一句业务话,全过才交还)
------------------------------------------------------
先由脚本结束一种题(close_unbought;另一种 outdated 在定格时已经结束):逐天题(questions.DAY_TYPES,问某一天还带不带他说的毛病)没答、那天现在的 app
不再买,写一条 unbought 结束记录,交还时报「N 天这一版不再买」。其余题(该不该买的题也在内)举的图变了的不结束
(见「要做的」)。然后:
1. 每道提过的题都有着落:开轮时还摆着的题(round 文件 backlog.open_questions)和题目录里现有的每道题,要么还摆着
   (没答的照旧在页面上)、要么答了(页面上的作答,或会话在对话里替他记下的 answer <题号>)、要么有结束记录;
   开轮时记着、现在哪儿都找不到的拦;读不出的题文件、结束记录也拦(读不出就等于没摆出来);换图的接替题不在的拦。
2. 他点了「先放着」的题(页面或对话里的 later)进了待办:账本里有一条 question 是这道题的待办。
3. 每条还在买的反馈都有去处:这一轮改了;牵涉它的题还没答(不论题型);有一条管它的待办(feedback 里有它);这一轮
   被挪出去了(毛病记录里这一轮 moved_out 的那一处的键里写着它的编号);或他对它的升级题现在的答法是接受 / 当天
   看不出(账本 escalation <反馈> 为 accept、hindsight)。都没有的拦:摆一道 orphan 题(--items 里引它)。
   只做一件事的一轮(Round.only_round)这一项不查:按设计不碰别的反馈,这一轮也不新加题(spec §1.5、§4.2「只做一件事
   的一轮里按设计不碰的反馈不计数」、D31)。
4. 连着两轮改了还在买(ESCALATE_AFTER,D8)的反馈,要有一道牵涉它的 escalation 题:还摆着没答,或是这一轮摆的。连着
   几轮从这一轮往前数,只数摆了上一道牵涉它的 escalation 题之后定格的轮;每一轮要「这一轮改了它、改完还在买」;
   只做一件事的一轮里没改它的跳过(不算、也不断开,D31);别的没改它的一轮断开。
5. 这一轮的改动挡掉了他的正样本(定格时的正样本,含他在对话里对整天下的正判断;改之前的买点里 matched、现在 unmatched)的,要有一道贴着那张样本
   那天的 collision 题(还摆着,或这一轮摆的)。挡掉它的是会话定的数值上限还是别的新条件,都成题(§4.7、SKILL.md
   「新条件挡掉他的正样本，成一道题」)。
6. 没答的题牵涉的那一处这一轮不改:还摆着没答的题(逐天题除外,hold_exempt)牵涉的反馈,账本里引它的条件或读法在
   这道题摆出之后改了的拦;改完才就后果摆的题不拦(拿掉的照账本 removed 记的时刻比,没记下时刻的当作在那之后)。换过图的照最早那道的摆出时刻比
   (asked_since):另摆一道接替它,不等于他答了。只按账本认:没答的题牵涉的反馈的买点因为别的改动跟着变了,不拦,列进「要做的」。
7. 每处挪出去的进了下一轮要做的事:下一轮开轮按毛病记录里 round 为「<pattern>/<round 名>」(move_out.bug_round)把这一轮
   挪出去的列回来(carried)。记着这一轮的 round 名、写法却不是这个的(只写 round 名、带 .json、带路径)拦:下一轮
   认不出它。别的 pattern 同名的一轮(<另一个 pattern>/<同一个 round 名>)不算。
8. 给了交还那几句的,里面查到内部词(internal_words.py;pattern 名与 app 的 node 名放过)拦:改成他的话再交还;最后一段
   里没有「现在要你做的：」或「现在不用你做什么」(NEXT_ACTION)的也拦:要他做什么埋在前面,他看完还得来问。会话平时每条消息的结尾照 SKILL.md「一轮四步」同样写,没有脚本经手,这里核不到。
9. 上一轮挪出去、这一轮回来的那一处(round 文件 backlog.carried)这一轮有着落(spec §5.1「挪出去变成悄悄丢掉」;那一处的
   键怎么认见 move_out.py):反馈由第 3 项管(还在买就要有去处;这一处不能再挪,挪出去的命令拒第二次);题还在(摆着、
   答了或有结束方式);样本、图:贴着那张图(样本取样本日)有一道还摆着或这一轮摆的题、有一条这一轮写的说明(挪出去的
   旁注不算),图另认账本里那天的逐天判断(他说的或 skill 判的);样本已不在这个 pattern 里的不用再做。都没有的拦:
   照常做,做不了就贴着它摆一道 deferral 题(同一处不挪第三次)。旧写法的自由文字认不出贴在哪,不核。只做一件事的一轮
   不查:按设计不碰,下一轮开轮把它接着列回来。
10. 回来的那一处这一轮又出了毛病(毛病记录里这一轮改成问他的那几条,带 deferral;挪出去的命令拒挪第二次时记下的):
   要有一道贴着它(怎么算贴着见 _about)、还摆着或这一轮摆的 deferral 题。会话绕过去照常做的(没挪、不带 deferral)
   不要题。
11. 挪出去的那条反馈这一轮没改:账本里引它的条件或读法这一轮变了的拦(挪出去的那一处不交给他,也就不为它改 app)。
12. 同一次形状上这一版新挪出来、他没评过的买点日,这一轮都判过或摆了题(spec §3.4「每轮都判这一版新挪出的日子，不延到
   下一轮」):还有 skill 没判、也没摆逐天题的日子(skill_days.to_judge)的反馈拦,照 references/agents.md「逐天判读」
   用 days.py 判。防:这些日子一天都没判时,反馈的状态是还没评、不算还在买,第 3、4 项管不到它,交还那几句的分方向
   计数也只列 skill 判过的反馈——他标的毛病在挪出来的日子上还在不在,就悄悄没人看了。有一道牵涉它的没答的题
   (如判读交回「问读法」后出的读法题)、这一轮挪出去了的不拦;只做一件事的一轮不查(按设计不碰别的反馈)。

挪出去的那一处(毛病记录里这一轮挪出去的那几处,键怎么认见 move_out.py),检查对它的判断照 spec §5.1 先放下:第 2 项
那道题不要待办,第 5 项那张样本或那张图不要 collision 题,第 3 项把它算成去处。第 4、6 项只在那条反馈这一轮改过时才拦,
挪出去的改不得(第 11 项),不必另放;第 1 项那道题不见了挪不出去(挪出去要那道题在)。其余照查。

要做的(不拦,会话照着做或在交还时说):
- 题举的图这一版变了(还摆着没答、不是逐天题、不是这一轮记完账才摆的,贴着的那天或引的某一条改之前买、现在不买,或反过来):换成看得出差别的图另摆一道、
  写 replaced(该不该买的题:同一次形状挪到别的那天买的,换成那天);处处看不出差别的,照旧那张图另摆一道并在题干
  注明「这一版这里已不买，你这句以后碰到时按哪种」,同样写 replaced。没标过的买点带不了题干(题面不讲 app 怎么认),
  没挪到别的那天的,题照留。
- 没答的题牵涉的反馈,买点这一版跟着别的改动变了。
- 这一轮到期的待办还在。
- 原因标签和现在的状态对不上(references/ledger.md「原因标签」:还在买的每一条都挂,不买了的拿掉,redefined 除外;
  基准 node 对不上的,认法变了就挂上):还在买却没挂、不买了或还有没评的日子却还挂着、基准 node 对不上却没挂。
  只照列、不拦;有漏挂的,末尾列一行各标签用在哪(mapping.TAG_USE)。

挪出去本身(记毛病、贴旁注、认第二次、提前结束)在 move_out.py;这里只核交还时它的着落与数。

交还那几句里归这里的数(numbers):还剩几道题没答、其中牵涉几条反馈(几处等答了再改);这一版不再买、题自然没了的
几天;这一轮做了哪几条待办(开轮时在、现在没了的);会话定的数值上限新加或改了的(条件带门槛、门槛不是由样本定的、
不读定义里的句子:skill 自己定的数,spec §4.7);这一轮挪出去几处;skill 判的逐天分方向的天数与哪几天(path2_web/
annotation/skill_days.py 的 count:这一版还在买、他没亲口改过的,分还带 / 不带,这一轮判的、他改过判的另标)。检查全过、给了交还那几句时,存成
<R 去掉 .json>.handback.md(已存过的不覆盖:交还之后发现说错了,在下一条消息里更正);存它之前先存下这一轮的改了几处
(version_diff ① 的条数,round_step.save_changed;比不出上一版的不存),页面后端 GET /progress 读它。

开轮的积压数(opening;spec §4.5、§4.6、D9、D10)
-----------------------------------------------
定格时算好、写进 round 文件的 backlog 键:
    {at: 定格时刻(UTC 到秒), single_task?: 只做一件事的一轮做的那件事(cut 只改切法 / tuning 只调参),
     open_questions: [[题号, 一句标签]…](这时还摆着没答的), outdated?: [[题号, 一句标签, 改前改后]…](他把要他判的几条
     全改了、定格时结束掉的), todos: [待办编号…](这时在的),
     due: [待办编号…](到这一轮该做的,含过期的), overdue: [[待办编号, 过期几轮]…],
     stale?: [[题号, 一句标签, 哪几处]…](题面写着要他判的几条还在买、这一版其实不买的:以前几轮改了 app、题面没跟着换),
     carried: [这一处的键…](上一轮挪出去的,这一轮回来要做;上一轮是只做一件事的一轮或提前结束的一轮时,连同它
               列回来的),
     counts: {open_questions, oldest_question_rounds, todos, oldest_todo_rounds, handback_chars, notes, moved_out,
              stuck_feedback}}
- open_questions / oldest_question_rounds:还摆着没答的题几道(照页面的数法,Q.on_page)、最老一道等了几轮(它摆出之后定格了几轮,含这一轮);
- todos / oldest_todo_rounds:待办几条、最老一条记下之后定格了几轮;
- handback_chars:上一轮交还那几句的字数(上一轮存下的 .handback.md;没有为 null);
- notes:上一轮贴在页面上的说明条数(说明的 round 是上一轮的那几条,后来撤回的也算:交还时它贴着;挪出去的旁注不算,
  它另计在 moved_out 里);说明文件有读不出的、或没有上一轮为 null;
- moved_out:上一轮挪出去几处(毛病记录里上一轮的 moved_out,提前结束记的整轮不算;没有上一轮为 null);
- stuck_feedback:还在买的反馈里,连着两轮以上(这一轮定格时、上一轮定格时都还在买)没改好的条数;只做一件事的
  一轮里没改它的那一轮跳过(D31);只数他写下这条之后定格的轮(按各轮快照截标注看那时有没有它);没有上一轮为 null。
数不了的记 null,不记 0:否则下一轮是一次假的「涨」。旧轮次没有 backlog 键,同样当数不了。
- 连着涨(RISING):这一轮、上一轮、上上一轮的同一个数都数得了,且一轮比一轮多,记一条毛病(tool_bugs 的 counted,
  键「<pattern> 计数 <数名>」,还没修完时不重记)。
- 待办到期:when 是 next 的,到期在它记下之后定格的第一轮;round <R> 的到期在那一轮(那一轮不在各轮里时按名字排进
  去);after <一句话> 的没有机器判得了的到期,每轮开头都列进 due,由会话看那件事做完没有,不算过期(待验证 · 检查)。
  过期两轮(OVERDUE_ROUNDS,D10:到期那轮之后又定格了两轮)还在的记一条毛病(键「<pattern> 待办 <编号>」)。
- 比先后:有 backlog.at 的轮按它比;旧轮只有快照日期,和一个时刻同一天时当作在那之后(往多报的方向)——数等了几轮、
  到期没有都这样取。升级的连着几轮另取(同一天当作在那之前):同一天摆的升级题不该让那一轮又算进来,否则那道题
  刚摆出、检查又要一道。
"""
from __future__ import annotations

import datetime as dt
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Mapping, Optional, Sequence

from path2_web import mapping as mapping_mod
from path2_web.annotation import internal_words
from path2_web.annotation import ledger as L
from path2_web.annotation import match, round_step, skill_days, store, tool_bugs, verbatim
from path2_web.annotation import move_out as MO
from path2_web.annotation import question_refs as QR
from path2_web.annotation import questions as Q
from path2_web.annotation import remarks as RA
from path2_web.annotation.round_checks import round_key
from path2_web.annotation.store import read_annotations

SINGLE_TASKS = ("cut", "tuning")             # 只做一件事的一轮做的那件事:只改切法 / 只调参(定格时记进 backlog.single_task)
ESCALATE_AFTER = 2          # D8:连着几轮改了还在买就问他差在哪(待验证 · 检查)
OVERDUE_ROUNDS = 2          # D10:待办过期几轮记成毛病(待验证 · 检查)
RISING_ROUNDS = 2           # D9:一个数连着几轮涨记成毛病(待验证 · 检查)
STUCK_ROUNDS = 2            # 「连着几轮没改好」算进 stuck_feedback 的轮数(待验证 · 检查)
STANDING = ("accept", "hindsight")           # 他对升级题现在的答法里,算这条反馈有去处的
COUNTS = (("open_questions", "没答的题"), ("oldest_question_rounds", "最老一道没答的题等的轮数"),
          ("todos", "待办"), ("oldest_todo_rounds", "最老一条待办等的轮数"),
          ("handback_chars", "上一轮交还那几句的字数"), ("notes", "页面上贴的说明"),
          ("moved_out", "上一轮挪出去的处数"), ("stuck_feedback", "连着两轮以上没改好的反馈"))
HANDBACK_SUFFIX = MO.HANDBACK_SUFFIX
NEXT_ACTION = round_step.NEXT_ACTION
_FID = re.compile(r"f-[A-Za-z0-9]+-\d+")


def hold_exempt() -> tuple:
    """没答也不拦「那一处这一轮不改」的题型:逐天题(questions.DAY_TYPES)。逐天题问的是某一天还带不带毛病,它牵涉的
    反馈照他答了的别的题改了、那天不再买,题自然结束(spec §4.2 脚本算的那种),不算替他答了这道题。"""
    return Q.DAY_TYPES


class BacklogError(ValueError):
    """读不了要核的东西(round 文件、mapping、账本):消息是给会话看的一句中文。"""


# ───────────────────────── 各轮 ─────────────────────────
@dataclass
class Round:
    """一轮:path 是 round 文件,rnd 是它的内容。"""
    path: Path
    rnd: dict

    @property
    def stem(self) -> str:
        return self.path.stem

    @property
    def backlog(self) -> dict:
        return self.rnd.get("backlog") or {}

    @property
    def at(self) -> str:
        """定格时刻:有 backlog.at 用它(到秒),否则只有快照日期。"""
        return self.backlog.get("at") or (self.rnd.get("snapshot") or {}).get("at") or ""

    @property
    def only_round(self) -> bool:
        """这一轮是只做一件事的一轮:定格时记了 backlog.single_task。"""
        return bool(self.backlog.get("single_task"))


def rounds_until(round_path: Path, pattern: str, current: Optional[dict] = None) -> list[Round]:
    """同一个目录里这个 pattern 的各轮,排到 round_path 为止(含它)。current 给了就用它当 round_path 的内容(定格时
    round 文件还没写下);读不出、不是定格写的 .json 跳过(各轮目录的整洁由开头判断管,这里只数)。"""
    from path2_web.annotation.revision import ROUND_FORMATS
    target = Path(round_path)
    out = []
    folder = target.parent
    for f in folder.glob("*.json") if folder.is_dir() else ():
        if f.name == target.name or round_key(f) > round_key(target):
            continue
        try:
            rnd = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(rnd, dict) and rnd.get("format") in ROUND_FORMATS and rnd.get("pattern") == pattern:
            out.append(Round(f, rnd))
    if current is None:
        try:
            current = json.loads(target.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            raise BacklogError(f"round 文件读不出: {target}({type(e).__name__})") from None
    out.append(Round(target, current))
    return sorted(out, key=lambda r: round_key(r.path))


def _moment(at: str) -> tuple[dt.datetime, bool]:
    """时刻 → (UTC 时刻, 是否到秒)。只到天的取那天 0 点;空的当最早。"""
    if not at:
        return dt.datetime.min.replace(tzinfo=dt.timezone.utc), False
    if len(at) == 10:
        return dt.datetime.fromisoformat(at).replace(tzinfo=dt.timezone.utc), False
    return dt.datetime.fromisoformat(at.replace("Z", "+00:00")), True


def frozen_after(r: Round, at: str, *, same_day_after: bool) -> bool:
    """这一轮是不是在时刻 at 之后定格的。两边都到秒时直接比;有一边只到天时比日子,同一天按 same_day_after 取
    (模块说明「比先后」)。"""
    a, a_full = _moment(r.at)
    b, b_full = _moment(at)
    if a_full and b_full:
        return a > b
    if a.date() != b.date():
        return a.date() > b.date()
    return same_day_after


def _earlier(a: str, b: str) -> bool:
    """时刻 a 是不是早于 b;有一边只到天时比日子,同一天不算早(往多报的方向:当作在那之后)。"""
    x, x_full = _moment(a)
    y, y_full = _moment(b)
    return x < y if x_full and y_full else x.date() < y.date()


def rounds_since(rounds: Sequence[Round], at: str) -> int:
    """时刻 at 之后定格了几轮(同一天当作在那之后)。"""
    return sum(frozen_after(r, at, same_day_after=True) for r in rounds)


# ───────────────────────── 账本:这一轮改了哪条反馈 ─────────────────────────
def _cited(cond: Optional[Mapping]) -> set:
    """一条条件引到的反馈:from 里的、lines 里那几行所在的。"""
    if not cond:
        return set()
    out = {x for x in cond.get("from") or () if _FID.fullmatch(x)}
    out |= {x.split("/")[0] for x in cond.get("lines") or () if _FID.fullmatch(x.split("/")[0])}
    return out


def _bare(v: Optional[Mapping]) -> Optional[dict]:
    """比较用:去掉时刻。"""
    return None if v is None else {k: x for k, x in v.items() if k != "at"}


@dataclass(frozen=True)
class Touch:
    """这一轮改了一条反馈的一处:what 是条件的 where 或读法的键,at 是改的时刻(拿掉的取账本 removed 里记的;没记下的
    为 None:手改的、node 改名的、账本还不记它时拿掉的)。"""
    what: str
    at: Optional[str]


def touched(before: Optional[L.Ledger], after: L.Ledger) -> dict:
    """两份账本之间会话定的条件、读法变了的,按反馈分:{反馈编号: [Touch…]}(模块说明「这一轮改了哪条反馈」)。
    before 为 None(没存定格前的 mapping)时当作空账本。"""
    out: dict = {}
    b = before.by_session if before is not None else {}
    a = after.by_session
    gone = a.get("removed") or {}
    for key in ("conditions", "readings"):
        old, new = b.get(key) or {}, a.get(key) or {}
        for k in sorted(set(old) | set(new)):
            o, n = old.get(k), new.get(k)
            if _bare(o) == _bare(n):
                continue
            fids = (_cited(o) | _cited(n)) if key == "conditions" else {k.split("/")[0]}
            for f in sorted(fids):
                out.setdefault(f, []).append(Touch(k, gone.get(k) if n is None else n.get("at")))
    return out


def _ledger_at(path: Path) -> Optional[L.Ledger]:
    """读一份 mapping 原样里的账本;文件不在为 None,读不出 → BacklogError。"""
    if not Path(path).is_file():
        return None
    try:
        return L.load(path)
    except L.LedgerError as e:
        raise BacklogError(f"{Path(path).name} 的账本读不出:{e}") from None


def _before_of(r: Round) -> Optional[L.Ledger]:
    """一轮定格前的账本(它的 mapping 原样),没存为 None。定格时还没有 app 的一轮那时没有账本,也就没有原样可存:按空账本
    算——第一版 app 建好后记下的都是这一轮新加的。"""
    if r.rnd.get("app_id") is None:
        return L.read_session(None)
    return _ledger_at(L.before_path(r.path))


# ───────────────────────── 读齐 ─────────────────────────
@dataclass
class Facts:
    """交还前的检查与开轮的数要读的全部东西(gather 读齐)。"""
    pattern: str
    round_path: Path
    rounds_dir: Path
    rounds: list                 # 排到这一轮为止的各轮(Round)
    ledger: L.Ledger             # 现在的账本
    before: Optional[L.Ledger]   # 这一轮定格前的账本
    values: dict                 # 每处现在的值(账本 + 页面,取晚的)
    feedback: dict               # 他的反馈 {编号: 反馈},定格时的,不含不再作数的
    samples: dict                # 这个 pattern 的样本 {编号: 样本},定格时的
    pos: dict                    # {股票: {正样本日: 编号}}
    cuts: dict                   # 切法记录(match.pattern_cuts)
    old_buys: dict               # {股票: AppBuys}:这一轮改之前(round 文件)
    new_buys: dict               # {股票: AppBuys}:现在的 app(定格时为 None)
    reading: Q.Reading
    bugs: tool_bugs.Reading
    machine: str
    history: dict                # 标注到现在的历次修改(store.record_history):页面照它把题收走
    frozen_history: dict         # 定格时有的那些修改:这一轮照它看题引的标注改没改过
    cfg: dict                    # 读标注用的配置(各轮定格时有哪些反馈,按那一轮的快照截)
    _memo: dict = field(default_factory=dict, repr=False)

    @property
    def stem(self) -> str:
        return self.round_path.stem

    def buys_at(self, k: int) -> dict:
        """第 k 轮(rounds 的下标)定格时的买点(round 文件里的),读一次记住。"""
        key = ("buys", k)
        if key not in self._memo:
            self._memo[key] = _buys_of(self.rounds[k].rnd)
        return self._memo[key]

    def before_at(self, k: int) -> Optional[L.Ledger]:
        """第 k 轮定格前的账本(它的 mapping 原样;没存为 None;这一轮就是 before:定格时 mapping 还没存成原样),读一次
        记住。"""
        if k == len(self.rounds) - 1:
            return self.before
        key = ("before", k)
        if key not in self._memo:
            self._memo[key] = _before_of(self.rounds[k])
        return self._memo[key]

    def touched_in(self, k: int) -> Optional[dict]:
        """第 k 轮改了哪些反馈(第 k 轮与第 k+1 轮定格前的账本之差;最后一轮比现在的账本);两头有一份没存为 None。"""
        key = ("touched", k)
        if key not in self._memo:
            before = self.before_at(k)
            after = self.ledger if k + 1 >= len(self.rounds) else self.before_at(k + 1)
            self._memo[key] = None if before is None or after is None else touched(before, after)
        return self._memo[key]

    def feedback_ids_at(self, k: int) -> set:
        """第 k 轮定格时已有的反馈编号(按那一轮快照的 seen 截标注;round 文件没有快照为空),读一次记住。"""
        key = ("feedback", k)
        if key not in self._memo:
            from path2_web.annotation import revision
            seen = (self.rounds[k].rnd.get("snapshot") or {}).get("seen")
            state = read_annotations(self.cfg, as_of=seen)["state"] if seen else None
            self._memo[key] = set() if state is None else set(revision._pattern_objects(state, self.pattern)[1])
        return self._memo[key]

    @property
    def tags(self) -> dict:
        """现在作数的原因标签(redefined 跟着 counts 现在的值,ledger.tags_now)。"""
        return L.tags_now(self.ledger.session, self.values)

    @property
    def verdicts(self) -> dict:
        return L.user_verdicts(self.values)

    def answer(self, qid: str) -> Optional[L.Value]:
        """这道题现在的作答:页面上的,或会话在对话里替他记下的 answer <题号>。逐天题另认他对那一天说的(days <反馈>
        <日期>:页面上答的、改判的,对话里记下的):他亲口判过那一天,这道题就答过了。"""
        q = next((x for x in self.every_question if x["id"] == qid), None)
        return L.answer_of(self.values, q if q is not None else {"id": qid})

    def look(self, q: Mapping) -> dict:
        """题 q 引的几条照这一轮定格时的标注过没过时(question_refs.look),算一次记住。"""
        key = ("look", q["id"])
        if key not in self._memo:
            self._memo[key] = QR.look(q, self.frozen_history)
        return self._memo[key]

    def covers(self, fid: str, q: Mapping, *, ever: bool = False) -> bool:
        """题 q 牵涉反馈 fid(模块说明「题对到哪一处」),他改过的那一条不算;ever 为真时改过的也算。"""
        old = () if ever or not QR.is_split(q) else [i for i, x in enumerate(self.look(q)["items"]) if x["outdated"]]
        return covers(fid, self.feedback[fid], q, skip=old)

    @property
    def live(self) -> list:
        """还摆着没答的题:没答、也没因为他改了标注而整道作废。"""
        return [q for q in self.reading.questions if self.answer(q["id"]) is None and not self.look(q)["gone"]]

    @property
    def every_question(self) -> list:
        """提过的每道题:还摆着的,加上已结束的。"""
        return self.reading.questions + [q for q, _e in self.reading.ended]

    def asked_since(self, fid: str, q: Mapping) -> str:
        """题 q 就反馈 fid 问他,是从什么时候问起的:q 接替的那一串题(换图)里牵涉 fid 的,取最早一道的摆出时刻。"""
        return min([q["created"]] + [self.asked_since(fid, old) for old, e in self.reading.ended
                                     if e["kind"] == Q.REPLACED and e["by"] == q["id"] and self.covers(fid, old)])

    @property
    def todos(self) -> list:
        """现在的待办。"""
        return list(self.ledger.user.get("todos") or ())


def _buys_of(rnd: Mapping) -> dict:
    from path2_web.app_run import AppBuys
    return {s: AppBuys.from_dict(d) for s, d in (rnd.get("buys") or {}).items()}


def gather(pattern: str, round_path, *, cfg: Optional[dict] = None, registry=None, mapping_file=None,
           current: Optional[dict] = None, run_app: bool = True) -> Facts:
    """读齐一轮的东西。round_path 是这一轮的 round 文件(定格时还没写下,内容由 current 给);mapping_file 缺省是
    这个 pattern 的 app 的 mapping;run_app 为真时用现在的 app 把要看的股票重跑一遍(交还时),否则不跑(定格时)。"""
    from path2_web.annotation import revision
    from path2_web.config import load_config, machine_name
    cfg = load_config() if cfg is None else cfg
    registry = revision._registry() if registry is None else registry
    R = Path(round_path)
    rounds = rounds_until(R, pattern, current)
    rnd = rounds[-1].rnd
    found = revision._find_mapping(pattern, registry)
    if found is None:
        raise BacklogError(f"没有哪个已注册 app 的 mapping 写了 pattern {pattern}:这一轮还没有 app,没有可核的")
    m, mod = found
    mapping_file = Path(mapping_file) if mapping_file is not None else mapping_mod.mapping_path(mod)
    ledger = _ledger_at(mapping_file)
    if ledger is None:
        raise BacklogError(f"mapping 文件不在: {mapping_file}")
    before = _before_of(rounds[-1]) if current is None else ledger
    now_read = read_annotations(cfg)
    values = L.now(ledger.session, L.page_values(now_read, pattern))
    frozen = read_annotations(cfg, as_of=rnd["snapshot"]["seen"])
    state = frozen["state"]
    samples, fbs = revision._pattern_objects(state, pattern)
    samples = L.merge_samples(samples, (before or ledger).session, frozen, pattern)   # 对话里的整天判断同样算
    feedback = {i: fb for i, fb in fbs.items() if store.own_feedback(fb)
                and getattr(values.get(f"counts {i}"), "value", None) != "no"}
    old_buys = _buys_of(rnd)
    reading = Q.read(R.parent.parent, pattern)
    new_buys = None
    if run_app:
        symbols = set(old_buys) | {fb["symbol"] for fb in feedback.values()} | {s["symbol"] for s in samples.values()} \
            | {s for q in reading.questions for s in Q.symbols_of(q)}
        try:
            revision._require_reference(m)
        except ValueError as e:                  # mapping 没写基准 node:判不了,照可预期的错报(check.py 印「读不出」)
            raise BacklogError(str(e)) from None
        new_buys, _missing = revision._run_all(mod, cfg, symbols, m["reference"])
    return Facts(pattern=pattern, round_path=R, rounds_dir=R.parent.parent, rounds=rounds, ledger=ledger,
                 before=before, values=values, feedback=feedback, samples=samples,
                 pos=revision._pos_samples(samples), cuts=match.pattern_cuts(state, pattern), old_buys=old_buys,
                 new_buys=new_buys, reading=reading, bugs=tool_bugs.read(R.parent.parent),
                 machine=machine_name(cfg), history=store.record_history(cfg),
                 frozen_history=store.record_history(cfg, as_of=rnd["snapshot"]["seen"]), cfg=cfg)


def _status(f: Facts, fb: Mapping, buys: Optional[Mapping]) -> Optional[str]:
    """这条反馈在这组买点下的状态(match.feedback_status 的值);这只股票没跑出买点为 None。"""
    b = (buys or {}).get(fb["symbol"])
    if b is None:
        return None
    return match.feedback_status(fb, b, f.verdicts.get(fb["id"]), pos_days=f.pos.get(fb["symbol"]),
                                 cuts=f.cuts.get(fb["symbol"]))


def _red(f: Facts, fb: Mapping, buys: Optional[Mapping]) -> Optional[bool]:
    """这条反馈在这组买点下还在买(朱红)没有;这只股票没跑出买点为 None。"""
    st = _status(f, fb, buys)
    return None if st is None else match.is_red(st, f.tags.get(fb["id"]))


def covers(fid: str, fb: Mapping, q: Mapping, *, skip: Sequence[int] = ()) -> bool:
    """题 q 牵涉反馈 fid(fb 是它:股票与起止),照模块说明「题对到哪一处」;skip 是不看的那几条(items 里第几条,从 0 数)。"""
    if "items" in q:
        return any(x.get("ref") == fid if "ref" in x else
                   x["symbol"] == fb["symbol"] and x["start"] <= fb["end"] and fb["start"] <= x["end"]
                   for i, x in enumerate(q["items"]) if x["role"] in Q.JUDGED and i not in skip)
    if q["type"] == Q.DAY and (q["feedback"] != fid or 0 in skip):
        return False
    return "symbol" in q and fb["symbol"] == q["symbol"] and fb["start"] <= q["date"] <= fb["end"]


def _on(q: Mapping, chart: Optional[tuple[str, str]], roles: Sequence[str] = Q.JUDGED) -> bool:
    """题 q 贴着 (股票, 日期) 这张图,或分了条的题里有一条(roles 里的)就是那一天。"""
    return chart is not None and ((q.get("symbol"), q.get("date")) == tuple(chart) or any(
        (x["symbol"], x["start"], x["end"]) == (*chart, chart[1]) for x in q.get("items") or () if x["role"] in roles))


def _label(q: Mapping) -> str:
    """题的一句标签:贴着图的写股票与日期,不带图的写关于哪件事。"""
    where = f"{q['symbol']} {q['date']}" if "symbol" in q else (q.get("topic") or q.get("text") or "")
    return f"{where}（{q['type']}）"


def _fb_label(fb: Mapping) -> str:
    span = fb["start"] if fb["start"] == fb["end"] else f"{fb['start']}～{fb['end']}"
    note = " ".join((fb.get("note") or "").split())
    return f"{fb['symbol']} {span}" + (f"「{note[:16]}{'…' if len(note) > 16 else ''}」" if note else "")




# ───────────────────────── 题的结束:脚本算的、他的话盖掉的、换图 ─────────────────────────
def close_unbought(f: Facts) -> list[tuple[str, str, str]]:
    """逐天题(DAY_TYPES)没答、那天现在的 app 不再买的,写 unbought 结束记录。返回 [(题号, 股票, 日期)]。
    这只股票没跑出买点的不动。"""
    out = []
    for q in f.reading.questions:
        if q["type"] not in Q.DAY_TYPES or f.answer(q["id"]) is not None:
            continue
        b = (f.new_buys or {}).get(q["symbol"])
        if b is None or q["date"] in b.buy_days:
            continue
        Q.end_question(f.rounds_dir, f.pattern, q["id"], Q.UNBOUGHT,
                       {"symbol": q["symbol"], "date": q["date"], "round": f.stem}, machine=f.machine)
        out.append((q["id"], q["symbol"], q["date"]))
    if out:
        f.reading = Q.read(f.rounds_dir, f.pattern)
    return out


def close_outdated(round_path, backlog: Mapping, *, machine: str) -> None:
    """定格写下 round 文件之后,给收走的题(问的事不在了,round 文件 backlog.outdated)写 outdated 结束记录。"""
    R = Path(round_path)
    qids = {row[0] for row in backlog.get("outdated") or ()}
    for q in Q.read(R.parent.parent, R.parent.name).questions if qids else ():
        if q["id"] in qids:
            refs = [x["ref"] for x in q.get("items") or () if x["role"] in Q.JUDGED and "ref" in x] or [q["feedback"]]
            Q.end_question(R.parent.parent, q["pattern"], q["id"], Q.OUTDATED, {"refs": refs, "round": R.stem}, machine=machine)


# check: verdict
def outdate(rounds_dir: Path, pattern: str, qid: str, *, machine: str, cfg: Optional[dict] = None,
            rnd: Optional[str] = None) -> dict:
    """没分条的旧题、该不该买的题引的标注他全改过、不用再问了:会话要结束它时写 outdated 结束记录(分了条的定格时脚本自己写)。
    还有一条没改的、认不出引了哪条的 → Q.Refused。"""
    q = next((x for x in Q.read(rounds_dir, pattern).questions if x["id"] == qid), None)
    asked = [x for x in (QR.look(q, store.record_history(cfg))["items"] if q else ()) if x["role"] == Q.ASKED]
    left = [QR.where(x) for x in asked if not x["outdated"]]
    if q is not None and (left or not asked):
        raise Q.Refused([f"题 {qid} 引的 {'、'.join(left)} 他没改过,还在问" if left else f"题 {qid} 认不出引了他哪条标注"])
    return Q.end_question(rounds_dir, pattern, qid, Q.OUTDATED,
                          {"refs": [x["ref"] for x in asked], **({"round": rnd} if rnd else {})}, machine=machine)


# check: verdict
def supersede(rounds_dir: Path, pattern: str, qid: str, quote: str, said: str, *, machine: str,
              transcripts: Sequence[Path] = (), record: Optional[str] = None, cfg: Optional[dict] = None,
              rnd: Optional[str] = None) -> dict:
    """他后来的话盖掉了这道题问的那句:写 superseded 结束记录。原话要逐字找得到——transcripts 给了在对话记录里他打的字
    里找(verbatim.check_quote),record 给了在标注里那条记录(反馈、样本、框、pattern、特征)现在的文字里找(两边去掉
    空白再比)。找不到 → Q.Refused。盖不盖照 spec §2.4 由会话判;这里只管依据在不在。"""
    if bool(transcripts) == (record is not None):
        raise Q.Refused(["原话在哪:对话记录(--transcript)与标注里的记录(--record)恰好给一种"])
    fields: dict = {"quote": quote, "said": said}
    if rnd is not None:
        fields["round"] = rnd
    if transcripts:
        c = verbatim.check_quote([Path(t) for t in transcripts], quote)
        if not c.found:
            raise Q.Refused([f"「{tool_bugs.clip(quote)}」{c.problem}"])
        fields["locations"] = [loc.to_dict() for loc in c.locations]
    else:
        text = _record_text(read_annotations(cfg)["state"], record)
        if text is None:
            raise Q.Refused([f"标注里没有记录 {record}"])
        q = verbatim.squeeze(quote)
        if len(q) < verbatim.MIN_CHARS or q not in verbatim.squeeze(text):
            raise Q.Refused([f"「{tool_bugs.clip(quote)}」在 {record} 现在的文字里逐字找不到(或太短)"])
        fields["record"] = record
    return Q.end_question(rounds_dir, pattern, qid, Q.SUPERSEDED, fields, machine=machine)


def _record_text(state: Mapping, rid: str) -> Optional[str]:
    """标注里一条记录现在的文字(store.text_marks):反馈、样本按编号,框按编号,pattern 按名字,特征按编号(定义)。"""
    for c in state.get("charts", []):
        for kind, key in (("feedback", "feedback"), ("sample", "samples"), ("box", "boxes")):
            for v in c.get(key) or ():
                if v.get("id") == rid:
                    return store.text_marks(kind, v)["text"]
    for p in state.get("patterns", []):
        if p.get("name") == rid:
            return store.text_marks("pattern", p)["text"]
    for w in state.get("features", []):
        if w.get("id") == rid:
            return w.get("definition") or ""
    return None


def replace(rounds_dir: Path, pattern: str, qid: str, by: str, *, machine: str, rnd: Optional[str] = None) -> dict:
    """换图:qid 由另摆好的 by 接替,写 replaced 结束记录。"""
    fields: dict = {"by": by}
    if rnd is not None:
        fields["round"] = rnd
    return Q.end_question(rounds_dir, pattern, qid, Q.REPLACED, fields, machine=machine)


# check: verdict
def settle(rounds_dir: Path, pattern: str, qid: str, on: str, *, machine: str, cfg: Optional[dict] = None,
           rnd: Optional[str] = None) -> dict:
    """他在撤下的旧题 on 上答了,接替它的 qid 问的也就定下了:写 settled 结束记录。定没定下由会话判;这里只管 qid 真是接替 on
    的那道、他在页面上答过 on、没答过 qid,问某一天的两道问的是同一天(换了日子的,旧答案说不了新的那天)。"""
    from path2_web.config import load_config
    reading = Q.read(rounds_dir, pattern)
    old = next((q for q, _e in reading.ended if q["id"] == on), None)
    new = next((q for q in reading.questions if q["id"] == qid), None)
    if old is None or new is None or Q.successor(reading, on) != qid:
        raise Q.Refused([f"还摆着的 {qid} 不是接替撤下的 {on} 的那道"])
    said = Q.answers(read_annotations(cfg if cfg is not None else load_config()), [old, new])
    if (pattern, on) not in said:
        raise Q.Refused([f"他没在 {on} 上答过"])
    if (pattern, qid) in said:
        raise Q.Refused([f"{qid} 他也答了:照他答的,不用结束"])
    if new["type"] in ("buy", Q.DAY) and new["date"] != old["date"]:
        raise Q.Refused([f"{on} 问的是 {old['date']},{qid} 问的是 {new['date']}:旧答案说不了新的这天,{qid} 照旧摆着"])
    return Q.end_question(rounds_dir, pattern, qid, Q.SETTLED, {"on": on, **({"round": rnd} if rnd else {})}, machine=machine)


# ───────────────────────── 交还前的检查 ─────────────────────────
@dataclass
class Outcome:
    """交还前的检查:problems 拦(每项一句业务话);todo 不拦、要做或要说的;numbers 交还那几句里归这里的数;
    closed 这一次由脚本结束的逐天题 [(题号, 股票, 日期)];saved 存下的交还那几句(没存为 None);changed 随交还那几句
    存下的改了几处(没存为 None:没存交还那几句,或这一轮比不出上一版)。"""
    problems: list = field(default_factory=list)
    todo: list = field(default_factory=list)
    numbers: dict = field(default_factory=dict)
    closed: list = field(default_factory=list)
    saved: Optional[Path] = None
    changed: Optional[int] = None

    @property
    def ok(self) -> bool:
        return not self.problems


# check: verdict
def check(pattern: str, round_path, *, cfg: Optional[dict] = None, registry=None, mapping_file=None,
          handback: Optional[str] = None) -> Outcome:
    """交还前的检查(模块说明各项):先结束这一版不再买那天的逐天题,再核。handback 是交还那几句:全过时存成
    <R>.handback.md(已存过的不覆盖,写进 problems)。"""
    f = gather(pattern, round_path, cfg=cfg, registry=registry, mapping_file=mapping_file)
    out = Outcome(closed=close_unbought(f))
    if f.before is None:
        out.problems.append(f"这一轮定格前的 mapping 原样({L.before_path(f.round_path).name})不在:认不出这一轮改了哪条"
                            "反馈,下面「改了」都当没改算。从另一台机器的同一个目录或 git 里找回定格前那份 mapping.yaml、存成"
                            "这个名字(不拿现在的顶替:这一轮可能已经改过);找不回就停下告诉用户,由他定")
    touches = f.touched_in(len(f.rounds) - 1) or {}
    still = {i: fb for i, fb in f.feedback.items() if _red(f, fb, f.new_buys)}
    live = f.live
    moved = set(MO.places_moved(f.bugs, f.pattern, f.stem))
    out.problems += _question_problems(f)
    out.problems += _later_problems(f, moved)
    if not f.rounds[-1].only_round:
        out.problems += _orphan_problems(f, still, touches, live)
    out.problems += _escalation_problems(f, still, touches)
    if not f.rounds[-1].only_round:
        out.problems += _unjudged_problems(f, live, moved)
    out.problems += _collision_problems(f, moved)
    out.problems += _moved_out_problems(f)
    if not f.rounds[-1].only_round:
        out.problems += _carried_problems(f)
    out.problems += _second_time_problems(f)
    out.problems += _moved_but_changed(f, moved, touches)
    holds, side = _hold(f, live, touches)
    out.problems += holds
    out.todo += _chart_changes(f, live, touches) + side + _due_left(f) + _tag_mismatch(f)
    out.numbers = _numbers(f, live, out.closed)
    if handback is not None:
        out.problems += _words_problems(f, handback)
    if handback is not None and out.ok:
        target = f.round_path.with_name(f.stem + HANDBACK_SUFFIX)
        if target.exists():
            out.problems.append(f"交还那几句已经存过({target.name}):交还之后发现说错了,在下一条消息里告诉他更正了什么,"
                                "不改记录")
        else:
            out.changed = _save_changed(f, registry)
            target.write_text(handback.rstrip("\n") + "\n", encoding="utf-8")
            out.saved = target
    return out


def _save_changed(f: Facts, registry) -> Optional[int]:
    """随交还那几句存下这一轮的改了几处(path2_web/annotation/round_step.py「改了几处」):version_diff ① 的条数
    (feedback_changes),和会话照 version_diff.py 说进交还那几句的是同一个数,页面后端 GET /progress 读它、不另算。先于交还
    那几句存:交还记录在,这份就已经存了(比得出时)。比不出上一版的(定格时还没有 app 等,compare 报 ValueError)
    不存、返回 None,不拦交还。按注册的 app 的 mapping 算(同 version_diff.py;试跑另给的 mapping_file 不用)。"""
    from path2_web.annotation import version_diff      # 推迟导入:同 gather 引 revision
    try:
        d = version_diff.compare(f.pattern, f.round_path, cfg=f.cfg, registry=registry)
    except ValueError:
        return None
    n = len(version_diff.feedback_changes(d))
    round_step.save_changed(f.round_path, n, machine=f.machine)
    return n


# check: form
def _words_problems(f: Facts, handback: str) -> list[str]:
    """第 8 项:交还那几句里没有内部词(pattern 名与这一版 app 的 node 名放过),最后一段写着要他做什么。"""
    nodes = sorted({n for b in (f.new_buys or {}).values() if b is not None for n in b.node_names})
    words = internal_words.find(handback, (f.pattern, *nodes))
    out = [f"交还那几句里{internal_words.describe(words)}"] if words else []
    if not any(w in re.split(r"\n\s*\n", handback.strip())[-1] for w in NEXT_ACTION):
        out.append(f"交还那几句的最后一段没写要他做什么:结尾单独一段,写「{'」或「'.join(NEXT_ACTION)}」")
    return out


# check: verdict
def _question_problems(f: Facts) -> list[str]:
    """第 1 项:每道提过的题都有着落。"""
    out = [f"题目录里有读不出的文件 {where}（{why}）:读不出就等于没摆出来,修好它" for where, why in f.reading.unreadable]
    known = {q["id"] for q in f.every_question}
    for qid, label in f.rounds[-1].backlog.get("open_questions") or ():
        if qid not in known:
            out.append(f"题 {qid}（{label}）开轮时还摆着,现在既不在页面上、也没有结束方式:照原样重摆,或照它真正的结束"
                       "方式记下")
    for q, e in f.reading.ended:
        if e["kind"] == Q.REPLACED and e["by"] not in known:
            out.append(f"题 {q['id']}（{_label(q)}）写了由 {e['by']} 接替,接替的题不在:先把接替的题摆好")
    return out


# check: verdict
def _later_problems(f: Facts, moved: set) -> list[str]:
    """第 2 项:点了「先放着」的题进了待办(挪出去的那道不拦)。页面上一起答的几天逐天题记一条就够,合成一行报。"""
    linked = {t.get("question") for t in f.todos}
    together: dict[tuple, list] = {}
    for q in f.every_question:
        if (v := f.answer(q["id"])) is not None and v.value == "later":
            together.setdefault((Q.page_key(q), v.at, v.quote), []).append(q)
    out = []
    for qs in together.values():
        left = [q for q in qs if q["id"] not in moved]
        if not left or any(q["id"] in linked for q in qs):
            continue
        days = "、".join(q["date"] for q in left) if len(left) > 1 else ""
        out.append(f"题 {left[0]['id']}（{_label(left[0])}）" + (f"和同一条反馈的另 {len(left) - 1} 天" if days else "")
                   + f"他{'一起' if days else ''}点了「先放着」,还没进待办:记一条带 --question {left[0]['id']} 的待办"
                   "（原话是他附的那句,没附写「先放着」" + (f";--what 里写全这 {len(left)} 天:{days}" if days else "") + "）")
    return out


# check: verdict
def _moved_out_problems(f: Facts) -> list[str]:
    """第 7 项:这一轮挪出去的,记的轮次是下一轮认得出的写法。"""
    rnd = MO.bug_round(f.pattern, f.stem)
    out = []
    for e in f.bugs.entries:
        r = str(e.get("round") or "")
        names_this = r.rsplit("/", 1)[-1].removesuffix(".json") == f.stem
        other_pattern = re.fullmatch(r"[^/\s]+/" + re.escape(f.stem), r)
        if e["source"] != tool_bugs.MOVED_OUT or r == rnd or not names_this or other_pattern:
            continue
        out.append(f"挪出去的那一处 {e['place']} 记的轮次写成了「{r}」:下一轮开轮认不出、不会把它列回来,用 "
                   f"move_out.py <R> 重挪那一处(它照这一轮的 round 文件记成「{rnd}」)")
    return out


# check: verdict
def _carried_problems(f: Facts) -> list[str]:
    """第 9 项:上一轮挪出去、这一轮回来的那一处这一轮有着落(反馈由第 3 项管)。"""
    out = []
    every = f.every_question
    for place in f.rounds[-1].backlog.get("carried") or ():
        pin = MO.pin_of(place) or {}
        if "question" in pin:
            if not any(q["id"] == pin["question"] for q in every):
                out.append(f"上一轮挪出去的题 {place} 这一轮回来了,却既不在页面上、也没有结束方式:照原样重摆,或照它真正"
                           "的结束方式记下")
            continue
        if "sample" in pin:
            s = f.samples.get(pin["sample"])
            if s is None:
                continue                      # 他删了这张样本、或挪到别的 pattern:这一处没有要做的了
            chart, what = (s["symbol"], s["date"]), f"样本 {place}（{s['symbol']} {s['date']}）"
        elif "symbol" in pin:
            chart, what = (pin["symbol"], pin["date"]), f"图 {place}"
        else:
            continue                          # 反馈(第 3 项管)、旧写法的自由文字
        if _landed(f, pin, chart):
            continue
        out.append(f"上一轮挪出去的{what}这一轮回来了,还没有着落:照常做(摆题、判那天、贴一条说明这一处做了什么);"
                   "做不了的,这一处不能再挪,贴着这张图摆一道 deferral 题问他")
    return out


def _moved_but_changed(f: Facts, moved: set, touches: Mapping) -> list[str]:
    """第 11 项:挪出去的那条反馈这一轮没改(账本里引它的条件、读法都没变)。"""
    return [f"反馈 {fid}（{_fb_label(f.feedback[fid])}）挪出这一轮了,账本里引它的却改了（{'、'.join(t.what for t in ts)}）:"
            "挪出去的那一处这一轮不改,撤回这处改动、照上一版"
            for fid, ts in sorted(touches.items()) if fid in moved and fid in f.feedback]


# check: verdict
def _unjudged_problems(f: Facts, live: Sequence[Mapping], moved: set) -> list[str]:
    """第 12 项:同一次形状上这一版新挪出来、他没评过、skill 也没判、也没摆逐天题的日子(skill_days.to_judge),这一轮
    要判掉;有一道牵涉这条反馈的没答的题、这一轮挪出去了(moved:毛病记录里这一轮挪出去的那几处的键)的不拦。"""
    out = []
    for fid, days in skill_days.to_judge(f).items():
        fb = f.feedback[fid]
        if any(f.covers(fid, q) for q in live) or any(fid in place.split() for place in moved):
            continue
        shown = "、".join(days[:5]) + (f" 等 {len(days)} 天" if len(days) > 5 else "")
        out.append(f"反馈 {fid}（{_fb_label(fb)}）同一次形状上还有 {len(days)} 天这一版在买、他没评过、skill 也没判（{shown}）:"
                   "照 references/agents.md「逐天判读」用 days.py 判,读不出的摆成逐天题")
    return out


# check: verdict
def _second_time_problems(f: Facts) -> list[str]:
    """第 10 项:回来的那一处又出了毛病(这一轮改成问他的那几条,挪出去的命令拒挪第二次时记下的),要有一道贴着它、
    还摆着或这一轮摆的 deferral 题。"""
    out = []
    for place in MO.places_deferred(f.bugs, f.pattern, f.stem):
        if any(q["type"] == "deferral" and _open_or_new(f, q) and _about(f, place, q)
                                       for q in f.every_question):
            continue
        out.append(f"上一轮挪出去的 {place} 这一轮又出了毛病、不再挪:还没有贴着它的 deferral 题,照挪出去的命令打印的那条"
                   "摆上(用业务话问他这一处怎么办)")
    return out


def _about(f: Facts, place: str, q: Mapping) -> bool:
    """题 q 贴着那一处:反馈——贴着它那几天里的一天;图——同一只股票同一天;样本——样本日;题——同那道题贴着的图,
    那道题不带图时 q 也不带图。"""
    pin = MO.pin_of(place) or {}
    if "feedback" in pin:
        return pin["feedback"] in f.feedback and f.covers(pin["feedback"], q)
    if "sample" in pin:
        s = f.samples.get(pin["sample"])
        chart = (s["symbol"], s["date"]) if s else None
    elif "question" in pin:
        asked = next((x for x in f.every_question if x["id"] == pin["question"]), {})
        chart = (asked["symbol"], asked["date"]) if "symbol" in asked else None
    elif "symbol" in pin:
        chart = (pin["symbol"], pin["date"])
    else:
        return False
    return _on(q, chart) if chart else "symbol" not in q


def _landed(f: Facts, pin: Mapping, chart: tuple[str, str]) -> bool:
    """第 9 项的着落:贴着那张图有一道还摆着或这一轮摆的题、有一条这一轮写的说明(挪出去的旁注不算);图另认账本里
    那天的逐天判断(他说的或 skill 判的)。"""
    if any(_on(q, chart) and _open_or_new(f, q) for q in f.every_question):
        return True
    notes = RA.read(f.rounds_dir, f.pattern).remarks
    if any(n["round"] == f.stem and n["kind"] != RA.DEFERRED and RA.same_pin(n, pin) for n in notes):
        return True
    if "symbol" not in pin:
        return False
    fids = {i for i, fb in f.feedback.items() if fb["symbol"] == chart[0]}
    said = any(f"days {i} {chart[1]}" in f.values for i in fids)
    judged = any(chart[1] in ((f.ledger.by_session.get("days") or {}).get(i) or {}) for i in fids)
    return said or judged


def _has_destination(f: Facts, fid: str, touches: Mapping, live: Sequence[Mapping]) -> bool:
    """第 3 项的去处:这一轮改了、牵涉它的题没答、有管它的待办、这一轮挪出去了、他对它的升级题答了接受或当天看不出。"""
    if fid in touches or any(f.covers(fid, q) for q in live):
        return True
    if any(fid in (t.get("feedback") or ()) for t in f.todos):
        return True
    if any(fid in place.split() for place in MO.places_moved(f.bugs, f.pattern, f.stem)):
        return True
    return getattr(f.values.get(f"escalation {fid}"), "value", None) in STANDING


# check: verdict
def _orphan_problems(f: Facts, still: Mapping, touches: Mapping, live: Sequence[Mapping]) -> list[str]:
    """第 3 项:每条还在买的反馈都有去处。"""
    return [f"反馈 {fid}（{_fb_label(fb)}）还在买,这一轮没改(按账本认:改了没记进账本的先补记)、没有牵涉它的没答的题、没有管它的待办、也没挪出去:"
            "摆一道 orphan 题,--items 里引它"
            for fid, fb in sorted(still.items()) if not _has_destination(f, fid, touches, live)]


# check: verdict
def _escalation_problems(f: Facts, still: Mapping, touches: Mapping) -> list[str]:
    """第 4 项:连着两轮改了还在买的,要有一道牵涉它的 escalation 题。"""
    out = []
    for fid, fb in sorted(still.items()):
        asked = [q for q in f.every_question if q["type"] == "escalation" and f.covers(fid, q, ever=True)]
        if any(_open_or_new(f, q) and f.covers(fid, q) for q in asked):
            continue
        latest = max((q["created"] for q in asked), default=None)
        n = escalation_streak(f, fid, touches, since=latest)
        if n >= ESCALATE_AFTER:
            out.append(f"反馈 {fid}（{_fb_label(fb)}）连着 {n} 轮改了还在买:摆一道 escalation 题问他差在哪,--items 里引它"
                       "(挪出去清不掉这一项,只能摆题)")
    return out


def escalation_streak(f: Facts, fid: str, touches_now: Mapping, *, since: Optional[str] = None) -> int:
    """从这一轮往前数,连着几轮「这一轮改了它、改完还在买」(模块说明第 4 项)。since 是上一道牵涉它的 escalation 题
    摆出的时刻:只数那之后定格的轮(同一天当作在那之前)。"""
    fb = f.feedback[fid]
    n = 0
    for k in range(len(f.rounds) - 1, -1, -1):
        r = f.rounds[k]
        if since is not None and not frozen_after(r, since, same_day_after=False):
            break
        if k == len(f.rounds) - 1:
            changed, red = fid in touches_now, _red(f, fb, f.new_buys)
        else:
            changed = fid in (f.touched_in(k) or {})
            red = _red(f, fb, f.buys_at(k + 1))
        if r.only_round and not changed:
            continue
        if not (changed and red):
            break
        n += 1
    return n


def _open_or_new(f: Facts, q: Mapping) -> bool:
    """题还摆着没答,或是这一轮摆的(这一轮定格之后摆的;同一天、旧轮只有日期时当作这一轮摆的)。"""
    live = any(x["id"] == q["id"] for x in f.reading.questions) and f.answer(q["id"]) is None
    return live or not frozen_after(f.rounds[-1], q["created"], same_day_after=False)


# check: verdict
def _collision_problems(f: Facts, moved: set) -> list[str]:
    """第 5 项:这一轮的改动挡掉了他的正样本,要有一道贴着那张样本那天的 collision 题(挪出去的那张样本、那张图不拦)。"""
    out = []
    for sid, s in sorted(f.samples.items()):
        if s.get("judgment") != "pos" or sid in moved or f"{s['symbol']} {s['date']}" in moved:
            continue
        old, new = f.old_buys.get(s["symbol"]), (f.new_buys or {}).get(s["symbol"])
        if old is None or new is None or not _sample_matched(s, old) or _sample_matched(s, new):
            continue
        if not any(q["type"] == "collision" and _on(q, (s["symbol"], s["date"]), Q.ITEM_ROLES) and _open_or_new(f, q)
                   for q in f.every_question):
            out.append(f"这一轮的改动挡掉了他的正样本 {s['symbol']} {s['date']}（改之前买得到、现在买不到）:"
                       "摆一道 collision 题,--items 里引这张样本(对话里说的那天写 chart)")
    return out


def _sample_matched(s: Mapping, b) -> bool:
    return match.sample_match(s["date"], "pos", b.buy_days, b.dates) == "matched"


def _hold(f: Facts, live: Sequence[Mapping], touches: Mapping) -> tuple[list[str], list[str]]:
    """第 6 项:没答的题牵涉的那一处这一轮不改。返回 (拦的, 只列出的:买点跟着别的改动变了的)。"""
    holds, side = [], []
    for q in live:
        if q["type"] in hold_exempt():
            continue
        for fid, fb in sorted(f.feedback.items()):
            if not f.covers(fid, q):
                continue
            since = f.asked_since(fid, q)
            after = [t.what for t in touches.get(fid, ()) if t.at is None or not _earlier(t.at, since)]
            if after:
                holds.append(f"题 {q['id']}（{_label(q)}）还没答,它牵涉的反馈 {fid}（{_fb_label(fb)}）这一轮改了"
                             f"（{'、'.join(after)}）:没答的那一处这一轮不改,照上一版;改动挪到他答了之后")
            elif _days_in(fb, f.old_buys) != _days_in(fb, f.new_buys):
                side.append(f"题 {q['id']}（{_label(q)}）还没答,它牵涉的反馈 {fid}（{_fb_label(fb)}）的买点这一版跟着别的"
                            "改动变了:交还时说一句")
    return holds, side


def _days_in(fb: Mapping, buys: Optional[Mapping]) -> Optional[tuple]:
    b = (buys or {}).get(fb["symbol"])
    return None if b is None else tuple(d for d in b.buy_days if fb["start"] <= d <= fb["end"])


REWRITE = "。新题照样引他那几句原话,题面里写着旧版买不买的(关于哪件事、app 现状、选项)照这一版改写"
_NOW = r"(?:(?!上一版|改之前)[^。；，：,;:])*?"           # 同一句里没说是以前的事
_SAYS_BUYS = {"topic": re.compile(r"^(?!.*(?:上一版|改之前)).*还在买"), "app": re.compile(rf"\{{asked\}}{_NOW}(?:还在|都|又)买")}


def _chart_changes(f: Facts, live: Sequence[Mapping], touches: Mapping) -> list[str]:
    """要做的:题举的图这一版变了(不是问某一天的题)。这一轮的账都记完才摆的,题面照这一版写的,不列。"""
    out = []
    ats = [t.at for ts in touches.values() for t in ts]
    for q in live:
        if q["type"] in Q.DAY_TYPES or "symbol" not in q or (ats and all(at and _earlier(at, q["created"]) for at in ats)):
            continue
        chart = {"symbol": q["symbol"], "start": q["date"], "end": q["date"]}
        diff = []
        for x in [*(q.get("items") or ()), chart]:     # 分了条的逐条比那几天里还买不买(拿来比的也看:题面写着 app 买不买它)
            if x is chart and diff:                    # 贴着的那天:引的一段里别的日子还在买时,只有它看得出变了
                continue
            old, new = (_days_in(x, b) for b in (f.old_buys, f.new_buys))
            if old is not None and new is not None and bool(old) != bool(new):
                diff.append((x, "改之前买、现在不买" if old else "改之前不买、现在买"))
        if not diff:
            continue
        head = f"题 {q['id']}（{_label(q)}）举的图这一版变了（" + "；".join(
            (f"{QR.where(x)} " if "items" in q else "") + was for x, was in diff) + "）:"
        if q.get("unannotated"):          # 没标过的买点带不了题干:题面不讲 app 怎么认、怎么买
            out.append(head + "同一次形状挪到别的那天买的,换成那天另摆一道并写 replaced;没挪到别的那天的,题照留")
            continue
        other = "同一次形状挪到别的那天买的,换成那天" if q["type"] == "buy" else "换成看得出差别的图"
        out.append(head + f"{other}另摆一道并写 replaced;处处看不出差别的,照旧那张图另摆一道、题干注明「这一版这里已不买，"
                   "你这句以后碰到时按哪种」,同样写 replaced" + (REWRITE if "items" in q else ""))
    return out


def _stale(f: Facts, live: Sequence[Mapping]) -> list[tuple]:
    """开轮时:题面写着要他判的几条还在买(关于哪件事、app 现状)、照这一版(old_buys)其实不买的题
    [(题, 不买的那几处)]。上一轮改了 app 却没换掉的题,这一轮前后的买点一样,_chart_changes 认不出。"""
    out = []
    for q in live:
        if not any(p.search(q.get(k) or "") for k, p in _SAYS_BUYS.items()):
            continue
        gone = [x for x in q.get("items") or () if x["role"] == Q.ASKED and _days_in(x, f.old_buys) == ()]
        if gone:
            out.append((q, "、".join(QR.where(x) for x in gone)))
    return out


def _tag_mismatch(f: Facts) -> list[str]:
    """要做的:原因标签和现在的状态对不上的反馈(模块说明「要做的」最后一条);有漏挂的,末尾一行列出各标签用在哪。"""
    out, untagged = [], False
    for fid, fb in sorted(f.feedback.items(), key=lambda x: (x[1]["symbol"], x[1]["start"], x[0])):
        st = _status(f, fb, f.new_buys)
        if st is None:
            continue
        tag, label = f.tags.get(fid), f"反馈 {fid}（{fb['symbol']} {fb['start']}）"
        if st == "matched" and tag is None:
            out.append(f"{label}还在买,没挂原因标签:挂上(ledger.py tag)")
            untagged = True
        elif st in ("unjudged", "unmatched") and tag not in (None, mapping_mod.TAG_REDEFINED):
            now = "同一次形状上还有没评的日子" if st == "unjudged" else "已经不买了"
            out.append(f"{label}{now},却还挂着 `{tag}`:拿掉(ledger.py untag)")
        elif st == "lost" and tag is None:
            out.append(f"{label}基准 node 对不上、没挂原因标签:认法变了、原来的毛病还在的挂上;改好了的交还时说一句")
            untagged = True
    if untagged:
        out.append("原因标签各用在哪:" + ";".join(f"`{t}` {use}" for t, use in mapping_mod.TAG_USE.items()))
    return out


def _due_left(f: Facts) -> list[str]:
    """要做的:开轮时到期的待办还在。只做一件事的一轮只看这件事的,别的照设计留到下一轮。"""
    only = f.rounds[-1].backlog.get("single_task")
    have = {t["id"]: t for t in f.todos if not only or t.get("single_task") == only}
    return [f"待办 {tid}（{have[tid]['what']}）这一轮到期,还在:做掉、变成题,或他改了主意就拿掉"
            for tid in f.rounds[-1].backlog.get("due") or () if tid in have]


def _numbers(f: Facts, live: Sequence[Mapping], closed: Sequence) -> dict:
    """交还那几句里归这里的数(模块说明)。"""
    shown, _gone = QR.waiting(live, f.history)               # 定格以后他又改了、页面上已收走的,不算还等他答
    waiting = sorted({fid for q in shown if q["type"] not in hold_exempt() for fid in f.feedback if f.covers(fid, q)})
    start_todos = f.rounds[-1].backlog.get("todos")
    now_todos = {t["id"]: t for t in f.todos}
    before_todos = {t["id"]: t for t in (f.before.user.get("todos") if f.before else None) or ()}
    done = None if start_todos is None else [
        {"id": tid, "what": before_todos.get(tid, {}).get("what")} for tid in start_todos if tid not in now_todos]
    return {"unanswered": Q.on_page(shown), "waiting_feedback": waiting,
            "unbought_days": [{"question": qid, "symbol": s, "date": d} for qid, s, d in closed],
            "todos_done": done, "caps": session_caps(f.before, f.ledger),
            "moved_out": len(MO.places_moved(f.bugs, f.pattern, f.stem)),
            "skill_days": skill_days.count(f, since=f.rounds[-1].backlog.get("at"))}


def session_caps(before: Optional[L.Ledger], after: L.Ledger) -> list[dict]:
    """会话定的数值上限这一轮新加或改了的:条件带门槛、门槛不是由样本定的(threshold.by 空)、也不读定义里的句子
    (reads 空)——skill 自己定的数。[{where, value, was}],was 是改之前的门槛(新加的为 None)。"""
    def caps(led: Optional[L.Ledger]) -> dict:
        conds = (led.by_session.get("conditions") or {}) if led is not None else {}
        return {w: c["threshold"]["value"] for w, c in conds.items()
                if c.get("threshold") and not c["threshold"].get("by") and not c.get("reads")}
    old, new = caps(before), caps(after)
    return [{"where": w, "value": v, "was": old.get(w)} for w, v in sorted(new.items()) if old.get(w) != v]


# ───────────────────────── 开轮的积压数 ─────────────────────────
def opening(pattern: str, round_path, rnd: Mapping, *, cfg: Optional[dict] = None, registry=None,
            mapping_file=None, single_task: Optional[str] = None, now: Optional[dt.datetime] = None) -> dict:
    """定格时算 round 文件的 backlog 键(模块说明「开轮的积压数」)。rnd 是要写下的 round 文件内容(买点、快照已算好)。"""
    t = (now or dt.datetime.now(dt.timezone.utc)).astimezone(dt.timezone.utc).replace(microsecond=0)
    cur = {**rnd, "backlog": _head(t, single_task)}
    f = gather(pattern, round_path, cfg=cfg, registry=registry, mapping_file=mapping_file, current=cur, run_app=False)
    rounds = f.rounds
    live = f.live
    gone = [q for q in f.reading.questions if f.answer(q["id"]) is None and q not in live]
    stale = _stale(f, live)
    todos = f.todos
    prev = rounds[-2] if len(rounds) > 1 else None
    due, overdue = [], []
    for todo in todos:
        k = due_index(rounds, todo)
        if k is None or todo["when"].startswith("after "):
            due.append(todo["id"])
            continue
        late = len(rounds) - 1 - k
        if late >= 0:
            due.append(todo["id"])
        if late >= OVERDUE_ROUNDS:
            overdue.append([todo["id"], late])
    counts = {
        "open_questions": Q.on_page(live),
        "oldest_question_rounds": max((rounds_since(rounds, q["created"]) for q in live), default=0),
        "todos": len(todos),
        "oldest_todo_rounds": max((rounds_since(rounds, t["at"] or "") for t in todos), default=0),
        "handback_chars": _handback_chars(prev),
        "notes": _notes(f.rounds_dir, pattern, prev),
        "moved_out": None if prev is None else len(MO.places_moved(f.bugs, pattern, prev.stem)),
        "stuck_feedback": _stuck(f) if prev is not None else None,
    }
    return {**cur["backlog"], "open_questions": [[q["id"], _label(q)] for q in live],
            **({"outdated": [[q["id"], _label(q), "；".join(QR.describe(x) for x in f.look(q)["items"] if x["outdated"])]
                             for q in gone]} if gone else {}),
            **({"stale": [[q["id"], _label(q), where] for q, where in stale]} if stale else {}),
            "todos": [x["id"] for x in todos], "due": due, "overdue": overdue,
            "carried": _carried(f, prev), "counts": counts}


def _carried(f: Facts, prev: Optional[Round]) -> list[str]:
    """这一轮回来要做的那几处:上一轮挪出去的;上一轮是只做一件事的一轮、或提前结束的一轮时,连同它开轮时列回来的
    (那一轮按设计不碰、或没做完,不接着列就悄悄丢了)。"""
    if prev is None:
        return []
    out = MO.places_moved(f.bugs, f.pattern, prev.stem)
    if prev.only_round or MO.ended_early(f.bugs, f.pattern, prev.stem):
        out += [p for p in prev.backlog.get("carried") or () if p not in out]
    return out


def due_index(rounds: Sequence[Round], todo: Mapping) -> Optional[int]:
    """待办到期在第几轮(rounds 的下标):next 是它记下之后定格的第一轮;round <R> 是那一轮(不在各轮里时按名字排进去,
    排在最后也算这一轮之后);after 的为 None。还没到为比最后一轮大的下标。"""
    when = todo["when"]
    if when.startswith("after "):
        return None
    if when.startswith("round "):
        name = when[6:]
        key = round_key(Path(name + ".json"))
        return sum(round_key(r.path) < key for r in rounds)
    for k, r in enumerate(rounds):
        if frozen_after(r, todo.get("at") or "", same_day_after=True):
            return k
    return len(rounds)


def _handback_chars(prev: Optional[Round]) -> Optional[int]:
    if prev is None:
        return None
    p = prev.path.with_name(prev.stem + HANDBACK_SUFFIX)
    return len(p.read_text(encoding="utf-8").strip()) if p.is_file() else None


def _notes(rounds_dir: Path, pattern: str, prev: Optional[Round]) -> Optional[int]:
    """上一轮贴在页面上的说明条数(模块说明 notes);数不全(有读不出的说明文件)或没有上一轮为 None。"""
    if prev is None:
        return None
    r = RA.read(rounds_dir, pattern)
    if r.unreadable:
        return None
    return sum(n["round"] == prev.stem and n["kind"] != RA.DEFERRED
               for n in [*r.remarks, *r.expired, *(n for n, _e in r.revoked)])


def _stuck(f: Facts) -> int:
    """还在买的反馈里,连着 STUCK_ROUNDS 轮以上没改好的条数(模块说明 stuck_feedback)。第 k 轮之后还在买 = 第 k+1 轮
    定格时的买点下还在买;第 k 轮定格时他还没写这条的,那一轮谈不上没改好,数到那里为止。"""
    n = 0
    for fid, fb in f.feedback.items():
        streak = 0
        for k in range(len(f.rounds) - 2, -1, -1):
            if fid not in f.feedback_ids_at(k):
                break
            if f.rounds[k].only_round and fid not in (f.touched_in(k) or {}):
                continue
            if not _red(f, fb, f.buys_at(k + 1)):
                break
            streak += 1
        n += streak >= STUCK_ROUNDS
    return n


def record_bugs(pattern: str, round_path, backlog: Mapping, *, machine: str,
                rounds: Optional[Sequence[Round]] = None) -> list[str]:
    """开轮时把连着涨的数、过期的待办记成毛病(tool_bugs.record_counted,写在 round 文件所在的轮次目录)。返回给会话
    看的几句(记了什么、哪件已有没修完的一条)。"""
    R = Path(round_path)
    rounds = list(rounds) if rounds is not None else rounds_until(R, pattern)
    out = []
    rnd = MO.bug_round(pattern, R.stem)
    step = "开轮（定格）"
    last = [r.backlog.get("counts") or {} for r in rounds[-(RISING_ROUNDS + 1):]]
    if len(last) == RISING_ROUNDS + 1:
        names = dict(COUNTS)
        for key, _label_ in COUNTS:
            vals = [c.get(key) for c in last]
            if any(v is None for v in vals) or not all(a < b for a, b in zip(vals, vals[1:])):
                continue
            text = (f"每轮开头数的「{names[key]}」连着 {RISING_ROUNDS} 轮涨:"
                    + " → ".join(f"{v}（{r.stem}）" for v, r in zip(vals, rounds[-(RISING_ROUNDS + 1):])))
            e = tool_bugs.record_counted(R.parent.parent, rnd=rnd, step=step, place=f"{pattern} 计数 {key}",
                                         text=text, machine=machine, category="积压")
            out.append(("记成一条毛病:" if e else "已有没修完的一条:") + text)
    for tid, late in backlog.get("overdue") or ():
        text = f"待办 {tid} 到期之后又定格了 {late} 轮,还没做"
        e = tool_bugs.record_counted(R.parent.parent, rnd=rnd, step=step, place=f"{pattern} 待办 {tid}",
                                     text=text, machine=machine, category="积压")
        out.append(("记成一条毛病:" if e else "已有没修完的一条:") + text)
    return out


def opening_lines(backlog: Mapping, todos: Sequence[Mapping]) -> list[str]:
    """定格之后给会话看的几行:这一轮到期的待办、上一轮挪出去要回来做的、各数。"""
    by_id = {t["id"]: t for t in todos}
    out = []
    if backlog.get("single_task"):
        out.append(f"这一轮只做一件事({backlog['single_task']}):按设计不碰的反馈不要求去处、不算进「连着两轮」")
    if backlog.get("outdated"):
        out.append("要他判的几条他后来全改过的题,结束了,不用等他答。照他改后的做;改的和题问的不相干、还要他定的,照现在的标注"
                   "重摆一道:")
        out += [f"  - {qid}（{label}）{changed}" for qid, label, changed in backlog["outdated"]]
    only = backlog.get("single_task")
    if backlog.get("stale") and not only:
        out.append("题面写着还在买、这一版其实已经不买的题:出题时另摆一道,写 replaced(处处看不出差别的,照旧那张图,问话注明这一版"
                   f"这里已不买){REWRITE}:")
        out += [f"  - {qid}（{label}）{where}" for qid, label, where in backlog["stale"]]
    for tid in backlog.get("due") or ():
        t = by_id.get(tid, {})
        todo = "这一轮开头做掉,或变成答题那一块里的题" if not only else \
            "就是这一轮做的那件事" if t.get("single_task") == only else "不是这一轮的事,留到下一轮"
        out.append(f"到期的待办 {tid}（{t.get('when')}）:{t.get('what')}——{todo}")
    for place in backlog.get("carried") or ():
        out.append(f"上一轮挪出去的一处回来了:{place}——" + ("这一轮不碰,下一轮接着列回来" if only else
                                                         "照常做,做了什么贴一条说明在那一处"))
    c = backlog.get("counts") or {}
    out.append("积压:" + "，".join(f"{label} {'数不了' if c.get(k) is None else c[k]}" for k, label in COUNTS))
    return out


def _head(t: dt.datetime, single_task: Optional[str]) -> dict:
    """backlog 键开头两项:定格时刻(UTC 到秒,同账本的时刻写法)、只做一件事的一轮做的那件事。"""
    return {"at": L.check_at(t.isoformat()), **({"single_task": single_task} if single_task else {})}


def opening_fn(pattern: str, round_path, *, cfg: Optional[dict] = None, registry=None,
               single_task: Optional[str] = None) -> Callable[[dict], dict]:
    """给 revision.start_round 的 backlog 参数:拿着算好买点、快照的 round 文件内容,返回 backlog 键。读不了要数的
    东西(账本、mapping)时不挡定格:backlog 只记时刻、single_task 与 problem(没数成的原因),各数当数不了。"""
    def run(rnd: dict) -> dict:
        now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
        try:
            return opening(pattern, round_path, rnd, cfg=cfg, registry=registry, single_task=single_task, now=now)
        except (BacklogError, L.LedgerError) as e:
            return {**_head(now, single_task), "problem": str(e)}
    return run
