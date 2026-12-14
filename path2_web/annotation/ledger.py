"""会话账本(mapping.yaml 的会话段 session)的写入:annotation-round 的会话写会话段只经本模块,skill 脚本
`ledger.py`、`freeze.py`、`pool_sample.py --answer` 是它的命令行外壳。

为什么要有它
------------
会话段(形状见 path2_web/mapping.py 模块说明「会话段」)由会话在一轮里写好几次:定格时写快照,出逐天题时记逐天
判断,记账时加条件行、挂原因标签,两轮之间记用户的决定。手写会出两种补不回的错:写坏一个字,整份 mapping 读不出
(compare 跟着不能用);写快照时顺手动了已有的条件、标签、逐天判断,这一轮的对照、用户以前的判断被悄悄改掉。
本模块把每次写入做成一个事务:只换被碰的那一小块文本,写后校验,任何一步不过就不落盘,原文件逐字不变。

前提
----
- 文件读得出(yaml 能解析)。读不出时本模块无从下手,由会话手修到读得出(skill 唯一允许手改会话段的情形)。
- 会话段是文件里最后一个顶层键,且写成块状(`session:` 单独一行,子键在下面缩进)。否则拒写,请会话先把它挪到
  末尾。还没有会话段时,写入的那一块连同 `session:` 加在文件末尾。
- 会话段各块、条件各行、标签与逐天判断各条的文本,单独解析出来要和整份文件解析出的一样;对不上(写法奇怪到
  认不出界线)就拒写,不猜。

事务的做法
----------
1. 读原文件,认出会话段各块(snapshot / conditions / tags / verdicts)、条件各行、标签与逐天判断各条在第几行;
2. 只替换这次要动的那几小块:快照块整块换;条件只换被接着写的那几行,或在条件末尾加一行;标签、逐天判断只换、
   加、删那一条反馈的那一行;缺这一块时按 snapshot → conditions → tags → verdicts 的次序插进去。其余文本一个
   字节不动(文件末尾缺换行、又要在末尾加东西时,补一个换行);
3. 写进同一目录的临时文件,读回来校验,三样都满足才 os.replace 换上去:
   - 形状:yaml 读得出,会话段仍是最后一个顶层键,会话段以外的键读出来和写之前相等,会话段形状检查没问题
     (mapping._session_problem);给了 app 模块时再用 mapping._read_one 读临时文件,mapping 的问题和写之前一样
     (写之前已有的问题不拦:定格不拦 mapping 的问题,第 0 步说留到改 app 那一步修),会话段问题为 None;
   - 只动了该动的:和写之前逐行比(difflib),变动只落在这次要动的那几块里;
   - 读出来对:写后的会话段读出来,等于「写之前的会话段 + 这次的改动」——没碰的项和写之前相等,碰了的项是要的值。
   换上去之前再核一次原文件没被别人改过。

条件行 state 的写法
-------------------
一律是「开头词 日期 理由」,整句加半角双引号;接着写时在末尾加「;日期 内容」。开头词只认 HEADS 九个(下表),
理由与接着写的内容由调用方给、日期缺省今天。固定句(下面「固定句」)由本模块的函数生成,会话不手拼。

    开头词            说的是                                                         条件在不在 app 里
    from_definition   照用户定义原文里的话                                            在
    from_choice       用户在题里选的,或在对话里明说同意的(出局核对、切法题、两轮之间的决定实施后都用它)   在
    by_session        会话定的:门槛、为对上正样本改的算法、会话自己对定义的理解;条件出自哪句定义写在理由里   在
    unmeasured        用户同意新加、还没量                                            在
    for_tuning        条件已有,只差门槛                                              在
    declined          用户明说不加                                                    不在
    not_worth         量过,不值得加                                                  不在
    noted             只记了用户的话,不涉及加不加条件                                  不在
    pending           两轮之间用户定下、待下一轮实施                                    不在

一行同时对得上几个词时,取表示当前去向的那个(pending、declined、noted、not_worth、for_tuning、unmeasured 优先),
其余才在三个来源词里挑。开头词只管账本读起来如实:任何检查都不靠它判来源,固定句才是认用户的话的依据。

输入校验(以下情况拒写,原文件不变)
----------------------------------
- 开头词不在 HEADS 之内;被接着写的那一行原来的开头词不在九个之内、又没给新开头词的,也拒写;
- 标签不在 mapping.SESSION_TAGS 六个之内;挂 redefined 而账本和本轮 .plan.md 里都找不到用户同意「不再作数」的记录
  (清单里的回答在挂标签时随同写进账本,见 set_tag;此后只认账本里那一句);
- 理由、原话、改法、补充、拟改、图等文字里有半角双引号(原话里的引号用「」)、换行,或「」不成对(识别固定句时
  成对的「…」里面会遮掉,不成对的会把后面真的固定句一起遮掉);
- 原话以外的自由文字(理由、改法、补充、拟改等)里出现固定句的开头(FIXED_MARKS:「出局核对：用户定为」「两轮之间
  用户定：」「两轮之间用户说」「升级题」「切法题：用户定为」「用户同意不再作数（」「引特征条目（」「读法（会话读出）」
  「出自特征 」「对着切法记录 」「读哪一段：」「node 改名：」「旧反馈换成新写法：」,以及固定标志「按 setback 理解」「用户明说这样就算这次
  失败」):固定句、固定标志只能由专用的子命令(标志由 between、said 的 --setback 和 between
  的 --invalidation)生成。用户原话(--quote)里出现它们照写:识别固定句时跳过原话(见下面「固定句」末尾);
- where 不是标识符写法(node、node.where、node.cut 这类,没点 node 写 none);
- 出局核对、上限题的选择不是 setback / invalidation;去图上标的图里有全角括号;
- 同一天既记还算又记不算:某天已记在另一边,不给 move=True 就拒写(挪是用户改了主意,要明说);
- 条件的 from 不是反馈 / 样本编号(f-机器-n、s-机器-n);标签、逐天判断的键不是反馈编号;
- 写完是 pending 的行 where 是 none(新起的,或接着写时开头词换成 pending 的):清单里按 pending:<where> 认待办行,
  none 分不清是哪一行;
- 新起的条件行(add,以及各子命令的 --new)where 和已有某行重名:以后接着写要靠 where 认行,重名就认不出是哪一行。
  没点 node 的 none 是占位、不是名字,几行都写它不算重名(只拒 where、from 都一样的);
- 要接着写的行按 where、行号(--row,从 1 起;老账本里 where 可能重名)、反馈编号找不到恰好一行(好几行时提示用
  --where 或 --row 指明)。--where none 只认 from 含这几条反馈的 none 行,不回退到别人的 none 行(要接就给 --row);
- 要换掉或删掉的那一行(那一块)带注释(整行注释或行尾注释):换掉会把注释一起丢掉,请会话先挪走。一块、一条末尾的
  注释行不算进它,加行、删行时原样留着。快照那一块是例外:定格、补写快照时整块换掉,里面的注释不保留,也不拦
  (拦了定格就停在半截);
- 出局核对的作答、两轮之间明说算失败的话(between --invalidation)落在 where 为 none 的行上(新起的,或接着写的
  那一行是 none):出局清单按 where 找撑着的话,none 是占位、对不上 app 里的哪一处;
- 引特征条目时:特征按编号或名字找不到、名字不唯一,它的定义不是四段写法,引的条目或口径在现在的定义里没有,
  用法不是 block / require,特征名里有「」或「；」(写进去认不回来);
- 记读法时:这条记录(反馈或样本)不在标注里这个 pattern 的记录之中,它的 note 没有这一行(行号照 plan_marks「note
  的行」,只有空白的行不算),接着写的那一行 from 不含这条记录(新起的行 --from 给了却不含它);
- 切法题时:作答不在 CUT_ANSWERS 与 to:<node>、prevail:<编号> 之内,说的那一头不是 start / end;新起的行 where 不是
  `<node>.cut`(一个 node 一行;接着写老账本里别的行照旧放行);
- 记出自哪个特征时:特征按编号或名字找不到、名字不唯一、名字里有「」或「；」,这个 pattern 的反馈与样本原话里没有
  引用它(认引用照 feature_checks.mention_places:主动引用、自动匹配都算,退出的不算),这一行(新起的看 --from)的 from
  里没有一条记录的原话引用它;给了条目却不是一个特征,条目的核对同引特征条目;
- 记切法记录时:编号写法不对,或不是标注里这个 pattern 的切法记录;
- 记读哪一段时:node 不是标识符写法(不带点),给了 app 模块时不是这个 app 现在的 node;出自的行写法不对、记录不在、
  没有这一行(带 lines 的按 lines 数,旧写法按 note 的换行数),或那条记录不在这一行的 from 里;
- 记 node 改名时:旧名、新名不是标识符写法或一样;给了 app 模块时新名不在 app 里、旧名还在 app 里(那是拆分或另起,
  不是改名)。改回去(A→B 之后又 B→A)照记,renames 按后记的算;

固定句(写进 state;下一块的检查认这些句子,不认开头词。生成见 *_sentence,识别见 decisions)
---------------------------------------------------------------------------------------
句子里的标点按下面原样(全角):
- 出局核对、上限题的作答:`出局核对：用户定为 setback|invalidation[，原话「…」][；<改法>]`(上限题答「就按这个
  上限」记 invalidation,答「改成能回来」记 setback);
- 两轮之间的决定:`两轮之间用户定：「<原话>」[；图：<股票 日期、…>][；按 setback 理解|；用户明说这样就算这次失败]
  [；待下一轮实施][；<补充>]`(「待下一轮实施」只在这一行写完后开头词是 pending 时加;两个固定标志至多一个:
  「按 setback 理解」只由 --setback 生成,用户只说了「以后别买」、没明说这一次从此不买;「用户明说这样就算这次失败」
  只由 --invalidation 生成,用户明说这样就算这次失败。出局清单核对只认带后一个的两轮之间的话撑着回不来的写法);
- 两轮之间对逐天说的话:`两轮之间用户说：「<原话>」；<股票 日期、…> 记还算|不算[；按 setback 理解]`;为「还算」新起
  的 pending 行写 `两轮之间用户说还算：「<原话>」；<股票 日期、…> 记还算；拟改：<…>（会话拟，未经用户同意）
  [；按 setback 理解]`;
- 升级题:`升级题（<组名>）：用户定为接受` / `……用户定为这一类当天看不出` / `……用户定为换个译法` /
  `升级题（<组名>）：用户选去图上标（<股票 日期、…>）`(图里不许有全角括号;组名同摘要「升级」:旧反馈是 issue 名,
  一行一行写的反馈是特征组(特征编号)、共享标识或 <反馈编号>/<行号>;按原子成组的 atom:<原子的字> 不再收;一行的 from
  可能跨几组,答的是哪一组只认句子里写的,识别出的 Decision.ids 就是它;旧写法没有括号,ids 为空);
- 切法题:`切法题：用户定为<作答>[（起点|终点）]；涉及 <股票 日期、…>`。作答是 改切法 / 现在的切法对 / 有意改，照用户
  拨的 / 随手拨的，照原来的认法 / 这几根归 <node> / 这几根是单独的一段 / 以 <编号> 那处为准 / 否认的那段根本不该有 /
  否认的那段并进前一次就对了 / 原话里的日期就是这一块的起止(键见 CUT_ANSWERS 上面的说明);括号里写作答
  说的是哪一头(「差一根无所谓」记现在的切法对并写明是哪一头),不说哪一头的不写。切法题一个 node 一行(`<node>.cut`);
- 出自特征(条件行出自哪个特征;由 feature_sources 认、不进 decisions):`出自特征 <特征编号>「<特征名>」[，<段> <n>
  [ / 口径 <m>]（会话读出|用户定）]`。认编号;名字是写下时的名字,只给人看,特征后来改了名照样留着(按编号仍找得到
  这一行)。后半句写这条条件对着这个特征定义里的哪一条,括号里写谁认的,缺省「会话读出」:只用来找定义里那句话,
  不当归段依据,不记成用户的;
- 对着切法记录(条件或切法题对着哪几份切法记录;由 cut_refs 认):`对着切法记录 <编号>（<node>）[、<编号>（<node>）…]`。
  只记编号,不抄用户拨的日期(用户的陈述留在标注里);node 只给人看;
- 读哪一段(条件读的是哪个 node 的段、从哪几行推出;由 reads 认):`读哪一段：<node>[、<node>…][（出自 <记录编号>/<行号>
  [、…]）]`。会话写条件时自己声明,供核对「从这一行推出的条件读的段在这一行挂的 node 里」;读整个复合事件上字段
  的条件,读的是哪一段只有这句话说得出;
- node 改名(由 renames_in、renames 认):`node 改名：<旧名> → <新名>`。标注里的行首、切法记录和账本里的 where 存的是
  旧名,按它找到新名;
- 用户同意不再作数:`用户同意不再作数（<反馈编号、…>）：「<原话>」`;
- 旧反馈标准化那一批(由 standardizations 认、不进 decisions):`旧反馈换成新写法：批次 <批次文件名去掉 .json>；表 <表文件>
  [；用户答题：「<回答>」]`,记在新起的 noted 行上(where none,from 是这一批换了的记录)。会话认「上一轮以来的变化」
  里这一批、升级的豁免时读它(path2_web/annotation/standardized.py);旧 issue 到新组的对应由这一批写之前、之后的值
  现算,不抄进句子;
- 引特征条目(条件行写明它对的是哪个特征的哪一条,由 cites 认、不进 decisions):
  `引特征条目（会话读出|用户定）：<特征编号>「<特征名>」<段> <n>[ / 口径 <m>]，拿来挡|拿来要求`。括号里写这条条件对
  哪一条是谁认的:缺省「会话读出」(会话照条件的写法认的,不记成用户的),用户在题里答了的才写「用户定」。段是
  都要有 / 有一种就算 / 辅证 / 反证,写法同特征定义(path2_web/annotation/feature_definition.py)里那一条的 part;
  认编号,名字只给人看(改名不影响)。
  「拿来挡」= 这一条成立就不买(如「没派发才买」的 no_dump),「拿来要求」= 这一条成立才买。只在写下时核特征、
  条目在现在的定义里找得到;后来那一条被删了,这句照样留着(四项核对据此找出用到它的条件,见 feature_checks.py)。
- 会话取的读法(四条要求的第 4 条:用户原话有几种读法时取最贴字面的那种,写在那句话旁边,后面的轮次照着读;由
  readings 认、不进 decisions):`读法（会话读出）：<记录编号>/<行号> #<那一行的指纹> 读作：<读法>`(记录是反馈或样本)。行号照
  plan_marks「note 的行」(只有一行的写 1);指纹是记下时那一行字的 plan_marks.line_mark,用户的原话留在标注里、不抄
  进账本,那一行后来改了字,摘要比对指纹就看得出这条读法已经不指原来那句。读法是会话自己的话,取到下一句之前;
  只在写下时核这条反馈、这一行在标注里。一句里不译成条件的半句(「机构吸筹不足」是理由)也这样记,落在 noted 行上。
每句前面紧贴「日期 」(新起一行时在开头词后面,接着写时在「；」后面),识别时连日期一起取出。原话可以连着几段
「…」「…」,识别时一并取出。识别只看原话以外的部分:成对的「…」里面先遮掉再找固定句和标志,所以原话里出现的
固定句、标志(用户的话里本来就可能有「setback」这类词)不会被认成固定句;找不到成对」的「不遮。

旧行兼容:现有账本里的「出局核对：用户定为 setback」「两轮之间用户定：「…」」「两轮之间用户说：「…」」
「升级题：用户定为……」照新句子的写法认得出;只写了「出局核对：」没写「用户定为」、只写「用户定为 invalidation」
没写「出局核对：」、或写成「两轮之间（…）用户提了」的行认不出,按新词表重标时补上固定句。

公开的东西
----------
- 常量:HEADS、IN_APP_HEADS、SESSION_ORDER;异常 LedgerError(ValueError);
- 写入:write_snapshot、add_condition、append_condition、set_tag、remove_tag、record_verdict,以及组合了固定句的
  record_outbound、record_between、record_said、record_escalation、record_cut、record_consent;
  每个都返回一段给会话看的说明(写了什么、落在哪);没有要改的(已经是这个值)时不写文件,说明里写明;
- 定格:freeze_round(调 revision.start_round、存原样、写快照、核对,不过就恢复)、write_round_snapshot(从已有
  round 文件写快照:续跑、还没有 app 那一轮建好 app 之后用);
- 识别:decisions(一行 state 里的全部固定句)、cites(一行里的全部「引特征条目」)、readings(一行里的全部读法)、
  head_of、find_redefined_consent;
- 引特征条目:cite_sentence、record_cite、parse_part、find_feature(要传标注里现在的特征 features,由命令行外壳读好;本模块不读标注);
- 会话取的读法:reading_sentence、record_reading(要传标注里这个 pattern 的反馈与样本 records,同样由命令行外壳读好);
- 行首新写法上的四样:feature_source_sentence、record_feature_source、feature_sources、feature_lines(出自特征;
  feature_lines 给出这个 pattern 原话里引用了各特征的行,要传 read_annotations 的状态与名字历史,写入函数收它算好的
  结果);cut_ref_sentence、record_cut_ref、cut_refs(对着切法记录,要传这个 pattern 的切法记录 cut_records);reads_sentence、record_reads、reads(读哪一段);
  rename_sentence、record_rename、renames_in、renames、current_node(node 改名);
- 旧反馈标准化那一批:standardize_sentence、record_standardize、standardizations_in、standardizations;
- 切法题的作答:CUT_ANSWERS、CUT_TO、CUT_PREVAIL、CUT_ENDS、cut_sentence;
- 抽看的回答:record_pool_answer(写进抽样文件,不在 mapping 里)。
全部写入函数的第一个参数是 mapping 文件路径(显式传,不查注册表);mod 是这个 app 的模块(给了才做 _read_one 那一项
校验,命令行总是给)。
"""
from __future__ import annotations

