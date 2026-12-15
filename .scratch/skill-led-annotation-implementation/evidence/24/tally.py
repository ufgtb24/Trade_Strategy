"""票 24 的对账表:从一次重放(replay.py --save 存下的各步原始输出)数出旧代码在旧 4 轮里拦下的每一处,逐处找新代码
在同一份材料上接没接住,按 spec §6.1 的 19 类汇总。

    python3 tally.py <save 目录> [--words <old_report_words.py 的输出>] [--detail]

<save 目录> 是 `replay.py new_step --a <旧代码> --b <新代码> --save <目录>` 存下的那个目录(下面有 A/、B/ 两边,
各轮各步一个 `<序号>-<步>.txt`)。重放要带交还前的检查那一步(handback),新代码那一边才有它的输出。

只用标准库;输出只写轮、步、编号和数,不抄他的原话(各步原始输出里有,留在 save 目录里,不入库)。

一处怎么数
----------
同一轮里同一种拦法、同一个对象(反馈、特征、样本、清单的条、行、引用)算一处,不管它在几步里报了几次
(出题前的清单检查、清单检查、走完常常报同一批)。不同轮各算各的。升级按组算(旧代码升级的是组):组里列出的反馈只有
两份报告都还没改好的那几条是它拦的,只出现在前一份报告里的是跟着组列出来的(那时已改好),不算。开头判断里改道的(先看没标过的股票、新开一轮
只改切法)也算一处:旧代码用它防的错,和拦下是同一回事。

去处分五种(只有「真跑接住」算接住)
--------------------------------
- 真跑接住:新代码在同一份旧材料上跑,报出了同一个对象(拦下,或照列给会话);
- 构造测试:旧材料上跑不到新代码那一步(出题、摆题、交还的那几句),由构造数据的测试核,写测试名;
- 随 spec 改:去掉或改成只报,是 spec 或调度定的(出处写在 KINDS 里),不算漏接;
- 没走到实质内容:旧检查拦的是材料的格式(清单、报告写的时候还没有那道标记),实质内容没核到;
- 没接住:以上都不是。
"""
from __future__ import annotations

import argparse
import re
import sys
from collections import OrderedDict, defaultdict
from pathlib import Path

ROUNDS = ["2026-11-16-1", "2026-11-16-2", "2026-11-19-1", "2026-12-11-1"]
CATS = ["A", "B", "C", "D", "E", "E2", "F", "G", "H", "I", "J", "K", "L", "M", "N", "O", "P", "Q", "T"]
CAT_TEXT = {
    "A": "改之前的对照丢了，或新旧两版混着读", "B": "他的话、留给下一轮的题、变坏的结论悄悄没了",
    "C": "会话把自己的读法记成他的", "D": "交给他的事实错了", "E": "读错他的意思",
    "E2": "特征定义和引它的条件脱节", "F": "白占他的时间", "G": "该让他看见的看不见",
    "H": "用了当天之后才知道的信息", "I": "app 只贴着标过的股票改", "J": "暂时利空写成出局",
    "K": "切错段在下游打补丁，或改切法和别的改动混一轮", "L": "为让结果好看拧门槛",
    "M": "app 声明写法不报错却悄悄错", "N": "内部词、编号漏到他面前", "O": "账本、标注或没提交的改动被写坏",
    "P": "会话自己放行，或压缩后凭印象做事", "Q": "代写定义写成他的话，或弄丢他在定义里标过的东西",
    "T": "检查本身拦错，或流程卡住",
}
REAL, TEST, SPEC, HOLLOW, GAP = "真跑接住", "构造测试", "随 spec 改", "没走到实质内容", "没接住"
OUTCOMES = [REAL, TEST, SPEC, HOLLOW, GAP]

