"""旧格式的会话账本(mapping.yaml 的会话段没有 format 键,snapshot / conditions / tags / verdicts 四块):识别,和换快照。

现在的账本是新格式(path2_web/annotation/ledger.py:只存现在的值,skill 的东西和用户说的分开存),会话记账只经它。
旧格式只有早先各轮存下的 mapping 原样里还有,本模块让它们照样读得出:
- 读旧账本:ledger.py 把旧格式转成新形状(convert_legacy)时,用这里的识别函数认出每一句;重放数记录(record_kinds)
  也用它们;
- 定格在旧格式的账本上换快照那一块(write_snapshot,ledger.write_snapshot 转过来),其余逐字不动、不转格式。
没有别的写法:条件、标签、逐天判断在旧格式上只读。新格式的会话段(有 format 键)本模块一律不认(_layout 拒)。
拒写的异常、落盘的做法、查特征与条目这几样,ledger.py 也用这里的(LedgerError、_write_atomic、_first_comment、find_feature、
parse_part、_feature_item、_app_nodes)。

换快照的前提
------------
- 文件读得出(yaml 能解析)。读不出时本模块无从下手,由会话手修到读得出(skill 唯一允许手改会话段的情形)。
- 会话段是文件里最后一个顶层键,且写成块状(`session:` 单独一行,子键在下面缩进)。否则拒写,请会话先把它挪到
  末尾。还没有会话段时,写入的那一块连同 `session:` 加在文件末尾。
- 会话段各块、条件各行、标签与逐天判断各条的文本,单独解析出来要和整份文件解析出的一样;对不上(写法奇怪到
  认不出界线)就拒写,不猜。

换快照的做法(一个事务:任何一步不过就不落盘,原文件逐字不变)
------------------------------------------------------------
1. 读原文件,认出会话段各块在第几行;
2. 只换快照那一块(整块换,里面的注释不保留;没有就插在会话段开头)。其余文本一个字节不动(文件末尾缺换行、又要在
   末尾加东西时,补一个换行);
3. 写进同一目录的临时文件,读回来校验,三样都满足才 os.replace 换上去:
   - 形状:yaml 读得出,会话段仍是最后一个顶层键,会话段以外的键读出来和写之前相等,会话段形状检查没问题
     (mapping._session_problem);给了 app 模块时再用 mapping._read_one 读临时文件,mapping 的问题和写之前一样
     (写之前已有的问题不拦:定格不拦 mapping 的问题,第 0 步说留到改 app 那一步修),会话段问题为 None;
   - 只动了该动的:和写之前逐行比(difflib),变动只落在快照那一块里;
   - 读出来对:写后的会话段读出来,等于「写之前的会话段 + 新快照」。
   换上去之前再核一次原文件没被别人改过。

条件行 state 的写法
-------------------
一律是「开头词 日期 理由」,整句加半角双引号;接着写的在末尾加「;日期 内容」。开头词是 HEADS 九个(下表)。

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

固定句(写在 state 里;识别认这些句子,不认开头词,见 decisions 等)
----------------------------------------------------------------
句子里的标点按下面原样(全角):
- 出局核对、上限题的作答:`出局核对：用户定为 setback|invalidation[，原话「…」][；<改法>]`(上限题答「就按这个
  上限」记 invalidation,答「改成能回来」记 setback);
- 两轮之间的决定:`两轮之间用户定：「<原话>」[；图：<股票 日期、…>][；按 setback 理解|；用户明说这样就算这次失败]
  [；待下一轮实施][；<补充>]`(「待下一轮实施」只在开头词是 pending 的行上有;两个固定标志至多一个:
  「按 setback 理解」是用户只说了「以后别买」、没明说这一次从此不买;「用户明说这样就算这次失败」是用户明说了这样就算
  这次失败,只有它撑得住回不来的写法);
- 两轮之间对逐天说的话:`两轮之间用户说：「<原话>」；<股票 日期、…> 记还算|不算[；按 setback 理解]`;为「还算」新起
  的 pending 行写 `两轮之间用户说还算：「<原话>」；<股票 日期、…> 记还算；拟改：<…>（会话拟，未经用户同意）
  [；按 setback 理解]`;
- 升级题:`升级题（<组名>）：用户定为接受` / `……用户定为这一类当天看不出` / `……用户定为换个译法` /
  `升级题（<组名>）：用户选去图上标（<股票 日期、…>）`(组名:旧反馈是 issue 名,一行一行写的反馈是特征组(特征编号)、
  共享标识或 <反馈编号>/<行号>;一行的 from 可能跨几组,答的是哪一组只认句子里写的,识别出的 Decision.ids 就是它;
  更早的写法没有括号,ids 为空);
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
  [、…]）]`。会话写条件时自己声明的;
- node 改名(由 renames_in、renames 认):`node 改名：<旧名> → <新名>`。标注里的行首、切法记录和账本里的 where 存的是
  旧名,按它找到新名;
- 用户同意不再作数:`用户同意不再作数（<反馈编号、…>）：「<原话>」`;
- 旧反馈标准化那一批(由 standardizations_in 认、不进 decisions):`旧反馈换成新写法：批次 <批次文件名去掉 .json>；表 <表文件>
  [；用户答题：「<回答>」]`,在 noted 行上(where none,from 是这一批换了的记录);
- 引特征条目(条件行写明它对的是哪个特征的哪一条,由 cites 认、不进 decisions):
  `引特征条目（会话读出|用户定）：<特征编号>「<特征名>」<段> <n>[ / 口径 <m>]，拿来挡|拿来要求`。括号里写这条条件对
  哪一条是谁认的:「会话读出」(会话照条件的写法认的),用户在题里答了的写「用户定」。段是 都要有 / 有一种就算 / 辅证 /
  反证,写法同特征定义(path2_web/annotation/feature_definition.py)里那一条的 part;
  认编号,名字只给人看(改名不影响)。
  「拿来挡」= 这一条成立就不买(如「没派发才买」的 no_dump),「拿来要求」= 这一条成立才买。写下之后那一条被删了,
  这句照样留着。
- 会话取的读法(用户原话有几种读法时会话取的那一种;由 readings 认、不进 decisions):
  `读法（会话读出）：<记录编号>/<行号> #<那一行的指纹> 读作：<读法>`(记录是反馈或样本)。行号照 note_lines「note 的行」(只有一行的写 1);指纹是记下时那一行字的 note_lines.line_mark,用户的原话留在标注里、不抄
  进账本,那一行后来改了字,摘要比对指纹就看得出这条读法已经不指原来那句。读法是会话自己的话,取到下一句之前。
每句前面紧贴「日期 」(第一句在开头词后面,接着写的在「；」后面),识别时连日期一起取出。原话可以连着几段
「…」「…」,识别时一并取出。识别只看原话以外的部分:成对的「…」里面先遮掉再找固定句和标志,所以原话里出现的
固定句、标志(用户的话里本来就可能有「setback」这类词)不会被认成固定句;找不到成对」的「不遮。

旧行兼容:现有账本里的「出局核对：用户定为 setback」「两轮之间用户定：「…」」「两轮之间用户说：「…」」
「升级题：用户定为……」照新句子的写法认得出;只写了「出局核对：」没写「用户定为」、只写「用户定为 invalidation」
没写「出局核对：」、或写成「两轮之间（…）用户提了」的行认不出。

公开的东西
----------
- 常量:HEADS、IN_APP_HEADS、CUT_ANSWERS、CUT_TO、CUT_PREVAIL、CUT_ENDS、CITE_USES、CITE_BY;异常 LedgerError(ValueError);
- 识别:decisions(一行 state 里的全部固定句)、cites(引特征条目)、readings(读法)、feature_sources(出自特征)、cut_refs
  (对着切法记录)、reads(读哪一段)、renames_in / renames / current_node(node 改名)、standardizations_in(旧反馈标准化
  那一批)、head_of(开头词);
- 换快照:write_snapshot(第一个参数是 mapping 文件路径,显式传、不查注册表;mod 是这个 app 的模块,给了才做
  mapping._read_one 那一项校验),返回一段给会话看的说明,已经是这一份时不写文件;_outside_snapshot(去掉快照那一块之后
  的各行,ledger.write_round_snapshot 核对旧格式用)。
"""
from __future__ import annotations