import contextlib
import copy
import datetime as dt
import difflib
import io
import json
import math
import os
import re
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Mapping, Optional, Sequence

import yaml

from path2_web import mapping as mapping_mod

# ───────────────────────── 词表 ─────────────────────────
HEADS = ("from_definition", "from_choice", "by_session", "unmeasured", "for_tuning",
         "declined", "not_worth", "noted", "pending")
# 条件在 app 里的开头词(改版报告「还没评的日子」只把这几种行算作这条反馈译出的条件)
IN_APP_HEADS = ("from_definition", "from_choice", "by_session", "unmeasured", "for_tuning")
SESSION_ORDER = ("snapshot", "conditions", "tags", "verdicts")
VERDICT_WORDS = {"还算": mapping_mod.VERDICT_UPHELD, "不算": mapping_mod.VERDICT_CLEARED,
                 mapping_mod.VERDICT_UPHELD: mapping_mod.VERDICT_UPHELD,
                 mapping_mod.VERDICT_CLEARED: mapping_mod.VERDICT_CLEARED}
_VERDICT_TEXT = {mapping_mod.VERDICT_UPHELD: "还算", mapping_mod.VERDICT_CLEARED: "不算"}
POOL_ANSWERS = ("yes", "no", "unsure")

_FID = re.compile(r"^f-[^\s,，、:：/]+-\d+$")
_OBJ_ID = re.compile(r"^[fs]-[^\s,，、:：/]+-\d+$")
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_KEY_LINE = re.compile(r"^([A-Za-z_]\w*)\s*:(\s.*|)$")
_CANON_ROW = re.compile(r'^(?P<pre>\s*- \{where: .*, from: \[.*\], state: )(?P<q>".*")\}\s*$')


class LedgerError(ValueError):
    """拒写:原文件没动。消息是给会话看的一句中文,写明为什么、怎么办。"""


# ───────────────────────── 输入校验 ─────────────────────────
def _today() -> str:
    return dt.date.today().isoformat()


def _date(d: Optional[str], what: str = "日期") -> str:
    """YYYY-MM-DD 的真实日期(缺省今天)。"""
    if d is None:
        return _today()
    if not isinstance(d, str) or not _DATE.match(d):
        raise LedgerError(f"{what}要写成 YYYY-MM-DD: {d!r}")
    try:
        return dt.date.fromisoformat(d).isoformat()
    except ValueError:
        raise LedgerError(f"{what}不是真实日期: {d!r}") from None


def check_text(text, what: str = "文字") -> str:
    """一段要写进账本(或抽样文件)的文字:非空、一行、不含半角双引号。返回去掉首尾空白的文字。"""
    if not isinstance(text, str) or not text.strip():
        raise LedgerError(f"{what}是空的")
    if '"' in text:
        raise LedgerError(f"{what}里有半角双引号 \"：原话里的引号改用「」括")
    if "\n" in text or "\r" in text:
        raise LedgerError(f"{what}要写成一行(里面有换行)")
    return text.strip()


# 固定句的开头 → 写它的子命令。原话以外的自由文字(理由、接着写的内容、改法、补充、拟改、图……)里出现这几样就
# 拒写:固定句只能由专用的子命令按参数生成,否则检查会把会话手拼的句子当成用户的话(如手写一句「用户同意不再作数」
# 去放行 redefined)。用户原话里照写:识别时原话里面先遮掉(_mask_quotes),认不成固定句。
SETBACK_MARK = "按 setback 理解"     # 两轮之间用户只说了「以后别买」、没明说这一次从此不买:按暂时利空写成能回来的
INVALIDATION_MARK = "用户明说这样就算这次失败"   # 两轮之间用户明说这样就算这次失败:撑得住回不来的写法
CITE_MARK = "引特征条目（"          # 条件行写明它对的是哪个特征的哪一条(cite_sentence)
READING_MARK = "读法（会话读出）"     # 会话对用户原话某一行取的读法(reading_sentence)
FEATURE_SOURCE_MARK = "出自特征 "     # 条件行出自哪个特征(feature_source_sentence)
CUT_REF_MARK = "对着切法记录 "        # 条件行、切法行对着哪几份切法记录(cut_ref_sentence)
READS_MARK = "读哪一段："             # 条件读的是哪个 node 的段、从哪一行推出(reads_sentence)
RENAME_MARK = "node 改名："           # node 改名时旧名到新名的对应(rename_sentence)
STANDARDIZE_MARK = "旧反馈换成新写法："  # 旧反馈标准化那一批(standardize_sentence)
CITE_USES = {"block": "挡", "require": "要求"}   # 条件怎么用那一条:成立就挡 / 成立才过
CITE_BY = {"session": "会话读出", "user": "用户定"}  # 这条条件对哪一条是谁认的
FIXED_MARKS = (("出局核对：用户定为", "outbound"), ("两轮之间用户定：", "between"), ("两轮之间用户说", "said"),
               ("升级题", "escalation"), ("切法题：用户定为", "cut"), ("用户同意不再作数（", "consent"),
               (CITE_MARK, "cite"), (READING_MARK, "reading"), (FEATURE_SOURCE_MARK, "source"), (CUT_REF_MARK, "cutref"),
               (READS_MARK, "reads"), (RENAME_MARK, "rename"), (STANDARDIZE_MARK, "standardize"),
               (SETBACK_MARK, "between / said 的 --setback"), (INVALIDATION_MARK, "between 的 --invalidation"))


def _balanced(text: str, what: str, tip: str) -> str:
    """里面的「」要成对(固定句识别时成对的「…」里面会遮掉;不成对就会把后面真的固定句一起遮掉)。"""
    depth = 0
    for ch in text:
        depth += {"「": 1, "」": -1}.get(ch, 0)
        if depth < 0:
            break
    if depth != 0:
        raise LedgerError(f"{what}里的「」不成对: {text}。{tip}")
    return text


def _text(text, what: str = "文字") -> str:
    """写进账本的自由文字:同 check_text,另要求「」成对,不许含固定句的开头(FIXED_MARKS)。"""
    text = _balanced(check_text(text, what), what, "引用的话用「」成对括起来,或去掉多出来的那个")
    for mark, cmd in FIXED_MARKS:
        if mark in text:
            raise LedgerError(f"{what}里有固定句的开头「{mark}」:固定句只能由专用的子命令写,这一句改用 {cmd}")
    return text


def _check_quote(text, what: str = "原话") -> str:
    """用户原话:同 check_text(非空、一行、没有半角双引号),另要求里面的「」成对(固定句用「」括原话,识别时按成对
    找结尾)。原话里可以有固定句的开头、固定标志(用户的话里本来就可能有「setback」这类词):识别固定句时跳过原话
    (decisions 先把原话里面遮掉),所以不会被认成固定句。"""
    return _balanced(check_text(text, what), what, "别自己补,把情况告诉用户")


def _check_head(head) -> str:
    if head not in HEADS:
        raise LedgerError(f"开头词 {head!r} 不在九个之内,只能是: {', '.join(HEADS)}")
    return head


def _check_tag(tag) -> str:
    if tag not in mapping_mod.SESSION_TAGS:
        raise LedgerError(f"标签 {tag!r} 不在六个之内,只能是: {', '.join(mapping_mod.SESSION_TAGS)}")
    return tag


def _check_fid(fid) -> str:
    if not isinstance(fid, str) or not _FID.match(fid):
        raise LedgerError(f"{fid!r} 不是反馈编号(f-<机器名>-<n>)")
    return fid


def _check_ids(ids, what: str = "from") -> list:
    ids = list(ids or [])
    bad = [i for i in ids if not isinstance(i, str) or not _OBJ_ID.match(i)]
    if bad:
        raise LedgerError(f"{what} 里要写反馈或样本编号(f-<机器名>-<n> / s-<机器名>-<n>),不是 issue 名或别的: "
                          f"{', '.join(map(str, bad))}")
    if len(set(ids)) != len(ids):
        raise LedgerError(f"{what} 里有重复的编号: {', '.join(ids)}")
    return ids


_WHERE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*)?$")


def _check_where(where) -> str:
    """where 写成标识符:node、node.where 名、node.cut 这类(没点 node 的写 none)。"""
    if not isinstance(where, str) or not _WHERE.match(where):
        raise LedgerError(f"where 要写成 node、node.where、node.cut 这类标识符(没点 node 写 none): {where!r}")
    return where


def head_of(state) -> str:
    """一行 state 的开头词(第一个词);不是字符串时为空串。"""
    return state.split(maxsplit=1)[0] if isinstance(state, str) and state.split() else ""


# ───────────────────────── 文本版式 ─────────────────────────
def _indent(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def _skip(line: str) -> bool:
    """空行或注释行。"""
    s = line.strip()
    return not s or s.startswith("#")


@dataclass
class _Span:
    """一段行:[start, end),end 不含,末尾的空行与不更深的注释行不算在内。"""
    start: int
    end: int
    key: object = None


@dataclass
class _Block:
    key: str
    start: int                 # 子键那一行
    end: int
    flow: bool                 # 子键那一行冒号后面直接写了值(如 tags: {})
    item_indent: Optional[int] = None
    items: list = field(default_factory=list)   # [_Span],conditions 的 key 是序号,tags / verdicts 的是反馈编号


@dataclass
class _Layout:
    data: bytes
    lines: list
    final_nl: bool
    raw: dict
    session: Optional[dict]    # 读出的会话段;没有会话段或 `session:` 下面是空的为 None
    session_line: Optional[int]
    child_indent: int
    blocks: dict
    region_end: int            # 会话段最后一行内容之后

    def sess(self) -> dict:
        return dict(self.session or {})


def _load(text: str, what: str):
    try:
        return yaml.safe_load(text)
    except yaml.YAMLError as e:
        raise LedgerError(f"{what}读不出({type(e).__name__})") from None


def _trim(lines: list, start: int, end: int) -> int:
    """从 end 往回去掉空行和注释行(不论缩进),返回新的 end(不小于 start + 1):一块、一条末尾的注释不算进它,
    动它时不跟着被删。"""
    while end - 1 > start and _skip(lines[end - 1]):
        end -= 1
    return end


def _first_comment(lines: list, start: int, end: int) -> Optional[int]:
    """[start, end) 里第一处注释所在的行(整行注释,或行尾注释);没有为 None。行尾的「 #」是不是注释:把这一行从
    那里截断后重新读,读出来不变才是(在引号里截断会读坏或读出别的值)。"""
    seg = lines[start:end]
    try:
        base = yaml.safe_load("\n".join(seg))
    except yaml.YAMLError:
        return start
    for k, line in enumerate(seg):
        if line.strip().startswith("#"):
            return start + k
        for m in re.finditer(r"(?<=[ \t])#", line):
            cut = seg[:k] + [line[:m.start()].rstrip()] + seg[k + 1:]
            try:
                if yaml.safe_load("\n".join(cut)) == base:
                    return start + k
            except yaml.YAMLError:
                continue
    return None


def _no_comment(lay: "_Layout", start: int, end: int) -> None:
    """要换掉或删掉 [start, end) 这几行:里面有注释就拒写(换掉会把注释一起丢掉)。"""
    at = _first_comment(lay.lines, start, end)
    if at is not None:
        raise LedgerError(f"mapping.yaml 第 {at + 1} 行带注释,这次要改的正是这一行(或它所在的这一块):"
                          "先把注释挪到这一块外面(或删掉),再写")


def _layout(data: bytes) -> _Layout:
    """认出会话段的版式;认不出、或不满足前提(模块说明「前提」)时 LedgerError。"""
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise LedgerError("mapping.yaml 不是 UTF-8 文本") from None
    raw = _load(text, "mapping.yaml ")
    if not isinstance(raw, dict):
        raise LedgerError("mapping.yaml 读出来不是键值(顶层应是 pattern、reference、features 这些键)")
    final_nl = text.endswith("\n")
    lines = text.split("\n")
    if final_nl:
        lines = lines[:-1]
    tops = [i for i, l in enumerate(lines)
            if l and not l[0].isspace() and not l.startswith("#") and not l.startswith(("---", "..."))]
    sess_lines = [i for i in tops if re.match(r"^session\s*:", lines[i])]
    if len(sess_lines) > 1:
        raise LedgerError("mapping.yaml 里有不止一行 session:,先手修成一个会话段")
    if ("session" in raw) != bool(sess_lines):
        raise LedgerError("会话段的写法认不出(session 这个键要顶格、不加引号写成 session:)")
    if not sess_lines:
        return _Layout(data, lines, final_nl, raw, None, None, 2, {}, len(lines))
    s = sess_lines[0]
    rest = lines[s].split(":", 1)[1].strip()
    if rest and not rest.startswith("#"):
        raise LedgerError("会话段要写成块状:session: 单独一行,下面缩进写 snapshot / conditions / tags / verdicts")
    if any(i > s for i in tops) or list(raw)[-1] != "session":
        raise LedgerError("会话段不是 mapping.yaml 最后一个顶层键:先把整个 session 段原样挪到文件末尾,再写")
    session = raw["session"]
    if session is not None and not isinstance(session, dict):
        raise LedgerError("会话段读出来不是键值,先手修(照 references/ledger.md 的写法)")

    ci, heads = None, []
    for i in range(s + 1, len(lines)):
        if _skip(lines[i]):
            continue
        ind, st = _indent(lines[i]), lines[i].strip()
        ci = ind if ci is None else ci
        if ind < ci:
            raise LedgerError(f"会话段第 {i + 1} 行的缩进比子键还浅,认不出它属于哪一块")
        if ind > ci:
            continue
        if st.startswith("- ") or st == "-":
            if not heads:
                raise LedgerError(f"会话段第 {i + 1} 行认不出")
            continue    # 和子键同缩进写的序列项,属于当前这一块
        m = _KEY_LINE.match(st)
        if not m:
            raise LedgerError(f"会话段第 {i + 1} 行认不出(应是 snapshot: / conditions: / tags: / verdicts: 之一)")
        if any(k == m.group(1) for k, _, _ in heads):
            raise LedgerError(f"会话段里 {m.group(1)} 写了两次,先手修成一个")
        heads.append((m.group(1), i, m.group(2).strip()))
    ci = 2 if ci is None else ci

    blocks = {}
    for n, (key, start, rest) in enumerate(heads):
        end = heads[n + 1][1] if n + 1 < len(heads) else len(lines)
        blk = _Block(key, start, _trim(lines, start, end), bool(rest) and not rest.startswith("#"))
        got = _load("\n".join(lines[blk.start:blk.end]), f"会话段 {key} 那一块")
        if got != {key: (session or {}).get(key)}:
            raise LedgerError(f"会话段 {key} 那一块的写法认不出(单独读出来和整份文件读出来的不一样),"
                              "先照 references/ledger.md 的写法手修")
        if key in ("conditions", "tags", "verdicts") and not blk.flow:
            _items(lines, blk, (session or {}).get(key))
        blocks[key] = blk
    region_end = max((b.end for b in blocks.values()), default=s + 1)
    return _Layout(data, lines, final_nl, raw, session, s, ci, blocks, region_end)


def _items(lines: list, blk: _Block, value) -> None:
    """块状的 conditions / tags / verdicts:认出每一行(每一条)在第几行,并逐条核对单独读出来和整份读出来一样。"""
    content = [i for i in range(blk.start + 1, blk.end) if not _skip(lines[i])]
    if not content:
        return
    ii = _indent(lines[content[0]])
    starts = []
    for i in content:
        ind, st = _indent(lines[i]), lines[i].strip()
        if ind < ii:
            raise LedgerError(f"会话段 {blk.key} 第 {i + 1} 行的缩进不齐")
        if ind == ii:
            if blk.key == "conditions" and not (st.startswith("- ") or st == "-"):
                raise LedgerError(f"会话段 conditions 第 {i + 1} 行认不出(每条条件以「- 」起头)")
            starts.append(i)
    blk.item_indent = ii
    spans = []
    for n, a in enumerate(starts):
        b = starts[n + 1] if n + 1 < len(starts) else blk.end
        spans.append(_Span(a, _trim(lines, a, b)))
    if blk.key == "conditions":
        rows = value or []
        if len(spans) != len(rows):
            raise LedgerError("会话段 conditions 的行数认不出,先照 references/ledger.md 的写法手修")
        for n, sp in enumerate(spans):
            if _load("\n".join(lines[sp.start:sp.end]), "条件行") != [rows[n]]:
                raise LedgerError(f"会话段 conditions 第 {sp.start + 1} 行的写法认不出,先照 references/ledger.md 手修")
            sp.key = n
    else:
        seen = {}
        for sp in spans:
            got = _load("\n".join(lines[sp.start:sp.end]), f"{blk.key} 那一条")
            if not isinstance(got, dict) or len(got) != 1:
                raise LedgerError(f"会话段 {blk.key} 第 {sp.start + 1} 行的写法认不出,先照 references/ledger.md 手修")
            (k, v), = got.items()
            if k in seen or (value or {}).get(k) != v:
                raise LedgerError(f"会话段 {blk.key} 第 {sp.start + 1} 行的写法认不出,先照 references/ledger.md 手修")
            seen[k] = v
            sp.key = k
        if len(seen) != len(value or {}):
            raise LedgerError(f"会话段 {blk.key} 的条数认不出,先照 references/ledger.md 的写法手修")
    blk.items = spans


# ───────────────────────── 渲染 ─────────────────────────
def _flow(v) -> str:
    """一个值在流式写法里的样子(单行,必要时 yaml 自己加引号)。"""
    out = yaml.safe_dump([v], default_flow_style=True, allow_unicode=True, width=math.inf).strip()
    return out[1:-1]


def _dq(text: str) -> str:
    """半角双引号括起来的一行(反斜杠等由 yaml 转义)。"""
    out = yaml.safe_dump(text, default_style='"', allow_unicode=True, width=math.inf)
    first = out.split("\n", 1)[0]
    if not (first.startswith('"') and first.endswith('"')) or len(first) < 2:
        raise LedgerError("这段文字写不成一行双引号字符串")
    return first


def _row_line(indent: int, row: Mapping) -> str:
    ids = ", ".join(_flow(i) for i in row["from"])
    return f"{' ' * indent}- {{where: {_flow(row['where'])}, from: [{ids}], state: {_dq(row['state'])}}}"


def _tag_line(indent: int, fid: str, tag: str) -> str:
    return f"{' ' * indent}{_flow(fid)}: {_flow(tag)}"


def _day(v) -> Optional[str]:
    if isinstance(v, dt.date) and not isinstance(v, dt.datetime):
        return v.isoformat()
    return v if isinstance(v, str) else None


def _verdict_value(v) -> dict:
    """一条反馈的逐天判断 → {upheld: [日期串], cleared: [日期串]}(排好序,两个键都在)。"""
    v = v or {}
    return {k: sorted({_day(d) for d in (v.get(k) or [])}) for k in
            (mapping_mod.VERDICT_UPHELD, mapping_mod.VERDICT_CLEARED)}


def _verdict_line(indent: int, fid: str, v: Mapping) -> str:
    parts = ", ".join(f"{k}: [{', '.join(v[k])}]" for k in (mapping_mod.VERDICT_UPHELD, mapping_mod.VERDICT_CLEARED))
    return f"{' ' * indent}{_flow(fid)}: {{{parts}}}"


def _snapshot_lines(indent: int, snap: Mapping) -> list:
    text = yaml.safe_dump({"snapshot": dict(snap)}, allow_unicode=True, sort_keys=False, default_flow_style=None)
    return [" " * indent + l for l in text.rstrip("\n").split("\n")]


def _norm(v):
    """比较用:日期转成 YYYY-MM-DD 串,其余原样(递归)。"""
    if isinstance(v, dict):
        return {k: _norm(x) for k, x in v.items()}
    if isinstance(v, list):
        return [_norm(x) for x in v]
    if isinstance(v, dt.date) and not isinstance(v, dt.datetime):
        return v.isoformat()
    return v


# ───────────────────────── 事务 ─────────────────────────
@dataclass
class _Edit:
    start: int
    end: int
    new: list
    order: int = 0     # 插在同一处的几段按它排(会话段子键的次序)


class _Txn:
    """一次写入要换的几段行。允许变动的范围 = 各段的 [start, end](插入时 start == end)。"""

    def __init__(self, lay: _Layout):
        self.lay = lay
        self.edits: list[_Edit] = []
        self.final_nl = lay.final_nl
        self.need_session = False   # 还没有会话段:插在文件末尾的那几块前面加一次 session:

    def put(self, start: int, end: int, new: list, order: int = 0) -> None:
        self.edits.append(_Edit(start, end, list(new), order))
        if end == len(self.lay.lines) and new:
            self.final_nl = True    # 在文件末尾加东西:补上末尾换行

    def text(self) -> str:
        out, pos, header = [], 0, self.need_session
        for e in sorted(self.edits, key=lambda e: (e.start, e.end, e.order)):
            if e.start < pos:
                raise LedgerError("内部错误:这次要换的几段重叠了,没写")
            out += self.lay.lines[pos:e.start]
            if header and e.start == len(self.lay.lines) and e.new:
                out.append("session:")
                header = False
            out += e.new
            pos = e.end
        out += self.lay.lines[pos:]
        return "\n".join(out) + ("\n" if self.final_nl and out else "")

    def allowed(self) -> list:
        return [(e.start, e.end) for e in self.edits]


def _merged(allowed: list) -> list:
    """允许变动的区间按起点排好,首尾相接或重叠的并成一段(difflib 会把相邻两行的改动并成一个 replace)。"""
    out = []
    for a, b in sorted(allowed):
        if out and a <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], b))
        else:
            out.append((a, b))
    return out