# 每种拦法:(类, 旧代码哪道检查, 新代码由什么接, 去处的判法)。判法是 resolve() 里的键;固定去处直接写去处。
KINDS = OrderedDict([
    ("pool-first", ("I", "开头判断:定格前先看没标过的股票", "开头判断照样指去看没标过的股票(挪到定格后挑图时)",
                    "b_pool")),
    ("cut-only", ("K", "开头判断:账本里有待实施的改切法 → 新开一轮只改切法", "开头判断按待办 single_task: cut 照样改道", "b_cut")),
    ("mapping-problem", ("M", "自查 / 走完:mapping.yaml 有问题", "自查照留", "b_mapping")),
    ("no-reference", ("M", "走完:没写基准 node,反馈状态判不了",
                      "自查报 mapping 有问题;version_diff 算不出;交还前的检查报错退出", "b_mapping")),
    ("app-tests", ("M", "自查:app 的测试没过", "自查照留", "b_apptests")),
    ("feature-unlinked", ("E2", "自查 / 清单:还没对到 node 的特征要在清单里写明",
                          "自查照列、不拦(21 去留表「自查：还没对到 node 的特征」，调度同意)", "b_unlinked")),
    ("feature-not-four", ("E2", "例图考题:定义不是四段写法、没有例图", "例图考题照留", HOLLOW)),
    ("exam-unrunnable", ("E2", "例图考题:账本没引这个特征的条目,考题跑不了", "例图考题照留", "b_exam")),
    ("outbound-no-block", ("J", "出局清单核对 / 清单 / 走完:清单没有出局清单块",
                           "出局清单随清单删(21 去留表，调度定 A);J 由 SKILL「改 app」、writing-app 第 11 节、§4.7 管",
                           HOLLOW)),
    ("outbound-ask", ("J", "出局清单核对:会话定的上限没有他的话撑着,进第二段问",
                      "随清单删(21 去留表，调度定 A);§4.7「问他一次」靠 SKILL;交还那几句报新加或改了的上限", SPEC)),
    ("legacy", ("B", "遗留题:上一份报告「下一轮要问你的」逐条进第二段",
                "题在答题那一块跨轮常驻;交还前的检查第 1 项(开轮时还摆着的题不见了拦)",
                TEST)),
    ("escalation", ("B", "升级:最近两份报告都没改好的组进第二段",
                    "交还前的检查第 3 项(还在买却没去处 → orphan 题)、第 4 项(连着两轮改了还在买 → escalation 题)",
                    "b_feedback")),
    ("report-no-next", ("B", "走完:报告没有「下一轮要问你的」",
                        "随报告删(§4.3);题跨轮常驻,交还前的检查第 1 项", SPEC)),
    ("unjudged", ("B", "清单 / 走完:同一次形状上还有没评的日子,要有 unjudged: 去处(逐天题)",
                  "§3.4 每轮由 skill 判(days.py);交还前的检查第 12 项:还有 skill 没判、也没摆题的日子拦", "b_unjudged")),
    ("sample-note", ("B", "清单 / 走完:正样本的话要有去处(K1)",
                     "改成逐条反馈的去处(21 去留表 K1，调度定 A);样本的话没有机检", SPEC)),
    ("line", ("B", "清单 / 走完:多行 note 每一行要有去处(K1)",
              "改成逐条反馈的去处(21 去留表 K1，调度定 A):还在买的反馈由交还前的检查第 3 项管", SPEC)),
    ("mention", ("B", "清单 / 走完:原话里每处引用要有去处(K1)",
                 "改成逐条反馈的去处(21 去留表 K1，调度定 A);摘要照列引用", SPEC)),
    ("factcheck", ("D", "清单 / 走完:出题前那次事实核对要有结果",
                   "摆题、贴说明的闸:没有对得上这一份的核对结果就拒摆(questions.place / remarks.write)", TEST)),
    ("ref-unexplained", ("G", "走完:基准 node 对不上、没挂标签,报告里要交代", "交还前的检查「要做的」照列(21 去留表原因标签，调度定 A)",
                         "b_todo_ref")),
    ("tag-stale", ("G", "走完:已经不买了却还挂着原因标签", "交还前的检查「要做的」照列(21 去留表原因标签，调度定 A)",
                   "b_todo_tag")),
    ("report-internal-ids", ("N", "走完:报告「引用读成了什么」正文里有内部编号",
                             "随报告删(§4.3);发给他的字先查内部词(internal_words,交还那几句、说明、题面)", "words")),
    ("amend-no-correction", ("N", "更正后的核对:报告里没有「更正：」",
                             "随报告删;交还那几句存过不覆盖", HOLLOW)),
])

# 旧检查认的记号晚于旧 4 轮的会话文件(清单写的时候还没有这种记号):这几种「拦下」一半是旧材料缺记号,不是旧流程
# 当时就拦过;实质内容(有没评的日子、有原话的行、有引用、有要核的条)是真材料里有的。
TOKEN_LATER = {"unjudged", "factcheck", "line", "mention", "sample-note"}
GROUPS: dict = {}     # {(轮, 组): [两份报告都还没改好的反馈]}

