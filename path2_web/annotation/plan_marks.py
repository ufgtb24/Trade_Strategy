"""处理清单 .plan.md 里的标记:会话在自己的 .plan.md 里用固定格式写明每条覆盖了哪些编号、每道题怎么答的、
出局清单,本模块把它们解析成结构化结果(轮次检查据此核对清单漏项;会话账本挂 redefined 前据此找用户同意的记录)。

标记只写在 .plan.md 里,给用户看的清单不带:每个标记是单独一行的 HTML 注释(Markdown 渲染时看不见),以 `<!-- @`
起头、`-->` 结尾,不跨行,也不和正文写在同一行(写在同一行的报错)。其余文字(清单全文、题目、说明)本模块不读,
只认三段的段名。

三段的段名
----------
清单正文里三行段名,各出现一次、按这个次序:`一、我这一版直接改`、`二、要你定`、`三、这一轮不改`(行首可带 Markdown
的 # 或 *,后面可跟「(a 条)」之类)。一个标记属于它上面最近的那个段名;中间隔着别的 Markdown 标题(# 开头的行,
如「## invalidation 一节」)就不再属于任何一段。

标记(N 是清单里那一条的序号,和正文里「N.」一致;编号之间用空格,也可用逗号、顿号)
------------------------------------------------------------------------------------
    <!-- @covers N: <编号> <编号> ... -->           第 N 条覆盖了哪些编号;每条一个,写在这一条末尾,必须在某一段里
    <!-- @answer N: <编号> ... => <所选项或原话> -->  第 N 题的回答:覆盖的编号、他选的那一项(或原话)
    <!-- @days N: <反馈编号> 还算|不算 <日期> ... --> 逐天题的回答:这条反馈的这几天他答还算 / 不算(一条反馈一种答
                                                   法一行;同一题可有好几行)
    <!-- @redefined N: <反馈编号> ... => 「原话」 -->  他在第 N 题同意这几条反馈「不再作数」(redefined 的依据;
                                                   原话必须用「」括,同账本里那句)
    <!-- @defer N: <理由> -->                         第 N 条延到下一轮(超出一轮题数上限等)
    <!-- @withdraw legacy:K: <理由> -->               上一份报告「下一轮要问你的」第 K 条不再成立,撤掉
    <!-- @only cut|tuning -->                         这一轮是只做一件事的一轮(只改切法 / 只调参);全文至多一个。
                                                   升级计数跳过这一轮的报告
    <!-- @unchecked N: <理由> -->                     第 N 条出题前没核对(核对或逐天判读缺了、app 已改过、核不了
                                                   清单里那一版);只认第一段与第二段答了的条,app 改过时才认
    <!-- @outbound -->                                出局清单块开始(全文恰好一个;没有回不来的写法也要写,块里留空)
    <!-- @out <名字>: definition 「<定义原话>」 -->     一处回不来的写法,撑着它的是 pattern 定义里的这句原话
    <!-- @out <名字>: ledger <where> -->              旧写法,照读;一律撑不住(回不来的写法只认定义里他明说的那句)
    <!-- @out <名字>: none [<说明>] -->               没有用户的话撑着(会话自己定的上限都属于这一类)
    <!-- @end -->                                     出局清单块结束

answer / days / redefined / defer 的 N 必须是第二段里某条 @covers 的序号(题只出第二段);days、redefined 点名的
反馈必须在第 N 条的 @covers 里(逐天题写 unjudged:<反馈编号> 也算);同一条不能既有 @defer 又有回答。代码块(``` 围起来的几行)里的标记不解析,段名也不认。

编号的写法(@covers、@answer 里用)
---------------------------------
- 反馈 f-<机器>-<n>、样本 s-<机器>-<n>、特征 w-<机器>-<n>(就是摘要里的编号);
- 账本里的待办:`pending:<待办编号>`(如 pending:t-1);旧格式账本的待实施行仍写 `pending:<那一行的 where>`;
- 上一份报告「下一轮要问你的」第 K 条(摘要里的遗留题号):`legacy:K`;
- 该升级的组:`escalate:<组名>`(组名同摘要「升级」:旧写法的反馈是 issue 名——带 issue 值的写 issue 值,如 i-pc-1,
  不带的写它那一处的反馈编号;一行一行写的是特征组的特征编号 w-…、共享的一行的共享标识,或 `<反馈编号>/<行号>`);
- 抽看(看你没标过的股票)答「不是」的买点:`pool:<股票>/<YYYY-MM-DD>`;
- 同一次形状上有还没评日子的反馈,它的逐天题:`unjudged:<反馈编号>`(只写在那道逐天题的条上;这条反馈本身的编号照常
  另要去处。出题前的检查据此认哪几条是这一轮要问的逐天题,要先判读);
- 出局清单里要问的那一处:`out:<出局清单里的名字>`;
- 提到特征名、却没引它任何一条的条件(摘要「提到特征名、没引它任何一条的条件」那一节):`cite:<where>/<特征编号>`;
- 旧写法(不带 lines)记录 note 的第 K 行(note 有几行时,每一行另要一个去处;行号见下「note 的行」):
  `line:<记录编号>/<K>`,记录编号是反馈 f-… 或样本 s-…;
- 原话里的引用(一行一行写的和旧写法都有;行号同上,一行一行写的就是 lines 的下标,从 1 起,同摘要「逐行的行首」):
  - 第 K 行里第 N 处引用(主动引用、自动匹配一起按位置数,没接上的主动引用也占号,退出的不占号;号同摘要「逐行的
    行首」「按特征分组」):`mention:<记录编号>/<K>/<N>`;
  - 一个特征在这一轮里被引用的全部各处(反馈、盲看标记、正样本的原话都算),一次覆盖:`feature-group:<特征编号>`;
    没接上的主动引用(没有特征编号)不进任何特征组,只能逐处写 mention:;
- 一行一行写的记录:
  - 第 K 行里引用之外的字(去掉标点、空白后还剩字的才要):`text:<记录编号>/<K>`;
  - 第 K 行行首挂的现象时段:`stretch:<记录编号>/<K>`;
- 切法记录(按记录编号 c-…,不论挂没挂反馈、样本):拨过或认可的 `cut:<编号>`,否认 `deny:<编号>`,补认 `add:<编号>`
  (前缀要和那份记录的种类对上)。
按原子写的旧写法 `atom:<记录编号>/<K>/<A>`、`atom-group:<原子的字>`、`escalate:atom:<原子的字>` 不再收
(.scratch/feature-unification/spec.md agent 默认 D27),写了就报认不出、说明换成哪种。组名里有空格、逗号、顿号时,
把它用「」括起来(`escalate:「…」`):解析时「」里面不切开,随后去掉这对「」。
出局清单里的名字是会话起的短名(通常就是 where 名,如 plateau.new_hold;detector 的截断写 node 名加短名)。

note 的行(note_lines、old_note_lines、line_problem、line_mark、line_token;处理清单的 line: 编号、账本里记的读法、
摘要里的行号共用)
--------------------------------------------------------------------------------------------------------
note 按换行拆开,第 K 行就是第 K 段(从 1 起;只有空白的行也占一个号,但不算一行话、不要求去处)。不认用户自己写
的「1.」「2.」:有的 note 没写编号。行号与标准化后一行一行的写法(lines)的下标一致:旧 note 只在已有的换行处拆。
要逐行给去处的只有旧写法(不带 lines)里有字的行不止一行的 note(old_note_lines);一行一行写的新写法按引用与引用之外
的字核(has_words),单行 note 由记录编号本身覆盖;两种写法里的引用都另要逐处的去处。
line_mark 是一行字的短指纹(去掉首尾空白后的 sha1 前 6 位):账本里的读法连同它记下,那一行的字后来改了,摘要据此
看得出这条读法指的已不是原来那句。

结构化结果(parse_plan / read_plan 返回 PlanMarks)
------------------------------------------------
- sections:{段号 1/2/3: 段名所在行号};
- items:{序号: Item(number, section 段号, tokens 编号元组, line 行号)};
- answers:[Answer(item, tokens, choice, line)];
- days:[DaysAnswer(item, feedback, verdict 'upheld'/'cleared', days 日期元组, line)];
- redefined:[Redefined(item, feedback 反馈编号元组, said 原话, line)];
- deferred:{序号: Defer(item, reason, line)};withdrawn:{K: Withdraw(legacy, reason, line)};
- only:只做一件事的一轮是哪一件('cut' / 'tuning'),不是这种轮次为 None;
- unchecked:{序号: Defer(item, reason, line)}:写明出题前没核过的条(app 改过之后才发现缺核对);
- outbound:[OutEntry(name, kind 'definition'/'ledger'/'none', quote, where, note, line)];
- 方法 covering(编号) → 覆盖它的 Item 列表;answered(序号) → 第 N 题有没有回答(answer / days / redefined 任一)。
行号从 1 起。

出错
----
标记写错、缺段名、缺出局清单块、编号认不出、序号对不上、同一天既答还算又答不算,都收进 PlanMarkError.problems
(每项一句「第 L 行:…」或「全文:…」),一次报全。
"""
from __future__ import annotations

