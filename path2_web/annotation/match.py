"""compare 对照的判法与容差(`.scratch/annotation-path2/spec.md` 第 10 节「match 容差」「认出」、6.13「状态判法」)。

容差(共用常数,只在这里设定一处):
- POS_TOL / NEG_TOL:sample 与 hit 比较时,hit 的买点离样本日几根以内算 matched;
- SUB_TOL:认出时子框对子段,子段终点离子框终点几根以内算对上(框本身按框终点那天精确取,不用容差)。
界面(`path2_web_ui/src/annotate/compareRead.ts` 的 matchOf、pairOn)读的是标注路由带出的同一组值
(GET /annotations 的 match)。

反馈状态(feedback_check / feedback_status、is_red):唯一实现在这里。后端的反馈状态接口与会话的摘要、这一版变了什么(version_diff)都调它,
界面只照接口给的状态、朱红与否、按天拆开的日子画、排、写悬停,不另写一套判法。页面上显示 matched / unjudged /
unmatched 三种(shown_status 把 lost 并进 unmatched),原因标签挂不挂由 shown_tag 判;lost 只留给会话。一条反馈
收进来的 hit(feedback_hits)和记号的颜色同一口径:让它朱红或 unjudged 的那些 hit;前端选中一条反馈时牵出的 hit
(path2_web_ui/src/annotate/feedback.ts 的 feedbackHits)照它写,两边逐例通过同一份例子文件
`tests/path2_web/fixtures/reference_examples.json`。

三种反馈都按基准 node 认「同一次形状」(spec 1.11「核对」、6.13「状态判法」;词条见 path2/GLOSSARY.md 的
reference node):反馈记录的 reference = {node, spans} 是写反馈时当天、这段日期或这一族在买的各 hit 的基准 event
起止;当前 app 的基准 event 与其中一段共用至少一根 K 线,就是同一次形状。日期都是交易日,两段日期有交集即共用
K 线。只比日期,不认是哪种走势。一天、一段的反馈没带 reference(补存之前写下的)只按范围判,不进第三态;整族反馈
没带的记第三态。

认同一次形状时并上用户对基准 node 的切法(reference_spans_with_cuts):这只股票上、这个 pattern 的切法记录里,node 是基准 node、
拨过或认可过的(否认、补认不算:前者说这里根本不该有,后者说这里该有一个),只要它的用户那段(store.cut_span)、
写下时这次形状的基准 event 起止(ref)或见到的段(seen)和反馈存下的某一段共用 K 线,它就是这条反馈这一次形状上
的切法,用户那段并进认同一次形状用的起止。是「并上」不是「替换」:存下的起止照旧算,用户把段拨短时原来认得出的
同一次不丢;切法记录不写进存下的起止,只在比对时并上。另一次形状上的切法记录和存下的起止不共用 K 线,不并进来。
没存 reference、或存的基准 node 不是 mapping 现在声明的反馈,没有可对的起止,也就不并切法记录。

用户的逐天判断(verdict,mapping 会话段 verdicts 里这条反馈的那一项,格式见 path2_web/mapping.py 的模块说明):
upheld 的日子是用户说「还算」(这天 app 在买就还算这条的错),cleared 是「不算」(这天不计)。判法只比日期、
减掉记录里的日子,不认是哪种走势;逐天判断只从会话账本来,这里不替用户判。

skill 判的逐天(skill,账本 by_session.days 里这条反馈的那一项,{upheld, cleared},path2_web/annotation/ledger.py 的
skill_days;spec §3.4、§2.6):同一次形状上、范围外、用户还没评过、又不是他正样本日的日子,skill 拿他标的那天比着判过
的,不归用户的三种,从「还没评」里拆出来单列成 skill_upheld(skill 判这天还带毛病)/ skill_cleared(skill 判不带)。
状态、朱红与收进来的 hit 一概不变:skill 判的日子对状态来说照旧是用户还没评的(状态 unjudged、浅黄),不朱红,也不算
改好了——skill 判「不带」不会把一条反馈悄悄关掉。用户说过的、正样本日盖过 skill 判的(那天照用户的、照正样本日算)。

用户自己的正样本日(pos_days,这只股票上、这个 pattern 的正样本的样本日,只取当天):范围外、同一次形状上、
用户还没评的日子正好是正样本日的,当他已判「不算」,归 POS_SAMPLE 一组(不计,只给悬停写来由)。它不写账本,
由调用方每次从标注现取现传,样本删掉或挪走那天就自动回到还没评;范围里的日子、用户说过「还算」或「不算」的
日子不受它影响。反馈收进来的 hit(feedback_hits,前端 feedbackHits 同)同样扣掉这几天,和颜色同一口径。

样本 match(sample_match):有两份实现——前端 compareRead.ts 的 matchOf(画图用)和这里(给会话的摘要、version_diff 用),
两份逐例通过同一份例子文件 `tests/path2_web/fixtures/match_examples.json`,答案只写在那份文件里。

三者的买点日都按 app 的 eval_meta 声明的买点 node 取(每个买点事件跨度里的每一根,见 path2_web/app_run.py 的
app_buys、前端 render/fold.ts 的 buyDaysOf),所以「样本日落在买点 node 那段事件里」已包含在「离样本日 0 根」里。
只比日期,不认任何具体 node 名或事件类型。
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Iterable, Mapping, Optional, Sequence

# 会话账本里「定义改过」的原因标签:挂了它的 matched 反馈不再算朱红(spec 6.14);逐天判断的两个键。取值只在
# path2_web/mapping.py(mapping 会话段的格式)写一处,这里引用同一组常量。
from path2_web.annotation.store import cut_span
from path2_web.mapping import TAG_REDEFINED, VERDICT_CLEARED, VERDICT_UPHELD

if TYPE_CHECKING:
    from path2_web.app_run import AppBuys

POS_TOL = 3   # 暂定值,待用户在第一批真实标注后定:正样本,买点离样本日几根以内算 matched
NEG_TOL = 1   # 暂定值,同上:负样本
SUB_TOL = 2   # 暂定值,同上:子框终点与子段终点相差几根以内算对上

FEEDBACK_TARGETS = ("point", "family", "range")

# feedback_check 按天拆开的买点日里「用户自己的正样本日」那一组的键(状态接口原样带给前端,悬停照它写)。
# 暂定名,待用户认;改名时前端 types.ts 的 FeedbackDays、render/feedbackStrip.ts 的 feedbackDaysLines 一起改。
POS_SAMPLE = "pos_sample"
# feedback_check 按天拆开的买点日里 skill 判的两组的键(spec D18 候选名,上线前给用户过目;状态接口原样带给前端,
# 前端 types.ts 的 FeedbackDays、render/feedbackStrip.ts 的 feedbackDaysLines 照它写)。
SKILL_UPHELD, SKILL_CLEARED = "skill_upheld", "skill_cleared"


def _overlaps(a: Sequence, b: Sequence) -> bool:
    """两段日期 (start, end) 有没有共用的 K 线(两端都含;日期都是交易日)。"""
    return a[0] <= b[1] and b[0] <= a[1]


def _stored_spans(fb: Mapping, buys: "AppBuys") -> Optional[list]:
    """反馈存下的基准 event 起止(三种反馈一样);认不了时为 None:没存 reference、或它存的基准 node 不是
    取 buys 时用的那个(mapping 现在声明的;没声明时 buys.reference 为 None,一样认不了)。"""
    ref = fb.get("reference")
    if not ref or buys.reference is None or ref.get("node") != buys.reference:
        return None
    return list(ref.get("spans") or ())


def pattern_cuts(state: Mapping, pattern: str) -> dict:
    """重放出的标注状态里这个 pattern 的切法记录,按股票:{股票: [切法记录]}(各股票下的先后照状态里的)。
    判法的 cuts 参数就传其中一只股票的那一份。"""
    return {c["symbol"]: [x for x in c["annotated_cuts"] if x["pattern"] == pattern]
            for c in state["charts"] if any(x["pattern"] == pattern for x in c.get("annotated_cuts", ()))}


def reference_spans_with_cuts(fb: Mapping, buys: "AppBuys",
                              cuts: Optional[Iterable[Mapping]] = None) -> Optional[list]:
    """认这条反馈的同一次形状用的起止:存下的基准 event 起止,并上这一次形状上用户对基准 node 的切法(模块说明
    「认同一次形状时并上……」)。认不了存下的起止时为 None(_stored_spans)。cuts 是这只股票上这个 pattern 的
    切法记录(pattern_cuts 的一只股票那份;不传或 None 当没有,结果就是存下的起止)。"""
    stored = _stored_spans(fb, buys)
    if not stored:
        return stored
    joined = []
    for c in cuts or ():
        if c["node"] != buys.reference or c.get("deny") or c.get("add"):
            continue
        mine = cut_span(c)
        if mine is None:
            continue
        marks = [mine, *c["seen"], *([c["ref"]] if c.get("ref") else [])]
        if any(_overlaps(a, b) for a in marks for b in stored):
            joined.append(tuple(mine))
    return stored + joined


def same_shape_hits(fb: Mapping, buys: "AppBuys", cuts: Optional[Iterable[Mapping]] = None) -> list[int]:
    """反馈的同一次形状上还在买的 hit(buys.hits 里的下标):基准 event 与认同一次形状用的某一段(reference_spans_with_cuts:
    存下的起止并上切法记录)共用 K 线、而且在买(买点日不论在哪)。逐个 hit 判,不按族合并起止;认不了存下的
    起止时为空。"""
    spans = reference_spans_with_cuts(fb, buys, cuts)
    if not spans:
        return []
    return [i for i, h in enumerate(buys.hits)
            if h.buy_days and any(_overlaps(a, b) for a in h.spans for b in spans)]


def _verdict_days(verdict: Optional[Mapping]) -> tuple[set, set]:
    """这条反馈的逐天判断:(用户说「还算」的日子, 说「不算」的日子)。没有记录为两个空集。"""
    v = verdict or {}
    return set(v.get(VERDICT_UPHELD) or ()), set(v.get(VERDICT_CLEARED) or ())


def feedback_hits(fb: Mapping, buys: "AppBuys", verdict: Optional[Mapping], *,
                  pos_days: Optional[Iterable[str]] = None,
                  cuts: Optional[Iterable[Mapping]] = None) -> list[int]:
    """一条反馈收进来的 hit(buys.hits 里的下标,即 res.hits 的先后;选中这条反馈时它牵出的 hit):让它朱红或
    unjudged 的那些 hit,即有一个买点日落在 feedback_check 拆出的 in_range / upheld / unjudged 里的 hit——
    买点日在 [start, end] 里且用户没说「不算」;或买点日是用户说「还算」的(不论哪一族);或它在同一次形状上
    (same_shape_hits,并上切法记录 cuts)、这天用户没说「不算」、也不是他的正样本日(pos_days,同 feedback_check:
    只在同一次形状上、范围外、用户没评过的日子扣掉)。逐天判断见 feedback_check。旧 round 文件读出的 buys 没有
    hits,结果为空。"""
    start, end = fb["start"], fb["end"]
    upheld, cleared = _verdict_days(verdict)
    pos = set(pos_days or ())
    shape = set(same_shape_hits(fb, buys, cuts))

    def counted(i: int, d: str) -> bool:
        return d not in cleared and (d in upheld or start <= d <= end or (i in shape and d not in pos))
    return [i for i, h in enumerate(buys.hits) if any(counted(i, d) for d in h.buy_days)]


def feedback_check(fb: Mapping, buys: "AppBuys", verdict: Optional[Mapping], *,
                   pos_days: Optional[Iterable[str]] = None,
                   cuts: Optional[Iterable[Mapping]] = None,
                   skill: Optional[Mapping] = None) -> tuple[str, dict]:
    """一条反馈在当前 app 下的状态,连同按天拆开的买点日。

    参数:fb 是重放出的反馈记录(用到 target、start、end、reference);buys 是这只股票上
    当前 app 的买点(path2_web/app_run.py 的 AppBuys,带着取它时 mapping 声明的基准 node);verdict 是用户对这条
    反馈的逐天判断(mapping 会话段 verdicts[反馈编号],{upheld: [日期], cleared: [日期]};没有记录传 None);
    pos_days 是这只股票上、这个 pattern 的用户正样本的样本日(只取当天;不传或 None 当没有,结果与不带它时
    逐字相同,只多一个空的 POS_SAMPLE 组);cuts 是这只股票上、这个 pattern 的切法记录(pattern_cuts 的一只股票
    那份;不传或 None 当没有,结果与不带它时逐字相同);skill 是 skill 判的这条反馈的逐天({upheld, cleared};不传或
    None 时结果与不带它时逐字相同,给了(哪怕为空)日子里多 SKILL_UPHELD、SKILL_CLEARED 两组)。下面说的「存下的
    起止」都已并上这一次形状上用户对基准 node 的切法(reference_spans_with_cuts,模块说明「认同一次形状时并上……」)。

    返回 (状态, 日子)。日子是当前 app 在买的日子,按用途拆成五组(各自升序、互不重叠):
    - in_range:[start, end] 里在买、用户没说「不算」的(范围里是正样本日的照旧在这里:那是用户自己的两句话
      在打架,由会话出题问);
    - upheld:范围外在买、用户说「还算」的(不论是不是同一次形状:用户答过还算的,只要当前在买就算;
      那天又是正样本日的照旧在这里,以他明说的为准);
    - unjudged:同一次形状上(same_shape_hits,存了 reference 才有)范围外在买、用户还没评过、又不是正样本日的;
    - cleared:本该计进上面几组、但用户说「不算」的(只给悬停写来由,不计;同一天两样都记了时「不算」优先,
      mapping 的形状检查本来就不让这样记);
    - POS_SAMPLE:同一次形状上范围外在买、用户还没评过、正好是正样本日的(当用户已判「不算」:不计,只给悬停
      写来由「这天是你的正样本」);
    - SKILL_UPHELD / SKILL_CLEARED(给了 skill 才有):本该在 unjudged 里、skill 判过还带 / 不带毛病的(模块说明
      「skill 判的逐天」:从 unjudged 里拆出来单列,对状态来说仍算 unjudged)。

    状态('matched' 朱红 / 'unjudged' 还没评 / 'unmatched' 常色 / 'lost' 第三态),几档同时有时取最重的:
    1. in_range 或 upheld 有日子 → matched;
    2. unjudged(连同 skill 判的两组)有日子 → unjudged;
    3. point / range 没存 reference(补存之前写下的)→ unmatched:只按范围判,不进第三态;
    4. 其余(整族反馈,和存了 reference 的一天、一段,一个规矩):认不了存下的起止(整族反馈没存 reference、或存的
       基准 node 不是 mapping 现在声明的)→ lost;存下的至少一段,当前 app 有与它共用 K 线的基准 event(不论档位、
       不论在不在 hit 里)→ unmatched;其余 → lost。
       lost = 基准 node 对不上:可能真改好了,也可能同一次形状挪远了还在买(version_diff 逐条列出,交还时会话说);
       不退回按 family_start 对。同一次形状上在买的日子全被用户说了「不算」、或是正样本日时,形状还认得出,
       记 unmatched。
    每个 hit 单独判,不按族合并起止。target 不认得 → ValueError。
    """
    target = fb["target"]
    if target not in FEEDBACK_TARGETS:
        raise ValueError(f"反馈 target 不认得: {target!r}")
    start, end = fb["start"], fb["end"]
    upheld, cleared = _verdict_days(verdict)
    pos = set(pos_days or ())
    in_range = {d for d in buys.buy_days if start <= d <= end}
    upheld_out = {d for d in buys.buy_days if d in upheld} - in_range     # 范围外在买、用户说还算的
    shape_out = {d for i in same_shape_hits(fb, buys, cuts) for d in buys.hits[i].buy_days} - in_range   # 同一次形状在范围外买的
    open_days = shape_out - upheld - cleared                               # 同一次形状上用户还没评的
    s_up, s_cl = (set((skill or {}).get(VERDICT_UPHELD) or ()), set((skill or {}).get(VERDICT_CLEARED) or ()))
    days = {"in_range": sorted(in_range - cleared),
            "upheld": sorted(upheld_out - cleared),
            "unjudged": sorted(open_days - pos - s_up - s_cl),
            "cleared": sorted((in_range | upheld_out | shape_out) & cleared),
            POS_SAMPLE: sorted(open_days & pos)}
    if skill is not None:
        days[SKILL_UPHELD] = sorted((open_days - pos) & s_up)
        days[SKILL_CLEARED] = sorted((open_days - pos) & s_cl - s_up)
    if days["in_range"] or days["upheld"]:
        return "matched", days
    if days["unjudged"] or days.get(SKILL_UPHELD) or days.get(SKILL_CLEARED):
        return "unjudged", days
    if target != "family" and not fb.get("reference"):
        return "unmatched", days
    spans = reference_spans_with_cuts(fb, buys, cuts)
    if spans and any(_overlaps(a, b) for a in buys.ref_spans for b in spans):
        return "unmatched", days
    return "lost", days


def feedback_status(fb: Mapping, buys: "AppBuys", verdict: Optional[Mapping], *,
                    pos_days: Optional[Iterable[str]] = None,
                    cuts: Optional[Iterable[Mapping]] = None,
                    skill: Optional[Mapping] = None) -> str:
    """一条反馈在当前 app 下的状态(feedback_check 的状态那一半):'matched' / 'unjudged' / 'unmatched' / 'lost'。
    pos_days、cuts、skill 同 feedback_check(skill 不改状态,只拆日子)。"""
    return feedback_check(fb, buys, verdict, pos_days=pos_days, cuts=cuts, skill=skill)[0]


def shown_status(status: Optional[str]) -> Optional[str]:
    """页面上显示的反馈状态:matched(app 还在买用户说不该买的日子)/ unjudged(同一次形状上还在买用户没评过的
    日子)/ unmatched(不买了)/ None(读不到行情)。lost 并进 unmatched:「基准 node 对不上」要懂机制才看得懂,
    对用户来说就是不买了;它是真改好了还是认法变了,交还时由会话说。会话这边(version_diff、摘要)
    照旧用 feedback_status 的四个值。"""
    return "unmatched" if status == "lost" else status


def shown_tag(status: Optional[str], tag: Optional[str]) -> Optional[str]:
    """页面上这条反馈挂不挂会话写的原因标签:状态是 matched 或 lost 才挂(status 是 feedback_status 的值,
    不是 shown_status 的结果;unjudged 不挂:它等的是用户的判断,不是会话的原因)。lost 而会话挂了标签的,是「认法变了、原来的毛病还在」:页面上显示成 unmatched
    加原因标签,看得出还没改好。挂不挂只在这里判一次,页面三处(面板、侧栏、图上记号的悬停)照着写。"""
    return tag if status in ("matched", "lost") else None


def is_red(status: Optional[str], tag: Optional[str]) -> bool:
    """这条反馈画不画朱红:状态 matched,且会话没给它挂「定义改过」的原因标签。朱红与否只在这里判一次。"""
    return status == "matched" and tag != TAG_REDEFINED


def sample_match(date: str, judgment: str, buy_days: Sequence[str], dates: Sequence[str],
                 tol: Optional[Mapping[str, int]] = None) -> str:
    """一个样本在一组买点日下的 match:'matched' / 'unmatched'(前端 compareRead.ts 的 matchOf 的 Python 版)。

    参数:date 是样本日;judgment 是 'pos' / 'neg';buy_days 是这只股票上 app 的全部买点日;dates 是窗口内全部
    交易日(升序,距离按 K 线根数算,不按自然日);tol 是 {pos, neg} 容差,省略时取本模块的 POS_TOL / NEG_TOL。
    有一个买点日离样本日不超过容差根数 → matched。样本日不是 dates 里的交易日 → unmatched(界面上那天也
    画不出样本);不在 dates 里的买点日不算。
    """
    if judgment not in ("pos", "neg"):
        raise ValueError(f"样本 judgment 不认得: {judgment!r}")
    t = tol if tol is not None else {"pos": POS_TOL, "neg": NEG_TOL}
    lim = t[judgment]
    idx = {d: i for i, d in enumerate(dates)}
    day = idx.get(date)
    if day is None:
        return "unmatched"
    for b in buy_days:
        i = idx.get(b)
        if i is not None and abs(i - day) <= lim:
            return "matched"
    return "unmatched"