TESTS = {
    "legacy": "tests/path2_web/test_annotation_backlog.py::test_lost_questions_from_the_opening_are_stopped",
    "factcheck": "tests/path2_web/test_annotation_factcheck.py::test_place_refuses_without_or_with_a_failing_check_and_places_after_fix",
    "report-internal-ids": "tests/path2_web/test_annotation_internal_words.py",
}


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.exists() else ""


def step_text(side: Path, rnd: str, step: str) -> str:
    """一边一轮一步的原始输出(按步名找,不按序号:有没有 handback 那一步序号不同)。"""
    hits = sorted((side / rnd).glob(f"[0-9][0-9]-{step}.txt"))
    return read(hits[0]) if hits else ""


# ───────────────────────── 旧代码那一边拦下的 ─────────────────────────
FB = r"(f-[A-Za-z0-9_]+-\d+)"
PLAN_RES = [
    ("unjudged", re.compile(rf"反馈 {FB}\(.*?同一次形状上还有 \d+ 天没评")),
    ("feature-unlinked", re.compile(r"还没对到 node 的特征 (w-[A-Za-z0-9_]+-\d+)\(")),
    ("sample-note", re.compile(r"正样本 (s-[A-Za-z0-9_]+-\d+)\(.*没有去处")),
    ("mention", re.compile(rf"反馈 {FB}\(.*?第 (\d+) 行.*?的第 (\d+) 处引用.*没有去处")),
    ("line", re.compile(rf"反馈 {FB}\(.*?note 第 (\d+) 行.*没有去处")),
    ("factcheck", re.compile(r"清单第 (\d+) 条没有事实核对结果")),
    ("outbound-no-block", re.compile(r"没有出局清单块")),
    ("mapping-problem", re.compile(r"mapping\.yaml 有问题")),
    ("no-reference", re.compile(r"mapping\.yaml 没写基准 node")),
    ("report-no-next", re.compile(r"报告草稿里没有「下一轮要问你的」")),
    ("ref-unexplained", re.compile(rf"反馈 {FB}\(.*基准 node 对不上、没挂标签")),
    ("tag-stale", re.compile(rf"反馈 {FB}\(.*已经不买了,却还挂着")),
    ("report-internal-ids", re.compile(r"「引用读成了什么」正文里有内部编号")),
]


def _key(kind: str, m: re.Match) -> str:
    if kind in ("mention",):
        return f"{m.group(1)}/{m.group(2)}/{m.group(3)}"
    if kind == "line":
        return f"{m.group(1)}/{m.group(2)}"
    if m.groups():
        return m.group(1)
    return "-"


def old_items(side: Path) -> "OrderedDict[tuple, set]":
    """旧代码那一边拦下的:{(轮, 种, 对象): {哪几步报的}}。"""
    items: OrderedDict = OrderedDict()

    def add(rnd, kind, key, step):
        items.setdefault((rnd, kind, key), set()).add(step)

    for rnd in ROUNDS:
        t = step_text(side, rnd, "open")
        if "结论：新开一轮：先看你没标过的股票" in t:
            add(rnd, "pool-first", "-", "open")
        t = step_text(side, rnd, "state.closed")
        if "账本里有待实施的改切法" in t:
            add(rnd, "cut-only", "-", "state.closed")
        t = step_text(side, rnd, "legacy")
        if re.search(r"共 \d+ 条", t):
            for m in re.finditer(r"^(\d+)\. ", t, re.M):
                add(rnd, "legacy", m.group(1), "legacy")
        t = step_text(side, rnd, "escalation")
        body = t.split("用户答过升级题的")[0]
        for gm in re.finditer(r"^- `([^`]+)`[^\n]*((?:\n  - [^\n]*)*)", body, re.M):
            bad = [m.group(1) for m in re.finditer(rf"^  - {FB} [^\n]*；", gm.group(2), re.M)]
            GROUPS[(rnd, gm.group(1))] = bad
            add(rnd, "escalation", gm.group(1), "escalation")
        t = step_text(side, rnd, "outbound")
        for m in re.finditer(r"^- 「([^」]+)」:没有用户的话撑着.*进了第二段", t, re.M):
            add(rnd, "outbound-ask", m.group(1), "outbound")
        for step in ("outbound", "plan.before", "plan", "finish"):
            t = step_text(side, rnd, step)
            if "通过" in t.split("\n")[1] if t.count("\n") else False:
                pass
            for line in t.splitlines():
                if not line.startswith("- "):
                    continue
                for kind, rx in PLAN_RES:
                    m = rx.search(line)
                    if m:
                        add(rnd, kind, _key(kind, m), step)
                        break
            m = re.search(r"还没有事实核对结果.*?清单第 ([\d、]+) 条", t)
            if m:
                for n in m.group(1).split("、"):
                    add(rnd, "factcheck", n, step)
        t = step_text(side, rnd, "selfcheck")
        if "自查：没通过" in t:
            if "app 的测试没过" in t:
                add(rnd, "app-tests", "-", "selfcheck")
            if "mapping.yaml 有问题" in t:
                add(rnd, "mapping-problem", "-", "selfcheck")
            for m in re.finditer(r"^- 特征 (w-[A-Za-z0-9_]+-\d+)\(.*?\)还没对到 node", t, re.M):
                add(rnd, "feature-unlinked", m.group(1), "selfcheck")
        t = step_text(side, rnd, "features")
        for m in re.finditer(r"^### (w-[A-Za-z0-9_]+-\d+)\(退出码 \d+\)\n读不出：.*不是四段写法", t, re.M):
            add(rnd, "feature-not-four", m.group(1), "features")
        for m in re.finditer(r"^### (w-[A-Za-z0-9_]+-\d+)\(退出码 \d+\)\n(?:.*\n){1,6}?没有哪个 app 的账本引了这个特征的条目", t, re.M):
            add(rnd, "exam-unrunnable", m.group(1), "features")
        t = step_text(side, rnd, "amend")
        if "报告里没有「更正：」" in t:
            add(rnd, "amend-no-correction", "-", "amend")
    return items