import datetime as dt
import difflib
import os
import re
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Mapping, Optional, Sequence

import yaml

from path2_web import mapping as mapping_mod

# ───────────────────────── 词表 ─────────────────────────
HEADS = ("from_definition", "from_choice", "by_session", "unmeasured", "for_tuning",
         "declined", "not_worth", "noted", "pending")
# 条件在 app 里的开头词(摘要「还没评的日子」只把这几种行算作这条反馈译出的条件)
IN_APP_HEADS = ("from_definition", "from_choice", "by_session", "unmeasured", "for_tuning")
SESSION_ORDER = ("snapshot", "conditions", "tags", "verdicts")
VERDICT_WORDS = {"还算": mapping_mod.VERDICT_UPHELD, "不算": mapping_mod.VERDICT_CLEARED,
                 mapping_mod.VERDICT_UPHELD: mapping_mod.VERDICT_UPHELD,
                 mapping_mod.VERDICT_CLEARED: mapping_mod.VERDICT_CLEARED}

_KEY_LINE = re.compile(r"^([A-Za-z_]\w*)\s*:(\s.*|)$")


class LedgerError(ValueError):
    """拒写:原文件没动。消息是给会话看的一句中文,写明为什么、怎么办。"""


# ───────────────────────── 输入校验 ─────────────────────────
# check: verdict
def check_text(text, what: str = "文字") -> str:
    """一段要写进账本的文字:非空、一行、不含半角双引号。返回去掉首尾空白的文字。"""
    if not isinstance(text, str) or not text.strip():
        raise LedgerError(f"{what}是空的")
    if '"' in text:
        raise LedgerError(f"{what}里有半角双引号 \"：原话里的引号改用「」括")
    if "\n" in text or "\r" in text:
        raise LedgerError(f"{what}要写成一行(里面有换行)")
    return text.strip()