def _outside(old: list, new: list, allowed: list) -> list:
    """逐行比:落在 allowed 以外的变动,返回原文件里的行号(从 1 起)。"""
    spans = _merged(allowed)
    bad = []
    for tag, i1, i2, _j1, _j2 in difflib.SequenceMatcher(None, old, new, autojunk=False).get_opcodes():
        if tag != "equal" and not any(a <= i1 and i2 <= b for a, b in spans):
            bad.append(i1 + 1)
    return bad


def _app_name(mod) -> str:
    parts = getattr(mod, "__name__", "").split(".")
    return parts[-2] if len(parts) >= 2 else parts[-1]


def _verify(lay: _Layout, text: str, txn: _Txn, expected: dict, mod, tmp: Path, before) -> list:
    """写后校验(模块说明「事务的做法」第 3 步),返回不过的各项(空 = 都过)。"""
    try:
        raw = yaml.safe_load(text)
    except yaml.YAMLError as e:
        return [f"写出来的文件读不出({type(e).__name__})"]
    if not isinstance(raw, dict) or not raw:
        return ["写出来的文件读出来不是键值"]
    out = []
    if list(raw)[-1] != "session":
        out.append("会话段不再是最后一个顶层键")
    old_rest = [(k, v) for k, v in lay.raw.items() if k != "session"]
    new_rest = [(k, v) for k, v in raw.items() if k != "session"]
    if old_rest != new_rest:
        out.append("会话段以外的内容读出来变了")
    sess = raw.get("session")
    problem = mapping_mod._session_problem(sess) if sess is not None else None
    if problem is not None:
        out.append(f"会话段形状不对: {problem}")
    elif _norm(sess or {}) != _norm(expected):
        diff = sorted(k for k in set(sess or {}) | set(expected) if _norm((sess or {}).get(k)) != _norm(expected.get(k)))
        out.append(f"会话段读出来和要写的不一样(差在 {', '.join(diff)})")
    bad = _outside(lay.lines, text.split("\n")[:-1] if text.endswith("\n") else text.split("\n"), txn.allowed())
    if bad:
        out.append(f"改动落到了这次不该碰的地方(原文件第 {', '.join(map(str, bad[:5]))} 行附近)")
    if mod is not None and before is not None:
        after = mapping_mod._read_one(_app_name(mod), mod, path=tmp)
        if after is None or after["problem"] != before["problem"]:
            out.append(f"mapping 的问题变了: 写之前 {before['problem']!r},写之后 {after and after['problem']!r}")
        if after is not None and after["session_problem"] is not None:
            out.append(f"会话段问题: {after['session_problem']}")
    return out


def _write_atomic(path: Path, data: bytes, check=None) -> None:
    """data 写进同目录的临时文件;check(临时文件路径, 读回的文本) 返回不过的各项,有就删临时文件、LedgerError;
    都过才换上去(保留原文件的权限)。"""
    fd, name = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    tmp = Path(name)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        if path.exists():
            os.chmod(tmp, path.stat().st_mode & 0o7777)
        if check is not None:
            problems = check(tmp, tmp.read_bytes().decode("utf-8"))
            if problems:
                raise LedgerError("写后校验没过,没落盘(原文件没动): " + ";".join(problems))
        os.replace(tmp, path)
    finally:
        if tmp.exists():
            tmp.unlink()


def _commit(path: Path, lay: _Layout, txn: _Txn, expected: dict, mod, what: str) -> str:
    """校验通过才换上去;返回 what。"""
    before = mapping_mod._read_one(_app_name(mod), mod, path=path) if mod is not None else None
    text = txn.text()

    def check(tmp: Path, back: str) -> list:
        problems = _verify(lay, back, txn, expected, mod, tmp, before)
        if not problems and path.read_bytes() != lay.data:
            problems = ["mapping.yaml 在写的过程中被别处改过;重跑这条命令"]
        return problems
    _write_atomic(path, text.encode("utf-8"), check)
    return what


def _open(path) -> tuple[Path, _Layout]:
    path = Path(path)
    if not path.is_file():
        raise LedgerError(f"没有这个 mapping 文件: {path}")
    return path, _layout(path.read_bytes())


# ───────────────────────── 块级的几种改法 ─────────────────────────
def _block_at(lay: _Layout, key: str) -> int:
    """缺这一块时插在哪一行之前:次序在它后面的第一块之前,没有就是会话段末尾。"""
    rank = SESSION_ORDER.index(key)
    later = [b.start for k, b in lay.blocks.items() if k in SESSION_ORDER and SESSION_ORDER.index(k) > rank]
    return min(later) if later else lay.region_end


def _put_block(txn: _Txn, key: str, body: list) -> None:
    """整块换成 `key:` + body(body 为空就整块删掉);缺这一块就插进去;连会话段都没有就加在文件末尾。"""
    lay, ci = txn.lay, txn.lay.child_indent
    new = [f"{' ' * ci}{key}:"] + body if body else []
    order = SESSION_ORDER.index(key)
    if key in lay.blocks:
        b = lay.blocks[key]
        if key != "snapshot":       # 快照整块换,不拦(定格不能因为它停在半截)
            _no_comment(lay, b.start, b.end)
        txn.put(b.start, b.end, new, order)
    elif lay.session_line is None:
        if new:
            txn.need_session = True
            txn.put(len(lay.lines), len(lay.lines), new, order)
    elif new:
        at = _block_at(lay, key)
        txn.put(at, at, new, order)


def _item_indent(lay: _Layout, key: str) -> int:
    b = lay.blocks.get(key)
    return b.item_indent if b is not None and b.item_indent is not None else lay.child_indent + 2


def _put_item(txn: _Txn, key: str, item_key, line: Optional[str], all_lines) -> None:
    """tags / verdicts 的一条:换掉(line 为 None 就删掉)这一条那一行;没有就加在这一块末尾;这一块是流式写法、
    或删完就空了时,整块重写(all_lines 是重写后的全部行)。"""
    lay = txn.lay
    b = lay.blocks.get(key)
    order = SESSION_ORDER.index(key)
    if b is None or b.flow:
        _put_block(txn, key, all_lines)
        return
    hit = [sp for sp in b.items if sp.key == item_key]
    if hit:
        _no_comment(lay, hit[0].start, hit[0].end)
    if line is None:
        if hit and len(b.items) == 1:
            _put_block(txn, key, [])
        elif hit:
            txn.put(hit[0].start, hit[0].end, [], order)
        return
    if hit:
        txn.put(hit[0].start, hit[0].end, [line], order)
    else:
        at = b.items[-1].end if b.items else b.start + 1
        txn.put(at, at, [line], order)


def _rows(lay: _Layout) -> list:
    return list((lay.session or {}).get("conditions") or [])


def _row_text(lay: _Layout, idx: int, row: Mapping) -> tuple[int, int, list]:
    """条件第 idx 行换成 row 时要换的行区间与新行:原行是标准的一行写法、state 的写法也对得上时只换 state 那一截
    (where、from 原样不动),否则整行重写成标准写法。"""
    b = lay.blocks["conditions"]
    sp = next(s for s in b.items if s.key == idx)
    _no_comment(lay, sp.start, sp.end)
    old = lay.lines[sp.start]
    if sp.end == sp.start + 1:
        m = _CANON_ROW.match(old)
        cur = _rows(lay)[idx]
        if m and m.group("q") == _dq(cur["state"]) and (row["where"], row["from"]) == (cur["where"], cur["from"]):
            return sp.start, sp.end, [f"{m.group('pre')}{_dq(row['state'])}}}"]
    return sp.start, sp.end, [_row_line(_indent(old), row)]


def _put_rows(txn: _Txn, changed: Mapping, added: Sequence) -> list:
    """条件:changed {序号: 新的一行} 换掉这几行,added 加在末尾;返回写后的全部条件。这次写的行写完是 pending、
    where 却是 none 的拒写(清单里按 pending:<where> 认行,none 分不清是哪一行)。"""
    lay = txn.lay
    rows = _rows(lay)
    for r in [*changed.values(), *added]:
        if r.get("where") == NONE_WHERE and head_of(r.get("state")) == "pending":
            raise LedgerError("pending 行的 where 不能是 none:清单里按 pending:<where> 认待办行,none 分不清是哪一行;"
                              "给它起个拟用的名字(node.where 这类)再写")
    new_rows = [dict(changed.get(i, r)) for i, r in enumerate(rows)] + [dict(r) for r in added]
    b = lay.blocks.get("conditions")
    order = SESSION_ORDER.index("conditions")
    ii = _item_indent(lay, "conditions")
    if b is None or b.flow:
        _put_block(txn, "conditions", [_row_line(ii, r) for r in new_rows])
        return new_rows
    for i, r in changed.items():
        a, e, new = _row_text(lay, i, r)
        txn.put(a, e, new, order)
    if added:
        at = b.items[-1].end if b.items else b.start + 1
        txn.put(at, at, [_row_line(ii, r) for r in added], order)
    return new_rows


def _find_rows(lay: _Layout, *, where: Optional[str] = None, row: Optional[int] = None,
               fids: Iterable[str] = ()) -> list:
    """按 where、序号(从 1 起)、反馈编号(from 含其中全部)挑条件行,返回序号(从 0 起)。"""
    fids = set(fids)
    out = []
    for i, r in enumerate(_rows(lay)):
        if where is not None and r.get("where") != where:
            continue
        if row is not None and i != row - 1:
            continue
        if fids and not fids <= set(r.get("from") or ()):
            continue
        out.append(i)
    return out


def _describe_rows(lay: _Layout, idxs) -> str:
    rows = _rows(lay)
    return ";".join(f"第 {i + 1} 行 where={rows[i]['where']} from={rows[i]['from']}" for i in idxs)


PICK_ROW = "用 --where 或 --row 指明是哪一行(--row 是条件的行号,从 1 起)"
NONE_WHERE = "none"     # 没点 node 的行的 where:是占位、不是名字,几行都写它不算重名(各管各的反馈,靠 --row 区分)


def _check_row(row) -> Optional[int]:
    if row is not None and (isinstance(row, bool) or not isinstance(row, int) or row < 1):
        raise LedgerError(f"--row 是条件的行号,从 1 起: {row!r}")
    return row


def _pick_rows(lay: _Layout, *, where=None, row=None, fids=()) -> list:
    """按 where、行号(从 1 起)、反馈编号挑要接着写的行:好几行时 LedgerError(列出候选,提示用 --where 或 --row
    指明);返回序号(从 0 起),一行都没有时为空。"""
    if where is not None:
        _check_where(where)
    idxs = _find_rows(lay, where=where, row=_check_row(row), fids=fids)
    if len(idxs) > 1:
        raise LedgerError(f"对得上的条件行不止一行,{PICK_ROW}: {_describe_rows(lay, idxs)}")
    return idxs


def _one_row(lay: _Layout, *, where=None, row=None, fids=()) -> Optional[int]:
    """恰好一行时返回它的序号;一行都没有返回 None;好几行时 LedgerError,列出候选。"""
    idxs = _pick_rows(lay, where=where, row=row, fids=fids)
    return idxs[0] if idxs else None


NEW_HINT = "要新起一行就加 --new"


def _need_rows(lay: _Layout, *, where=None, row=None, fids=(), hint: str = NEW_HINT) -> list:
    """接着写的那一行(恰好一行),找不到 LedgerError(hint 说怎么办,缺省是加 --new 新起)。where、row 都没给时也
    LedgerError。"""
    if where is None and row is None and not fids:
        raise LedgerError(f"要指明接着写哪一行:--where 或 --row({hint})")
    idxs = _pick_rows(lay, where=where, row=row, fids=fids)
    if not idxs:
        what = "、".join(x for x in (f"where={where}" if where is not None else "",
                                     f"第 {row} 行" if row is not None else "",
                                     f"from 含 {', '.join(fids)}" if fids else "") if x)
        raise LedgerError(f"账本里没有对得上的行({what}):{hint}")
    return idxs


def _named_rows(lay: _Layout, *, where=None, row=None, fids=(), any_id: bool = False) -> list:
    """where / row 指明的行里挑一行:from 含这几条反馈(any_id:含任一条)的优先;一行都不含时取指明的全部(新起的行
    where 不能重名,同一个 where 的话只能接着写那一行,from 不含也接,说明里会点出)——只给 --where none 时例外,不
    回退(none 是占位、各管各的反馈)。好几行时 LedgerError;一行都没有时为空。"""
    named = _find_rows(lay, where=_check_where(where) if where is not None else None, row=_check_row(row))
    rows = _rows(lay)
    has = (lambda f: bool(set(fids) & f)) if any_id else (lambda f: set(fids) <= f)
    pick = [i for i in named if fids and has(set(rows[i].get("from") or ()))]
    if not pick and (where != NONE_WHERE or row is not None):    # none 是占位:只给 --where none 时不回退到别人的行
        pick = named
    if len(pick) > 1:
        raise LedgerError(f"对得上的条件行不止一行,{PICK_ROW}: {_describe_rows(lay, pick)}")
    return pick


def _named_or_by_fids(lay: _Layout, *, where=None, row=None, fids=(), any_id: bool = False,
                      hint: str = NEW_HINT) -> list:
    """接在哪一行:给了 where / row 就在它指明的行里挑(见 _named_rows);都没给就按反馈编号找恰好一行。找不到
    LedgerError(要新起就加 --new)。"""
    if where is None and row is None:
        return _need_rows(lay, fids=fids, hint=hint)
    pick = _named_rows(lay, where=where, row=row, fids=fids, any_id=any_id)
    if pick:
        return pick
    if where == NONE_WHERE and row is None and _find_rows(lay, where=NONE_WHERE):
        raise LedgerError(f"where=none 的行里没有 from 含 {', '.join(fids)} 的:none 是占位、各管各的反馈,不接到别人的"
                          f"行上;要接到某一行就用 --row 指明,{hint}")
    return _need_rows(lay, where=where, row=row, hint=hint)


def _from_note(lay: _Layout, idxs, fids) -> str:
    """接着写的那一行 from 不含这几条反馈时,说明里点一句(新起的行 idxs 为空,不点)。"""
    if not idxs:
        return ""
    miss = [f for f in fids if not any(f in (_rows(lay)[i].get("from") or ()) for i in idxs)]
    return f"(注意:这一行的 from 不含 {', '.join(miss)})" if miss else ""