import datetime as dt
import hashlib
import unicodedata
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Mapping, Optional

SECTIONS = {1: "一、我这一版直接改", 2: "二、要你定", 3: "三、这一轮不改"}
VERDICTS = {"还算": "upheld", "不算": "cleared", "upheld": "upheld", "cleared": "cleared"}

_MARK = re.compile(r"^<!--\s*@(\S+)\s*(.*?)\s*-->$")
_HEADING = re.compile(r"^#{1,6}\s")
_NUM = re.compile(r"^(\d+)\s*:\s*(.*)$")
_ID = re.compile(r"^[fsw]-[^\s,，、:：/]+-\d+$")
_FID = re.compile(r"^f-[^\s,，、:：/]+-\d+$")
_RID = re.compile(r"^[fs]-[^\s,，、:：/]+-\d+$")
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_CID = re.compile(r"^c-[^\s,，、:：/]+-\d+$")
CUT_PREFIXES = ("cut", "deny", "add")     # 切法记录的编号前缀:就是它的种类名(heads.cut_form)
FEATURE_GROUP = "feature-group"           # 一个特征被引用的全部各处一次覆盖的编号前缀
ONLY_KINDS = ("cut", "tuning")             # @only 的两种:只改切法 / 只调参
UNJUDGED = "unjudged"                     # 逐天题的编号前缀:unjudged:<反馈编号>,这一条是这条反馈的逐天题
_TOKEN_FORMS = ("f-…/s-…/w-… 编号、pending:<待办编号>、legacy:<号>、escalate:<组名>、pool:<股票>/<日期>、unjudged:<反馈编号>、"
                "out:<出局清单里的名字>、cite:<where>/<特征编号>、line:<记录编号>/<行号>、"
                "mention:<记录编号>/<行号>/<第几处引用>、feature-group:<特征编号>、text:<记录编号>/<行号>、"
                "stretch:<记录编号>/<行号>、cut: / deny: / add:<切法记录编号>")