# 固定句的开头与标志
SETBACK_MARK = "按 setback 理解"     # 两轮之间用户只说了「以后别买」、没明说这一次从此不买:按暂时利空写成能回来的
INVALIDATION_MARK = "用户明说这样就算这次失败"   # 两轮之间用户明说这样就算这次失败:撑得住回不来的写法
CITE_MARK = "引特征条目（"          # 条件行写明它对的是哪个特征的哪一条
READING_MARK = "读法（会话读出）"     # 会话对用户原话某一行取的读法
FEATURE_SOURCE_MARK = "出自特征 "     # 条件行出自哪个特征
CUT_REF_MARK = "对着切法记录 "        # 条件行、切法行对着哪几份切法记录
READS_MARK = "读哪一段："             # 条件读的是哪个 node 的段、从哪一行推出
RENAME_MARK = "node 改名："           # node 改名时旧名到新名的对应
STANDARDIZE_MARK = "旧反馈换成新写法："  # 旧反馈标准化那一批
CITE_USES = {"block": "挡", "require": "要求"}   # 条件怎么用那一条:成立就挡 / 成立才过
CITE_BY = {"session": "会话读出", "user": "用户定"}  # 这条条件对哪一条是谁认的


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


# check: verdict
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


# check: verdict
def _layout(data: bytes) -> _Layout:
    """认出会话段的版式;认不出、或不满足前提(模块说明「换快照的前提」)时 LedgerError。"""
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
    if isinstance(session, dict) and "format" in session:
        raise LedgerError("会话段是新格式(有 format 键):旧格式的写与识别不认它,经 path2_web/annotation/ledger.py 写")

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


# check: verdict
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
    """一次写入要换的那一段:原文件的 [start, end) 行换成 new(插入时 start == end);允许变动的就是这一段。"""
    lay: _Layout
    start: int
    end: int
    new: list

    def text(self) -> str:
        """换过之后的全文;在文件末尾加东西时补上末尾换行。"""
        lines = self.lay.lines
        out = lines[:self.start] + self.new + lines[self.end:]
        return "\n".join(out) + ("\n" if self.lay.final_nl or self.end == len(lines) else "")

    def outside(self, text: str) -> list:
        """换过之后的全文和原文件逐行比:落在这一段以外的变动,返回原文件里的行号(从 1 起)。"""
        new = text.split("\n")[:-1] if text.endswith("\n") else text.split("\n")
        ops = difflib.SequenceMatcher(None, self.lay.lines, new, autojunk=False).get_opcodes()
        return [i1 + 1 for tag, i1, i2, _j1, _j2 in ops if tag != "equal" and not (self.start <= i1 and i2 <= self.end)]