def _undated(text: str, date: str) -> str:
    """text 开头已经写了这一句的日期(会话顺手写的)就去掉它:日期由账本自己加,写两遍读起来像两句。只认日期后面
    紧跟空白的(「2026-11-18 第 3 轮实施」);日期连着别的字(「2026-11-18～11-20 的几天」)是内容,不动。"""
    rest = text[len(date):]
    return rest.lstrip() if text.startswith(date) and rest[:1].isspace() and rest.strip() else text


def _appended(state: str, text: str, date: str, head: Optional[str]) -> str:
    """在 state 后面接着写「；日期 text」;head 给了就先把原来的开头词换成它。没给 head 时原来的开头词必须在九个
    之内。text 开头重复写了同一个日期的去掉一个(_undated)。"""
    text = _undated(text, date)
    words = state.split(maxsplit=1)
    if head is None:
        if head_of(state) not in HEADS:
            raise LedgerError(f"这一行原来的开头词 {head_of(state)!r} 不在九个之内:接着写时给一个新的开头词"
                              f"(--head),只能是: {', '.join(HEADS)}")
        base = state
    else:
        base = head + (f" {words[1]}" if len(words) > 1 else "")
    return f"{base}；{date} {text}"


# ───────────────────────── 写入 ─────────────────────────
def write_snapshot(path, snapshot: Mapping, *, mod=None) -> str:
    """写快照:整块换掉 snapshot(没有就插进会话段开头;连会话段都没有就加在文件末尾)。conditions、tags、verdicts
    与文件别处逐字不动。snapshot = {seen: {机器: 序号}, samples: [样本编号], at?: 'YYYY-MM-DD'}。"""
    path, lay = _open(path)
    snap = {k: snapshot[k] for k in ("seen", "samples", "at") if k in snapshot}
    if set(snapshot) - set(snap):
        raise LedgerError(f"快照只能有 seen、samples、at: {sorted(snapshot)}")
    if mapping_mod._session_problem({"snapshot": snap}) is not None:
        raise LedgerError(f"快照形状不对: {mapping_mod._session_problem({'snapshot': snap})}")
    if _norm(lay.sess().get("snapshot")) == _norm(snap):
        return "快照已经是这一份,没写"
    txn = _Txn(lay)
    _put_block(txn, "snapshot", _snapshot_lines(lay.child_indent, snap)[1:])
    return _commit(path, lay, txn, {**lay.sess(), "snapshot": snap}, mod,
                   f"快照已写进 {path}(只换了 snapshot 那一块)")


def add_condition(path, where: str, from_ids: Sequence[str], head: str, text: str, *, date: Optional[str] = None,
                  mod=None) -> str:
    """新加一条条件行 {where, from, state: "<head> <日期> <text>"},加在 conditions 末尾。"""
    path, lay = _open(path)
    row = _new_row(lay, where, from_ids, head, _text(text, "理由"), date)
    txn = _Txn(lay)
    rows = _put_rows(txn, {}, [row])
    return _commit(path, lay, txn, {**lay.sess(), "conditions": rows}, mod,
                   f"新加了条件第 {len(rows)} 行: {_row_brief(row)}")


def _new_row(lay: _Layout, where, from_ids, head, text, date) -> dict:
    """新起的一行。where 不能和已有的行重名(以后接着写要靠 where 认行);占位的 none 例外,但 where、from 都一样的
    也拒(同一条条件只占一行)。"""
    where, ids = _check_where(where), _check_ids(from_ids)
    day = _date(date)
    state = f"{_check_head(head)} {day} {_undated(check_text(text, '理由'), day)}"
    same = [i for i, r in enumerate(_rows(lay)) if r.get("where") == where]
    if where == NONE_WHERE:
        same = [i for i in same if sorted(_rows(lay)[i].get("from") or []) == sorted(ids)]
    if same:
        raise LedgerError(f"已经有 where={where} 的行({_describe_rows(lay, same)}):同一个 where 只占一行——要补内容"
                          f"就接着写那一行(add 换成 append,其余子命令去掉 --new;{PICK_ROW});确实是另一条,就给它起个"
                          "不同的 where")
    return {"where": where, "from": ids, "state": state}


def _row_brief(row: Mapping) -> str:
    return f"where={row['where']} from={row['from']} state=\"{row['state']}\""


def append_condition(path, text: str, *, where: Optional[str] = None, row: Optional[int] = None,
                     head: Optional[str] = None, date: Optional[str] = None, mod=None) -> str:
    """在已有某行(按 where 找;where 重名时加 row 行号,从 1 起)的 state 后面接着写「;<日期> <text>」;head 给了就
    同时换开头词(后面重标开头词靠它)。"""
    path, lay = _open(path)
    if head is not None:
        _check_head(head)
    idxs = _need_rows(lay, where=where, row=row, hint="要新加一行用 add")
    return _append_rows(path, lay, idxs, _text(text, "内容"), _date(date), head, mod)


def _append_rows(path, lay, idxs, text, date, head, mod, extra_txn=None, extra_expected=None) -> str:
    rows = _rows(lay)
    changed = {i: {**rows[i], "state": _appended(rows[i]["state"], text, date, head)} for i in idxs}
    txn = extra_txn or _Txn(lay)
    new_rows = _put_rows(txn, changed, [])
    expected = {**lay.sess(), **(extra_expected or {}), "conditions": new_rows}
    return _commit(path, lay, txn, expected, mod,
                   "接着写了条件 " + ";".join(f"第 {i + 1} 行: {_row_brief(changed[i])}" for i in idxs))


def set_tag(path, fid: str, tag: str, *, plan=None, where: Optional[str] = None, row: Optional[int] = None,
            date: Optional[str] = None, mod=None) -> str:
    """挂或换某条反馈的原因标签。tag 是 redefined 时要有用户同意「不再作数」的记录,从此只认账本里那一句:
    - 账本里已经有(某一行的「用户同意不再作数(…fid…):「原话」」)→ 直接挂;
    - 账本里没有、本轮 .plan.md 里有这条的 `@redefined` 回答(plan 是 .plan.md 路径或已解析的结果;标记写错时
      plan_marks.PlanMarkError 原样抛出)→ 在同一个事务里把那道题的回答写成固定句(consent 那一句,点名那道题里的
      全部反馈、带原话),接在 from 含那几条反馈的那一行后面(好几行时用 where 或 row 指明;给了 where 或 row 就接
      它指明的那一行;一行都没有就新起一行 noted,where 缺省 none,from 是那几条反馈),再挂标签;
    - 两处都没有 → 拒写。"""
    path, lay = _open(path)
    fid, tag = _check_fid(fid), _check_tag(tag)
    tags = dict(lay.sess().get("tags") or {})
    if tags.get(fid) == tag:
        return f"{fid} 已经挂着 {tag},没写"
    tags[fid] = tag
    txn = _Txn(lay)
    ii = _item_indent(lay, "tags")
    _put_item(txn, "tags", fid, _tag_line(ii, fid, tag), [_tag_line(ii, k, v) for k, v in tags.items()])
    if tag == mapping_mod.TAG_REDEFINED and find_redefined_consent(lay.sess(), fid) is None:
        rec = _plan_consent(plan, fid)
        if rec is None:
            raise LedgerError(f"找不到用户同意 {fid}「不再作数」的记录,不挂 redefined:先问用户,他点头后把回答记进本轮"
                              ".plan.md(<!-- @redefined 题号: 编号 => 「原话」 -->,挂标签时带 --round <R>,回答会随标签"
                              "一起写进账本),或两轮之间用 consent 记进账本")
        fids = [_check_fid(f) for f in rec.feedback]
        sentence = f"用户同意不再作数（{'、'.join(fids)}）：{_check_quote(rec.said)}"
        if row is not None:
            idxs = _named_or_by_fids(lay, where=where, row=row, fids=fids,
                                     hint="去掉 --where / --row(按反馈编号找,找不到就新起 noted 行),或者给对")
        elif where is not None:     # 给了 where 而没有这一行时,新起的行就用这个 where
            idxs = _named_rows(lay, where=where, fids=fids)
        else:
            idxs = _pick_rows(lay, fids=fids)
        msg = _row_or_new(path, lay, sentence, idxs=idxs or None, where=where or NONE_WHERE, new=not idxs,
                          from_ids=fids, new_head="noted", date=date, mod=mod,
                          extra_txn=txn, extra_expected={"tags": tags}) + _from_note(lay, idxs, fids)
        return f"{fid} 挂上了 {tag};用户同意的记录(本轮清单第 {rec.item} 题)写进了账本: {msg}"
    return _commit(path, lay, txn, {**lay.sess(), "tags": tags}, mod, f"{fid} 挂上了 {tag}")


def _plan_consent(plan, fid: str):
    """本轮清单里同意 fid「不再作数」的那条 @redefined 回答(plan_marks.Redefined);plan 为 None、文件不存在、没有
    这一条 → None。"""
    if plan is None:
        return None
    from path2_web.annotation import plan_marks
    if not isinstance(plan, plan_marks.PlanMarks):
        p = Path(plan)
        if not p.is_file():
            return None
        plan = plan_marks.read_plan(p)
    return next((r for r in plan.redefined if fid in r.feedback), None)


def remove_tag(path, fid: str, *, mod=None) -> str:
    """去掉某条反馈的原因标签(没挂就不写)。删完 tags 空了,整块去掉。"""
    path, lay = _open(path)
    fid = _check_fid(fid)
    tags = dict(lay.sess().get("tags") or {})
    if fid not in tags:
        return f"{fid} 没挂标签,没写"
    old = tags.pop(fid)
    txn = _Txn(lay)
    ii = _item_indent(lay, "tags")
    _put_item(txn, "tags", fid, None, [_tag_line(ii, k, v) for k, v in tags.items()])
    expected = {**lay.sess(), "tags": tags} if tags else {k: v for k, v in lay.sess().items() if k != "tags"}
    return _commit(path, lay, txn, expected, mod, f"{fid} 去掉了 {old}")


def _verdict_change(lay: _Layout, fid: str, verdict: str, days: Sequence[str], move: bool) -> tuple[dict, list]:
    """记逐天判断后这条反馈的 {upheld, cleared},以及从另一边挪过来的日子。"""
    fid = _check_fid(fid)
    if verdict not in VERDICT_WORDS:
        raise LedgerError(f"逐天判断只能是 还算 / 不算(upheld / cleared): {verdict!r}")
    side = VERDICT_WORDS[verdict]
    other = mapping_mod.VERDICT_CLEARED if side == mapping_mod.VERDICT_UPHELD else mapping_mod.VERDICT_UPHELD
    days = sorted({_date(d, "逐天判断的日子") for d in days})
    if not days:
        raise LedgerError("要给出至少一天")
    cur = _verdict_value((lay.sess().get("verdicts") or {}).get(fid))
    clash = sorted(set(days) & set(cur[other]))
    if clash and not move:
        raise LedgerError(f"{fid} 的 {', '.join(clash)} 已经记在「{_VERDICT_TEXT[other]}」那边:同一天不能两边都记;"
                          f"用户对这几天改了主意,就加 move(--move)把它们挪到「{_VERDICT_TEXT[side]}」")
    new = {side: sorted(set(cur[side]) | set(days)), other: sorted(set(cur[other]) - set(days))}
    return {k: new[k] for k in (mapping_mod.VERDICT_UPHELD, mapping_mod.VERDICT_CLEARED)}, clash


def _put_verdict(txn: _Txn, fid: str, value: dict) -> dict:
    """逐天判断这一条换成 value;返回写后应读出的全部逐天判断。整块重写(流式写法、或还没有这一块)时每条都按
    _verdict_value 补全两个键写出,期望值也照它算,两边一致。"""
    lay = txn.lay
    verdicts = dict(lay.sess().get("verdicts") or {})
    b = lay.blocks.get("verdicts")
    if b is None or b.flow:
        verdicts = {k: _verdict_value(v) for k, v in verdicts.items()}
    verdicts[fid] = value
    ii = _item_indent(lay, "verdicts")
    _put_item(txn, "verdicts", fid, _verdict_line(ii, fid, value),
              [_verdict_line(ii, k, _verdict_value(v)) for k, v in verdicts.items()])
    return verdicts


def record_verdict(path, fid: str, verdict: str, days: Sequence[str], *, move: bool = False, mod=None) -> str:
    """记某条反馈某几天「还算」(upheld)或「不算」(cleared);某天已在另一边时要 move=True 才挪过来。
    只换这条反馈那一行(重写成 {upheld: [...], cleared: [...]},两个键都写)。"""
    path, lay = _open(path)
    value, moved = _verdict_change(lay, fid, verdict, days, move)
    if value == _verdict_value((lay.sess().get("verdicts") or {}).get(fid)):
        return f"{fid} 这几天已经记过「{_VERDICT_TEXT[VERDICT_WORDS[verdict]]}」,没写"
    txn = _Txn(lay)
    verdicts = _put_verdict(txn, fid, value)
    note = f"(从另一边挪过来: {', '.join(moved)})" if moved else ""
    return _commit(path, lay, txn, {**lay.sess(), "verdicts": verdicts}, mod,
                   f"{fid} 记了「{_VERDICT_TEXT[VERDICT_WORDS[verdict]]}」: {', '.join(sorted(set(days)))}{note}")


# ───────────────────────── 固定句 ─────────────────────────
# 出局核对、上限题的选择:setback(好转了照样买,改成能回来的写法)/ invalidation(这次从此不买,保持回不来的写法;
# 上限题答「就按这个上限」也是它)。别的内容进原话或改法。
OUTBOUND_CHOICES = ("setback", "invalidation")


def outbound_sentence(choice: str, quote: Optional[str] = None, how: Optional[str] = None) -> str:
    """出局核对、上限题的作答。choice 是 OUTBOUND_CHOICES 之一。"""
    if choice not in OUTBOUND_CHOICES:
        raise LedgerError(f"出局核对、上限题的选择只能是 {' / '.join(OUTBOUND_CHOICES)}: {choice!r}"
                          "(他的原话写进 quote,改法写进 how)")
    s = f"出局核对：用户定为 {choice}"
    if quote is not None:
        s += f"，原话「{_check_quote(quote)}」"
    if how is not None:
        s += f"；{_text(how, '改法')}"
    return s


def between_sentence(quote: str, charts: Optional[str] = None, *, todo: bool = False,
                     extra: Optional[str] = None, setback: bool = False, invalidation: bool = False) -> str:
    """两轮之间的决定。todo:这一行写完后是 pending,加「待下一轮实施」。setback:用户只说了「以后别买」、没明说
    这一次从此不买,加固定标志「按 setback 理解」(出局清单核对见到它就不算撑着回不来的写法)。invalidation:用户
    明说这样就算这次失败,加固定标志「用户明说这样就算这次失败」(两轮之间的话只有带它,出局清单核对才算撑着回不来
    的写法)。两个不能同时给。"""
    if setback and invalidation:
        raise LedgerError("--setback 和 --invalidation 只能给一个:他明说这样就算这次失败的给 --invalidation,"
                          "只说了以后别买、没明说这一次从此不买的给 --setback")
    s = f"两轮之间用户定：「{_check_quote(quote)}」"
    if charts is not None:
        s += f"；图：{_text(charts, '图')}"
    if setback:
        s += f"；{SETBACK_MARK}"
    if invalidation:
        s += f"；{INVALIDATION_MARK}"
    if todo:
        s += "；待下一轮实施"
    if extra is not None:
        s += f"；{_text(extra, '补充')}"
    return s


def said_sentence(quote: str, days_text: str, verdict: str, proposal: Optional[str] = None,
                  setback: bool = False) -> str:
    """两轮之间对逐天说的话。proposal 只用于为「还算」新起的 pending 行(会话拟的改法)。setback 同 between_sentence。"""
    word = _VERDICT_TEXT[VERDICT_WORDS[verdict]]
    tail = f"；{SETBACK_MARK}" if setback else ""
    if proposal is not None:
        return (f"两轮之间用户说还算：「{_check_quote(quote)}」；{_text(days_text, '日子')} 记还算；"
                f"拟改：{_text(proposal, '拟改')}（会话拟，未经用户同意）{tail}")
    return f"两轮之间用户说：「{_check_quote(quote)}」；{_text(days_text, '日子')} 记{word}{tail}"


ESCALATION_ANSWERS = {"accept": "接受", "hindsight": "这一类当天看不出", "retranslate": "换个译法"}


def _check_issue(issue) -> str:
    """升级的组名(同摘要「升级」:旧反馈是 issue 名——带 issue 值的写 issue 值,如 i-pc-1,不带的写它那一处的反馈编号;
    一行一行写的反馈是特征组(特征编号,如 w-pc-3)、共享的一行的共享标识,或 `<反馈编号>/<行号>`)。一个词,不能有空白、
    括号、顿号、逗号、半角双引号(句子用（）括住组名)。按原子成组的旧写法 `atom:<原子的字>` 不再收:现在按特征成组,
    账本里也没有这种存量(.scratch/feature-unification/spec.md agent 默认 D27)。"""
    if isinstance(issue, str) and issue.startswith("atom:"):
        raise LedgerError(f"组名 {issue!r} 是按原子成组的旧写法:一行一行写的反馈现在按特征成组,组名写特征编号(w-…),"
                          "照摘要「升级」里的组名抄")
    if not isinstance(issue, str) or not re.match(r"^[^\s（）()、,，\"]+$", issue):
        raise LedgerError(f"组名要是一个词(如 i-pc-1、不带 issue 值的那一处的反馈编号、特征编号 w-…): {issue!r}")
    return issue


def escalation_sentence(answer: str, issue: str, charts: Optional[str] = None) -> str:
    """升级题的四种作答:accept / hindsight / retranslate / mark(去图上标,charts 写哪几张图)。issue 写进句子:
    一行条件的 from 可能跨好几个 issue,答的是哪一个要从句子里认,不从 from 猜。"""
    head = f"升级题（{_check_issue(issue)}）："
    if answer == "mark":
        charts = _text(charts, "图")
        if "（" in charts or "）" in charts:
            raise LedgerError(f"去图上标的图里不能有全角括号(句子用（）括住图,识别时到第一个）为止): {charts}")
        return f"{head}用户选去图上标（{charts}）"
    if answer not in ESCALATION_ANSWERS:
        raise LedgerError(f"升级题的作答只能是 accept / hindsight / retranslate / mark: {answer!r}")
    return f"{head}用户定为{ESCALATION_ANSWERS[answer]}"