_OLD_ATOM = ("按原子写的旧写法不再收:一处引用写 mention:<记录编号>/<行号>/<第几处引用>(号照摘要「逐行的行首」),"
             "一个特征的全部各处写 feature-group:<特征编号>,升级的组写 escalate:<组名>(特征组的组名是特征编号)")
_TOKEN = re.compile(r"(?:「[^」]*」|[^\s,，、「])+")


class PlanMarkError(ValueError):
    """.plan.md 的标记有错;problems 是每一处的说明。"""

    def __init__(self, problems: list):
        self.problems = list(problems)
        super().__init__("处理清单的标记有错:\n" + "\n".join(f"- {p}" for p in self.problems))


@dataclass(frozen=True)
class Item:
    number: int
    section: int
    tokens: tuple
    line: int


@dataclass(frozen=True)
class Answer:
    item: int
    tokens: tuple
    choice: str
    line: int


@dataclass(frozen=True)
class DaysAnswer:
    item: int
    feedback: str
    verdict: str
    days: tuple
    line: int


@dataclass(frozen=True)
class Redefined:
    item: int
    feedback: tuple
    said: str
    line: int


@dataclass(frozen=True)
class Defer:
    item: int
    reason: str
    line: int


@dataclass(frozen=True)
class Withdraw:
    legacy: int
    reason: str
    line: int


@dataclass(frozen=True)
class OutEntry:
    name: str
    kind: str
    quote: Optional[str]
    where: Optional[str]
    note: Optional[str]
    line: int