# ───────────────────────── 新代码那一边报出的 ─────────────────────────
def new_view(side: Path) -> dict:
    """新代码那一边各轮报出的东西,给 resolve() 比。"""
    out = {}
    for rnd in ROUNDS:
        v = {"orphan": set(), "escalation": set(), "unjudged": set(), "todo_ref": set(), "todo_tag": set(),
             "unlinked": set(), "exam": set(), "status": {}}
        hb = step_text(side, rnd, "handback")
        v["handback_ran"] = bool(hb) and "invalid choice" not in hb and "usage:" not in hb
        v["handback_crash_ref"] = "Traceback" in hb and "没写基准 node" in hb
        todo = hb.split("要做的（不拦）：")
        for line in todo[0].splitlines():
            m = re.match(rf"^- 反馈 {FB}（", line)
            if not m:
                continue
            if "orphan" in line:
                v["orphan"].add(m.group(1))
            elif "escalation" in line:
                v["escalation"].add(m.group(1))
            elif "没判" in line:
                v["unjudged"].add(m.group(1))
        if len(todo) > 1:
            for line in todo[1].split("交还那几句里的数")[0].splitlines():
                m = re.match(rf"^- 反馈 {FB}（", line)
                if m and "基准 node 对不上" in line:
                    v["todo_ref"].add(m.group(1))
                elif m and "已经不买了" in line:
                    v["todo_tag"].add(m.group(1))
        sc = step_text(side, rnd, "selfcheck")
        v["mapping"] = "mapping.yaml 有问题" in sc
        v["apptests"] = "app 的测试没过" in sc
        m = re.search(r"还没对到 node 的特征\(不拦[^)]*\):(.*)", sc)
        if m:
            v["unlinked"] = set(re.findall(r"(w-[A-Za-z0-9_]+-\d+)", m.group(1)))
        ft = step_text(side, rnd, "features")
        v["exam"] = set(re.findall(r"^### (w-[A-Za-z0-9_]+-\d+)\(退出码 \d+\)\n(?:.*\n){1,6}?没有哪个 app 的账本引了这个特征的条目",
                                   ft, re.M))
        v["pool"] = "看你没标过的股票" in step_text(side, rnd, "open")
        v["cut"] = "账本里有待实施的改切法" in step_text(side, rnd, "state.closed")
        v["diff_noref"] = "没写基准 node" in step_text(side, rnd, "diff")
        # 摘要 issue 一节各处一行:[股票 起～止](链接) `种` `状态`…;同一次形状上还没评 N 天。按 (股票, 起) 认反馈。
        dg = step_text(side, rnd, "digest").split("## issue", 1)[-1].split("## 逐行的行首")[0]
        for m in re.finditer(r"^\s*- \[([A-Z.]+) (\d{4}-\d{2}-\d{2})[^\]]*\]\([^)]*\)\s*`\w+`\s*(?:（[^）]*）\s*)*`(\w+)`(.*)$",
                             dg, re.M):
            v["status"][(m.group(1), m.group(2))] = (m.group(3), "同一次形状上还没评" in m.group(4))
        out[rnd] = v
    return out