def _app_name(mod) -> str:
    parts = getattr(mod, "__name__", "").split(".")
    return parts[-2] if len(parts) >= 2 else parts[-1]


def _verify(edit: _Edit, text: str, expected: dict, mod, tmp: Path, before) -> list:
    """写后校验(模块说明「换快照的做法」第 3 步),返回不过的各项(空 = 都过)。"""
    try:
        raw = yaml.safe_load(text)
    except yaml.YAMLError as e:
        return [f"写出来的文件读不出({type(e).__name__})"]
    if not isinstance(raw, dict) or not raw:
        return ["写出来的文件读出来不是键值"]
    out = []
    if list(raw)[-1] != "session":
        out.append("会话段不再是最后一个顶层键")
    old_rest = [(k, v) for k, v in edit.lay.raw.items() if k != "session"]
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
    bad = edit.outside(text)
    if bad:
        out.append(f"改动落到了这次不该碰的地方(原文件第 {', '.join(map(str, bad[:5]))} 行附近)")
    if mod is not None and before is not None:
        after = mapping_mod._read_one(_app_name(mod), mod, path=tmp)
        if after is None or after["problem"] != before["problem"]:
            out.append(f"mapping 的问题变了: 写之前 {before['problem']!r},写之后 {after and after['problem']!r}")
        if after is not None and after["session_problem"] is not None:
            out.append(f"会话段问题: {after['session_problem']}")
    return out


# check: verdict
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


def _commit(path: Path, edit: _Edit, expected: dict, mod, what: str) -> str:
    """校验通过才换上去;返回 what。"""
    before = mapping_mod._read_one(_app_name(mod), mod, path=path) if mod is not None else None

    def check(tmp: Path, back: str) -> list:
        problems = _verify(edit, back, expected, mod, tmp, before)
        if not problems and path.read_bytes() != edit.lay.data:
            problems = ["mapping.yaml 在写的过程中被别处改过;重跑这条命令"]
        return problems
    _write_atomic(path, edit.text().encode("utf-8"), check)
    return what


# check: verdict
def _open(path) -> tuple[Path, _Layout]:
    path = Path(path)
    if not path.is_file():
        raise LedgerError(f"没有这个 mapping 文件: {path}")
    return path, _layout(path.read_bytes())


# ───────────────────────── 换快照那一块 ─────────────────────────
def _block_at(lay: _Layout, key: str) -> int:
    """缺这一块时插在哪一行之前:次序在它后面的第一块之前,没有就是会话段末尾。"""
    rank = SESSION_ORDER.index(key)
    later = [b.start for k, b in lay.blocks.items() if k in SESSION_ORDER and SESSION_ORDER.index(k) > rank]
    return min(later) if later else lay.region_end


def _snapshot_edit(lay: _Layout, body: list) -> _Edit:
    """快照整块换成 body;缺这一块就插进去;连会话段都没有就连同 session: 加在文件末尾。"""
    new = [f"{' ' * lay.child_indent}snapshot:"] + body
    if "snapshot" in lay.blocks:
        b = lay.blocks["snapshot"]
        return _Edit(lay, b.start, b.end, new)
    if lay.session_line is None:
        return _Edit(lay, len(lay.lines), len(lay.lines), ["session:"] + new)
    at = _block_at(lay, "snapshot")
    return _Edit(lay, at, at, new)


NONE_WHERE = "none"     # 没点 node 的行的 where:是占位、不是名字,几行都可以写它


# check: verdict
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
    edit = _snapshot_edit(lay, _snapshot_lines(lay.child_indent, snap)[1:])
    return _commit(path, edit, {**lay.sess(), "snapshot": snap}, mod,
                   f"快照已写进 {path}(只换了 snapshot 那一块)")


# ───────────────────────── 固定句 ─────────────────────────
# 出局核对、上限题的选择:setback(好转了照样买,改成能回来的写法)/ invalidation(这次从此不买,保持回不来的写法;
# 上限题答「就按这个上限」也是它)。别的内容进原话或改法。
OUTBOUND_CHOICES = ("setback", "invalidation")


ESCALATION_ANSWERS = {"accept": "接受", "hindsight": "这一类当天看不出", "retranslate": "换个译法"}