@dataclass
class PlanMarks:
    sections: dict = field(default_factory=dict)
    items: dict = field(default_factory=dict)
    answers: list = field(default_factory=list)
    days: list = field(default_factory=list)
    redefined: list = field(default_factory=list)
    deferred: dict = field(default_factory=dict)
    withdrawn: dict = field(default_factory=dict)
    outbound: list = field(default_factory=list)
    only: Optional[str] = None
    unchecked: dict = field(default_factory=dict)

    def covering(self, token: str) -> list:
        """覆盖这个编号的各条(按序号)。"""
        return [it for _, it in sorted(self.items.items()) if token in it.tokens]

    def answered(self, number: int) -> bool:
        """第 number 题有没有回答(answer / days / redefined 任一)。"""
        return any(a.item == number for a in (*self.answers, *self.days, *self.redefined))


def exam_cuts(marks: "PlanMarks") -> dict:
    """这一轮当考题用的切法记录:第一段的条、第二段答了(没写 @defer)的条覆盖的 cut: / deny: / add:。{切法记录编号: 清单
    序号}(几条都覆盖时取序号最小的)。改版报告据此在那份记录下面留一句「这一轮当考题」,走完时核它写了(K5)。"""
    out = {}
    for n, it in sorted(marks.items.items()):
        if it.section == 1 or (it.section == 2 and n not in marks.deferred):
            for t in it.tokens:
                kind, _, cid = t.partition(":")
                if kind in CUT_PREFIXES:
                    out.setdefault(cid, n)
    return out


def token_problem(token: str) -> Optional[str]:
    """一个编号的写法对不对(见模块说明「编号的写法」);对返回 None,否则一句说明。"""
    if _ID.match(token):
        return None
    kind, sep, rest = token.partition(":")
    if kind in ("atom", "atom-group") or (kind == "escalate" and rest.startswith("atom:")):
        return f"认不出的编号 {token!r}:{_OLD_ATOM}"
    if sep and rest:
        if kind in ("pending", "escalate", "out"):
            return None
        if kind == UNJUDGED and _FID.match(rest):
            return None
        if kind == "legacy" and rest.isdigit() and int(rest) > 0:
            return None
        if kind == "pool":
            sym, slash, day = rest.partition("/")
            if sym and slash and _real_day(day):
                return None
        if kind == "cite":
            where, slash, fid = rest.partition("/")
            if where and slash and _ID.match(fid) and fid.startswith("w-"):
                return None
        if kind == "line" and line_address(token) is not None:
            return None
        if kind in ("mention", "text", "stretch") and line_address(token, kind) is not None:
            return None
        if kind == FEATURE_GROUP and _ID.match(rest) and rest.startswith("w-"):
            return None
        if kind in CUT_PREFIXES and _CID.match(rest):
            return None
    return f"认不出的编号 {token!r}(可写:{_TOKEN_FORMS})"


def line_token(rid: str, k) -> str:
    """记录 rid 的 note 第 k 行在处理清单里的编号:`line:<记录编号>/<k>`。"""
    return f"line:{rid}/{k}"


def line_address(token: str, kind: str = "line"):
    """一行(或一行里的一处)的编号拆开:kind 是 line / text / stretch 时 `<kind>:<记录编号>/<K>` → (记录编号, K);
    kind 是 mention 时 `mention:<记录编号>/<K>/<N>` → (记录编号, K, N)。前缀不是 kind、或写法不对(记录编号是 f-… 或
    s-…,K、N 要是正整数)返回 None。"""
    head, sep, rest = token.partition(":")
    parts = rest.split("/")
    want = 3 if kind == "mention" else 2
    if (head == kind and sep and len(parts) == want and _RID.match(parts[0])
            and all(x.isdigit() and int(x) > 0 for x in parts[1:])):
        return (parts[0], *map(int, parts[1:]))
    return None


def mention_token(rid: str, k: int, n: int) -> str:
    """记录 rid 第 k 行第 n 处引用在处理清单里的编号(n 同 feature_checks.Place.n)。"""
    return f"mention:{rid}/{k}/{n}"


def text_token(rid: str, k: int) -> str:
    """记录 rid 第 k 行引用之外的字在处理清单里的编号。"""
    return f"text:{rid}/{k}"