# 切法题的作答(用户在题里选的):不带参数的几种 → 句中的字;另有两种带参数的:to:<node>(这几根归 <node>)、
# prevail:<编号>(以那一处为准,编号是切法记录 c-…、反馈或样本 f-… / s-…,可带 /<行号>)。
CUT_ANSWERS = {"change": "改切法", "keep": "现在的切法对",
               "intended": "有意改，照用户拨的", "casual": "随手拨的，照原来的认法",
               "separate": "这几根是单独的一段",
               "absent": "否认的那段根本不该有", "merge": "否认的那段并进前一次就对了",
               "text_dates": "原话里的日期就是这一块的起止"}
CUT_TO, CUT_PREVAIL = "to:", "prevail:"
CUT_CHANGES = ("change", "intended", "separate")   # 连同 to:<node>:要改切法的作答,记成待实施(pending)
CUT_ENDS = {"start": "起点", "end": "终点"}       # 作答说的是哪一头(如「差一根无所谓」记 keep 并写明是终点)
_NODE_RE = r"[A-Za-z_][A-Za-z0-9_]*"
_NODE = re.compile(rf"^{_NODE_RE}$")
_MACHINE_RE = r"[^\s,，、:：/（）；「」]+"      # 记录编号里的机器名(c- / f- / s- 后面、-<n> 前面那段)
_PLACE_RE = rf"[cfs]-{_MACHINE_RE}-\d+(?:/\d+)?"
CUT_CHOICE_FORMS = ", ".join([*CUT_ANSWERS, f"{CUT_TO}<node>", f"{CUT_PREVAIL}<编号>"])


def _check_node(node, what: str = "node", app_nodes=None) -> str:
    """node 名:标识符写法(不带点);给了 app_nodes(这个 app 现在的全部 node)时还要在里面。"""
    if not isinstance(node, str) or not _NODE.match(node):
        raise LedgerError(f"{what}要写成 node 名(标识符,不带点): {node!r}")
    if app_nodes is not None and node not in app_nodes:
        raise LedgerError(f"{what} {node!r} 不是这个 app 现在的 node;有的是: {', '.join(sorted(app_nodes))}")
    return node


def _cut_answer(choice, app_nodes=None) -> str:
    """切法题作答在句中的字(见 CUT_ANSWERS 上面的说明);写法不对 → LedgerError。"""
    if choice in CUT_ANSWERS:
        return CUT_ANSWERS[choice]
    if isinstance(choice, str) and choice.startswith(CUT_TO):
        return f"这几根归 {_check_node(choice[len(CUT_TO):], '这几根归的 node', app_nodes)}"
    if isinstance(choice, str) and choice.startswith(CUT_PREVAIL):
        place = choice[len(CUT_PREVAIL):]
        if not re.fullmatch(_PLACE_RE, place):
            raise LedgerError(f"以哪处为准要写成 prevail:<编号>,编号是 c-… / f-… / s-…,可带 /<行号>: {choice!r}")
        return f"以 {place} 那处为准"
    raise LedgerError(f"切法题的作答只能是 {CUT_CHOICE_FORMS}: {choice!r}")


def cut_sentence(choice: str, charts: str, end: Optional[str] = None, app_nodes=None) -> str:
    """切法题的作答(choice 见 CUT_ANSWERS 上面的说明),charts 写涉及的那几次形状;end 是作答说的那一头(start /
    end,不说哪一头的不给)。app_nodes 给了就核 to:<node> 的 node 是这个 app 现在的 node。"""
    s = f"切法题：用户定为{_cut_answer(choice, app_nodes)}"
    if end is not None:
        if end not in CUT_ENDS:
            raise LedgerError(f"作答说的那一头只能是 start / end: {end!r}")
        s += f"（{CUT_ENDS[end]}）"
    return s + f"；涉及 {_text(charts, '图')}"


def consent_sentence(fids: Sequence[str], quote: str) -> str:
    """用户同意这几条反馈「不再作数」(redefined)。"""
    fids = [_check_fid(f) for f in fids]
    if not fids:
        raise LedgerError("要点名至少一条反馈")
    return f"用户同意不再作数（{'、'.join(fids)}）：「{_check_quote(quote)}」"


@dataclass(frozen=True)
class Decision:
    """一行 state 里认出的一句固定句。kind:outbound(出局核对、上限题)/ between(两轮之间的决定)/ said(两轮之间
    对逐天说的话)/ escalation(升级题)/ cut(切法题)/ consent(同意不再作数)。value:outbound 是他的选择;said 是
    upheld / cleared;escalation 是 accept / hindsight / retranslate / mark;cut 是 CUT_ANSWERS 的键,或 to:<node>、
    prevail:<编号>;其余为 None。
    quote:句中「」括的原话(没有为 None);charts:句中写的图(没有为 None);ids:consent 点名的反馈,escalation
    句中写的 issue 名(一个;旧写法没写为空);setback:between、said 句子里带着固定标志「按 setback 理解」,
    invalidation:between 句子里带着固定标志「用户明说这样就算这次失败」(都在原话之后、下一句之前,单独一段);
    end:切法题的作答说的是哪一头(start / end,没写为 None)。
    识别只看原话以外的部分:原话里面先遮掉,原话里出现的固定句、标志不算。"""
    kind: str
    date: str
    value: Optional[str] = None
    quote: Optional[str] = None
    charts: Optional[str] = None
    ids: tuple = ()
    setback: bool = False
    invalidation: bool = False
    end: Optional[str] = None


def _quoted(text: str, at: int) -> tuple[Optional[str], int]:
    """text[at] 是「:取到与它成对的」为止;紧接着还有「…」的一并取(原话可以连着几段),返回
    (里面的话,几段之间照原样用」「连起来, 最后一个」之后的位置);text[at] 不是「或不成对为 (None, at)。"""
    parts, pos = [], at
    while pos < len(text) and text[pos] == "「":
        depth, end = 0, None
        for i in range(pos, len(text)):
            depth += {"「": 1, "」": -1}.get(text[i], 0)
            if depth == 0:
                end = i
                break
        if end is None:
            break
        parts.append(text[pos + 1:end])
        pos = end + 1
    return ("」「".join(parts), pos) if parts else (None, at)


_D = r"(\d{4}-\d{2}-\d{2}) "
_RE_OUTBOUND = re.compile(_D + r"出局核对：用户定为 ?(setback|invalidation)(?![A-Za-z0-9_])")
_RE_BETWEEN = re.compile(_D + r"两轮之间用户定：(?=「)")
_RE_SAID = re.compile(_D + r"两轮之间用户说(还算)?：(?=「)")
_RE_ESC = re.compile(_D + r"升级题(?:（([^）]*)）)?：用户(?:定为(接受|这一类当天看不出|换个译法)|选去图上标（([^）]*)）)")
_RE_CUT = re.compile(_D + r"切法题：用户定为(?:(" + "|".join(map(re.escape, CUT_ANSWERS.values())) + r")|这几根归 ("
                     + _NODE_RE + r")|以 (" + _PLACE_RE + r") 那处为准)(?:（(起点|终点)）)?")
_RE_CONSENT = re.compile(_D + r"用户同意不再作数（([^）]*)）：(?=「)")
_RE_CHARTS = re.compile(r"^；图：([^；]*)")
_RE_NEXT = re.compile(r"；\d{4}-\d{2}-\d{2} ")     # 下一句固定句(或接着写的一段)的开头


def _has_mark(masked: str, after: int, mark: str) -> bool:
    """原话之后、下一句之前,有没有单独一段 mark(masked 是遮掉原话之后的 state)。"""
    nxt = _RE_NEXT.search(masked, after)
    seg = masked[after:nxt.start() if nxt else len(masked)]
    return mark in (p.strip() for p in seg.split("；"))


def _g(state: str, m, k: int) -> Optional[str]:
    """在遮过原话的文本上匹配到的第 k 组,从原文按位置取(两者等长,固定句的各组本来就不在原话里)。"""
    return None if m.start(k) < 0 else state[m.start(k):m.end(k)]


def _mask_quotes(state: str) -> str:
    """把原话(成对的「…」,含嵌套的)里面的字换成占位「＿」,括号本身和长度不变:识别固定句只看原话以外的部分。
    配对同 _quoted:找不到成对」的「照原样留着(不遮它后面的字),多出来的」也照原样。"""
    chars, stack, pairs = list(state), [], []
    for i, ch in enumerate(state):
        if ch == "「":
            stack.append(i)
        elif ch == "」" and stack:
            pairs.append((stack.pop(), i))      # 每一对都遮(嵌在外层里的本来就在外层范围内)
    for a, b in pairs:
        chars[a + 1:b] = "＿" * (b - a - 1)
    return "".join(chars)


def decisions(state) -> list:
    """一行 state 里的全部固定句(按出现次序),见 Decision。旧行里写法对得上的照认(模块说明「旧行兼容」)。"""
    if not isinstance(state, str):
        return []
    ms = _mask_quotes(state)     # 只在原话以外找固定句;原话本身从 state 原文取
    found = []
    for m in _RE_OUTBOUND.finditer(ms):
        q = re.match(r"，原话(?=「)", state[m.end():])
        quote = _quoted(state, m.end() + q.end())[0] if q else None
        found.append((m.start(), Decision("outbound", _g(state, m, 1), _g(state, m, 2), quote)))
    for m in _RE_BETWEEN.finditer(ms):
        quote, after = _quoted(state, m.end())
        c = _RE_CHARTS.match(state[after:]) if quote is not None else None
        found.append((m.start(), Decision("between", _g(state, m, 1), None, quote, c.group(1) if c else None,
                                          setback=quote is not None and _has_mark(ms, after, SETBACK_MARK),
                                          invalidation=quote is not None and _has_mark(ms, after, INVALIDATION_MARK))))
    for m in _RE_SAID.finditer(ms):
        quote, after = _quoted(state, m.end())
        word = re.match(r"；(.*?) 记(还算|不算)", state[after:]) if quote is not None else None
        value = VERDICT_WORDS[word.group(2)] if word else (mapping_mod.VERDICT_UPHELD if _g(state, m, 2) else None)
        found.append((m.start(), Decision("said", _g(state, m, 1), value, quote, word.group(1) if word else None,
                                          setback=quote is not None and _has_mark(ms, after, SETBACK_MARK))))
    rev = {v: k for k, v in ESCALATION_ANSWERS.items()}
    for m in _RE_ESC.finditer(ms):
        kind = rev[_g(state, m, 3)] if _g(state, m, 3) else "mark"
        ids = (_g(state, m, 2),) if _g(state, m, 2) else ()
        found.append((m.start(), Decision("escalation", _g(state, m, 1), kind, None, _g(state, m, 4), ids)))
    rev_cut = {v: k for k, v in CUT_ANSWERS.items()}
    rev_end = {v: k for k, v in CUT_ENDS.items()}
    for m in _RE_CUT.finditer(ms):
        c = re.match(r"；涉及 ([^；]*)", state[m.end():])
        value = (rev_cut[_g(state, m, 2)] if _g(state, m, 2) else CUT_TO + _g(state, m, 3) if _g(state, m, 3)
                 else CUT_PREVAIL + _g(state, m, 4))
        found.append((m.start(), Decision("cut", _g(state, m, 1), value, None, c.group(1) if c else None,
                                          end=rev_end.get(_g(state, m, 5)))))
    for m in _RE_CONSENT.finditer(ms):
        quote = _quoted(state, m.end())[0]
        ids = tuple(x for x in re.split(r"[、,，\s]+", _g(state, m, 2)) if x)
        found.append((m.start(), Decision("consent", _g(state, m, 1), None, quote, None, ids)))
    return [d for _, d in sorted(found, key=lambda x: x[0])]


def find_redefined_consent(session: Optional[Mapping], fid: str, plan=None) -> Optional[str]:
    """用户同意 fid「不再作数」的记录,找到返回一句说明(在哪),找不到 None。走完的检查只查账本(不给 plan);挂标签时
    清单里的回答由 set_tag 随同写进账本。认两种:
    - 本轮处理清单里那道题的回答标记 `<!-- @redefined 题号: 编号 => 「原话」 -->`(plan 是 .plan.md 路径、文本以外
      的已解析结果 PlanMarks,或 None;路径不存在当作没有;标记写错时 plan_marks.PlanMarkError 原样抛出);
    - 会话段 conditions 里某一行的「用户同意不再作数(…fid…):「原话」」(带原话、点名这条反馈)。"""
    for row in (session or {}).get("conditions") or []:
        for d in decisions(row.get("state")):
            if d.kind == "consent" and fid in d.ids and d.quote:
                return f"账本 {row.get('where')} 那一行 {d.date} 记的「用户同意不再作数」"
    if plan is None:
        return None
    from path2_web.annotation import plan_marks
    if not isinstance(plan, plan_marks.PlanMarks):
        p = Path(plan)
        if not p.is_file():
            return None
        plan = plan_marks.read_plan(p)
    for r in plan.redefined:
        if fid in r.feedback:
            return f"本轮清单第 {r.item} 题的回答(.plan.md 第 {r.line} 行)"
    return None


# ───────────────────────── 组合了固定句的写入 ─────────────────────────
def _row_or_new(path, lay, sentence: str, *, idxs: Optional[list] = None, where: Optional[str] = None,
                row: Optional[int] = None, new: bool = False, from_ids: Sequence[str] = (),
                new_head: Optional[str] = None, head: Optional[str] = None, date: Optional[str] = None, mod=None,
                extra_txn: Optional[_Txn] = None, extra_expected: Optional[dict] = None) -> str:
    """把一句固定句接在已有的行后面(idxs 给出的那几行,或按 where / row 找到的恰好一行),开头词不动(给 head 才
    换);new=True 时改为新起一行(where、from_ids,开头词 head 或 new_head;where 不能和已有的行重名,见 _new_row)。
    extra_txn / extra_expected:同一个事务里另外要动的块(逐天判断、标签)。"""
    date = _date(date)
    if head is not None:
        _check_head(head)
    if new:
        if where is None:
            raise LedgerError("新起一行要给 --where(这一行管的 node、where,没点 node 写 none)")
        row = _new_row(lay, where, from_ids, head or new_head, sentence, date)
        txn = extra_txn or _Txn(lay)
        rows = _put_rows(txn, {}, [row])
        return _commit(path, lay, txn, {**lay.sess(), **(extra_expected or {}), "conditions": rows}, mod,
                       f"新加了条件第 {len(rows)} 行: {_row_brief(row)}")
    if idxs is None:
        idxs = _need_rows(lay, where=where, row=row)
    return _append_rows(path, lay, idxs, sentence, date, head, mod, extra_txn, extra_expected)


SOURCE_HEADS = ("from_definition", "from_choice", "by_session")   # 说来源的开头词;其余六个说去向


def _choice_head(lay: _Layout, idx: int, head: Optional[str]) -> Optional[str]:
    """出局核对、切法题接在第 idx 行后面时的开头词:给了 head 照给的;原行开头词是来源词的换成 from_choice(这一行
    从此是用户在题里选的;原来就是 from_choice 的照旧);原行是去向词的不换。"""
    if head is not None:
        return head
    return "from_choice" if head_of(_rows(lay)[idx]["state"]) in SOURCE_HEADS else None


def _not_on_none(lay: _Layout, where, idxs, what: str) -> None:
    """撑回不来的写法的话(出局核对、两轮之间明说算失败)不能落在 where 为 none 的行上。"""
    if (idxs is None and where == NONE_WHERE) or any(_rows(lay)[i].get("where") == NONE_WHERE for i in idxs or ()):
        raise LedgerError(f"{what}不能记在 where 为 none 的行上:出局清单按 where 找撑着回不来的写法的话,none 是占位、"
                          "对不上 app 里的哪一处;记在那处写法所在的 where 上")


def _choice_row(path, lay, sentence: str, *, where, row, new, from_ids, head, date, mod,
                no_none: Optional[str] = None) -> str:
    """出局核对、切法题:新起一行(开头词缺省 from_choice),或接在 where / row 指明的那一行后面(开头词见
    _choice_head)。no_none:落在 none 行上就拒写,值是拒写时说的那句话的主语。"""
    idxs = None if new else _need_rows(lay, where=where, row=row)
    if no_none:
        _not_on_none(lay, where, idxs, no_none)
    if new:
        return _row_or_new(path, lay, sentence, where=where, new=True, from_ids=from_ids, new_head="from_choice",
                           head=head, date=date, mod=mod)
    return _row_or_new(path, lay, sentence, idxs=idxs, head=_choice_head(lay, idxs[0], head), date=date, mod=mod)


def record_outbound(path, choice: str, *, where: Optional[str] = None, row: Optional[int] = None,
                    quote: Optional[str] = None, how: Optional[str] = None, new: bool = False,
                    from_ids: Sequence[str] = (), head: Optional[str] = None, date: Optional[str] = None,
                    mod=None) -> str:
    """出局核对、上限题的作答:接在 where(重名时加 row,或只给 row)那一行后面(原行开头词是来源词的自动换成
    from_choice,去向词不换;给了 head 照给的);new=True 新起一行(要给 where,from 缺省 [],开头词缺省
    from_choice)。"""
    path, lay = _open(path)
    return _choice_row(path, lay, outbound_sentence(choice, quote, how), where=where, row=row, new=new,
                       from_ids=from_ids, head=head, date=date, mod=mod, no_none="出局核对、上限题的作答")


