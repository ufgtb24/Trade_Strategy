"""这一版相对上一版变了什么:用现在的 app 重跑,和 round 文件里存的改之前那一版求差。annotation-round 的会话侧
命令 version_diff.py 是它的外壳(spec §3.1 挑图来源「新一版变了的买点」、§4.3 交还那几句)。

为什么要有它
------------
交还那几句(spec §4.3)与挑图要用的几样数,由脚本算、会话照着说,不手数:
- 变了的买点(buys):挑图的来源之一(新多出来的、砍掉的,挑几个出成「该不该买」的题);
- 改了几处(feedback):他的反馈这一版状态变了的几条,交还那几句里的「改了几处」;
- 样本结论翻转(samples):翻了的分「app 改的」「他改标注造成的」,让他看得见 compare 是怎么变绿的(交还那几句;
  他 2026-11-09 定);
- 切法这一版对上了几处(cuts):只改切法的一轮交还时多说的那一句。
两头怎么取:挑图时给上一轮的 round 文件(它存着上一版的买点,现在的 app 就是新一版);交还时给这一轮的 round 文件
(它存着改之前的买点,现在的 app 是改完的)。

对照的口径
----------
- 旧 = 上一轮定格时的标注 × round 文件里改之前的买点;新 = 这一轮定格时的标注 × 现在的 app 重跑的买点。「定格时的标注」
  用 read_annotations(as_of=定格的 seen) 截出。没有上一轮定格(第一轮)时旧标注就是新标注,只比 app 的改动。两次
  定格之间写进了旧反馈标准化那一批时,旧标注先过 standardized.prior_state:换成那一批写之后的样子,只加结构的改动不当成
  他改了意见;改名一起换的字同样先换进旧标注(changes.renamed_old)。
- 股票 = round 文件里跑过的 ∪ 新旧标注里这个 pattern 有样本、反馈或切法记录的股票。每只都用全历史区间、label_horizon
  20 跑 app(同 compare 图上看到的买点,revision._run_all);有行首或切法记录的股票另取各个 node 的事件。
- 反馈只看他的反馈(store.own_feedback:他自己挑的,和题带出的作答里答「不是」的);盲看标记、答「是」的作答不算。
  状态按 match.feedback_status 判(逐天判断用他说的现在的值,和他在定格时的页面上的作答取晚的;正样本日取这一轮
  定格时的标注,并进账本里他在对话里对整天说的判断(ledger.merge_samples,同一天和页面样本取晚的);认同一次形状时
  并上切法记录),新旧两版都按同一份判:它们不随版本变。
- 样本结论的翻转(⑤⑥)也并进他在对话里对整天说的判断(ledger.merge_samples),两边都取定格那一刻的账本,和页面样本
  按定格截一样:新的一边是这一轮定格时的标注与这一轮的定格前原样(<R>.mapping-before.yaml),旧的一边是上一轮定格时
  的标注与上一轮的定格前原样(账本只存现在的值,旧值只能从这里取)。一轮中途在对话里说的,和一轮中途在页面上放的
  样本一样,下一轮才算进来,只报一次。对话样本的增改和页面样本一样算「你改标注造成的」(同一天两边取晚的,本来就是
  他对同一天的判断)。同一天页面样本与对话样本互相盖掉的,当成同一张改判,不算一张删掉、一张新放。定格前原样
  找不到(round 文件不在轮次目录里、那个文件没了)时,那一边按现在的账本算、开头提醒一句:对话样本的增改这时算不全。
  两种账本格式都读(旧格式没有对话样本)。
- 样本级的改动取 changes.pattern_changes(和 GET /annotations/changes 同一个函数),对话样本的(新说的、改判的)按两边
  的账本比出;会话代写的定义批次(kind drafted)不是样本级的改动,不进「他改标注造成的」。
- 基准 node:跑 app 时把 mapping 声明的基准 node 交给 app_buys;mapping 没写(或写错)时整族反馈判不了,拒算
  (ValueError),改 app 那一步一并补上。
- 定格时还没有 app(round 文件 app_id 为 None)的那一轮没有上一版可比:改出「第一版」——用现在的 app 跑这一轮定格时
  全部样本的股票,逐张给结论(一致 / 相反 / 没比)。现在还没有 app → ValueError。

各节(render 的 parts)
---------------------
- feedback ①:他的反馈新旧状态变了的逐条列出(上一轮没有、这一轮新标的也算),其余几条没变;现在各状态几条(朱红按
  原因标签判,match.is_red);各组现在(组 = heads.group_places:旧写法按 issue,一行一行写的按特征,一处接上了特征的
  引用都没有的一行按这一行;有一处还在买、还没评、基准 node 对不上,或这一版有一处变了的组各一行,其余给个数);
  基准 node 对不上的逐条列出(页面上显示成 unmatched;改了基准 node 的意思时交还要说)。
- buys ②③④:反馈范围里砍掉的买点日只给个数;范围外砍掉的、新长出来的按族(hit 起点日期)折叠,每族一行「X 天剩 Y 天」
  「X 天变 Y 天」和一个落在 compare 的链接(链接日期取这一族第一个变了的买点日);两节合起来细看以 FOLD_LIMIT 族为限,
  按变化天数从大到小挑,其余给个数。砍掉的日子归它在改之前所在的族,新长的归改完后所在的族。两边都跑出了买点的股票
  才比。
- samples ⑤⑥:样本结论(✓ = 正样本 matched、负样本 unmatched;✗ 相反)的翻转,只数新旧两边都有结论、✓ / ✗ 变了的,
  按原因拆——样本有样本级改动(新放、挪进、改判、换样本日、换股票)的归「你改标注造成的」,其余归「app 改动造成的」;
  新放、挪进的没有旧结论,另起一行计数;经他改动的正样本里样本日正好落在 app 买点日上的,注明落在旧版、新版还是两版
  都有(要防的是照着页面上的买点放样本);删掉、挪走的正样本全部列出,点名旧版 app 原来就认不出的。
- cuts:每份切法记录一行——这一版、上一版按每版核对(cut_check.check_cut)的归类,下面是他的、上一版、这一版的事实;
  末尾「你给了 n 处，这一版对上 m 处，上一版 k 处」(对上 = 归为跟上 follows,否认归为不再认出 not_found;差 0 根才算;
  被并进更大同名事件的否认单列,不算对上也不算倒退)。没有切法记录写没有。
四样都没有变化时 render 照常出各节(各写「没有」),开头写明「无变化」。

只读:不写 mapping、不写标注、不写文件。链接格式同 revision._link。
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Mapping, Optional

import yaml

from path2_web.annotation import heads, match, round_step, standardized
from path2_web.annotation import ledger as L
from path2_web.annotation.changes import pattern_changes, renamed_old
from path2_web.annotation.cut_check import check_cut
from path2_web.annotation.revision import (_JUDGMENT, _check_text, _cut_said, _fb_content, _fb_label, _fb_status,
                                           _find_mapping, _hanging_lines, _issue_rank, _ledger, _lined_records, _link,
                                           _link_base, _pattern_objects, _pos_samples, _read_round, _registry,
                                           _require_reference, _run_all, _short, _status_text, _symbols, _verdict, read_annotations)
from path2_web.annotation.store import blind_mark, own_feedback
from path2_web.app_run import AppBuys
from path2_web.app_version import app_ver
from path2_web.config import load_config

PARTS = ("feedback", "buys", "samples", "cuts")
FOLD_LIMIT = 12            # ③④ 合起来细看几族
# 会改变样本 match 的样本级改动(pattern_changes 的 change 取值);只改 note、成员框的不算
_MATCH_CHANGES = frozenset({"added", "moved_in", "judgment", "date", "symbol"})
_KIND_WORDS = {"follows": "跟上", "off": "偏了", "split": "被切成几段", "merged": "被并进更大的一段",
               "not_found": "这一次没了", "node_gone": "这个 node 没了"}
_DENY_WORDS = {"not_found": "不再认出", "off": "还认出", "merged": "被并进更大的同名事件", "node_gone": "这个 node 没了"}


@dataclass
class Diff:
    """两版对照要用的全部输入(旧 / 新各一份)与开头几行。"""
    pattern: str
    link_base: str
    head: list                 # 开头几行:app 改没改、对照的是哪两份、没比的股票
    old_buys: dict             # {股票: AppBuys},改之前
    new_buys: dict             # {股票: AppBuys},现在的 app
    s_old: dict                # 旧标注里这个 pattern 的样本
    s_new: dict
    f_old: dict                # 旧标注里他的反馈(store.own_feedback)
    f_new: dict
    state_new: Mapping         # 新标注的整个状态(查挪走的样本挪到了哪、认引用)
    tags: dict                 # 账本里现在作数的原因标签
    verdicts: dict             # 他说的逐天判断现在的值(新旧两版都按它判)
    ann_changes: dict = field(default_factory=dict)   # {样本编号: 会改变 match 的样本级改动}
    pos: dict = field(default_factory=dict)   # 新标注里的正样本日 {股票: {样本日: 样本编号}}(新旧两版都按它判)
    cuts: dict = field(default_factory=dict)  # 新标注里这个 pattern 的切法记录 {股票: [切法记录]}
    blind: dict = field(default_factory=dict)  # 新标注里这个 pattern 的盲看标记(只用来找挂着切法记录的行)
    history: dict = field(default_factory=dict)  # 新标注的名字历史 by_name(认写着旧名的主动引用,分组用)

    def link(self, symbol: str, date: str) -> str:
        return _link(self.link_base, self.pattern, symbol, date)


# ───────────────────────── 取两版 ─────────────────────────
def _mapping_of(pattern: str, registry) -> tuple[dict, object]:
    """同 revision._find_mapping,但没有 app 也报 ValueError(要有 app 才比得出)。"""
    found = _find_mapping(pattern, registry)
    if found is None:
        raise ValueError(f"没有哪个 app 的 mapping.yaml 写了 pattern {pattern!r}")
    return found


def _session_notes(m: Mapping, snap: Mapping) -> list[str]:
    """开头关于 mapping 会话段的提醒:会话段读不到时说明;否则里面的定格不是这一轮开头那份时提醒写上。"""
    if m["session_problem"] is not None:
        return [f"- 会话段读不到（原因：{m['session_problem']}），原因标签没读到，朱红按没有标签算"]
    written = (m["session"] or {}).get("snapshot") or {}
    if (written.get("seen"), written.get("samples")) != (snap["seen"], snap["samples"]):
        return [f"- 注意：{m['app']} 的 mapping.yaml 里的定格不是这一轮开头那份；没写进去的话先写上，"
                "否则下一轮会把这一轮的标注改动再报一遍"]
    return []


def compare(pattern: str, round_path, link_base: Optional[str] = None, *, cfg: Optional[dict] = None,
            registry=None) -> Diff:
    """用现在的 app 重跑,和 round 文件里改之前那一版对照(口径见模块说明)。round 文件定格时还没有 app → ValueError
    (改用 first_version);mapping 没写基准 node → ValueError。cfg、registry 缺省同 revision。"""
    cfg = load_config() if cfg is None else cfg
    registry = _registry() if registry is None else registry
    rnd = _read_round(pattern, round_path)
    if rnd["app_id"] is None:
        raise ValueError("这一轮定格时还没有 app,没有上一版可比:用 first_version")
    link_base = _link_base(cfg, link_base)
    m, mod = _mapping_of(pattern, registry)
    _require_reference(m)
    prev, snap = rnd["prev"], rnd["snapshot"]

    read_new = read_annotations(cfg, as_of=snap["seen"])
    state_new = read_new["state"]
    state_old = (standardized.prior_state(cfg, prev["seen"], snap["seen"])[0] if prev else state_new)
    state_old = renamed_old(state_old, state_new, pattern)[0]
    s_old, f_old = _pattern_objects(state_old, pattern)
    s_new, f_new = _pattern_objects(state_new, pattern)
    old_buys = {s: AppBuys.from_dict(d) for s, d in rnd["buys"].items()}
    ran_before = set(old_buys) | set(rnd["unavailable"])
    symbols = (ran_before | _symbols(s_old, f_old, s_new, f_new) | heads.cut_symbols(state_old, pattern)
               | heads.cut_symbols(state_new, pattern))
    new_buys, new_missing = _run_all(mod, cfg, symbols, m["reference"], heads.head_symbols(state_new, pattern))

    changes: dict = {}
    for c in pattern_changes(state_old, state_new, pattern):
        if c["kind"] == "sample" and c["change"] in _MATCH_CHANGES:
            changes.setdefault(c["id"], set()).add(c["change"])
    _, tags, verdicts, _conds = _ledger(m["session"], read_new, pattern)
    s_old, s_new, said_notes = _with_said(pattern, round_path, prev, s_old, s_new, changes, m["session"], read_new, cfg)

    head = []
    if m["app"] != rnd["app_id"]:
        head.append(f"- app：由 {rnd['app_id']} 换成了 {m['app']}")
    else:
        same = "没改" if app_ver(mod) == rnd["app_ver"] else "改过"
        head.append(f"- app：{m['app']}（这个 app 自己的代码和默认参数{same}）")
    if prev:
        head.append(f"- 对照：上一轮定格时的标注配改之前的买点，对这一轮定格时的标注配现在的买点；共 {len(symbols)} 只股票")
    else:
        head.append(f"- 对照：第一轮，没有上一轮的定格，两边用同一份标注，只比 app 的改动；共 {len(symbols)} 只股票")
    missing = sorted(set(rnd["unavailable"]) | set(new_missing))
    not_run = sorted(symbols - ran_before - set(missing))
    if missing:
        head.append(f"- 读不到行情、没比的股票：{'、'.join(missing)}")
    if not_run:
        head.append(f"- 开头没跑、没有旧买点的股票：{'、'.join(not_run)}")
    head += _session_notes(m, snap) + said_notes
    return Diff(pattern=pattern, link_base=link_base, head=head, old_buys=old_buys, new_buys=new_buys,
                s_old=s_old, s_new=s_new,
                f_old={i: f for i, f in f_old.items() if own_feedback(f)},
                f_new={i: f for i, f in f_new.items() if own_feedback(f)},
                state_new=state_new, tags=tags, verdicts=verdicts, ann_changes=changes,
                pos=_pos_samples(L.merge_samples(s_new, m["session"], read_new, pattern)),   # 并进对话里对整天说的判断
                cuts=match.pattern_cuts(state_new, pattern),
                blind={i: f for i, f in f_new.items() if blind_mark(f)},
                history=read_new["name_history"]["by_name"])


def _session_at(path: Optional[Path]):
    """一份 mapping 原样里的会话段(两种格式都行);文件不在、读不出为 None。"""
    if path is None or not path.is_file():
        return None
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError):
        return None
    return (raw or {}).get("session") if isinstance(raw, dict) else None


def _previous_before(round_path, prev: Mapping) -> Optional[Path]:
    """上一轮的定格前原样:和这一轮同一个轮次目录里、排在这一轮之前最近的那一轮,它定格时的快照就是这一轮的 prev;
    找不到为 None。"""
    R = Path(round_path)
    if not round_step.ROUND_NAME.fullmatch(R.stem):
        return None
    earlier = [f for f in round_step.round_paths(R.parent.parent, R.parent.name) if _key(f) < _key(R)]
    if not earlier:
        return None
    last = earlier[-1]
    try:
        seen = (json.loads(last.read_text(encoding="utf-8")).get("snapshot") or {}).get("seen")
    except (OSError, ValueError):
        return None
    before = L.before_path(last)
    return before if seen == prev.get("seen") and before.is_file() else None


def _key(f: Path) -> tuple:
    date, _, n = f.stem.rpartition("-")
    return date, int(n) if n.isdigit() else 0


def _with_said(pattern: str, round_path, prev: Optional[Mapping], s_old: dict, s_new: dict, changes: dict,
               session_now, read_new: Mapping, cfg: dict) -> tuple[dict, dict, list]:
    """⑤⑥ 的新旧样本并进对话样本(口径见模块说明),对话样本的样本级改动记进 changes(就地)。返回 (旧, 新, 开头提醒)。"""
    notes = []
    new_session = _session_at(L.before_path(round_path))
    if new_session is None:
        new_session = session_now
        if L.said_samples(session_now, read_new, pattern):
            notes.append("- 这一轮的定格前原样找不到：新的一边的对话样本按现在的账本算（一轮中途说的也算了进来）")
    new = L.merge_samples(s_new, new_session, read_new, pattern)
    if not prev:
        return L.merge_samples(s_old, new_session, read_new, pattern), new, notes
    old_session = _session_at(_previous_before(round_path, prev))
    if old_session is None:
        old_session = new_session
        if L.said_samples(new_session, read_new, pattern):
            notes.append("- 上一轮的定格前原样找不到：对话里对整天说的判断两边按同一份账本算，两轮之间的增改没算进样本翻转")
    old = L.merge_samples(s_old, old_session, read_annotations(cfg, as_of=prev["seen"]), pattern)
    # 同一天页面样本与对话样本互相盖掉的,当成同一张接着算(改判),不算一张删掉、一张新放
    for sid in [i for i in new if i not in old]:
        s = new[sid]
        twin = next((i for i in old if i not in new and (old[i]["symbol"], old[i]["date"]) == (s["symbol"], s["date"])
                     and (L.is_said(i) or L.is_said(sid))), None)
        if twin is not None:
            old[sid] = old.pop(twin)
            changes.pop(sid, None)
            if old[sid]["judgment"] != s["judgment"]:
                changes[sid] = {"judgment"}
    for sid, s in new.items():
        if not L.is_said(sid):
            continue
        if sid not in old:
            changes[sid] = {"added"}
        elif old[sid]["judgment"] != s["judgment"]:
            changes[sid] = {"judgment"}
    return old, new, notes


# ───────────────────────── ① 改了几处 ─────────────────────────
def _fb_order(d: Diff, fid: str) -> tuple:
    """各写各的排前(按股票、日期);共享同一个 issue 的几处挨在一起。"""
    f = d.f_new.get(fid) or d.f_old[fid]
    return f.get("issue") or "", f["symbol"], f["start"], f["end"], fid


def _group_content(fbs: Mapping, places: list) -> str:
    """一组的内容说法:旧写法的反馈(一个 issue)同 revision._fb_content;一行一行写的,写这一组第一处那一行的原话
    前几个字。"""
    fid, k, _ = places[0]
    if k is None:
        return _fb_content(fbs[fid])
    return f"「{_short(heads.line_text(fbs[fid]['lines'][k - 1]))}」"


def _group_lines(d: Diff, now: Mapping, changed: set) -> list[str]:
    """各组现在怎样(组 = heads.group_places 的分组):有一处还在买、有一处还没评、有一处基准 node 对不上、或这一版有一处
    状态变了的组各一行(标了几处、还在买几处、还没评几处、对不上几处、这一版变了几处),其余只给个数。一处同时在几组
    里,就在几组里都算。now 是 {反馈编号: 现在的状态};changed 是这一版状态变了的反馈编号。"""
    rows, quiet = [], 0
    fbs = {fid: d.f_new[fid] for fid in now}
    for name, places in heads.group_places(fbs, d.state_new["features"], d.history):
        ids = list(dict.fromkeys(fid for fid, _, _ in places))
        statuses = [now[fid] for fid in ids]
        still, lost, moved = statuses.count("matched"), statuses.count("lost"), sum(fid in changed for fid in ids)
        unjudged = statuses.count("unjudged")
        if not (still or unjudged or lost or moved):
            quiet += 1
            continue
        text = f"- `{name}`{_group_content(fbs, places)}：{len(ids)} 处，还在买 {still} 处"
        text += (f"，还没评 {unjudged} 处" if unjudged else "")
        text += (f"，基准 node 对不上 {lost} 处" if lost else "") + (f"，这一版变了 {moved} 处" if moved else "")
        rows.append((_issue_rank(statuses), name, text))
    if not rows and not quiet:
        return []
    lines = ["各组现在：", *[text for _, _, text in sorted(rows)]]
    if quiet:
        lines.append(f"另有 {quiet} 组各处都不买了、这一版没变。")
    return lines + [""]


def _lost_lines(d: Diff, now: Mapping) -> list[str]:
    """现在是基准 node 对不上(lost)的反馈逐条列出。now 是 {反馈编号: 现在的状态}。"""
    lost = [fid for fid, s in now.items() if s == "lost"]
    if not lost:
        return []
    return ["基准 node 对不上的反馈（页面上显示成 `unmatched`）：", *[f"- {_fb_label(d.link, d.f_new[fid])}" for fid in lost], ""]


def _now_summary(d: Diff, now: Mapping) -> str:
    """现在各状态几条(朱红按原因标签判,见 match.is_red)。"""
    red = sum(match.is_red(s, d.tags.get(i)) for i, s in now.items())
    n = {k: sum(s == k for s in now.values()) for k in ("unjudged", "lost", "unmatched", "na")}
    text = (f"现在 {len(now)} 条反馈：朱红 {red} 条、还没评 {n['unjudged']} 条、基准 node 对不上 {n['lost']} 条、"
            f"`unmatched` {n['unmatched']} 条")
    return text + (f"、读不到行情 {n['na']} 条。" if n["na"] else "。")


def _feedback_now(d: Diff) -> dict:
    """{反馈编号: 现在的状态}(他这一轮定格时的反馈,按现在的 app)。"""
    return {fid: _fb_status(f, d.new_buys, d.verdicts, d.pos, d.cuts) for fid, f in d.f_new.items()}


def feedback_changes(d: Diff) -> list[tuple[str, str, str]]:
    """他的反馈新旧状态变了的:[(反馈编号, 旧状态, 新状态)],按 _fb_order。状态是 revision._fb_status 的值,
    没有这一条为 absent(上一轮没有、这一轮新标的,或这一轮删掉的)。交还那几句的「改了几处」就是它的条数。"""
    out = []
    for fid in sorted(d.f_old.keys() | d.f_new.keys(), key=lambda i: _fb_order(d, i)):
        old = _fb_status(d.f_old.get(fid), d.old_buys, d.verdicts, d.pos, d.cuts)
        new = _fb_status(d.f_new.get(fid), d.new_buys, d.verdicts, d.pos, d.cuts)
        if old != new:
            out.append((fid, old, new))
    return out


def feedback_lines(d: Diff) -> tuple[list[str], bool]:
    """① 他的反馈的状态。返回 (行, 有没有变化)。"""
    lines = ["## ① 反馈的状态（改了几处）", ""]
    ids = d.f_old.keys() | d.f_new.keys()
    if not ids:
        return lines + ["这个 pattern 还没有反馈。", ""], False
    now = _feedback_now(d)
    changes = feedback_changes(d)
    changed = [f"- {_fb_label(d.link, d.f_new.get(fid) or d.f_old[fid])}：{_status_text(old)} → {_status_text(new)}"
               for fid, old, new in changes]
    rest = len(ids) - len(changed)
    lines += (changed + (["", f"其余 {rest} 条没变。"] if rest else [])) if changed else ["状态都没变。"]
    lines += ["", _now_summary(d, now), ""]
    return lines + _group_lines(d, now, {fid for fid, _, _ in changes}) + _lost_lines(d, now), bool(changed)


# ───────────────────────── ②③④ 变了的买点 ─────────────────────────
@dataclass(frozen=True)
class Fold:
    """③④ 里的一族:kind 'cut'(范围外砍掉)/ 'grown'(新长出来)。"""
    kind: str
    symbol: str
    start: str        # 族的起点(hit 起点日期)
    before: int       # 改之前这一族(或这些日子)有几天买点
    after: int        # 现在剩几天 / 变成几天
    changed: int      # 这一族里砍掉(范围外)/ 新长的天数
    first: str        # 第一个变了的买点日(链接落在这天)
    in_range: int = 0  # cut 时:这一族另有几天砍在反馈范围里

    def sort_key(self):
        return (-self.changed, self.symbol, self.start, self.kind)


def day_changes(d: Diff) -> tuple[int, list[Fold]]:
    """② 反馈范围里砍掉的买点日数;③④ 按族折叠的条目(全部,不截)。两边都跑出了买点的股票才比。"""
    in_range_total, folds = 0, []
    fbs = [*d.f_old.values(), *d.f_new.values()]
    for sym in sorted(d.old_buys.keys() & d.new_buys.keys()):
        ob, nb = d.old_buys[sym], d.new_buys[sym]
        old_days, new_days = set(ob.buy_days), set(nb.buy_days)
        ranges = [(f["start"], f["end"]) for f in fbs if f["symbol"] == sym]
        cut = old_days - new_days
        cut_in = {x for x in cut if any(s <= x <= e for s, e in ranges)}
        cut_out, grown = cut - cut_in, new_days - old_days
        in_range_total += len(cut_in)
        for start, days in ob.families.items():
            c = set(days) & cut_out
            if c:
                folds.append(Fold("cut", sym, start, len(days), len(set(days) - cut), len(c), min(c),
                                  len(set(days) & cut_in)))
        for start, days in nb.families.items():
            g = set(days) & grown
            if g:
                folds.append(Fold("grown", sym, start, len(set(days) - grown), len(days), len(g), min(g)))
    return in_range_total, folds


def buy_lines(d: Diff) -> tuple[list[str], bool]:
    """②③④ 变了的买点。返回 (行, 有没有变化)。"""
    in_range, folds = day_changes(d)
    picked = set(sorted(folds, key=Fold.sort_key)[:FOLD_LIMIT])
    lines = ["## ② 反馈范围里砍掉的买点", "",
             f"共 {in_range} 天。" if in_range else "没有。", ""]
    for kind, title in (("cut", "## ③ 反馈范围外砍掉的买点（按族）"), ("grown", "## ④ 新长出来的买点（按族）")):
        mine = sorted((f for f in folds if f.kind == kind), key=Fold.sort_key)
        lines += [title, ""]
        if not mine:
            lines += ["没有。", ""]
            continue
        lines.append(f"共 {sum(f.changed for f in mine)} 天、{len(mine)} 族。")
        for f in mine:
            if f not in picked:
                continue
            head = f"- [{f.symbol} {f.start} 起的一族]({d.link(f.symbol, f.first)})"
            if kind == "cut":
                extra = f"，另有 {f.in_range} 天砍在反馈范围里" if f.in_range else ""
                lines.append(f"{head}：{f.before} 天剩 {f.after} 天{extra}")
            else:
                lines.append(f"{head}：新长出的一族，{f.after} 天" if f.before == 0 else
                             f"{head}：{f.before} 天变 {f.after} 天")
        rest = [f for f in mine if f not in picked]
        if rest:
            lines.append(f"- 另有 {len(rest)} 族（共 {sum(f.changed for f in rest)} 天）没列出。")
        lines.append("")
    return lines, bool(in_range or folds)


# ───────────────────────── ⑤⑥ 样本结论 ─────────────────────────
def _mark(v: tuple[str, bool]) -> str:
    """样本结论(match, 一致没有)写成 ✓ / ✗。"""
    return "✓" if v[1] else "✗"


def _sample_label(d: Diff, s: Mapping) -> str:
    """一张样本的说法:落在 compare 的链接、正负样本、编号(对话里说的写「对话里说的」)。"""
    who = "对话里说的" if L.is_said(s["id"]) else s["id"]
    return f"[{s['symbol']} {s['date']}]({d.link(s['symbol'], s['date'])}) {_JUDGMENT[s['judgment']]}（{who}）"


def _why(d: Diff, sid: str) -> str:
    """样本级改动的说法。"""
    ch, old, new = d.ann_changes[sid], d.s_old.get(sid), d.s_new[sid]
    parts = []
    if "added" in ch:
        parts.append("对话里新说的" if L.is_said(sid) else "新放")
    if "moved_in" in ch:
        parts.append("挪进这个 pattern")
    if "judgment" in ch and old is not None:
        how = "对话里改判" if L.is_said(sid) else "改判"
        parts.append(f"{how}：{_JUDGMENT[old['judgment']]} → {_JUDGMENT[new['judgment']]}")
    if "date" in ch and old is not None:
        parts.append(f"换样本日：{old['date']} → {new['date']}")
    if "symbol" in ch and old is not None:
        parts.append(f"换股票：{old['symbol']} → {new['symbol']}")
    return "；".join(parts)


def _on_buy_day(d: Diff, s: Mapping) -> Optional[str]:
    """样本日落在哪一版 app 的买点日上:'旧版' / '新版' / '两版';都不在 → None。"""
    old, new = d.old_buys.get(s["symbol"]), d.new_buys.get(s["symbol"])
    on_old = old is not None and s["date"] in old.buy_days
    on_new = new is not None and s["date"] in new.buy_days
    return "两版" if on_old and on_new else "旧版" if on_old else "新版" if on_new else None


def _flip_lines(d: Diff) -> tuple[list[str], bool, int]:
    """⑤ 样本结论的翻转。返回 (行, 有没有变化, 读不到行情没比的样本数)。翻转只数新旧两边都有结论的样本;新放、挪进
    的没有旧结论,另起一行计数;删掉、挪走的进 ⑥。"""
    app_worse, app_better, by_you, fresh, named, na = [], [], [], [], [], 0
    fresh_ok = 0
    for sid in sorted(d.s_new, key=lambda i: (d.s_new[i]["symbol"], d.s_new[i]["date"], i)):
        s = d.s_new[sid]
        if sid in d.ann_changes and s["judgment"] == "pos":
            where = _on_buy_day(d, s)
            if where is not None:
                named.append(f"- {_sample_label(d, s)}（{_why(d, sid)}）：落在{where}的买点日上")
        new = _verdict(s, d.new_buys)
        old = _verdict(d.s_old[sid], d.old_buys) if sid in d.s_old else None
        if new is None or (sid in d.s_old and old is None):
            na += 1
            continue
        if sid not in d.s_old:   # 新放、挪进:没有旧结论
            fresh.append(f"- {_sample_label(d, s)}（{_why(d, sid)}）：{_mark(new)}（`{new[0]}`）")
            fresh_ok += new[1]
        elif old[1] == new[1]:
            continue
        elif sid in d.ann_changes:
            by_you.append(f"- {_sample_label(d, s)}（{_why(d, sid)}）：{_mark(old)} → {_mark(new)}"
                          f"（`{old[0]}` → `{new[0]}`）")
        else:
            row = f"- {_sample_label(d, s)}：{_mark(old)} → {_mark(new)}（`{old[0]}` → `{new[0]}`）"
            (app_worse if old[1] else app_better).append(row)
    n_app, n_you = len(app_worse) + len(app_better), len(by_you)
    lines = ["## ⑤ 样本结论的翻转", ""]
    if n_app + n_you == 0:
        lines += ["没有翻转。", ""]
    else:
        lines += [f"翻了 {n_app + n_you} 张：app 改的 {n_app}、你改标注的 {n_you}。", ""]
        if n_app:
            lines.append("app 改动造成的：")
            if app_worse:
                lines += ["", "变坏（✓ → ✗）：", *app_worse]
            if app_better:
                lines += ["", "变好（✗ → ✓）：", *app_better]
            lines.append("")
        if n_you:
            lines += ["你改标注造成的：", *by_you, ""]
    if fresh:
        lines += [f"新放 / 挪进 {len(fresh)} 张：✓ {fresh_ok}、✗ {len(fresh) - fresh_ok}（没有旧结论，不算翻转）。",
                  *fresh, ""]
    if named:
        lines += ["你新放或改过的正样本里，样本日正好是 app 买点日的（旧版买点是改之前页面上看得到的）：", *named, ""]
    if na:
        lines += [f"读不到行情、没比的样本 {na} 张。", ""]
    return lines, bool(n_app + n_you or fresh or named), na


def _removed_lines(d: Diff) -> tuple[list[str], bool]:
    """⑥ 删掉、挪走的正样本。返回 (行, 有没有变化)。"""
    where_now = {s["id"]: s["pattern"] for c in d.state_new["charts"] for s in c["samples"]}
    gone = [d.s_old[i] for i in sorted(d.s_old.keys() - d.s_new.keys(),
                                       key=lambda i: (d.s_old[i]["symbol"], d.s_old[i]["date"], i))]
    pos = [s for s in gone if s["judgment"] == "pos"]
    n_neg = len(gone) - len(pos)
    lines = ["## ⑥ 删掉、挪走的正样本", ""]
    if not pos:
        lines.append("没有。")
    for s in pos:
        if L.is_said(s["id"]):
            how = "对话里收回了"
        elif s["id"] not in where_now:
            how = "删掉了"
        elif where_now[s["id"]] is None:
            how = "挪回 unsorted"
        else:
            how = f"挪到 {where_now[s['id']]}"
        v = _verdict(s, d.old_buys)
        if v is None:
            was = "旧版读不到行情"
        elif v[0] == "unmatched":
            was = "**旧版 app 原来就认不出**（`unmatched`）"
        else:
            was = "旧版 ✓"
        lines.append(f"- {_sample_label(d, s)}：{how}；{was}")
    if n_neg:
        lines.append(f"另有删掉、挪走的负样本 {n_neg} 张。")
    return lines + [""], bool(gone)


def sample_lines(d: Diff) -> tuple[list[str], bool]:
    """⑤⑥ 样本结论翻转按原因拆开、删掉挪走的正样本。返回 (行, 有没有变化)。"""
    flips, flipped, _na = _flip_lines(d)
    gone, removed = _removed_lines(d)
    return flips + gone, flipped or removed


# ───────────────────────── 切法这一版对上了几处 ─────────────────────────
def cut_state(cut: Mapping, buys: Optional[AppBuys]) -> str:
    """一份切法记录在 buys 那一版的归类名(cut_check.check_cut 的 kind);这只股票没有各 node 的事件、读不到行情,或不带
    日期的补认认不出同一次形状时是「核不了」。"""
    if buys is None or not buys.node_names:
        return "核不了"
    return check_cut(cut, buys)["kind"] or "核不了"


def _state_words(cut: Mapping, state: str) -> str:
    """归类名写成给人看的样子:`<名>`(白话);否认的几种事实用否认的说法。"""
    if state == "核不了":
        return "核不了"
    words = (_DENY_WORDS if cut.get("deny") else _KIND_WORDS).get(state, state)
    return f"`{state}`（{words}）"


def cut_lines(d: Diff) -> tuple[list[str], bool]:
    """切法记录这一版对上了几处:每份一行(他的 / 上一版 / 这一版 / 归类),末尾「你给了 n 处，这一版对上 m 处，上一版
    k 处」。返回 (行, 有没有切法记录)。"""
    lines = ["## 切法记录这一版对上了几处", ""]
    if not d.cuts:
        return lines + ["没有切法记录。", ""], False
    lines += ["每份切法记录一行：这一版、上一版按每版核对归类（差 0 根才算跟上；算不算对上由会话按这一头是谁定的判）。", ""]
    recs = _lined_records(d.s_new, {**d.f_new, **d.blind})
    n = now_ok = old_ok = old_na = merged = 0
    for sym in sorted(d.cuts):
        for c in d.cuts[sym]:
            n += 1
            new_s, old_s = cut_state(c, d.new_buys.get(sym)), cut_state(c, d.old_buys.get(sym))
            ok = "not_found" if c.get("deny") else "follows"
            now_ok += new_s == ok
            old_ok += old_s == ok
            old_na += old_s == "核不了"
            merged += bool(c.get("deny")) and new_s == "merged"
            hang = _hanging_lines(c, sym, recs)
            src = "来自 " + "、".join(hang) + " 的行首" if hang else "不挂反馈、不挂样本"
            lines.append(f"- {sym} `{c['node']}` {c['id']}（{src}）：这一版 {_state_words(c, new_s)}；"
                         f"上一版 {_state_words(c, old_s)}")
            lines.append(f"  - 你的：{_cut_said(c)}")
            lines.append(f"  - 上一版：{_check_text(c, d.old_buys.get(sym), True)}")
            lines.append(f"  - 这一版：{_check_text(c, d.new_buys.get(sym), True)}")
            if c.get("deny") and new_s == "merged":
                lines.append("  - 你否认了这一段，我按「这里根本不该有」读；这一版 app 把它并进了更大的同名事件"
                             "（单列，不算对上也不算倒退）")
    tail = f"你给了 {n} 处，这一版对上 {now_ok} 处，上一版 {old_ok} 处（对上 = 每版核对归为跟上、否认归为不再认出，差 0 根；"
    tail += "差几根算不算切错，看各条的事实）"
    tail += f"；上一版另有 {old_na} 处核不了" if old_na else ""
    tail += f"；被并进更大同名事件的否认 {merged} 处单列，不算对上也不算倒退" if merged else ""
    return lines + ["", tail + "。", ""], True


# ───────────────────────── 拼起来 ─────────────────────────
_SECTIONS = {"buys": buy_lines, "feedback": feedback_lines, "samples": sample_lines, "cuts": cut_lines}


def render(d: Diff, parts=PARTS) -> str:
    """给会话读的 Markdown:开头几行,再按 parts 的先后出各节(取值见 PARTS)。四样都没变化时开头写「无变化」。"""
    bad = [p for p in parts if p not in _SECTIONS]
    if bad:
        raise ValueError(f"不认这几节:{'、'.join(bad)}(只认 {' / '.join(PARTS)})")
    body, moved = [], False
    for p in parts:
        lines, changed = _SECTIONS[p](d)
        body += lines
        moved = moved or (changed and p != "cuts")
    head = [f"# {d.pattern} 这一版变了什么", "", *d.head, ""]
    if not moved:
        head += ["**无变化**：" + "、".join({"buys": "买点日", "feedback": "反馈的状态", "samples": "样本结论",
                                            "cuts": "切法记录"}[p] for p in parts) + "都和改之前一样。", ""]
    return "\n".join(head + body)


def first_version(pattern: str, round_path, link_base: Optional[str] = None, *, cfg: Optional[dict] = None,
                  registry=None) -> str:
    """定格时还没有 app 的那一轮:用现在的 app 跑这一轮定格时这个 pattern 全部样本的股票,逐张给结论(一致 = 正样本
    matched、负样本 unmatched;相反;读不到行情的没比),相反的排前,每张带落在 compare 的链接。现在还没有 app →
    ValueError。"""
    cfg = load_config() if cfg is None else cfg
    registry = _registry() if registry is None else registry
    rnd = _read_round(pattern, round_path)
    link_base = _link_base(cfg, link_base)
    found = _find_mapping(pattern, registry)
    if found is None:
        raise ValueError(f"pattern {pattern!r} 这一轮定格时还没有 app,现在也没有哪个 app 的 mapping.yaml 写它:"
                         "没有 app 可跑,先建好 app 和 mapping 再比")
    m, mod = found
    _require_reference(m)
    snap = rnd["snapshot"]
    samples, _ = _pattern_objects(read_annotations(cfg, as_of=snap["seen"])["state"], pattern)
    buys, missing = _run_all(mod, cfg, _symbols(samples), m["reference"])
    verdicts = {sid: _verdict(s, buys) for sid, s in samples.items()}
    order = sorted(samples, key=lambda i: (samples[i]["symbol"], samples[i]["date"], i))
    groups = {False: [i for i in order if verdicts[i] is not None and not verdicts[i][1]],
              None: [i for i in order if verdicts[i] is None],
              True: [i for i in order if verdicts[i] is not None and verdicts[i][1]]}

    def row(sid: str) -> str:
        s, v = samples[sid], verdicts[sid]
        label = (f"[{s['symbol']} {s['date']}]({_link(link_base, pattern, s['symbol'], s['date'])}) "
                 f"{_JUDGMENT[s['judgment']]}（{sid}）")
        return f"- {label}：读不到行情" if v is None else f"- {label}：{_mark(v)}（`{v[0]}`）"

    lines = [f"# {pattern} 这一版变了什么（第一版）", "",
             f"- app：{m['app']}（第一版：这一轮定格时还没有 app，没有上一版可比，只列各样本的结论）",
             f"- 对照：这一轮定格时的标注配第一版 app 的买点；共 {len(_symbols(samples))} 只股票"]
    if missing:
        lines.append(f"- 读不到行情、没比的股票：{'、'.join(sorted(missing))}")
    lines += _session_notes(m, snap) + ["", "## 样本结论", ""]
    if not samples:
        return "\n".join(lines + ["这个 pattern 还没有样本。", ""])
    lines += [f"样本 {len(samples)} 张：一致（✓）{len(groups[True])}、相反（✗）{len(groups[False])}、"
              f"没比 {len(groups[None])}。", ""]
    lines += ["和 app 相反的：", *[row(i) for i in groups[False]], ""] if groups[False] else ["没有和 app 相反的。", ""]
    if groups[None]:
        lines += ["没比的：", *[row(i) for i in groups[None]], ""]
    if groups[True]:
        lines += ["一致的：", *[row(i) for i in groups[True]], ""]
    return "\n".join(lines)