def fb_places(side: Path) -> dict:
    """旧代码那一边各步输出里出现过的反馈:{编号: (股票, 起)}(拿去新代码那一边的摘要里认它现在的状态)。"""
    out = {}
    for p in side.glob("*/*.txt"):
        for m in re.finditer(rf"{FB}[ (]([A-Z.]+) (\d{{4}}-\d{{2}}-\d{{2}})", read(p)):
            out.setdefault(m.group(1), (m.group(2), m.group(3)))
    return out


PLACES: dict = {}
WORDS: dict = {}      # old_report_words.py 的输出:{轮: 旧报告「引用读成了什么」正文里新查法查到的编号个数}


def status(nv: dict, rnd: str, fid: str) -> tuple:
    """新代码那一边、这一轮摘要里这条反馈现在的状态 (状态, 同一次形状上有没有还没评的日子);认不出为 (None, False)。"""
    return nv[rnd]["status"].get(PLACES.get(fid), (None, False))


def resolve(kind: str, rnd: str, key: str, nv: dict) -> tuple[str, str]:
    """一处的去处与依据。"""
    how = KINDS[kind][3]
    if how in OUTCOMES:
        extra = TESTS.get(kind, "")
        return how, extra
    if how == "words":
        n = WORDS.get(rnd)
        if n:
            return REAL, f"新代码的查内部词在旧报告这一节上查到 {n} 个编号(old_report_words.py)"
        return TEST, TESTS[kind]
    v = nv[rnd]
    prev = ROUNDS[ROUNDS.index(rnd) - 1] if ROUNDS.index(rnd) else None
    if how == "b_pool":
        return (REAL, "开头判断") if v["pool"] else (GAP, "")
    if how == "b_cut":
        return (REAL, "开头判断(走完后)") if v["cut"] else (GAP, "")
    if how == "b_mapping":
        where = [w for w, ok in (("自查", v["mapping"]), ("version_diff 算不出", v["diff_noref"]),
                                 ("交还前的检查报错退出", v["handback_crash_ref"])) if ok]
        return (REAL, "、".join(where)) if where else (GAP, "")
    if how == "b_apptests":
        return (REAL, "自查") if v["apptests"] else (GAP, "")
    if how == "b_unlinked":
        return (REAL, "自查照列(不拦)") if key in v["unlinked"] else (SPEC, "")
    if how == "b_exam":
        return (REAL, "例图考题") if key in v["exam"] else (GAP, "")
    if how == "b_todo_ref":
        return (REAL, "交还前的检查「要做的」(不拦)") if key in v["todo_ref"] else (GAP, "")
    if how == "b_todo_tag":
        return (REAL, "交还前的检查「要做的」(不拦)") if key in v["todo_tag"] else (GAP, "")
    if how == "b_unjudged":
        if not v["handback_ran"]:
            return GAP, "交还前的检查没跑起来"
        if key in v["unjudged"]:
            return REAL, "交还前的检查第 12 项"
        st, open_days = status(nv, rnd, key)
        if st is not None and not open_days:
            return SPEC, f"重放用现在的 app,这条现在 {st}、同一次形状上没有还没评的日子"
        return GAP, f"现在 {st or '认不出'}、同一次形状上还有没评的日子,交还前的检查没拦"
    if how == "b_feedback":
        # 旧的升级在这一轮开头按前两份报告算;新的在每轮交还时算。组里两份报告都还没改好的每条反馈,上一轮或这一轮
        # 交还时被拦下(要它成题),这个组算接住。
        found, left = [], []
        for fid in GROUPS.get((rnd, key), []):
            hit = next((f"{fid} {lab}第 {name}" for r, lab in ((prev, "上一轮"), (rnd, "这一轮")) if r is not None
                        for k, name in (("orphan", "3 项 orphan"), ("escalation", "4 项 escalation"),
                                        ("unjudged", "12 项 没判的日子")) if fid in nv[r][k]), None)
            (found if hit else left).append(hit or fid)
        if not left:
            return REAL, "交还前的检查:" + "、".join(found)
        why = []
        for fid in left:
            st, open_days = status(nv, prev or rnd, fid)
            if st in ("unmatched", "lost") and not open_days:
                why.append(f"{fid} 重放用现在的 app 已不在买({st})")
            else:
                return GAP, f"{fid} 现在 {st or '认不出'},交还前的检查没拦"
        return (REAL if found else SPEC), "；".join(found + why)
    raise ValueError(how)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("save", help="replay.py --save 给的目录")
    ap.add_argument("--words", help="old_report_words.py 的输出(新代码在旧报告上查内部词)")
    ap.add_argument("--detail", action="store_true", help="另列逐处")
    a = ap.parse_args(argv)
    save = Path(a.save)
    items = old_items(save / "A")
    nv = new_view(save / "B")
    PLACES.update(fb_places(save / "A"))
    if a.words:
        for line in read(Path(a.words)).splitlines():
            rnd, n, *_ = line.split(" ")
            if n.isdigit():
                WORDS[rnd] = int(n)
    rows = []
    for (rnd, kind, key), steps in items.items():
        outcome, why = resolve(kind, rnd, key, nv)
        rows.append((rnd, kind, key, sorted(steps), outcome, why))

    print("## 19 类各一行\n")
    print("| 类 | 防的错 | 旧代码拦下(处) | " + " | ".join(OUTCOMES) + " | 旧代码哪几道 → 新代码由什么接 |")
    print("|" + "---|" * (4 + len(OUTCOMES)))
    for c in CATS:
        mine = [r for r in rows if KINDS[r[1]][0] == c]
        n = {o: sum(1 for r in mine if r[4] == o) for o in OUTCOMES}
        kinds = OrderedDict()
        for r in mine:
            kinds.setdefault(r[1], 0)
            kinds[r[1]] += 1
        how = "；".join(f"{KINDS[k][1]}({cnt} 处{'，旧材料早于这种记号' if k in TOKEN_LATER else ''})→ {KINDS[k][2]}"
                       for k, cnt in kinds.items()) or "旧 4 轮里一处没拦过(没有真材料证明新流程接住了它)"
        print(f"| {c} | {CAT_TEXT[c]} | {len(mine)} | " + " | ".join(str(n[o]) for o in OUTCOMES) + f" | {how} |")
    tot = {o: sum(1 for r in rows if r[4] == o) for o in OUTCOMES}
    print(f"| 合计 | | {len(rows)} | " + " | ".join(str(tot[o]) for o in OUTCOMES) + " | |")

    print("\n## 按轮、按种\n")
    print("| 轮 | 种 | 类 | 旧材料早于记号 | 处数 | " + " | ".join(OUTCOMES) + " |")
    print("|" + "---|" * (5 + len(OUTCOMES)))
    agg = OrderedDict()
    for r in rows:
        agg.setdefault((r[0], r[1]), []).append(r)
    for (rnd, kind), rs in agg.items():
        n = {o: sum(1 for r in rs if r[4] == o) for o in OUTCOMES}
        later = "是" if kind in TOKEN_LATER else ""
        print(f"| {rnd} | `{kind}` | {KINDS[kind][0]} | {later} | {len(rs)} | " + " | ".join(str(n[o]) for o in OUTCOMES) + " |")

    if a.detail:
        print("\n## 逐处\n")
        print("| 轮 | 种 | 对象 | 旧代码哪几步报的 | 去处 | 依据 |")
        print("|---|---|---|---|---|---|")
        for rnd, kind, key, steps, outcome, why in rows:
            print(f"| {rnd} | `{kind}` | {key} | {'、'.join(steps)} | {outcome} | {why} |")

    print("\n## 新代码在旧材料上多拦的(旧代码那一轮没拦这条反馈)\n")
    old_fb = defaultdict(set)
    for (rnd, kind, key), _s in items.items():
        if kind == "escalation":
            old_fb[rnd].update(GROUPS.get((rnd, key), []))
        elif kind in ("unjudged", "line", "mention", "ref-unexplained", "tag-stale"):
            old_fb[rnd].add(key.split("/")[0])
    for rnd in ROUNDS:
        v = nv[rnd]
        nxt = ROUNDS[ROUNDS.index(rnd) + 1] if ROUNDS.index(rnd) + 1 < len(ROUNDS) else None
        seen = old_fb[rnd] | (old_fb[nxt] if nxt else set())
        for k in ("orphan", "escalation", "unjudged"):
            extra = sorted(v[k] - seen)
            if extra:
                print(f"- {rnd} 交还前的检查 {k}:{'、'.join(extra)}")
        if v["handback_crash_ref"]:
            print(f"- {rnd} 交还前的检查报错退出(mapping 没写基准 node;自查同样报出)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