def record_between(path, quote: str, *, where: Optional[str] = None, row: Optional[int] = None,
                   charts: Optional[str] = None, extra: Optional[str] = None, new: bool = False,
                   from_ids: Sequence[str] = (), head: Optional[str] = None, setback: bool = False,
                   invalidation: bool = False, date: Optional[str] = None, mod=None) -> str:
    """两轮之间的决定:new=True 新起一行(要给 where,开头词缺省 pending);否则接在 where(重名时加 row,或只给
    row)那一行后面(给 head 才换开头词,用户改主意、改的是这一行时通常给 pending)。写完开头词是 pending 的,句中
    带「待下一轮实施」。setback:用户只说了「以后别买」、没明说这一次从此不买,句中带固定标志「按 setback 理解」;
    invalidation:用户明说这样就算这次失败,句中带固定标志「用户明说这样就算这次失败」(出局清单核对只认带它的)。"""
    path, lay = _open(path)
    idxs = None
    if new:
        final = head or "pending"
    else:
        idxs = _need_rows(lay, where=where, row=row)
        final = head or head_of(_rows(lay)[idxs[0]]["state"])
    sentence = between_sentence(quote, charts, todo=final == "pending", extra=extra, setback=setback,
                                invalidation=invalidation)
    if invalidation:
        _not_on_none(lay, where, idxs, "两轮之间明说算失败的话(--invalidation)")
    return _row_or_new(path, lay, sentence, idxs=idxs, where=where, new=new, from_ids=from_ids, new_head="pending",
                       head=head, date=date, mod=mod)


def record_said(path, fid: str, symbol: str, days: Sequence[str], verdict: str, quote: str, *,
                where: Optional[str] = None, row: Optional[int] = None, new: bool = False,
                proposal: Optional[str] = None, move: bool = False, setback: bool = False,
                date: Optional[str] = None, mod=None) -> str:
    """两轮之间用户对某条反馈逐天说了「还算 / 不算」:一次写两处(同一个事务)——逐天判断 verdicts 记这几天,
    条件行记他的原话。原话接在 from 含 fid 的那一行后面(好几行时用 where 或 row 指明;给了 where 或 row 就接它
    指明的那一行);一行都没有时要 new=True 新起:
    「不算」起 noted 行(where 缺省 none),「还算」起 pending 行(要给 where 即拟用的名字,和 proposal 即会话拟的
    改法)。"""
    path, lay = _open(path)
    value, _moved = _verdict_change(lay, fid, verdict, days, move)
    days = sorted({_date(d) for d in days})
    days_text = "、".join(f"{_text(symbol, '股票')} {d}" for d in days)
    upheld = VERDICT_WORDS[verdict] == mapping_mod.VERDICT_UPHELD
    if new and upheld and (where is None or proposal is None):
        raise LedgerError("为「还算」新起的行要给 where(拟用的名字)和 proposal(会话拟的改法)")
    sentence = said_sentence(quote, days_text, verdict, proposal if new and upheld else None, setback=setback)
    idxs = None if new else _named_or_by_fids(lay, where=where, row=row, fids=[_check_fid(fid)])
    txn = _Txn(lay)
    verdicts = _put_verdict(txn, fid, value)
    return _row_or_new(path, lay, sentence, idxs=idxs, where=where or NONE_WHERE, new=new,
                       from_ids=[fid], new_head="pending" if upheld else "noted", date=date, mod=mod,
                       extra_txn=txn, extra_expected={"verdicts": verdicts}) + _from_note(lay, idxs or [], [fid])


def record_escalation(path, issue: str, fids: Sequence[str], answer: str, *, charts: Optional[str] = None,
                      where: Optional[str] = None, row: Optional[int] = None, new: bool = False,
                      head: Optional[str] = None, date: Optional[str] = None, mod=None) -> str:
    """升级题的作答(issue 是这个 issue 的名字,写进句子;fids 是它各处的反馈编号)。接在 from 含任一处编号的每一行
    后面(给了 where 或 row 就只接它指明的那一行,from 不含这几处也接;where 重名时加 row),开头词不动;一行都没有时要 new=True 新起一行(where 必给,写这个 issue 点出的
    node,没点写 none;from 是 fids;开头词缺省:接受、这一类当天看不出 → declined,去图上标 → noted,换个译法 →
    必须给 head,即新译法那一行的去向)。"""
    path, lay = _open(path)
    fids = [_check_fid(f) for f in fids]
    sentence = escalation_sentence(answer, issue, charts)
    if new:
        if where is None:
            raise LedgerError("新起一行要给 where(这个 issue 点出的 node,没点写 none)")
        default = {"accept": "declined", "hindsight": "declined", "mark": "noted"}.get(answer)
        if default is None and head is None:
            raise LedgerError("答「换个译法」新起的是新译法那一行:给 head(它的去向,如 unmeasured / by_session)")
        return _row_or_new(path, lay, sentence, where=where, new=True, from_ids=fids, new_head=default or head,
                           head=head, date=date, mod=mod)
    if where is not None or row is not None:
        idxs = _named_or_by_fids(lay, where=where, row=row, fids=fids, any_id=True)
        note = "" if any(set(fids) & set(_rows(lay)[i].get("from") or ()) for i in idxs) else _from_note(lay, idxs, fids)
        return _row_or_new(path, lay, sentence, idxs=idxs, head=head, date=date, mod=mod) + note
    idxs = [i for i, r in enumerate(_rows(lay)) if set(fids) & set(r.get("from") or ())]
    if not idxs:
        raise LedgerError(f"账本里没有 from 含 {', '.join(fids)} 的行:要新起一行就加 --new 并给 where;这个 issue 点出的"
                          f"node 已经有一行的,不新起,{PICK_ROW}")
    return _row_or_new(path, lay, sentence, idxs=idxs, head=head, date=date, mod=mod)


_CUT_WHERE = re.compile(r"^" + _NODE_RE + r"\.cut$")


def record_cut(path, choice: str, charts: str, *, end: Optional[str] = None, cuts: Sequence[str] = (),
               cut_records: Optional[Mapping] = None, where: Optional[str] = None, row: Optional[int] = None,
               new: bool = False, from_ids: Sequence[str] = (), head: Optional[str] = None,
               date: Optional[str] = None, mod=None) -> str:
    """切法题的作答(choice 见 CUT_ANSWERS 上面的说明;end 是作答说的那一头):new=True 新起一行(要给 where,写成
    `<node>.cut`,一个 node 一行;开头词缺省 from_choice),否则接在 where(重名时加 row,或只给 row)那一行后面(开头词
    同 record_outbound:来源词自动换成 from_choice,去向词不换,给了 head 照给的;老账本里切法写在别的行上的照接)。
    cuts:这道题问的是哪几份切法记录(编号),给了就在同一次写入里接一句「对着切法记录」(cut_ref_sentence,
    cut_records 同那里)。给了 mod 时 to:<node> 的 node 要是这个 app 现在的 node。
    要改切法的作答(CUT_CHANGES 与 to:<node>)不给 head 时:落在 `<node>.cut` 行上的自动记成 pending(改切法推到
    下一轮单独做,开头判断据此判只改切法的一轮);落在别的行上的拒写,要给 head 写明去向(不静默落成 from_choice)。"""
    path, lay = _open(path)
    date = _date(date)
    if head is None and (choice in CUT_CHANGES or str(choice).startswith(CUT_TO)):
        target = where if new else _rows(lay)[_need_rows(lay, where=where, row=row)[0]]["where"]
        if str(target or "").endswith(".cut"):
            head = "pending"
        else:
            raise LedgerError(f"作答 {choice} 要改切法:记在 <node>.cut 行上(开头词自动是 pending);接在 {target!r} 这种"
                              "别的行上要给 --head 写明去向")
    if (new and isinstance(where, str) and not _CUT_WHERE.match(where)
            and (where == NONE_WHERE or not _find_rows(lay, where=where))):
        # 已有同名的行时不在这里拦:让下面照常提示「去掉 --new、接着写那一行」(老账本里切法写在别的行上的照接);
        # none 行本来就能重名,不走这条退路
        raise LedgerError(f"切法题新起的行 where 写成 <node>.cut(一个 node 一行,如 step.cut): {where!r}")
    sentence = cut_sentence(choice, charts, end, app_nodes=_app_nodes(mod))
    if cuts:
        sentence += f"；{date} " + cut_ref_sentence(cuts, cut_records or {})
    return _choice_row(path, lay, sentence, where=where, row=row, new=new,
                       from_ids=from_ids, head=head, date=date, mod=mod)


def record_consent(path, fids: Sequence[str], quote: str, *, where: Optional[str] = None, row: Optional[int] = None,
                   new: bool = False, date: Optional[str] = None, mod=None) -> str:
    """用户同意这几条反馈「不再作数」:接在 from 含其中全部编号的那一行后面(好几行时用 where 或 row 指明;给了
    where 或 row 就接它指明的那一行);一行都没有时 new=True 新起 noted 行(where 缺省 none,from 是 fids)。之后 set_tag(…, 'redefined') 才放行。"""
    path, lay = _open(path)
    fids = [_check_fid(f) for f in fids]
    sentence = consent_sentence(fids, quote)
    if new:
        return _row_or_new(path, lay, sentence, where=where or NONE_WHERE, new=True, from_ids=fids,
                           new_head="noted", date=date, mod=mod)
    idxs = _named_or_by_fids(lay, where=where, row=row, fids=fids)
    return _row_or_new(path, lay, sentence, idxs=idxs, date=date, mod=mod) + _from_note(lay, idxs, fids)


# ───────────────────────── 引特征条目 ─────────────────────────
def _feature_named(feature, features: Sequence[Mapping]) -> tuple[str, str]:
    """特征(编号或名字,见 find_feature) → (编号, 现在的特征名);特征名里有「」或「；」(写进句子认不回来)
    → LedgerError。"""
    f = find_feature(feature, features)
    name = check_text(f.get("name"), "特征名")
    if "「" in name or "」" in name or "；" in name:
        raise LedgerError(f"特征名「{name}」里有「」或「；」,写进账本会认不回来:请用户在页面上改个名字再记")
    return f["id"], name


_PART = re.compile(r"^\s*(都要有|有一种就算|辅证|反证)\s*(\d+)\s*(?:/\s*口径\s*(\d+)\s*)?$")
_RE_CITE = re.compile(_D + CITE_MARK + r"(会话读出|用户定)）：(w-[^\s「」,，、:：/]+-\d+)「(＿*)」"
                      r"(都要有|有一种就算|辅证|反证) (\d+)(?: / 口径 (\d+))?，拿来(挡|要求)")


@dataclass(frozen=True)
class Cite:
    """条件行里的一句「引特征条目」:这条条件对的是特征 fid 的哪一条。part 同特征定义的写法(「有一种就算 1」
    「有一种就算 1 / 口径 1」,见 feature_definition.Item.part);role、number、measure 是拆开的段、编号、口径编号
    (没有口径为 None);use 是条件怎么用这一条:block(这一条成立就挡,如「没派发才买」)/ require(这一条成立才过);
    name 是写下时的特征名,只给人看(改名不影响,认编号);by 是谁认的这条条件对这一条:session(会话读出,缺省)/
    user(用户在题里定的)。"""
    date: str
    fid: str
    name: str
    role: str
    number: int
    measure: Optional[int]
    use: str
    by: str = "session"

    @property
    def part(self) -> str:
        return f"{self.role} {self.number}" + (f" / 口径 {self.measure}" if self.measure is not None else "")


def cites(state) -> list:
    """一行 state 里的全部「引特征条目」(按出现次序)。识别同 decisions:原话里面先遮掉,原话里的同样字样不算。"""
    if not isinstance(state, str):
        return []
    ms = _mask_quotes(state)
    uses, by = {v: k for k, v in CITE_USES.items()}, {v: k for k, v in CITE_BY.items()}
    out = []
    for m in _RE_CITE.finditer(ms):
        measure = _g(state, m, 7)
        out.append(Cite(_g(state, m, 1), _g(state, m, 3), _g(state, m, 4), _g(state, m, 5), int(_g(state, m, 6)),
                        int(measure) if measure is not None else None, uses[_g(state, m, 8)], by[_g(state, m, 2)]))
    return out


def parse_part(item) -> tuple:
    """「有一种就算 1」「有一种就算 1 / 口径 1」(空白可多可少)→ (段, 编号, 口径编号或 None);写法不对 → LedgerError。"""
    m = _PART.match(item if isinstance(item, str) else "")
    if m is None:
        raise LedgerError(f"条目要写成「<段> <编号>」或「<段> <编号> / 口径 <编号>」,段是 都要有 / 有一种就算 / 辅证 / "
                          f"反证: {item!r}")
    return m.group(1), int(m.group(2)), (int(m.group(3)) if m.group(3) else None)


def find_feature(key, features: Sequence[Mapping]) -> Mapping:
    """按编号或名字(名字要唯一)找特征;找不到、名字不唯一 → LedgerError。"""
    if not isinstance(key, str) or not key.strip():
        raise LedgerError("要给特征的名字或编号(w-…)")
    key = key.strip()
    found = [f for f in features if f.get("id") == key] or [f for f in features if f.get("name") == key]
    if not found:
        raise LedgerError(f"标注里没有叫「{key}」的特征(名字或编号都对不上):先在页面上建它,或经特征定义那一步新建")
    if len(found) > 1:
        raise LedgerError(f"有几个特征都叫「{key}」:{'、'.join(f['id'] for f in found)},改用编号")
    return found[0]


def cite_sentence(feature, item: str, use: str, features: Sequence[Mapping], by: str = "session") -> str:
    """一句「引特征条目」:`引特征条目（会话读出|用户定）：<编号>「<名字>」<段> <n>[ / 口径 <m>]，拿来挡|拿来要求`。
    features 是标注里现在的特征(read_annotations 的 state["features"])。特征、条目、口径要在这个特征现在的定义里
    找得到(四段写法,见 feature_definition.py),否则拒写并列出有哪几条;use 只能是 block / require;by 是 session
    (会话认的,缺省)或 user(用户在题里定的)。"""
    if use not in CITE_USES:
        raise LedgerError(f"--use 只能是 block(这一条成立就挡)/ require(这一条成立才过): {use!r}")
    if by not in CITE_BY:
        raise LedgerError(f"谁认的只能是 session / user: {by!r}")
    fid, name, part = _feature_item(feature, item, features)
    return f"{CITE_MARK}{CITE_BY[by]}）：{fid}「{name}」{part}，拿来{CITE_USES[use]}"


def _feature_item(feature, item: str, features: Sequence[Mapping]) -> tuple[str, str, str]:
    """特征(编号或名字,见 find_feature)现在的定义里的一条(item 写法见 parse_part):返回 (特征编号, 特征名, 规范写法
    的条目「<段> <n>[ / 口径 <m>]」)。特征名里有「」或「；」(写进句子认不回来)、定义不是四段写法、没有这一条或这个
    口径 → LedgerError(列出有哪几条)。"""
    from path2_web.annotation.feature_definition import parse_definition
    f = find_feature(feature, features)
    name = _feature_named(f["id"], features)[1]
    role, number, measure = parse_part(item)
    d = parse_definition(f.get("definition"))
    if not d.structured:
        raise LedgerError(f"特征「{name}」({f['id']})的定义不是四段写法,没有条目可引")
    have = [p for i in d.items for p in (i.part, *(f"{i.part} / 口径 {x.number}" for x in i.measures))]
    it = d.item(role, number)
    if it is None or (measure is not None and all(x.number != measure for x in it.measures)):
        want = f"{role} {number}" + (f" / 口径 {measure}" if measure is not None else "")
        raise LedgerError(f"特征「{name}」({f['id']})现在的定义里没有「{want}」;有的是: {'、'.join(have) or '(没有条目)'}")
    return f["id"], name, f"{role} {number}" + (f" / 口径 {measure}" if measure is not None else "")


def record_cite(path, feature, items: Sequence[str], use: str, *, features: Sequence[Mapping], by: str = "session",
                where: Optional[str] = None, row: Optional[int] = None, new: bool = False,
                from_ids: Sequence[str] = (), head: Optional[str] = None, date: Optional[str] = None, mod=None) -> str:
    """在条件行上写明它对的是特征的哪几条(每条一句「引特征条目」,见 cite_sentence):接在 where(重名时加 row,或只给
    row)那一行后面,开头词不动(给 head 才换);new=True 新起一行(要给 where 和 head)。那一行已经引过同一条、同一种
    用法的(不论谁认的),不重写那一条;全都引过了就不写文件。"""
    path, lay = _open(path)
    date = _date(date)
    sentences = list(dict.fromkeys(cite_sentence(feature, it, use, features, by) for it in items or ()))
    if not sentences:
        raise LedgerError("要给至少一条 --item")
    if new:
        if head is None:
            raise LedgerError("新起一行要给 --head(这条条件现在的去向)")
        return _row_or_new(path, lay, f"；{date} ".join(sentences), where=where, new=True, from_ids=from_ids,
                           head=head, date=date, mod=mod)
    idxs = _need_rows(lay, where=where, row=row)
    def key(c: Cite) -> tuple:
        return c.fid, c.part, c.use

    have = {key(c) for i in idxs for c in cites(_rows(lay)[i]["state"])}
    todo = [s for s in sentences if key(cites(f"{date} {s}")[0]) not in have]
    if not todo:
        return "这一行已经引了这几条,没写"
    return _row_or_new(path, lay, f"；{date} ".join(todo), idxs=idxs, head=head, date=date, mod=mod)


# ───────────────────────── 会话取的读法 ─────────────────────────
_RE_READING = re.compile(_D + READING_MARK + r"：([fs]-[^\s,，、:：/]+-\d+)/(\d+) #([0-9a-f]{6}) 读作：")


@dataclass(frozen=True)
class Reading:
    """条件行里的一句「读法（会话读出）」:会话对记录 fid(反馈 f-… 或样本 s-…)的 note 第 line 行取的读法 text。
    mark 是记下时那一行字的短指纹(plan_marks.line_mark):那一行后来改了字,指纹对不上,这条读法就不再指原来那句
    (摘要会点出)。"""
    date: str
    fid: str
    line: int
    mark: str
    text: str