def stretch_token(rid: str, k: int) -> str:
    """记录 rid 第 k 行行首的现象时段在处理清单里的编号。"""
    return f"stretch:{rid}/{k}"


def feature_group_token(fid: str) -> str:
    """一个特征在这一轮被引用的全部各处的编号 `feature-group:<特征编号>`。"""
    return f"{FEATURE_GROUP}:{fid}"


def unjudged_token(fid: str) -> str:
    """反馈 fid 的逐天题在处理清单里的编号:`unjudged:<反馈编号>`。"""
    return f"{UNJUDGED}:{fid}"


def escalate_token(group: str) -> str:
    """升级的组在处理清单里的编号 `escalate:<组名>`(组名里有空格、逗号、顿号时用「」括起来)。"""
    return f"escalate:{_quoted(group)}"


def cut_token(cut: Mapping) -> str:
    """一份切法记录在处理清单里的编号:前缀是它的种类(heads.cut_form:拨过或认可的 cut、否认 deny、补认 add),后面是
    记录编号。"""
    from path2_web.annotation.heads import cut_form
    return f"{cut_form(cut)}:{cut['id']}"


def _quoted(text: str) -> str:
    """写进编号的字:有会被当成分隔的字符(空白、逗号、顿号)时用「」括起来。"""
    return f"「{text}」" if re.search(r"[\s,，、]", text) else text


def has_words(text: Optional[str]) -> bool:
    """一段字去掉标点、空白后还剩不剩字(一行原话里引用之外的字只剩标点、空白时,不另要去处)。"""
    return any(not ch.isspace() and not unicodedata.category(ch).startswith("P") for ch in text or "")


def note_lines(note: Optional[str]) -> list[tuple[int, str]]:
    """note 里有字的各行:[(行号, 这一行的字)],行号从 1 起、按换行数(只有空白的行占号、不列出);见模块说明
    「note 的行」。没写 note 为 []。"""
    return [(k, line) for k, line in enumerate((note or "").split("\n"), 1) if line.strip()]


def old_note_lines(record: Mapping) -> list[tuple[int, str]]:
    """要逐行给去处的行:旧写法(不带 lines)的 note 里有字的行不止一行时就是它们(同 note_lines),否则为 []。"""
    rows = note_lines(record.get("note"))
    return rows if "lines" not in record and len(rows) > 1 else []


def line_problem(rid: str, note: Optional[str], k: int) -> Optional[str]:
    """记录 rid 的 note 有没有有字的第 k 行:有返回 None,没有返回一句说明(列出有字的是哪几行)。"""
    have = [x for x, _ in note_lines(note)]
    if k in have:
        return None
    return f"{rid} 的 note 没有第 {k} 行(有字的行是第 {'、'.join(map(str, have)) or '没有'} 行;按换行数,只有一行的是 1)"


def line_mark(text: str) -> str:
    """一行字的短指纹:去掉首尾空白后的 sha1 前 6 位(见模块说明「note 的行」)。"""
    return hashlib.sha1(text.strip().encode("utf-8")).hexdigest()[:6]


def _real_day(s: str) -> bool:
    if not _DATE.match(s):
        return False
    try:
        dt.date.fromisoformat(s)
    except ValueError:
        return False
    return True


def _split(text: str) -> list:
    """编号之间用空白、逗号、顿号隔开;「」括住的一段里面不切,切完去掉这对「」(见模块说明「编号的写法」)。"""
    return [re.sub(r"「([^」]*)」", r"\1", m.group(0)) for m in _TOKEN.finditer(text)]


def _section_of(line: str) -> Optional[int]:
    """这一行是不是三段之一的段名。"""
    body = re.sub(r"^[#*\s]+", "", line)
    for n, name in SECTIONS.items():
        if body.startswith(name):
            return n
    return None