# 切法题的作答(用户在题里选的):不带参数的几种 → 句中的字;另有两种带参数的:to:<node>(这几根归 <node>)、
# prevail:<编号>(以那一处为准,编号是切法记录 c-…、反馈或样本 f-… / s-…,可带 /<行号>)。
CUT_ANSWERS = {"change": "改切法", "keep": "现在的切法对",
               "intended": "有意改，照用户拨的", "casual": "随手拨的，照原来的认法",
               "separate": "这几根是单独的一段",
               "absent": "否认的那段根本不该有", "merge": "否认的那段并进前一次就对了",
               "text_dates": "原话里的日期就是这一块的起止"}
CUT_TO, CUT_PREVAIL = "to:", "prevail:"
CUT_ENDS = {"start": "起点", "end": "终点"}       # 作答说的是哪一头(如「差一根无所谓」记 keep 并写明是终点)
_NODE_RE = r"[A-Za-z_][A-Za-z0-9_]*"
_MACHINE_RE = r"[^\s,，、:：/（）；「」]+"      # 记录编号里的机器名(c- / f- / s- 后面、-<n> 前面那段)
_PLACE_RE = rf"[cfs]-{_MACHINE_RE}-\d+(?:/\d+)?"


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


# ───────────────────────── 引特征条目 ─────────────────────────
# check: verdict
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


# check: verdict
def parse_part(item) -> tuple:
    """「有一种就算 1」「有一种就算 1 / 口径 1」(空白可多可少)→ (段, 编号, 口径编号或 None);写法不对 → LedgerError。"""
    m = _PART.match(item if isinstance(item, str) else "")
    if m is None:
        raise LedgerError(f"条目要写成「<段> <编号>」或「<段> <编号> / 口径 <编号>」,段是 都要有 / 有一种就算 / 辅证 / "
                          f"反证: {item!r}")
    return m.group(1), int(m.group(2)), (int(m.group(3)) if m.group(3) else None)


# check: verdict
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


# check: verdict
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


# ───────────────────────── 会话取的读法 ─────────────────────────
_RE_READING = re.compile(_D + READING_MARK + r"：([fs]-[^\s,，、:：/]+-\d+)/(\d+) #([0-9a-f]{6}) 读作：")


@dataclass(frozen=True)
class Reading:
    """条件行里的一句「读法（会话读出）」:会话对记录 fid(反馈 f-… 或样本 s-…)的 note 第 line 行取的读法 text。
    mark 是记下时那一行字的短指纹(note_lines.line_mark):那一行后来改了字,指纹对不上,这条读法就不再指原来那句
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


# ───────────────────────── 特征、切法记录、读哪一段、node 改名 ─────────────────────────
# 一行一行写的反馈(行首 + 原话)上,条件行另能记四样(原子反馈 spec 第 12 节「账本」):出自哪个特征、对着哪几份切法
# 记录、读的是哪个 node 的段、node 改名的对应。用户的陈述留在标注里,这里只记编号、地址、node 名和特征编号(连同写下
# 时的名字,只给人看)。都只在写下时核对得上标注或 app;后来那份记录删了、那一行改了、特征改了名,句子照样留着。
_CUT_ID_RE = rf"c-{_MACHINE_RE}-\d+"
_LINE_RE = rf"[fs]-{_MACHINE_RE}-\d+/\d+"


def _app_nodes(mod) -> Optional[set]:
    """这个 app 现在的全部 node(含子结构 node);没给 app 模块(试跑)时 None,不核。"""
    return None if mod is None else set(mapping_mod._dag_index(mapping_mod._spec(mod)))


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


# ── 旧反馈标准化那一批 ──
_BATCH_RE = r"[A-Za-z0-9_]+-\d{8}T\d{6}\.\d{3}Z-[1-9]\d*"      # 批次文件名去掉 .json(store 的批次文件名)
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


def standardizations_in(state) -> list:
    """一行 state 里的全部「旧反馈换成新写法」(按出现次序)。识别同 decisions(原话里面不认)。"""
    if not isinstance(state, str):
        return []
    ms, out = _mask_quotes(state), []
    for m in _RE_STANDARDIZE.finditer(ms):
        answers = _quoted(state, m.end())[0] if _g(state, m, 4) else None
        out.append(Standardization(_g(state, m, 1), _g(state, m, 2), _g(state, m, 3), answers))
    return out


# ───────────────────────── 定格用 ─────────────────────────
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