def readings(state) -> list:
    """一行 state 里的全部「读法（会话读出）」(按出现次序)。识别同 decisions:原话里面先遮掉,原话里的同样字样不算;
    读法的字取到下一句(「；日期 」)之前。"""
    if not isinstance(state, str):
        return []
    ms = _mask_quotes(state)
    out = []
    for m in _RE_READING.finditer(ms):
        nxt = _RE_NEXT.search(ms, m.end())
        out.append(Reading(_g(state, m, 1), _g(state, m, 2), int(_g(state, m, 3)), _g(state, m, 4),
                           state[m.end():nxt.start() if nxt else len(state)]))
    return out


def reading_sentence(rid: str, line: int, text: str, records: Mapping) -> str:
    """一句「读法（会话读出）」:`读法（会话读出）：<记录编号>/<行号> #<那一行的指纹> 读作：<读法>`。records 是标注里
    这个 pattern 的反馈与样本({编号: 记录},由命令行外壳经 read_annotations 读好:这一轮里按定格时的标注,两轮之间
    按现在的)。这条记录要在里面,第 line 行要是它 note 里有字的一行(行号照 plan_marks「note 的行」;只有一行的写 1):
    用户的原话留在标注里,账本只记它在哪一行和那一行的指纹,不抄原话。读法是会话自己的话(同理由的校验,不许含固定句
    的开头)。"""
    from path2_web.annotation.plan_marks import line_mark, line_problem, note_lines
    rid = _check_ids([rid], "记录编号")[0]
    rec = records.get(rid)
    if rec is None:
        raise LedgerError(f"这个 pattern 的标注里没有 {rid}:读法要挂在用户写下的某条反馈或样本的某一行上")
    if isinstance(line, bool) or not isinstance(line, int) or line < 1:
        raise LedgerError(f"--line 是 note 的行号,从 1 起: {line!r}")
    problem = line_problem(rid, rec.get("note"), line)
    if problem is not None:
        raise LedgerError(problem)
    return f"{READING_MARK}：{rid}/{line} #{line_mark(dict(note_lines(rec['note']))[line])} 读作：{_text(text, '读法')}"


def record_reading(path, fid: str, line: int, text: str, *, records: Mapping, where: Optional[str] = None,
                   row: Optional[int] = None, new: bool = False, from_ids: Sequence[str] = (),
                   head: Optional[str] = None, date: Optional[str] = None, mod=None) -> str:
    """把会话对记录 fid(反馈或样本)的 note 第 line 行取的读法(reading_sentence,records 同那里)记在条件行上:接在
    where(重名时加 row,或只给 row)、from 含 fid 的那一行后面,开头词不动(给 head 才换);new=True 新起一行(要给
    where;from 缺省就是 fid、给了要含 fid;开头词缺省 noted)。读法记在 from 含这条记录的行上,摘要才会把它带到这条
    反馈下面。那一行已经记了同一行的同一种读法(指纹也一样)就不写文件。"""
    path, lay = _open(path)
    date = _date(date)
    sentence = reading_sentence(fid, line, text, records)
    if new:
        ids = list(from_ids) or [fid]
        if fid not in ids:
            raise LedgerError(f"--from 要含 {fid}:读法要记在 from 含这条记录的行上,摘要才把它带到这条反馈下面")
        return _row_or_new(path, lay, sentence, where=where, new=True, from_ids=ids, new_head="noted", head=head,
                           date=date, mod=mod)
    idxs = _need_rows(lay, where=where, row=row, fids=(fid,),
                      hint=f"读法要记在 from 含 {fid} 的行上(摘要按 from 把它带到这条反馈下面);没有这一行就加 --new")
    want = readings(f"{date} {sentence}")[0]
    if any((r.fid, r.line, r.mark, r.text) == (want.fid, want.line, want.mark, want.text)
           for r in readings(_rows(lay)[idxs[0]]["state"])):
        return "这一行已经记了这条读法,没写"
    return _row_or_new(path, lay, sentence, idxs=idxs, head=head, date=date, mod=mod)


# ───────────────────────── 特征、切法记录、读哪一段、node 改名 ─────────────────────────
# 一行一行写的反馈(行首 + 原话)上,条件行另能记四样(原子反馈 spec 第 12 节「账本」):出自哪个特征、对着哪几份切法
# 记录、读的是哪个 node 的段、node 改名的对应。用户的陈述留在标注里,这里只记编号、地址、node 名和特征编号(连同写下
# 时的名字,只给人看)。都只在写下时核对得上标注或 app;后来那份记录删了、那一行改了、特征改了名,句子照样留着。
_CUT_ID_RE = rf"c-{_MACHINE_RE}-\d+"
_LINE_RE = rf"[fs]-{_MACHINE_RE}-\d+/\d+"


def _app_nodes(mod) -> Optional[set]:
    """这个 app 现在的全部 node(含子结构 node);没给 app 模块(试跑)时 None,不核。"""
    return None if mod is None else set(mapping_mod._dag_index(mapping_mod._spec(mod)))


def _row_ids(lay: _Layout, idxs) -> set:
    """接着写的那几行(idxs)的 from 里的全部记录编号。"""
    return {x for i in idxs for x in (_rows(lay)[i].get("from") or ())}


def _record_sentences(path, lay, sentences: list, *, where, row, new, from_ids, head, date, mod,
                      same=None, ids_needed: Sequence[str] = (), what: str = "") -> str:
    """把几句同一种的句子接在 where / row 那一行后面(开头词不动,给 head 才换),或 new=True 新起一行(要给 where 和
    head)。same(句子) 给出判重的键:那一行已有同样的就不重写,全有了不写文件。ids_needed:这几条记录要在那一行的
    from 里(新起的行在 --from 里),what 是它们为什么要在的那句说明。"""
    if not sentences:
        raise LedgerError("没有要记的内容")
    if new:
        if head is None:
            raise LedgerError("新起一行要给 --head(这条条件现在的去向)")
        missing = [x for x in ids_needed if x not in set(from_ids)]
        if missing:
            raise LedgerError(f"--from 要含 {', '.join(missing)}:{what}")
        return _row_or_new(path, lay, f"；{date} ".join(sentences), where=where, new=True, from_ids=from_ids,
                           head=head, date=date, mod=mod)
    idxs = _need_rows(lay, where=where, row=row)
    missing = [x for x in ids_needed if x not in _row_ids(lay, idxs)]
    if missing:
        raise LedgerError(f"这一行的 from 不含 {', '.join(missing)}:{what}")
    if same is not None:
        have = {same(s) for i in idxs for s in _split_sentences(_rows(lay)[i]["state"])}
        sentences = [s for s in sentences if same(s) not in have]
        if not sentences:
            return "这一行已经记了这几句,没写"
    return _row_or_new(path, lay, f"；{date} ".join(sentences), idxs=idxs, head=head, date=date, mod=mod)


def _split_sentences(state) -> list:
    """一行 state 按「；日期 」切开的各句(去掉日期;第一段去掉开头词和日期)。只用来判重,不认原话里面的边界。"""
    if not isinstance(state, str):
        return []
    parts = re.split(r"；\d{4}-\d{2}-\d{2} ", state)
    parts[0] = re.sub(r"^\S+ \d{4}-\d{2}-\d{2} ", "", parts[0])
    return parts


# ── 出自哪个特征 ──
_RE_FEATURE_SOURCE = re.compile(_D + re.escape(FEATURE_SOURCE_MARK) + r"(w-[^\s「」,，、:：/]+-\d+)「(＿*)」"
                                r"(?:，(都要有|有一种就算|辅证|反证) (\d+)(?: / 口径 (\d+))?（(会话读出|用户定)）)?")


@dataclass(frozen=True)
class FeatureSource:
    """条件行里的一句「出自特征」:这条条件出自特征 fid(认编号;name 是写下时的特征名,只给人看,改名后照样留着)。
    role 等几项是这条条件对着这个特征定义里的哪一条(没写为 None):by 是谁认的,session(会话读出,缺省)/ user
    (用户在题里定的);只用来找定义里那句话,不当归段的依据。"""
    date: str
    fid: str
    name: str
    role: Optional[str] = None
    number: Optional[int] = None
    measure: Optional[int] = None
    by: str = "session"

    @property
    def part(self) -> Optional[str]:
        """对着的那一条的规范写法「<段> <n>[ / 口径 <m>]」(同 cite_sentence 句中的写法);没写条目为 None。"""
        if self.role is None:
            return None
        return f"{self.role} {self.number}" + (f" / 口径 {self.measure}" if self.measure is not None else "")


def feature_sources(state) -> list:
    """一行 state 里的全部「出自特征」(按出现次序)。识别同 decisions:原话里面先遮掉,原话里的同样字样不算。"""
    if not isinstance(state, str):
        return []
    ms = _mask_quotes(state)
    by = {v: k for k, v in CITE_BY.items()}
    out = []
    for m in _RE_FEATURE_SOURCE.finditer(ms):
        num, measure, who = _g(state, m, 5), _g(state, m, 6), _g(state, m, 7)
        out.append(FeatureSource(_g(state, m, 1), _g(state, m, 2), _g(state, m, 3), _g(state, m, 4),
                                 int(num) if num else None, int(measure) if measure else None,
                                 by[who] if who else "session"))
    return out


def feature_lines(state: Mapping, pattern: str, history: Optional[Mapping]) -> dict:
    """这个 pattern 的反馈与样本原话里引用了各特征的行:{特征编号: [(记录编号, 行号)…]}(按记录先后,不重复)。
    认引用照 feature_checks.mention_places(主动引用、自动匹配都算,退出的不算;history 是名字历史 by_name,写着旧名的
    主动引用照它认)。state 是 read_annotations 的 state(这一轮里按定格时的)。命令行外壳与轮次检查调它,本模块的
    写入函数只收它算好的结果(feature_checks 引了本模块,这里在函数里引它)。"""
    from path2_web.annotation.feature_checks import mention_places
    out: dict = {}
    for p in mention_places(state, pattern, history):
        if p.record.kind in ("feedback", "sample"):
            for fid in p.fids:
                got = out.setdefault(fid, [])
                if (p.record.rid, p.line) not in got:
                    got.append((p.record.rid, p.line))
    return out




def feature_source_sentence(feature, *, refs: Mapping, features: Sequence[Mapping], item: Optional[str] = None,
                            by: str = "session") -> str:
    """一句「出自特征」:`出自特征 <特征编号>「<特征名>」[，<段> <n>[ / 口径 <m>]（会话读出|用户定）]`。特征名是写下
    时的,改名后照样留着,认的是编号。features 是标注里的特征(read_annotations 的 state["features"]),refs 是
    feature_lines 的结果({特征编号: [(记录编号, 行号)…]}):这个特征要在这个 pattern 的反馈或样本原话里被引用过。给了 item 就写明这条条件对着这个特征
    定义里的哪一条(核对同 cite_sentence),by 缺省 session(会话读出,不记成用户的)。"""
    fid, name = _feature_named(feature, features)
    if not refs.get(fid):
        names = {f["id"]: f.get("name") for f in features}
        have = "、".join(f"{names.get(x, x)}（{x}）" for x in refs if refs[x]) or "(还没有引用)"
        raise LedgerError(f"这个 pattern 的反馈与样本原话里没有引用特征「{name}」({fid});引用了的有: {have}")
    s = f"{FEATURE_SOURCE_MARK}{fid}「{name}」"
    if item is None:
        return s
    if by not in CITE_BY:
        raise LedgerError(f"谁认的只能是 session / user: {by!r}")
    part = _feature_item(fid, item, features)[2]
    return s + f"，{part}（{CITE_BY[by]}）"


def record_feature_source(path, feature_keys: Sequence[str], *, refs: Mapping, features: Sequence[Mapping],
                          item: Optional[str] = None, by: str = "session", where: Optional[str] = None,
                          row: Optional[int] = None, new: bool = False, from_ids: Sequence[str] = (),
                          head: Optional[str] = None, date: Optional[str] = None, mod=None) -> str:
    """在条件行上写明它出自哪几个特征(每个一句「出自特征」,见 feature_source_sentence;refs、features 同那里):接在
    where(重名时加 row,或只给 row)那一行后面,开头词不动;new=True 新起一行(要给 where、head)。每个特征要在这一行
    from 里至少一条记录的原话里被引用:from 记各处编号,特征记它们共有的那件事。给了 item 只能给一个特征。那一行已经
    记过同一个特征(按编号认,改过名也算同一个)、同一条的,不重写。"""
    path, lay = _open(path)
    date = _date(date)
    fids = list(dict.fromkeys(_feature_named(k, features)[0] for k in feature_keys or ()))
    if not fids:
        raise LedgerError("要给至少一个 --feature")
    if item is not None and len(fids) != 1:
        raise LedgerError("--item 只能配一个 --feature(说的是这条条件对着这个特征定义里的哪一条)")
    sentences = [feature_source_sentence(f, refs=refs, features=features, item=item, by=by) for f in fids]
    idxs = None if new else _need_rows(lay, where=where, row=row)
    ids = set(from_ids) if new else _row_ids(lay, idxs)
    for f in fids:
        at = list(dict.fromkeys(rid for rid, _ in refs[f]))
        if not set(at) & ids:
            raise LedgerError(f"特征 {f} 在 {'、'.join(at)} 的原话里被引用,{'--from' if new else '这一行的 from'} "
                              "里一条都没有:from 记引用它的各处编号")

    def same(s: str):
        got = feature_sources(f"{date} {s}")
        return (got[0].fid, got[0].part) if got else s

    return _record_sentences(path, lay, sentences, where=where, row=row, new=new, from_ids=from_ids, head=head,
                             date=date, mod=mod, same=same)


# ── 对着哪几份切法记录 ──
_RE_CUT_REF = re.compile(_D + re.escape(CUT_REF_MARK) + r"(" + _CUT_ID_RE + r"（[^（）；]*）(?:、" + _CUT_ID_RE
                         + r"（[^（）；]*）)*)")
_RE_CUT_ITEM = re.compile(r"(" + _CUT_ID_RE + r")（([^（）；]*)）")


@dataclass(frozen=True)
class CutRef:
    """条件行里的一句「对着切法记录」:这条条件(或切法题的作答)对着 ids 这几份切法记录;nodes 是写下时各份记录的
    node(和 ids 一一对应,只给人看)。"""
    date: str
    ids: tuple
    nodes: tuple


def cut_refs(state) -> list:
    """一行 state 里的全部「对着切法记录」(按出现次序)。识别同 decisions。"""
    if not isinstance(state, str):
        return []
    ms = _mask_quotes(state)
    out = []
    for m in _RE_CUT_REF.finditer(ms):
        items = _RE_CUT_ITEM.findall(_g(state, m, 2))
        out.append(CutRef(_g(state, m, 1), tuple(i for i, _ in items), tuple(n for _, n in items)))
    return out


def cut_ref_sentence(ids: Sequence[str], cut_records: Mapping) -> str:
    """一句「对着切法记录」:`对着切法记录 <编号>（<node>）[、<编号>（<node>）…]`。cut_records 是标注里这个 pattern
    的切法记录({编号: 记录},由命令行外壳经 read_annotations 读好),每份都要在里面。"""
    ids = list(dict.fromkeys(ids or ()))
    if not ids:
        raise LedgerError("要给至少一份切法记录的编号(c-…)")
    out = []
    for cid in ids:
        if not isinstance(cid, str) or not re.fullmatch(_CUT_ID_RE, cid):
            raise LedgerError(f"切法记录的编号要写成 c-<机器名>-<n>: {cid!r}")
        rec = cut_records.get(cid)
        if rec is None:
            raise LedgerError(f"这个 pattern 的标注里没有切法记录 {cid};有的是: {'、'.join(cut_records) or '(没有)'}")
        node = rec.get("node")
        if not isinstance(node, str) or not node or re.search(r"[（）；\"\n]", node):
            raise LedgerError(f"切法记录 {cid} 的 node 名 {node!r} 写不进句子(里面有（）、；或引号)")
        out.append(f"{cid}（{node}）")
    return CUT_REF_MARK + "、".join(out)


def record_cut_ref(path, ids: Sequence[str], *, cut_records: Mapping, where: Optional[str] = None,
                   row: Optional[int] = None, new: bool = False, from_ids: Sequence[str] = (),
                   head: Optional[str] = None, date: Optional[str] = None, mod=None) -> str:
    """在条件行上写明它对着哪几份切法记录(cut_ref_sentence,cut_records 同那里):接在 where(重名时加 row,或只给
    row)那一行后面,开头词不动;new=True 新起一行(要给 where、head)。那一行已经对着这几份的不重写。"""
    path, lay = _open(path)
    date = _date(date)
    sentence = cut_ref_sentence(ids, cut_records)
    have = set() if new else {c for i in _need_rows(lay, where=where, row=row)
                              for r in cut_refs(_rows(lay)[i]["state"]) for c in r.ids}
    todo = [c for c in dict.fromkeys(ids) if c not in have]
    if not todo:
        return "这一行已经对着这几份切法记录,没写"
    if len(todo) != len(list(dict.fromkeys(ids))):
        sentence = cut_ref_sentence(todo, cut_records)
    return _record_sentences(path, lay, [sentence], where=where, row=row, new=new, from_ids=from_ids, head=head,
                             date=date, mod=mod)


# ── 读哪一段 ──
_RE_READS = re.compile(_D + re.escape(READS_MARK) + r"(" + _NODE_RE + r"(?:、" + _NODE_RE + r")*)(?:（出自 ("
                       + _LINE_RE + r"(?:、" + _LINE_RE + r")*)）)?")


@dataclass(frozen=True)
class Reads:
    """条件行里的一句「读哪一段」:这条条件读的是 nodes 这几个 node 的段;lines 是它从哪几行推出的
    ((记录编号, 行号),没写为空)。会话写条件时自己声明的,供核对「条件读的段在这一行挂的 node 里」。"""
    date: str
    nodes: tuple
    lines: tuple = ()