def parse_plan(text: str) -> PlanMarks:
    """把 .plan.md 的文本解析成 PlanMarks(格式见模块说明);有错时 PlanMarkError,一次列全。"""
    out, errs = PlanMarks(), []
    section: Optional[int] = None
    in_block, blocks = False, 0
    pending_refs = []    # (种类, 序号, 行号):answer / days / redefined / defer 要对上第二段的某条

    def err(ln: int, msg: str) -> None:
        errs.append(f"第 {ln} 行:{msg}")

    fenced = False
    for ln, raw in enumerate(text.split("\n"), 1):
        line = raw.strip()
        if line.startswith("```"):
            fenced = not fenced
            continue
        if fenced:
            continue
        if not line.startswith("<!--"):
            if "<!-- @" in line or "<!--@" in line:
                err(ln, "标记要单独占一行(这一行里还有别的字)")
            sec = _section_of(line)
            if sec is not None:
                if sec in out.sections:
                    err(ln, f"段名「{SECTIONS[sec]}」出现了不止一次(第 {out.sections[sec]} 行已有)")
                out.sections.setdefault(sec, ln)
                section = sec
            elif _HEADING.match(line):
                section = None
            continue
        if not line.startswith("<!-- @") and not line.startswith("<!--@"):
            if "<!-- @" in line or "<!--@" in line:
                err(ln, "标记要单独占一行(这一行里还有别的字)")
            continue    # 普通注释
        m = _MARK.match(line)
        if not m:
            err(ln, "标记要单独占一行、以 <!-- @ 起头、--> 结尾")
            continue
        kw, rest = m.group(1), m.group(2)
        if in_block and kw not in ("out", "end"):
            err(ln, f"出局清单块里只能有 @out,到 @end 结束(这里是 @{kw})")
            continue
        if kw == "outbound":
            if in_block or blocks:
                err(ln, "出局清单块只能有一个")
            in_block, blocks = True, blocks + 1
            continue
        if kw == "end":
            if not in_block:
                err(ln, "@end 前面没有 @outbound")
            in_block = False
            continue
        if kw == "out":
            if not in_block:
                err(ln, "@out 要写在 @outbound 与 @end 之间")
                continue
            entry = _out(rest, ln, err)
            if entry is not None:
                if any(e.name == entry.name for e in out.outbound):
                    err(ln, f"出局清单里 {entry.name} 写了两次")
                else:
                    out.outbound.append(entry)
            continue
        if kw == "withdraw":
            w = re.match(r"^legacy:(\d+)\s*:\s*(.*)$", rest)
            if not w or not w.group(2).strip():
                err(ln, "撤掉遗留题的写法是 <!-- @withdraw legacy:K: 理由 -->,理由不能空")
            elif int(w.group(1)) in out.withdrawn:
                err(ln, f"遗留题 {w.group(1)} 撤了两次")
            else:
                out.withdrawn[int(w.group(1))] = Withdraw(int(w.group(1)), w.group(2).strip(), ln)
            continue
        if kw == "only":
            if rest.strip() not in ONLY_KINDS:
                err(ln, f"只做一件事的一轮写 <!-- @only {' 或 '.join(ONLY_KINDS)} -->")
            elif out.only is not None:
                err(ln, "@only 只能写一个")
            else:
                out.only = rest.strip()
            continue
        if kw not in ("covers", "answer", "days", "redefined", "defer", "unchecked"):
            err(ln, f"认不出的标记 @{kw}(只有 covers、answer、days、redefined、defer、unchecked、withdraw、only、outbound、"
                    "out、end)")
            continue
        num = _NUM.match(rest)
        if not num:
            err(ln, f"@{kw} 后面要先写序号和冒号,如 <!-- @{kw} 4: … -->")
            continue
        n, body = int(num.group(1)), num.group(2).strip()
        if kw == "covers":
            if section is None:
                err(ln, "@covers 不在三段的任何一段里(上面最近的标题不是段名)")
                continue
            if n in out.items:
                err(ln, f"第 {n} 条的 @covers 写了两次(第 {out.items[n].line} 行已有)")
                continue
            tokens = _split(body)
            if not tokens:
                err(ln, f"第 {n} 条的 @covers 没写覆盖哪些编号")
                continue
            bad = [p for p in map(token_problem, tokens) if p]
            for p in bad:
                err(ln, p)
            if not bad:
                out.items[n] = Item(n, section, tuple(tokens), ln)
            continue
        if kw != "unchecked":          # @unchecked 也写在第一段的条上,另核(见下)
            pending_refs.append((kw, n, ln))
        if kw == "answer":
            left, arrow, choice = body.partition("=>")
            tokens = _split(left)
            if not arrow or not tokens or not choice.strip():
                err(ln, "回答的写法是 <!-- @answer N: 编号 ... => 所选项或原话 -->,编号和回答都不能空")
                continue
            bad = [p for p in map(token_problem, tokens) if p]
            for p in bad:
                err(ln, p)
            if not bad:
                out.answers.append(Answer(n, tuple(tokens), choice.strip(), ln))
        elif kw == "days":
            parts = _split(body)
            if len(parts) < 3 or not _FID.match(parts[0]) or parts[1] not in VERDICTS:
                err(ln, "逐天题回答的写法是 <!-- @days N: 反馈编号 还算|不算 日期 ... -->")
                continue
            bad = [d for d in parts[2:] if not _real_day(d)]
            if bad:
                err(ln, f"日期要写成 YYYY-MM-DD 的真实日期: {', '.join(bad)}")
                continue
            out.days.append(DaysAnswer(n, parts[0], VERDICTS[parts[1]], tuple(sorted(set(parts[2:]))), ln))
        elif kw == "redefined":
            left, arrow, said = body.partition("=>")
            fids = _split(left)
            if not arrow or not fids or not said.strip():
                err(ln, "同意不再作数的写法是 <!-- @redefined N: 反馈编号 ... => 「原话」 -->")
                continue
            bad = [f for f in fids if not _FID.match(f)]
            if bad:
                err(ln, f"@redefined 只能点名反馈编号: {', '.join(bad)}")
                continue
            said = said.strip()
            if not (said.startswith("「") and said.endswith("」")) or len(said) <= 2:
                err(ln, "@redefined 的原话要用「」括起来(同账本里「用户同意不再作数」那句的写法)")
                continue
            out.redefined.append(Redefined(n, tuple(fids), said, ln))
        elif kw == "defer":
            if not body:
                err(ln, f"第 {n} 条延到下一轮要写理由")
            elif n in out.deferred:
                err(ln, f"第 {n} 条的 @defer 写了两次")
            else:
                out.deferred[n] = Defer(n, body, ln)
        elif kw == "unchecked":
            if not body:
                err(ln, f"第 {n} 条出题前没核过要写理由")
            elif n in out.unchecked:
                err(ln, f"第 {n} 条的 @unchecked 写了两次")
            else:
                out.unchecked[n] = Defer(n, body, ln)

    if in_block:
        errs.append("全文:出局清单块没有 @end")
    if not blocks:
        errs.append("全文:没有出局清单块(<!-- @outbound --> … <!-- @end -->;查过没有回不来的写法也要写,块里留空)")
    for n, name in SECTIONS.items():
        if n not in out.sections:
            errs.append(f"全文:缺段名「{name}」(三段都要写,空的写「没有」)")
    order = [out.sections[n] for n in sorted(out.sections)]
    if order != sorted(order):
        errs.append("全文:三段的次序要是一、二、三")
    for kw, n, ln in pending_refs:
        it = out.items.get(n)
        if it is None:
            err(ln, f"@{kw} 指的第 {n} 条没有 @covers 标记")
        elif it.section != 2:
            err(ln, f"@{kw} 指的第 {n} 条在第{'一二三'[it.section - 1]}段,题和延期只在第二段")
    for kw, n, fids, ln in [("days", d.item, (d.feedback,), d.line) for d in out.days] + \
            [("redefined", r.item, r.feedback, r.line) for r in out.redefined]:
        it = out.items.get(n)
        missing = [f for f in fids if it is not None and f not in it.tokens and unjudged_token(f) not in it.tokens]
        if missing:
            err(ln, f"@{kw} 点名的 {', '.join(missing)} 不在第 {n} 条的 @covers 里")
    for n, u in sorted(out.unchecked.items()):
        it = out.items.get(n)
        if it is None:
            err(u.line, f"@unchecked 指的第 {n} 条没有 @covers 标记")
        elif not (it.section == 1 or (it.section == 2 and out.answered(n))):
            err(u.line, f"@unchecked 只写在第一段的条、第二段答了的条上(第 {n} 条在第{'一二三'[it.section - 1]}段"
                        f"{'、还没有回答' if it.section == 2 else ''})")
    for n in sorted(out.deferred):
        if out.answered(n):
            err(out.deferred[n].line, f"第 {n} 条既写了 @defer 又有回答(@answer / @days / @redefined):问了就记回答、去掉 @defer,"
                                      "没问才写 @defer")
    clash = {}
    for d in out.days:
        for day in d.days:
            clash.setdefault((d.feedback, day), set()).add(d.verdict)
    for (fid, day), vs in sorted(clash.items()):
        if len(vs) > 1:
            errs.append(f"全文:{fid} 的 {day} 既答了还算又答了不算")
    if errs:
        raise PlanMarkError(errs)
    return out