def reads(state) -> list:
    """一行 state 里的全部「读哪一段」(按出现次序)。识别同 decisions。"""
    if not isinstance(state, str):
        return []
    ms = _mask_quotes(state)
    out = []
    for m in _RE_READS.finditer(ms):
        lines = tuple((x.rsplit("/", 1)[0], int(x.rsplit("/", 1)[1])) for x in (_g(state, m, 3) or "").split("、") if x)
        out.append(Reads(_g(state, m, 1), tuple(_g(state, m, 2).split("、")), lines))
    return out


def _check_line(addr, records: Mapping) -> tuple:
    """`<记录编号>/<行号>` → (记录编号, 行号);记录要在 records 里,行号是它的第几行(带 lines 的按 lines 数,旧写法的
    按 note 的换行数,都从 1 起;只挂行首、没写字的行也算一行)。"""
    from path2_web.annotation.heads import record_lines
    if not isinstance(addr, str) or not re.fullmatch(_LINE_RE, addr):
        raise LedgerError(f"行要写成 <记录编号>/<行号>(记录是 f-… / s-…,行号从 1 起): {addr!r}")
    rid, k = addr.rsplit("/", 1)
    rec = records.get(rid)
    if rec is None:
        raise LedgerError(f"这个 pattern 的标注里没有 {rid}")
    n = len(record_lines(rec))
    if not 1 <= int(k) <= n:
        raise LedgerError(f"{rid} 没有第 {k} 行(它有 {n} 行)")
    return rid, int(k)


def reads_sentence(nodes: Sequence[str], lines: Sequence[str] = (), *, records: Optional[Mapping] = None,
                   app_nodes=None) -> str:
    """一句「读哪一段」:`读哪一段：<node>[、<node>…][（出自 <记录编号>/<行号>[、…]）]`。nodes 是这条条件读的段
    (node 名;给了 app_nodes 时要是这个 app 现在的 node);lines 是它从哪几行推出(要给 records:标注里这个 pattern 的反馈与
    样本 {编号: 记录},同 reading_sentence)。"""
    nodes = list(dict.fromkeys(nodes or ()))
    if not nodes:
        raise LedgerError("要给至少一个 node(这条条件读的是哪个 node 的段)")
    for n in nodes:
        _check_node(n, "读的段", app_nodes)
    s = READS_MARK + "、".join(nodes)
    lines = list(dict.fromkeys(lines or ()))
    if lines:
        if records is None:
            raise LedgerError("给了出自哪几行,要连同标注里的记录一起给")
        for x in lines:
            _check_line(x, records)
        s += f"（出自 {'、'.join(lines)}）"
    return s


def record_reads(path, nodes: Sequence[str], *, lines: Sequence[str] = (), records: Optional[Mapping] = None,
                 where: Optional[str] = None, row: Optional[int] = None, new: bool = False,
                 from_ids: Sequence[str] = (), head: Optional[str] = None, date: Optional[str] = None,
                 mod=None) -> str:
    """在条件行上声明它读哪一段(reads_sentence;给了 mod 时 node 要是这个 app 现在的 node):接在 where(重名时加
    row,或只给 row)那一行后面,开头词不动;new=True 新起一行(要给 where、head;from 缺省是出自那几行的记录)。出自
    那几行的记录要在这一行的 from 里。那一行已有同样一句的不重写。"""
    path, lay = _open(path)
    date = _date(date)
    sentence = reads_sentence(nodes, lines, records=records, app_nodes=_app_nodes(mod))
    rids = list(dict.fromkeys(x.rsplit("/", 1)[0] for x in lines or ()))
    if new and not from_ids:
        from_ids = rids

    def same(s: str):
        got = reads(f"{date} {s}")
        return (got[0].nodes, got[0].lines) if got else s

    return _record_sentences(path, lay, [sentence], where=where, row=row, new=new, from_ids=from_ids, head=head,
                             date=date, mod=mod, same=same, ids_needed=rids,
                             what="条件从哪几行推出,那几条记录就是它的来源")


# ── node 改名 ──
_RE_RENAME = re.compile(_D + re.escape(RENAME_MARK) + r"(" + _NODE_RE + r") → (" + _NODE_RE + r")")


@dataclass(frozen=True)
class Rename:
    """条件行里的一句「node 改名」:app 里的 node old 改叫 new(标注里存的、账本里写的旧名,按它找新名)。"""
    date: str
    old: str
    new: str


def renames_in(state) -> list:
    """一行 state 里的全部「node 改名」(按出现次序)。识别同 decisions。"""
    if not isinstance(state, str):
        return []
    ms = _mask_quotes(state)
    return [Rename(_g(state, m, 1), _g(state, m, 2), _g(state, m, 3)) for m in _RE_RENAME.finditer(ms)]


def renames(session: Optional[Mapping]) -> dict:
    """会话段里记下的全部 node 改名:{旧名: 现在的名字}。按记下的日期先后(同一天按行、句的先后)排,后记的盖住先记的;
    改过几次的顺着走到最后一个名字(A→B、B→C 时 A、B 都对到 C);改回去的(A→B 之后又 B→A),新名又成了现在的名字,
    不再对到别处(只剩 B 对到 A)。"""
    found = []
    for i, row in enumerate((session or {}).get("conditions") or []):
        for k, r in enumerate(renames_in(row.get("state"))):
            found.append((r.date, i, k, r))
    step = {}
    for *_, r in sorted(found, key=lambda x: x[:3]):
        step[r.old] = r.new
        step.pop(r.new, None)            # 新名是现在的名字:以前从它改出去的那一步作废
    return {old: current_node(old, step) for old in step}


def current_node(name: str, renamed: Mapping) -> str:
    """name 顺着改名对应(renames 的结果,或一步一步的 {旧: 新})走到现在的名字;没改过名的原样返回。"""
    seen = {name}
    while name in renamed and renamed[name] not in seen:
        name = renamed[name]
        seen.add(name)
    return name


def rename_sentence(old: str, new: str, *, app_nodes=None) -> str:
    """一句「node 改名」:`node 改名：<旧名> → <新名>`。给了 app_nodes(这个 app 现在的 node)时,新名要在里面、旧名
    不能还在(旧名还在就不是改名,是拆分或另起,由会话判、出题)。"""
    _check_node(old, "旧名")
    _check_node(new, "新名", app_nodes)
    if old == new:
        raise LedgerError(f"旧名和新名一样: {old}")
    if app_nodes is not None and old in app_nodes:
        raise LedgerError(f"{old} 还是这个 app 现在的 node:旧名还在就不是改名(是拆分或另起一个),不记改名")
    return f"{RENAME_MARK}{old} → {new}"


def record_rename(path, old: str, new: str, *, where: Optional[str] = None, row: Optional[int] = None,
                  new_row: bool = False, date: Optional[str] = None, mod=None) -> str:
    """记一次 node 改名(rename_sentence;给了 mod 时核新名在 app 里、旧名不在):接在 where(缺省是新名)那一行后面,
    开头词不动;那一行还没有时 new_row=True 新起一行(where 缺省新名,from 为空,开头词 noted)。已记的改名里旧名现在
    就对到这个新名时不重写(按现在的对应比,不按句子比:改回去之后再改过来要照记)。"""
    path, lay = _open(path)
    date = _date(date)
    sentence = rename_sentence(old, new, app_nodes=_app_nodes(mod))
    if renames(lay.sess()).get(old) == new:
        return "已经记了这次改名(旧名现在就对到这个新名),没写"
    where = where or (None if row is not None and not new_row else new)
    return _record_sentences(path, lay, [sentence], where=where, row=row, new=new_row, from_ids=(),
                             head="noted" if new_row else None, date=date, mod=mod)


# ── 旧反馈标准化那一批 ──
_BATCH_RE = r"[A-Za-z0-9_]+-\d{8}T\d{6}\.\d{3}Z-[1-9]\d*"      # 批次文件名去掉 .json(store 的批次文件名)
_BATCH = re.compile(rf"^{_BATCH_RE}$")
_RE_STANDARDIZE = re.compile(_D + re.escape(STANDARDIZE_MARK) + rf"批次 ({_BATCH_RE})"
                             r"；表 ([^；\s「」]+)(；用户答题：(?=「))?")


@dataclass(frozen=True)
class Standardization:
    """条件行里的一句「旧反馈换成新写法」:date 是记下的日期(用户认那张表、写进标注的那天);batch 是写进标注的那一批
    (批次文件名去掉 .json);table 是那张表的文件;answers 是用户每道题的回答(原话,没有为 None)。"""
    date: str
    batch: str
    table: str
    answers: Optional[str] = None


def standardize_sentence(batch: str, table: str, answers: Optional[str] = None) -> str:
    """一句「旧反馈换成新写法」:`旧反馈换成新写法：批次 <批次>；表 <表文件>[；用户答题：「<回答>」]`。批次要是批次
    文件名(去掉 .json);表文件路径不能有空白、「」、「；」;回答是用户的话(同原话,「」要成对)。旧 issue 到新组的对应
    不抄进句子:由这一批写之前、之后的值现算(path2_web/annotation/standardized.py),和批次永远一致。"""
    if not isinstance(batch, str) or not _BATCH.match(batch):
        raise LedgerError(f"批次要写成批次文件名去掉 .json(如 pc-20261201T080000.000Z-12): {batch!r}")
    if not isinstance(table, str) or not table or re.search(r"[\s；「」]", table):
        raise LedgerError(f"表文件路径不能是空的,也不能有空白、「」、「；」: {table!r}")
    out = f"{STANDARDIZE_MARK}批次 {batch}；表 {table}"
    return out + (f"；用户答题：「{_check_quote(answers, '用户的回答')}」" if answers is not None else "")


def standardizations_in(state) -> list:
    """一行 state 里的全部「旧反馈换成新写法」(按出现次序)。识别同 decisions(原话里面不认)。"""
    if not isinstance(state, str):
        return []
    ms, out = _mask_quotes(state), []
    for m in _RE_STANDARDIZE.finditer(ms):
        answers = _quoted(state, m.end())[0] if _g(state, m, 4) else None
        out.append(Standardization(_g(state, m, 1), _g(state, m, 2), _g(state, m, 3), answers))
    return out


def standardizations(session: Optional[Mapping]) -> list:
    """会话段里记下的全部旧反馈标准化(按记下的日期先后,同一天按行、句的先后);同一批记了几次只取第一次。"""
    found = []
    for i, row in enumerate((session or {}).get("conditions") or []):
        for k, s in enumerate(standardizations_in(row.get("state"))):
            found.append((s.date, i, k, s))
    out, seen = [], set()
    for *_, s in sorted(found, key=lambda x: x[:3]):
        if s.batch not in seen:
            seen.add(s.batch)
            out.append(s)
    return out


def record_standardize(path, batch: str, table: str, ids: Sequence[str], *, answers: Optional[str] = None,
                       date: Optional[str] = None, mod=None) -> str:
    """账本记一条旧反馈标准化:新起一行 noted、where none,from 是这一批换了的记录(ids,反馈与样本编号),state 是
    standardize_sentence。这一批已经记过时不重写。"""
    path, lay = _open(path)
    ids = _check_ids(ids, "换了的记录")
    if not ids:
        raise LedgerError("这一批没换任何记录:批次是不是写错了")
    sentence = standardize_sentence(batch, table, answers)
    if any(s.batch == batch for s in standardizations(lay.sess())):
        return f"已经记了这一批({batch}),没写"
    return _row_or_new(path, lay, sentence, where=NONE_WHERE, new=True, from_ids=ids, new_head="noted",
                       date=date, mod=mod)


# ───────────────────────── 定格 ─────────────────────────
def before_path(round_path) -> Path:
    """定格前存下的 mapping 原样:<round 文件去掉 .json>.mapping-before.yaml。"""
    r = Path(round_path)
    return r.with_name(f"{r.stem}.mapping-before.yaml")


def _outside_snapshot(data: bytes) -> list:
    """去掉快照那一块(只剩快照的会话段连 session: 一起去掉)之后的各行,用来核对「除快照外逐字没变」。"""
    lay = _layout(data)
    drop = set()
    b = lay.blocks.get("snapshot")
    if b is not None:
        drop |= set(range(b.start, b.end))
        if set(lay.blocks) == {"snapshot"}:
            drop |= set(range(lay.session_line, lay.region_end))
    return [l for i, l in enumerate(lay.lines) if i not in drop]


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


def write_round_snapshot(round_path, path, *, mod=None, save_before: bool = False) -> str:
    """把 round 文件里的快照写进 mapping(path),再核对除快照那一块外逐字没变;不过就用写之前的原样恢复,
    LedgerError。save_before=True 时先把写之前的原样存成 before_path(round_path)(已存在且内容不同就拒写)。
    round_path 之后这个 pattern 已经定格了新的一轮时拒写(LedgerError):账本里的快照是最新那一轮的,补写旧轮次的
    会把它换回去。"""
    later = later_rounds(round_path)
    if later:
        raise LedgerError(f"{Path(round_path).name} 之后已经定格了新的一轮({'、'.join(f.name for f in later)}):"
                          "账本里的快照该是最新那一轮的,不补写旧轮次的快照")
    rnd = json.loads(Path(round_path).read_text(encoding="utf-8"))
    path = Path(path)
    data = path.read_bytes()
    if _norm((_layout(data).session or {}).get("snapshot")) == _norm(rnd["snapshot"]):
        return "快照已经是这一份,没写"
    before = before_path(round_path)
    if save_before:
        try:
            with open(before, "xb") as f:
                f.write(data)
        except FileExistsError:
            if before.read_bytes() != data:
                raise LedgerError(f"{before} 已经存在、内容和现在的 mapping 不一样:不覆盖它(那是这一轮定格前的原样)。"
                                  "快照没写;把情况告诉用户") from None
    msg = write_snapshot(path, rnd["snapshot"], mod=mod)
    after = path.read_bytes()
    problems = []
    try:
        if _outside_snapshot(data) != _outside_snapshot(after):
            problems.append("除快照那一块以外有改动")
        written = (_layout(after).session or {}).get("snapshot") or {}
        if _norm({k: written.get(k) for k in ("seen", "samples")}) != _norm(
                {k: rnd["snapshot"].get(k) for k in ("seen", "samples")}):
            problems.append("会话段里的快照不是这个 round 文件里那份")
    except LedgerError as e:
        problems.append(str(e))
    if problems:
        _write_atomic(path, data)
        raise LedgerError(f"写快照后核对没过({';'.join(problems)}),已用写之前的原样恢复 {path}")
    return msg + (f";写之前的原样存在 {before}" if save_before else "")


def snapshot_problem(path) -> Optional[str]:
    """mapping 现在写不写得进快照(会话段的版式认不认得出、满不满足模块说明「前提」,如会话段不是最后一个顶层键):
    写不进返回原因,写得进为 None。定格前(freeze_round)与开头判断、续跑(round_checks.opening / resume)都用它,
    两处口径一样——开头判断放行了、定格却拦下,会话就会在两条命令之间打转。只读。"""
    try:
        _layout(Path(path).read_bytes())
    except LedgerError as e:
        return str(e)
    except OSError as e:
        return f"读不了 {path}: {e}"
    return None


def freeze_round(pattern: str, round_path, *, no_app: bool = False, cfg=None, registry=None,
                 code_version=None) -> tuple[dict, str]:
    """定格一条命令做完:先看 mapping 写不写得进快照(会话段不在末尾、写法认不出等,这时不定格)→
    revision.start_round(它的各种拦截照旧)→ 存 mapping 原样到
    <round 文件去掉 .json>.mapping-before.yaml → 用本模块写快照 → 核对除快照那一块外逐字没变,不过就用原样恢复、
    LedgerError。no_app=True(还没有 app)时只定格、不写 mapping。cfg 只决定读哪份标注与行情(改指标注副本时传
    with_annotation_dir 换过的);mapping 照旧写这份代码里 app 的那份。code_version 原样交给 start_round 写进
    round 文件(定格脚本给 code_version.round_code_version 的结果)。返回 (round 文件内容, 一段说明)。
    start_round 打印的「把下面这段写进 mapping」那几行吞掉不印(写入已由这里做)。"""
    from path2_web.annotation import revision
    registry = revision._registry() if registry is None else registry
    found = None if no_app else revision._find_mapping(pattern, registry)
    if found is not None:      # 写快照的前提不满足就先别定格:否则 round 文件写了、快照写不进去
        problem = snapshot_problem(mapping_mod.mapping_path(found[1]))
        if problem is not None:
            raise LedgerError(f"还没定格(没写 round 文件):mapping.yaml 现在写不进快照——{problem}")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rnd = revision.start_round(pattern, round_path, no_app=no_app, cfg=cfg, registry=registry,
                                   code_version=code_version)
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
    return rnd, "\n".join(notes + [msg])


# ───────────────────────── 抽看的回答 ─────────────────────────
def record_pool_answer(pool_path, symbol: str, answer: str, note: Optional[str] = None) -> str:
    """抽看(pool_sample.py)的回答记进抽样文件:只改这只股票那个买点的 answer、note(note 不给就清空),
    其余逐项不变;先写临时文件、读回来核对再换上去。answer 只能是 yes / no / unsure;note 同账本的文字校验。"""
    path = Path(pool_path)
    if answer not in POOL_ANSWERS:
        raise LedgerError(f"回答只能是 yes / no / unsure: {answer!r}")
    note = check_text(note, "原话") if note is not None else None
    doc = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    hits = [i for i, x in enumerate(doc.get("samples") or []) if x.get("symbol") == symbol]
    if len(hits) != 1:
        raise LedgerError(f"{path.name} 里{'没有' if not hits else '不止一个'} {symbol} 的买点")
    new = copy.deepcopy(doc)
    new["samples"][hits[0]]["answer"] = answer
    new["samples"][hits[0]]["note"] = note

    def check(_tmp, back: str) -> list:
        got = yaml.safe_load(back)
        return [] if got == new else ["写出来的抽样文件读出来和要写的不一样"]
    text = yaml.safe_dump(new, allow_unicode=True, sort_keys=False, width=1000)
    _write_atomic(path, text.encode("utf-8"), check)
    return f"{symbol} {new['samples'][hits[0]].get('date')} 记了 {answer}" + (f"（{note}）" if note else "")