def _out(rest: str, ln: int, err) -> Optional[OutEntry]:
    """@out 那一行的内容 → OutEntry;写错时记错、返回 None。"""
    name, sep, body = rest.partition(":")
    name, body = name.strip(), body.strip()
    if not sep or not name or " " in name:
        err(ln, "出局清单一条的写法是 <!-- @out 名字: definition 「原话」 | ledger <where> | none [说明] -->")
        return None
    kind, _, arg = body.partition(" ")
    arg = arg.strip()
    if kind == "definition":
        if not (arg.startswith("「") and arg.endswith("」")) or len(arg) <= 2:
            err(ln, f"{name}:definition 后面要写「」括起来的定义原话")
            return None
        return OutEntry(name, "definition", arg[1:-1], None, None, ln)
    if kind == "ledger":
        if not arg or " " in arg:
            err(ln, f"{name}:ledger 后面要写账本那一行的 where(一个词)")
            return None
        return OutEntry(name, "ledger", None, arg, None, ln)
    if kind == "none":
        return OutEntry(name, "none", None, None, arg or None, ln)
    err(ln, f"{name}:撑着它的只能是 definition / ledger / none(这里是 {kind!r})")
    return None


# ───────────────────────── 第 N 条的正文与摘要值(出题前的事实核对用) ─────────────────────────
_XREF = re.compile(r"第\s*\d+\s*[条题]")       # 「第 M 条」「第 M 题」这类交叉引用:清单重排编号不该让核对作废
_LEAD_NUM = re.compile(r"^\d+\s*[.、．)]\s*")    # 这一条行首的序号
_ANY_MARK = re.compile(r"^<!--.*-->$")


def item_text(text: str, marks: PlanMarks, number: int) -> Optional[str]:
    """清单第 number 条的正文:从上一个界(上一条的 @covers、段名行、Markdown 标题行)之后,到这一条的 @covers 之前,
    去掉注释行(标记行)。这一条不存在时为 None。题答完补的 @answer 之类写在 @covers 之后,不算正文。"""
    it = marks.items.get(number)
    if it is None:
        return None
    lines = text.split("\n")
    bounds = {x.line for x in marks.items.values()} | set(marks.sections.values())
    bounds |= {ln for ln, raw in enumerate(lines, 1) if _HEADING.match(raw.strip())}
    start = max((b for b in bounds if b < it.line), default=0)
    body = [lines[k - 1] for k in range(start + 1, it.line) if not _ANY_MARK.match(lines[k - 1].strip())]
    return "\n".join(body).strip("\n")


def item_stamp(body: str) -> str:
    """一条正文的摘要值(出题前的事实核对拿它认「核的就是现在这段话」):去掉行首序号、「第 M 条」这类交叉引用和全部
    空白后取 sha1 的前 8 位。所以只改编号、重新折行不改摘要值;改了一个字就改了。"""
    t = _LEAD_NUM.sub("", body.strip(), count=1)
    t = re.sub(r"\s+", "", _XREF.sub("", t))
    return hashlib.sha1(t.encode("utf-8")).hexdigest()[:8]


def stamp_mark(number: int, stamp: str) -> str:
    """事实核对结果里每条一节的节首标记行。"""
    return f"<!-- @factcheck {number} {stamp} -->"


def read_plan(path) -> PlanMarks:
    """读 .plan.md 并解析(见 parse_plan)。"""
    return parse_plan(Path(path).read_text(encoding="utf-8"))


def plan_path(round_path) -> Path:
    """这一轮的处理清单:<round 文件去掉 .json>.plan.md。"""
    r = Path(round_path)
    return r.with_name(f"{r.stem}.plan.md")
