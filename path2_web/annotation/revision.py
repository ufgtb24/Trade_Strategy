"""会话侧一轮的两个函数:开头定格(start_round)、读齐这一轮的输入(round_digest)。这一版相对上一版变了什么
(变了的买点、改了几处、样本结论翻转、切法对上几处)在 path2_web/annotation/version_diff.py,它借用这里读 mapping、
跑 app、写反馈与样本的几个函数。

一轮的顺序(照做,次序不能换)
-----------------------------
① start_round(pattern, out_path):用**改之前**的 app 把要看的股票全跑一遍,连同上一轮的定格存进 round 文件;
   它打印一段新快照的 YAML,要**立刻**写进 `path2_apps/<app>/mapping.yaml` 会话段的 `snapshot`(只替换
   snapshot,会话段的 conditions、tags、verdicts 原样保留;mapping 还没有会话段就整段加进去)。会话不直接调它:
   path2_web/annotation/ledger.py 的 freeze_round(skill 脚本 freeze.py)一条命令做完定格、存 mapping 原样、写快照、
   核对。这一步就是「开头定格」:此后用户再改的标注归下一轮。这个 pattern 还没有 app 时照常定格(不跑买点),
   快照等建好 app 和 mapping 再写(ledger.write_round_snapshot)。
② round_digest(pattern, round_path):这一轮要看的东西一次读齐(定义、mapping、账本、上一轮以来的变化、
   按 issue 分组的反馈、全部样本),返回给会话读的 Markdown。状态用 round 文件里改之前的买点算。
③ 改 app(或调参);改完和改之前比,用 version_diff。

round 文件
----------
放 `outputs/annotation_rounds/<pattern 名>/<YYYY-MM-DD>-<n>.json`(`outputs/` 不入库;n 是当天第几轮,从 1 起)。
不放会话的 scratchpad:那里按会话隔离,会话断了新会话找不到,「中途断掉接着做」就落空。**有 round 文件、还没交还
(同名的交还记录 .handback.md 与旧流程的报告 .report.md 都没有,认法在 path2_web/annotation/round_step.py)= 这一轮
没走完**,新会话接着做、不再定格。
`outputs/` 各 worktree 不共用,一轮要在同一个工作目录里走完。
大小:有行首或切法记录的股票另存各 node 的全部事件(摘要、version_diff 认切法记录与现象时段要用到没被点到的 node),
这样的股票在 round 文件里要大好几倍(没成买点的候选每天都有,大头在这里);outputs/ 不入库。
code_version 键记定格时 skill 目录与会话侧代码各自的提交号,和它们所在工作目录里没提交的文件(格式见
path2_web/annotation/code_version.py)。这个键可能没有(定格的调用方没给,或那一轮定格时还不记),格式标记不管它。

禁忌
----
- **不要用 `git stash` 回到旧版 app 去补旧买点**:主目录里用户没提交的改动会被一起收走。旧版买点只来自
  round 文件;round 文件丢了,这一版就没有对照,下一轮从头来。
- 一轮只调一次 start_round。新快照写进 mapping 之后再调,它会把这份新快照当成「上一轮」,这一轮用户改的标注
  就漏掉了(app 若已改过,存下的也不是旧版买点)。会话中途断掉时,mapping 里的新快照和 round 文件
  都还在,直接接着做后面几步;为此 round 文件已存在时 start_round 拒绝覆盖,同一个目录里这个 pattern 还有
  没走完的一轮(有 round 文件、还没交还)时换个文件名也拒绝。
- 把有 app 的 pattern 当成「还没有 app」去定格,旧版买点就没存下、补不回。所以没有 app 的定格必须显式传
  no_app=True,并且分不清有没有 app 时(见 _ensure_no_app)照样拒绝。
- 本模块不写 mapping.yaml、不写标注:只打印要写的 YAML、返回 Markdown,写入由会话侧脚本做。读标注只经
  store.read_annotations,读 mapping 只经 mapping.read_mappings。

cfg 缺省读 path2_web.config.load_config()(会话是独立进程,读的就是网页那份配置);registry 缺省现建
path2_web.discovery.PatternRegistry()。两者都可传入(测试用)。

定格时跑哪些股票、怎么跑
------------------------
- 股票 = 上一轮定格时的标注 ∪ 这一轮定格时的标注里这个 pattern 有样本、反馈或切法记录的股票(只有切法记录、没有样本
  也不买的股票也跑:否则这些记录没有改之前的对照),加上轮次目录里这个 pattern 还摆着的题贴着的股票。每只都用全历史
  区间(1900-01-01 到训练段末日)、label_horizon 20 跑 app,与 compare 图上、反馈状态接口看到的买点一致
  (path2_web/app_run.py 的 app_buys)。
- 有行首或切法记录的股票(heads.head_symbols,按这一轮的标注定),另取各个 node 的全部事件(不论档位、在不在 hit 里)
  和每个 hit 绑了哪些事件(app_buys(nodes=True)),一并存进 round 文件;别的股票只存买点与基准 event(AppBuys.to_dict
  不写各 node 的那几个键)。
- 基准 node:跑 app 时把 mapping 声明的基准 node(reference)交给 app_buys,每只股票的买点连同每个 hit 的基准
  event 起止、全部基准 event 的起止存进 round 文件。mapping 没写 reference(或它指向不存在的 node)时照常定格(这时
  这些反馈都判不了、记 lost,会打印一句提醒),改 app 那一步一并补上。旧 round 文件里没有基准 event,读出来按没声明算。
- 反馈只看他的反馈(store.own_feedback:他自己挑的,和题带出的作答里答「不是」的)。一条反馈的内容是 note 加 nodes
  (一行一行写的,note、nodes 由各行的原话与行首派生);记录里若还带着 answer、dag(store 模块说明「反馈」),摘要不
  输出、不拿来分类。例外:摘要「逐行的行首」一节连盲看标记的行也列。
- issue:带同一个 issue 值的几处反馈是一个 issue,不带的各自一个(用反馈编号当名字)。
- 判法全部复用 path2_web/annotation/match.py:反馈状态与按天拆开的买点日 feedback_check(按账本里他说的逐天判断
  现在的值判——和他在定格时的页面上的作答取晚的,_ledger;原因标签同样取现在作数的:redefined 只在他还说着「不再
  作数」时作数。用户自己的正样本日取这一轮定格时的标注里这个 pattern 的正样本,不写账本)、朱红 is_red、样本 match
  用 sample_match(按 K 线根数算距离);样本级的改动用 path2_web/annotation/changes.py 的 pattern_changes 取(与
  GET /annotations/changes 同一个函数)。

链接格式:`<前端地址>#symbol=<代码>&date=<YYYY-MM-DD>&pattern=<pattern 名>&mode=compare`,前端地址缺省
`http://localhost:<配置的 frontend_port>/`,值按查询串编码(前端用 URLSearchParams 解)。
"""
from __future__ import annotations

import bisect
import datetime as dt
import importlib
import json
from pathlib import Path
from typing import Callable, Mapping, Optional
from urllib.parse import quote, urlencode

import yaml

from path2_web import mapping as mapping_mod
from path2_web.annotation import day_cells, feature_checks, heads, match, round_step, standardized
from path2_web.annotation.note_lines import old_note_lines
from path2_web.annotation import questions as annotation_questions
from path2_web.annotation.changes import pattern_changes, renamed_old
from path2_web.annotation.cut_check import check_cut
from path2_web.annotation.feature_checks import ASKED, BLIND, FAILED, NEG, PICKED, POS, by_feature
from path2_web.annotation import ledger as L
from path2_web.annotation.ledger_legacy import CITE_USES
from path2_web.annotation import retranslate
from path2_web.annotation.mentions import AUTO_MATCHED, MARKED
from path2_web.annotation.store import blind_mark, cut_span, own_feedback, read_annotations
from path2_web.app_run import AppBuys, BarsUnavailable, app_buys, run_app
from path2_web.app_version import app_ver
from path2_web.config import DEFAULT_CONFIG, load_config
from path2_web.data import TRAIN_END

# round 文件的格式标记:定格写的是 ROUND_FORMAT,读的时候 ROUND_FORMATS 里的都认。两版内容一样(第 2 版只表示这一轮是
# 由知道「还没评」的流程定格的)。
ROUND_FORMAT = "path2_web.revision_round/2"
ROUND_FORMATS = ("path2_web.revision_round/1", ROUND_FORMAT)
FIRST_DAY = "1900-01-01"   # 全历史区间的起点(同前端 stores/appLink.ts 调单股预览)
LABEL_HORIZON = 20         # 同上
NOTE_CHARS = 30            # 摘要、version_diff 里反馈理由最多显示几个字

# 摘要「还没评的日子」里「按你原话的字面读」那一格:摘要不判,问到这几天的那一轮由读原话的人判(用户 2026-12-12 定)
LITERAL_LATER = "问到这几天的那一轮再判"
# 逐天材料的条件格算不了时的说法:摘要里 app 在定格之后改过(条件要按改之前的 app 算)、或这只股票没跑出读数
NO_RUN_CHANGED = "（app 在定格之后改过，按改之前的 app 算不了）"
NO_RUN = "（这只股票没跑出逐天读数）"

# 逐天判断的两个键在摘要里的说法
_VERDICT_WORDS = ((mapping_mod.VERDICT_UPHELD, "还算"), (mapping_mod.VERDICT_CLEARED, "不算"))
# 反馈改写了哪一样(带着逐天判断的,改了要请用户核对):(说法, 取值)
_REWRITE_PARTS = (("理由", lambda f: f.get("note")), ("点出的 node", lambda f: sorted(f.get("nodes") or [])),
                  ("issue", lambda f: f.get("issue")))
# 会改变样本 match 的样本级改动(pattern_changes 的 change 取值);只改 note、成员框的不算
_JUDGMENT = {"pos": "正样本", "neg": "负样本"}


# ───────────────────────── 读 mapping、标注,跑 app ─────────────────────────
def _registry():
    """现建 app 注册表(会导入全部 app,所以只在需要时建)。"""
    from path2_web.discovery import PatternRegistry
    return PatternRegistry()


def _find_mapping(pattern: str, registry) -> Optional[tuple[dict, object]]:
    """写了这个 pattern 的那个 mapping 及其 app 模块;没有哪个 app 写它 → None(这个 pattern 还没有 app);
    有几个 → ValueError(分不清是哪个 app)。

    mapping 的 problem(features、notes 对不上 dag 等)不拦:改版途中 app 改了 node 名、mapping 还没跟上是常事。"""
    ms = [m for m in mapping_mod.read_mappings(registry) if m["pattern"] == pattern]
    if not ms:
        return None
    if len(ms) > 1:
        raise ValueError(f"pattern {pattern!r} 被几个 app 的 mapping 写了: {', '.join(m['app'] for m in ms)}")
    return ms[0], registry.get(ms[0]["app"])


def _unregistered_mapping_files(registry) -> list[tuple[str, Path]]:
    """磁盘上不属于任何已注册 app 的 mapping 文件:[(app 目录名, 路径)]。

    按「apps 包下每个子目录里的 mapping 文件,凡所在目录不是已注册 app 的」算,不只看注册表记下的出错项:
    导入失败、缺 eval_meta 的会记进出错项,而没有 PATTERN_DAG、或 pattern_id 撞名被盖掉的是悄悄跳过的。
    registry 不带 apps_pkg(测试用的替身)时为空。"""
    pkg = getattr(registry, "apps_pkg", None)
    if pkg is None:
        return []
    try:
        roots = [Path(p) for p in importlib.import_module(pkg).__path__]
    except Exception:
        return []
    registered = {Path(registry.get(app).__file__).parent.resolve() for app in registry.ids()}
    return [(f.parent.name, f) for root in roots for f in sorted(root.glob(f"*/{mapping_mod.MAPPING_FILE}"))
            if f.parent.resolve() not in registered]


def _unfinished_rounds(folder: Path, pattern: str) -> list[str]:
    """folder 里这个 pattern 没走完的 round 文件名:是 start_round 写的、pattern 相同、还没交还(交还记录与旧流程的
    .report.md 都没有;认法同开着的轮,path2_web/annotation/round_step.py 的 closing)。"""
    out = []
    for f in sorted(folder.glob("*.json")) if folder.is_dir() else []:
        try:
            rnd = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(rnd, dict) and rnd.get("format") in ROUND_FORMATS and rnd.get("pattern") == pattern \
                and round_step.closing(f) is None:
            out.append(f.name)
    return out


def _ensure_no_app(pattern: str, registry) -> None:
    """走「这个 pattern 还没有 app」之前的兜底:分不清有没有 app 时报 ValueError、不定格。

    定格时把有 app 的 pattern 当成没有 app,旧版买点就没存下,这一轮再也补不回;所以两种情形一律拦:
    - 已注册 app 的 mapping 读不出 pattern(文件写坏、pattern 行丢了):它可能正是这个 pattern 的;
    - 没注册上的 app(导入失败、缺 eval_meta、没被认出来),磁盘上的 mapping 写的是这个 pattern,或那份
      mapping 读不出。"""
    unreadable = [m["app"] for m in mapping_mod.read_mappings(registry)
                  if m["pattern"] is None and m["problem"] is not None]
    if unreadable:
        raise ValueError(f"app {', '.join(unreadable)} 的 mapping.yaml 读不出 pattern,分不清 pattern {pattern!r} "
                         "有没有 app:先把它修好(只动 mapping.yaml),不要当成还没有 app 去定格")
    for app, f in _unregistered_mapping_files(registry):
        try:
            raw = yaml.safe_load(f.read_text(encoding="utf-8"))
        except (OSError, yaml.YAMLError):
            raw = None
        if not isinstance(raw, dict) or raw.get("pattern") == pattern:
            raise ValueError(f"目录 {app} 的 app 没注册上(导入失败、缺 eval_meta 或没被认出来),而它的 mapping.yaml "
                             f"{'写的正是' if isinstance(raw, dict) else '读不出,可能写的是'} pattern {pattern!r}:"
                             "这不是还没有 app,不要定格、也不要改 app,把没注册上的原因告诉用户")


def _pattern_objects(state: Mapping, pattern: str) -> tuple[dict, dict]:
    """状态里这个 pattern 的样本、反馈(全部来源),按编号:({id: 样本}, {id: 反馈}),都带上所在股票 symbol。"""
    samples, feedback = {}, {}
    for c in state["charts"]:
        for s in c["samples"]:
            if s["pattern"] == pattern:
                samples[s["id"]] = {**s, "symbol": c["symbol"]}
        for f in c.get("feedback", []):
            if f["pattern"] == pattern:
                feedback[f["id"]] = {**f, "symbol": c["symbol"]}
    return samples, feedback


def _symbols(*groups: Mapping) -> set:
    return {o["symbol"] for g in groups for o in g.values()}


def _require_reference(m: Mapping) -> None:
    """和改之前比(version_diff)、交还前的检查重跑之前,mapping 必须声明了合格的基准 node(reference):没有就判不了
    整族反馈,不往下算。"""
    if m["reference"] is None:
        raise ValueError(f"app {m['app']} 的 mapping.yaml 没写基准 node(reference),或它指向不存在的 node"
                         f"({m['problem']}):整族反馈判不了,先在 mapping.yaml 写上 reference")


def _run_all(mod, cfg: dict, symbols, reference: Optional[str], nodes_for=frozenset()) -> tuple[dict, dict]:
    """当前 app 逐只跑一遍:({股票: AppBuys}, {读不到行情的股票: 原因})。区间与 compare 的图一致;reference 是
    mapping 声明的基准 node(没声明为 None),交给 app_buys 取基准 event;nodes_for 里的股票另取各个 node 的事件
    (app_buys(nodes=True),模块说明「对照的口径」)。"""
    load = getattr(mod, "load_params", None)
    params = load() if callable(load) and symbols else None
    buys, missing = {}, {}
    for sym in sorted(symbols):
        try:
            res, win, meta = run_app(mod, cfg, sym, FIRST_DAY, TRAIN_END, params, LABEL_HORIZON)
        except BarsUnavailable as e:
            missing[sym] = str(e)
            continue
        buys[sym] = app_buys(res, win, meta["end_node"], reference=reference, nodes=sym in nodes_for)
    return buys, missing


def _day_runs(mod, cfg: dict, symbols, reference: Optional[str]) -> dict:
    """「还没评的日子」逐天材料要用的读数:symbols 里每只股票跑一次现在的 app,{股票: day_cells.DayRun}(区间同
    _run_all;读不到行情的跳过)。它另跑一遍而不复用 _run_all,是因为 round 文件、AppBuys 只存日期,条件格要事件上的
    字段。测试里换成合成结果。"""
    load = getattr(mod, "load_params", None)
    params = load() if callable(load) and symbols else None
    out = {}
    for sym in sorted(symbols):
        try:
            res, win, meta = run_app(mod, cfg, sym, FIRST_DAY, TRAIN_END, params, LABEL_HORIZON)
        except BarsUnavailable:
            continue
        out[sym] = day_cells.DayRun.of(res, win, meta["end_node"], reference)
    return out


def _unjudged_symbols(fbs: Mapping, buys: Mapping, verdicts: Mapping, pos: Mapping, cuts: Mapping) -> set:
    """有「还没评」日子的反馈所在的股票(逐天材料要跑读数的那几只)。"""
    out = set()
    for fid, fb in fbs.items():
        b = buys.get(fb["symbol"])
        if b is not None and _unjudged_days(fb, b, verdicts.get(fid), pos.get(fb["symbol"]),
                                            cuts.get(fb["symbol"]))[0]:
            out.add(fb["symbol"])
    return out


# ───────────────────────── ① 开头定格 ─────────────────────────
def start_round(pattern: str, out_path, *, no_app: bool = False, cfg: Optional[dict] = None,
                registry=None, code_version: Optional[dict] = None,
                backlog: Optional[Callable[[dict], dict]] = None) -> dict:
    """一轮开头:定格 + 用改之前的 app 存下旧买点。

    参数:pattern 是标注里的 pattern 名;out_path 是 round 文件(JSON,位置见模块说明「round 文件」;已存在 →
    FileExistsError);no_app=True 表示调用方确认这个 pattern 真的还没有 app(见下);cfg、registry 缺省见
    模块说明;code_version 是定格时的代码版本(code_version.round_code_version 的结果,定格脚本给),原样写进
    round 文件,不给为 None;backlog 给了(有 app 时)就拿着算好买点与快照的 round 文件内容调它,结果写进 round 文件的
    backlog 键(开轮的积压数,path2_web/annotation/backlog.py 的 opening;定格脚本给),不给就没有这个键。

    下面几种情形一律 ValueError、不写 round 文件(都是定格错了补不回的):
    - out_path 所在目录里,这个 pattern 还有没走完的一轮(有 round 文件、还没交还,_unfinished_rounds):接着那一轮做;
    - 没有 app 的 pattern,标注里又没有它的任何东西(没有样本、反馈,也不在 pattern 表里):多半是名字敲错了
      (有 app 的不查:用户把样本全挪走也是正常的一轮);
    - 没有哪个已注册 app 的 mapping 写这个 pattern,而调用方没传 no_app=True:可能是 pattern 改过名、mapping
      丢了或写错、app 没被认出来,要逐条排除后才能当成没有 app;
    - 传了 no_app=True,但分不清有没有 app(_ensure_no_app),或这个 pattern 其实有 app。

    做的事:
    1. 由 mapping 找到 app,把 mapping 会话段里现有的 snapshot 抄下来记作 prev(没有为 None;会话段写坏了
       → ValueError,先修好再来,否则分不清上一轮定在哪);几个 app 的 mapping 写了这个 pattern → ValueError;
    2. 读当前标注,新快照 = {seen: {机器: 从 1 起连续到齐的序号}, samples: 这个 pattern 的样本编号(按 seen
       截出的状态), at: 今天};
    3. 股票 = prev 时的状态 ∪ 新快照时的状态里这个 pattern 有样本、反馈或切法记录的股票,加上 round 文件所在的
       轮次目录里这个 pattern 还摆着的题贴着的股票(path2_web/annotation/questions.py),再加上账本里他在对话里对
       整天说的判断所在的股票(ledger.said_samples),当前 app 逐只跑出买点;
       新快照时有行首或切法记录的股票另取各个 node 的事件(模块说明「对照的口径」);
    4. 写 round 文件 {format, pattern, app_id, app_ver, prev, snapshot, buys: {股票: AppBuys}, unavailable:
       {读不到行情的股票: 原因}, code_version, backlog?},去掉同目录里的开轮记号(round_step.clear_opened),打印要写进
       mapping 的新快照 YAML。
    返回写进 round 文件的那个字典。

    这个 pattern 还没有 app(没有哪个 mapping 写它)时照常定格:不跑买点,round 文件里 app_id、app_ver、prev 为
    None,buys、unavailable 为空;打印的快照等建好 app 和 mapping 之后写进它的会话段。没有 mapping 就没有地方
    记上一轮的定格:定格之后一直没建出 app、又另开一轮时,新一轮的 prev 仍为 None(接着做没走完的那一轮就
    遇不到)。
    """
    cfg = load_config() if cfg is None else cfg
    registry = _registry() if registry is None else registry
    out = Path(out_path)
    if out.exists():
        raise FileExistsError(
            f"round 文件已存在: {out}。这一轮已经定格过,不要再定格、也不要换个文件名重来"
            "(再定格一次,这一轮用户改的标注就漏掉了):直接用它接着做这一轮")
    unfinished = _unfinished_rounds(out.parent, pattern)
    if unfinished:
        raise ValueError(f"pattern {pattern!r} 还有没走完的一轮({', '.join(unfinished)} 还没交还):"
                         "不要再定格,接着那一轮做完、交还,再开新的一轮")
    found = _find_mapping(pattern, registry)
    if found is None:
        _ensure_no_app(pattern, registry)
        if not no_app:
            raise ValueError(
                f"没有哪个已注册 app 的 mapping.yaml 写了 pattern {pattern!r}。这不一定是还没有 app:pattern 改过名、"
                "mapping.yaml 丢了或 pattern 写错、app 没被认出来,都是这个样子,而当成没有 app 去定格就存不下旧版买点。"
                "逐条排除、确认它真的还没有 app 之后,再传 no_app=True 定格")
    elif no_app:
        raise ValueError(f"pattern {pattern!r} 已有 app {found[0]['app']},不要传 no_app=True")
    m, mod = found if found is not None else (None, None)
    if m is not None and m["session_problem"] is not None:
        raise ValueError(f"app {m['app']} 的 mapping 会话段写坏了,先修好: {m['session_problem']}")
    prev = ((m["session"] or {}).get("snapshot") if m is not None else None)
    prev = json.loads(json.dumps(prev)) if prev else None

    seen = {k: v["through"] for k, v in read_annotations(cfg)["machines"].items()}
    read = read_annotations(cfg, as_of=seen)
    state = read["state"]
    samples, feedback = _pattern_objects(state, pattern)
    if m is None and not samples and not feedback and pattern not in {p["name"] for p in state["patterns"]}:
        raise ValueError(f"标注里没有 pattern {pattern!r} 的任何东西(没有样本、反馈,pattern 表里也没有):名字敲错了?")
    symbols = _symbols(samples, feedback) | heads.cut_symbols(state, pattern)
    # 他在对话里对整天说的判断(账本里的对话样本)所在的股票也跑:交还前「挡掉他的正样本」要比改之前的买点
    if m is not None:
        symbols |= {x["symbol"] for x in L.said_samples(m["session"], read, pattern)}
    # 还摆着的题贴着的股票也跑:交还时要比题举的图改之前、改之后买不买(path2_web/annotation/backlog.py)
    symbols |= {s for q in annotation_questions.read(out.parent.parent, pattern).questions
                for s in annotation_questions.symbols_of(q)}
    if prev is not None:
        prev_state = read_annotations(cfg, as_of=prev["seen"])["state"]
        symbols |= _symbols(*_pattern_objects(prev_state, pattern)) | heads.cut_symbols(prev_state, pattern)
    snapshot = {"seen": seen, "samples": sorted(samples), "at": dt.date.today().isoformat()}

    buys, missing = (_run_all(mod, cfg, symbols, m["reference"], heads.head_symbols(state, pattern))
                     if m is not None else ({}, {}))
    rnd = {"format": ROUND_FORMAT, "pattern": pattern, "app_id": m["app"] if m is not None else None,
           "app_ver": app_ver(mod) if m is not None else None, "prev": prev, "snapshot": snapshot,
           "buys": {s: b.to_dict() for s, b in buys.items()}, "unavailable": missing,
           "code_version": code_version}
    if backlog is not None and m is not None:
        rnd["backlog"] = backlog(rnd)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "x", encoding="utf-8") as f:
        f.write(json.dumps(rnd, ensure_ascii=False, indent=1) + "\n")
    round_step.clear_opened(out.parent)      # 开轮记号到此为止:round 文件在,这一轮就开着(round_step 模块说明)

    if m is None:
        print(f"# round 文件: {out}(这个 pattern 还没有 app,没跑买点)")
        print("# 建好 app 和 mapping.yaml 之后,把下面这段写进它的会话段")
    else:
        print(f"# round 文件: {out}(股票 {len(symbols)} 只,读不到行情 {len(missing)} 只)")
        if m["reference"] is None:
            print("# 注意: mapping.yaml 没写基准 node(reference)或写错,这一版的整族反馈都记「基准 node 对不上」;"
                  "改 app 那一步一并补上,不补和改之前比不了、交还前的检查也跑不了")
        print(f"# 立刻写进 {mapping_mod.mapping_path(mod)}:只替换 session 下的 snapshot,conditions、tags、verdicts 原样保留")
    print(yaml.safe_dump({"session": {"snapshot": snapshot}}, allow_unicode=True, sort_keys=False,
                         default_flow_style=None), end="")
    return rnd


# ───────────────────────── 反馈、样本的说法与状态(摘要与 version_diff 共用) ─────────────────────────


def _link(link_base: str, pattern: str, symbol: str, date: str) -> str:
    """落在 compare 那只股票那一天的链接(格式见模块说明)。"""
    q = urlencode({"symbol": symbol, "date": date, "pattern": pattern, "mode": "compare"}, quote_via=quote)
    return f"{link_base}#{q}"


def _span(start: str, end: str) -> str:
    return start if start == end else f"{start}～{end}"


def _short(text: Optional[str]) -> str:
    """反馈理由的前几个字(用户写的内容,原样只去换行)。"""
    t = " ".join((text or "").split())
    return t if len(t) <= NOTE_CHARS else t[:NOTE_CHARS] + "…"


def _fb_label(link, fb: Mapping) -> str:
    """一条反馈的显示:链接(股票 + 日期范围,落在 start)、点出的 node、理由、编号(与别处共享时带上 issue 值)。
    没点 node 就没有「落在」那个括号,没写理由就没有「」。link(股票, 日期) 给落在 compare 的链接。"""
    issue = f"，issue {fb['issue']}" if fb.get("issue") else ""
    return (f"[{fb['symbol']} {_span(fb['start'], fb['end'])}]({link(fb['symbol'], fb['start'])}) "
            f"{_fb_content(fb)}（{fb['id']}{issue}）")


def _fb_content(fb: Mapping) -> str:
    """一条反馈(或一个 issue)的内容:`（落在 a、b）「理由前几个字」`,两样都可能没有。"""
    nodes = fb.get("nodes") or []
    return (f"（落在 {'、'.join(nodes)}）" if nodes else "") + \
        (f"「{_short(fb['note'])}」" if fb.get("note") else "")


def _fb_status(fb: Optional[Mapping], buys: Mapping, verdicts: Mapping, pos: Mapping,
               cuts: Optional[Mapping] = None) -> str:
    """反馈在一组买点下的状态(按会话段的逐天判断 verdicts、用户的正样本日 pos 判,认同一次形状时并上切法记录 cuts,
    见 match.feedback_check);没有这条 → 'absent';这只股票读不到行情 → 'na'。pos 是 _pos_samples 的结果,cuts 是
    match.pattern_cuts 的结果。"""
    if fb is None:
        return "absent"
    b = buys.get(fb["symbol"])
    return "na" if b is None else match.feedback_status(fb, b, verdicts.get(fb["id"]), pos_days=pos.get(fb["symbol"]),
                                                        cuts=(cuts or {}).get(fb["symbol"]))


def _status_text(s: str) -> str:
    return {"absent": "（没有这条）", "na": "（读不到行情）", "lost": "基准 node 对不上",
            "unjudged": "还没评（`unjudged`）"}.get(s, f"`{s}`")


def _bars_from_range(day: str, start: str, end: str, dates) -> int:
    """day 离反馈范围 [start, end] 几根 K 线:在范围后为正(离 end 几根),在范围前为负(离 start 几根),在范围里为 0。
    dates 是升序的交易日(AppBuys.dates);范围两端不是交易日时,按范围里最后一根 / 最早一根算。"""
    i = bisect.bisect_left(dates, day)
    if day > end:
        return i - (bisect.bisect_right(dates, end) - 1)
    if day < start:
        return i - bisect.bisect_left(dates, start)
    return 0


def _unjudged_days(fb: Mapping, buys: AppBuys, verdict: Optional[Mapping],
                   pos_days=None, cuts=None) -> tuple[list[tuple[str, int]], list[tuple[str, int]]]:
    """一条反馈同一次形状上、用户没标的日子还在买、他还没逐天判过的日子,拆成两份、各带离范围几根:
    (还没评、要出逐天题的, 正好是他正样本日、按「不算」算的)。

    日子只取判法 match.feedback_check 拆出的 unjudged 与 POS_SAMPLE 两组(判法只有那一份;它扩到哪种反馈,这里
    就跟到哪种),各按日期升序;距离见 _bars_from_range。verdict 是 mapping 会话段 verdicts 里这条反馈的那一项
    (没有传 None);pos_days 是这只股票上这个 pattern 的正样本日(没有传 None);cuts 是这只股票上这个 pattern 的
    切法记录(没有传 None)。"""
    days = match.feedback_check(fb, buys, verdict, pos_days=pos_days, cuts=cuts)[1]

    def with_bars(ds):
        return [(d, _bars_from_range(d, fb["start"], fb["end"], buys.dates)) for d in ds]
    return with_bars(days["unjudged"]), with_bars(days[match.POS_SAMPLE])


def _ledger(session, read: Optional[Mapping] = None, pattern: Optional[str] = None) -> tuple:
    """账本此刻现在的值(session 是 mapping 会话段原样,两种格式都行:ledger.read_session,旧格式在内存里转好):
    (新形状, 现在作数的原因标签, 他说的逐天判断, 条件 [{where, 条件现在的值…}] 按 where 排)。read 是同一刻的标注
    读结果(定格时的),给了就和他在页面上的作答取晚的(答逐天题、在反馈面板上改判)。读不出当作空的。"""
    try:
        led = L.read_session(session)
    except L.LedgerError:
        led = L.Ledger({"format": L.FORMAT})
    values = L.now(led.session, L.page_values(read, pattern) if read is not None else {})
    conds = [{"where": w, **c} for w, c in sorted((led.by_session.get("conditions") or {}).items())]
    return led.session, L.tags_now(led.session, values), L.user_verdicts(values), conds


def _cond_text(c: Mapping) -> str:
    """一条条件现在的值写成一句(摘要里看):读定义的哪一句、读哪一段、门槛、理由;一样都没记为空串。"""
    parts = [*(f"读 pattern 定义「{_short(r['pattern'])}」" for r in c.get("reads") or () if "pattern" in r),
             *(f"读 {r['feature']} 的「{r['item']}」(拿来{CITE_USES.get(r['use'], r['use'])})"
               for r in c.get("reads") or () if "feature" in r)]
    if c.get("segment"):
        parts.append(f"读 {'、'.join(c['segment'])} 那一段")
    if c.get("lines"):
        parts.append(f"出自 {'、'.join(c['lines'])}")
    if c.get("sources"):
        parts.append(f"出自特征 {'、'.join(c['sources'])}")
    if c.get("cuts"):
        parts.append(f"对着切法记录 {'、'.join(c['cuts'])}")
    if c.get("threshold"):
        t = c["threshold"]
        parts.append(f"门槛 {t['value']}" + (f"(由 {'、'.join(t['by'])} 定)" if t.get("by") else ""))
    if c.get("why"):
        parts.append(f"理由:{_short(c['why'])}")
    return "；".join(parts)


def _conds_from(conds: list, ids) -> list:
    """账本里 from 含 ids 任一个编号的条件(conds 是 _ledger 给的条件列表;原顺序)。"""
    ids = set(ids)
    return [c for c in conds if ids & set(c.get("from") or ())]


def _said(verdict: Optional[Mapping]) -> str:
    """一条反馈记过的逐天判断,写成「还算 日期、日期；不算 日期」;没记过为空串。"""
    v = verdict or {}
    return "；".join(f"{text} {'、'.join(v[key])}" for key, text in _VERDICT_WORDS if v.get(key))


def _pos_samples(samples: Mapping) -> dict:
    """{股票: {样本日: 样本编号}}:这个 pattern 的正样本落在哪只股票哪一天(同一天几张取编号最小的)。某只股票下
    的样本日就是交给判法的正样本日(只取当天);编号只给摘要写「这天是你的正样本（编号）」用。"""
    out: dict = {}
    for sid in sorted(samples):
        s = samples[sid]
        if s.get("judgment") == "pos":
            out.setdefault(s["symbol"], {}).setdefault(s["date"], sid)
    return out


def _unjudged_block(link, fb: Mapping, buys: AppBuys, verdict: Optional[Mapping], conds: list,
                    reference: Optional[str], pos: Optional[Mapping] = None,
                    cuts: Optional[list] = None, run: Optional["day_cells.DayRun"] = None,
                    no_run: str = NO_RUN, notes: Optional[Mapping] = None) -> tuple[list[str], bool]:
    """一条反馈的逐天材料(决策票 17 结论 3 定的三格,格子和字眼不动):一行这条反馈;有「还没评」的日子时,一行它
    译出的条件(账本里 from 含它编号的条件的 where:账本只记 app 里现在有的条件;没有就写没有)
    连同「在你标的那几天」那一格、点出的 node 含基准 node 时一行写明;再逐天一行——还没评的日子三格:离你标的范围
    几根、译出的条件这天(有条件时)、按原话字面读这天带不带着毛病,下面附一行事实。答案唯一的几格(在你标的那几天、
    这天、事实)由 day_cells 照 run 算(说法见它的模块说明);run 为 None(摘要里 app 改过、或没跑出读数)时这两格写
    no_run。按字面读一律写 LITERAL_LATER:延到下一轮的日子不判,这一轮要问的在出题前另判(用户 2026-12-12 定)。
    判法按用户正样本算「不算」的日子(feedback_check 的 POS_SAMPLE 组)照列,写明是他的正样本、不出题(不写账本,
    样本删掉或挪走就回到还没评)。两种日子都没有 → 空。link(股票, 日期) 给落在 compare 的链接;pos 是这只股票上的
    正样本日 {样本日: 样本编号}(_pos_samples 里这只股票那一项,没有传 None);cuts 是这只股票上这个 pattern 的切法
    记录(match.pattern_cuts 里这只股票那一项,没有传 None),交给判法认同一次形状;notes 是 mapping 的 notes,条件的
    名字照它用用户的说法(day_cells.where_label)。
    返回 (行, 列没列正样本日)。不放「上一版买不买这天」一类的列:旧版买不买和这天带不带着用户说的毛病无关。"""
    pos = pos or {}
    days, on_pos = _unjudged_days(fb, buys, verdict, pos, cuts)
    if not (days or on_pos):
        return [], False
    lines = [f"- {_fb_label(link, fb)}：还没评 {len(days)} 天"
             + (f"，另有 {len(on_pos)} 天是你的正样本、按「不算」算" if on_pos else "")]
    if not days:
        return lines + [f"  - [{d}]({link(fb['symbol'], d)})：离你标的范围 {n:+d} 根；"
                        f"这天是你的正样本（{pos[d]}）：按你的正样本算「不算」，不出题" for d, n in on_pos], True
    mine = [c["where"] for c in _conds_from(conds, [fb["id"]])]
    if mine:
        wheres = "、".join(day_cells.where_label(w, notes) for w in mine)
        cell = day_cells.range_cell(run, fb, mine, cuts, notes) if run is not None else no_run
        lines.append(f"  - 译出的条件：{wheres}；在你标的那几天：{cell}")
    else:
        lines.append("  - 译出的条件：app 里还没有从这条译出的条件")
    if reference is not None and reference in (fb.get("nodes") or ()):
        lines.append(f"  - 这条点在基准 node `{reference}` 上（这一次形状以它为准）")
    stretches = [ln["stretch"] for ln in fb.get("lines") or () if ln.get("stretch")]
    for d, n, is_pos in sorted([(d, n, False) for d, n in days] + [(d, n, True) for d, n in on_pos]):
        head = f"  - [{d}]({link(fb['symbol'], d)})：离你标的范围 {n:+d} 根；"
        if is_pos:
            lines.append(f"{head}这天是你的正样本（{pos[d]}）：按你的正样本算「不算」，不出题")
            continue
        hit = day_cells.shape_hit(run, fb, d, cuts) if run is not None else None
        cond_cell = (f"译出的条件这天：{day_cells.day_cell(run, hit, mine, notes) if run is not None else no_run}；"
                     if mine else "")
        lines.append(f"{head}{cond_cell}按字面读：{LITERAL_LATER}")
        fact = day_cells.facts(run, hit, d, stretches, buys.dates)
        if fact:
            lines.append(f"    - 事实：{fact}")
    return lines, bool(on_pos)


def _unjudged_section(link, fbs: Mapping, buys: Mapping, verdicts: Mapping, conds: list,
                      reference: Optional[str], order, pos: Optional[Mapping] = None,
                      cuts: Optional[Mapping] = None, runs: Optional[Mapping] = None,
                      no_run: str = NO_RUN, notes: Optional[Mapping] = None) -> list[str]:
    """「还没评的日子」一段:fbs 里有「还没评」日子、或有按正样本算「不算」的日子的每条反馈一块(_unjudged_block),
    按 order 给的先后;都没有 → 空。buys 是 {股票: AppBuys}(读不到行情的股票跳过);pos 是这个 pattern 的正样本日
    (_pos_samples 的结果,交给判法,也标出样本编号);cuts 是这个 pattern 的切法记录(match.pattern_cuts 的结果,
    交给判法);runs 是 {股票: day_cells.DayRun}(_day_runs 的结果,算条件格与事实),没有那只股票的写 no_run;notes
    是 mapping 的 notes(条件的名字)。段首说明正样本日的那半句,只在确实列了正样本日时才有。"""
    blocks, any_pos, pos, cuts, runs = [], False, pos or {}, cuts or {}, runs or {}
    for fid in order:
        sym = fbs[fid]["symbol"]
        b = buys.get(sym)
        if b is not None:
            lines, has_pos = _unjudged_block(link, fbs[fid], b, verdicts.get(fid), conds, reference,
                                             pos.get(sym), cuts.get(sym), runs.get(sym), no_run, notes)
            blocks, any_pos = blocks + lines, any_pos or has_pos
    if not blocks:
        return []
    tail = "；正好是你正样本的那几天照列，按你的正样本算「不算」，不出题：" if any_pos else "："
    return ["还没评的日子：同一次形状上、你没标的这些日子还在买，等你逐天说「还算」还是「不算」这条的错"
            "（每天三格：离你标的范围几根；这条译出的条件在你标的那几天挡没挡、这天过没过；按你原话的字面读，"
            f"这天带不带着这个毛病——这一格{LITERAL_LATER}；每天下面附几样事实）" + tail, *blocks, ""]


def _conflict_section(link, fbs: Mapping, buys: Mapping, verdicts: Mapping, order, pos: Mapping) -> list[str]:
    """「还算与正样本冲突的日子」一段:用户对一条反馈说过「还算」(verdicts 的 upheld)、那天在反馈范围外、又是他在
    这只股票上的正样本日(pos,_pos_samples 的结果)的,每天一行请他过目;以他明说的「还算」为准,判法照旧计还算
    (不论这一版买不买这天都列:两句话本身就对不上)。范围里的正样本日不列:那种照旧作为「范围里有正样本」出题。
    每行注明这一版买不买这天(buys 是 {股票: AppBuys},读不到行情的写读不到)。按 order 给的先后;都没有 → 空。"""
    rows = []
    for fid in order:
        fb = fbs[fid]
        mine = pos.get(fb["symbol"]) or {}
        upheld = set((verdicts.get(fid) or {}).get(mapping_mod.VERDICT_UPHELD) or ())
        b = buys.get(fb["symbol"])
        for d in sorted(x for x in upheld & set(mine) if not fb["start"] <= x <= fb["end"]):
            now = ("读不到行情" if b is None else
                   "这一版在买这天，按你说的「还算」算" if d in b.buy_days else "这一版不买这天")
            rows.append(f"- {_fb_label(link, fb)}：[{d}]({link(fb['symbol'], d)}) 是你的正样本（{mine[d]}）；{now}")
    if not rows:
        return []
    return ["还算与正样本冲突的日子：你对这条反馈说过这天「还算」，这天又是你的正样本；以你说的「还算」为准，"
            "两句里哪句不对请告诉我：", *rows, ""]


def _issue_groups(fbs: Mapping) -> list[tuple[str, list[str]]]:
    """把反馈按 issue 分组:[(名字, [反馈编号])]。带同一个 issue 值的为一组,名字就是那个值;不带的各自一组,
    名字是那条反馈的编号。组内按(股票、起止、编号)排,组按第一次出现的先后。"""
    groups: dict = {}
    order = sorted(fbs, key=lambda i: (fbs[i]["symbol"], fbs[i]["start"], fbs[i]["end"], i))
    for fid in order:
        issue = fbs[fid].get("issue")
        groups.setdefault(("issue", issue) if issue else ("single", fid), []).append(fid)
    return [(key[1], ids) for key, ids in groups.items()]


def _issue_rank(statuses: list[str]) -> int:
    """issue 的排序档:有处还在买的在前,有处还没评(unjudged)或 lost 的其次,其余在后。"""
    return 0 if "matched" in statuses else 1 if "unjudged" in statuses or "lost" in statuses else 2


def _verdict(s: Mapping, buys: Mapping) -> Optional[tuple[str, bool]]:
    """样本在一组买点下的结论 (match, 一致与否);这只股票读不到行情 → None。"""
    b = buys.get(s["symbol"])
    if b is None:
        return None
    m = match.sample_match(s["date"], s["judgment"], b.buy_days, b.dates)
    return m, (m == "matched") == (s["judgment"] == "pos")




def _mention_words(places) -> str:
    """一行里各处引用的写法:「第几处「字」(主动引用 / 自动匹配,指哪个特征)」,号按这一行里的位置数。"""
    return "、".join(f"{p.n}「{p.text}」（{'主动引用' if p.state == MARKED else '自动匹配'}，"
                    + ("、".join(f"`{f}`" for f in p.fids) if p.fids else "没接上特征") + "）" for p in places)


def _read_round(pattern: str, round_path) -> dict:
    """读 start_round 写的 round 文件;不是它写的、或是别的 pattern 的 → ValueError。"""
    rnd = json.loads(Path(round_path).read_text(encoding="utf-8"))
    if rnd.get("format") not in ROUND_FORMATS:
        raise ValueError(f"不是 start_round 写的 round 文件: {round_path}")
    if rnd["pattern"] != pattern:
        raise ValueError(f"round 文件是 pattern {rnd['pattern']!r} 的,不是 {pattern!r}")
    return rnd


def _link_base(cfg: dict, link_base: Optional[str]) -> str:
    """链接前缀:没给就取 `http://localhost:<配置的 frontend_port>/`。"""
    if link_base is not None:
        return link_base
    return f"http://localhost:{cfg.get('frontend_port', DEFAULT_CONFIG['frontend_port'])}/"


# ───────────────────────── 这一轮的输入摘要 ─────────────────────────
_VERDICT = {True: "一致", False: "相反", None: "没比"}
_VERDICT_ORDER = {False: 0, None: 1, True: 2}   # 相反的排前,没比的其次


def _quoted(text: Optional[str], indent: str = "") -> list[str]:
    """用户写的原文,逐行引用(不截断、不改字);没写 → 一行「（没写）」。"""
    if not (text or "").strip():
        return [f"{indent}> （没写）"]
    return [f"{indent}> {line}" for line in text.splitlines()]


def _one_line(text: Optional[str]) -> str:
    """用户写的原文压成一行(只把换行、连续空白并成一个空格,不截断)。"""
    return " ".join((text or "").split())


def _feature_name(features: Mapping, fid: Optional[str]) -> str:
    """特征编号 → 给人看的名字;框还没起名、词表里已没有这个编号时各有说法。"""
    if fid is None:
        return "（没起名）"
    return features[fid]["name"] if fid in features else f"{fid}（词表里没有）"


_USE_WORDS = {feature_checks.MAPPING: "mapping", feature_checks.BOX: "框 {n} 个",
              feature_checks.PATTERN_DEFINITION: "pattern 定义 {n} 处", POS: "positive sample 原话 {n} 处",
              NEG: "negative sample 原话 {n} 处", PICKED: "feedback 原话 {n} 处", ASKED: "题带出的作答原话 {n} 处",
              BLIND: "盲看标记原话 {n} 处"}


def _use_text(counts: Mapping) -> str:
    """一个特征用在哪(feature_checks.used_features 的一项)写成一句:「mapping、框 2 个、feedback 原话 3 处」。"""
    return "、".join(_USE_WORDS[src].format(n=n) for src, n in counts.items())


def _digest_definitions(state: Mapping, pattern: str, m: Optional[Mapping], uses: Mapping) -> list[str]:
    """「定义」一节:pattern 定义原文;这个 pattern 用到的特征(uses 是 feature_checks.used_features 的结果),各带
    编号、名字、用在哪几处、定义原文、对到的 node,分三组:对到 node 的、还没对到 node 的(feature_checks.unmapped_of,
    同自查)、只在 feedback、negative sample 原话里用到的(不进那张清单)。"""
    lines = ["## 定义", ""]
    pat = next((p for p in state["patterns"] if p["name"] == pattern), None)
    if pat is None:
        lines += ["标注的 pattern 表里没有这个 pattern。", ""]
    else:
        lines += ["pattern 定义：", *_quoted(pat.get("definition")), ""]
    features = {f["id"]: f for f in state["features"]}
    mapped = dict(m["features"]) if m is not None else {}
    by_where = dict(m.get("feature_wheres") or {}) if m is not None else {}
    listed = set(feature_checks.node_list(uses))

    def row(fid: str) -> list[str]:
        # 两种「认」都写出来:feature_wheres 漏写了,这里会说成 node 本身就是它,一眼看得见
        how = f"，由 `{by_where[fid]}` 认" if fid in by_where else "（node 本身就是它）"
        node = f" → node `{mapped[fid]}`{how}" if fid in mapped else ""
        used = f"（用在：{_use_text(uses[fid])}）"
        if fid not in features:
            return [f"- `{fid}`（词表里没有这个编号）{node}{used}"]
        return [f"- `{fid}` {features[fid]['name']}{node}{used}", *_quoted(features[fid].get("definition"), "  ")]

    on_node = [fid for fid in uses if fid in mapped]
    off_node = feature_checks.unmapped_of(uses, m)
    elsewhere = [fid for fid in uses if fid not in listed]
    if not uses:
        lines += ["这个 pattern 还没有用到任何特征（mapping、样本收的框与属性、pattern 定义、样本原话、反馈原话里都没有）。",
                  ""]
    else:
        lines += ["下面是这个 pattern 用到的特征：mapping 写了的、样本收的框与属性里有的、pattern 定义 / sample 原话 / "
                  "feedback 原话里引用了的（主动引用和自动匹配都算，退出的不算），按此刻用在哪现算。每轮都读；"
                  "别的特征用到才读。", ""]
    if on_node:
        lines += ["对到 node 的特征：", *[x for fid in on_node for x in row(fid)], ""]
    if off_node:
        lines += ["还没对到 node 的特征" + ("：" if m is not None else "（还没有 app）："),
                  *[x for fid in off_node for x in row(fid)], ""]
    if elsewhere:
        lines += ["只在 feedback 原话、negative sample 原话里用到的特征（不进上面「还没对到 node 的特征」；feedback "
                  "原话里的各处由「每一句都有去处」管）：", *[x for fid in elsewhere for x in row(fid)], ""]
    return lines


_PLACE_KIND = {("feedback", "picked"): "feedback 原话", ("feedback", "asked"): "题带出的作答原话",
               ("feedback", "blind"): "盲看标记原话",
               ("sample", "pos"): "positive sample 原话", ("sample", "neg"): "negative sample 原话",
               ("pattern_definition", None): "pattern 定义", ("feature_definition", None): "特征定义",
               ("box_note", None): "框的 note"}


def _day_ref(symbol: str, start: str, end: str, ctx_link) -> str:
    """一条反馈、样本所在的股票与日子:有 ctx_link 时写成落在 compare 那一天的链接。"""
    text = f"{symbol} {_span(start, end)}"
    return f"[{text}]({ctx_link(symbol, start)})" if ctx_link else text


def _place_ref(p, ctx_link, current: Mapping, with_state: bool = False) -> str:
    """一处引用写在哪:记录种类、哪条记录、第几行(反馈、样本再写这一行第几处引用)、字(写的是旧名的标出);with_state 时再写主动引用还是自动匹配。current 是 {特征编号: 现在的名字}。"""
    r = p.record
    where = f"第 {p.line} 行"
    if r.kind in ("feedback", "sample"):
        ref = f"{_day_ref(r.symbol, r.start, r.end, ctx_link)} {r.rid}"
        where += f"第 {p.n} 处"
    elif r.kind == "feature_definition":
        ref = f"`{r.rid}` {r.name}"
    elif r.kind == "box_note":
        ref = f"{r.rid}（{r.symbol} {_span(r.start, r.end)}）"
    else:
        ref = ""
    how = ("主动引用" if p.state == MARKED else "自动匹配") if with_state else ""
    word = f"{how}「{p.text}」" + (f"（写的是旧名，现名「{current[p.fids[0]]}」）" if p.link == "former" else "")
    return f"{_PLACE_KIND[(r.kind, r.source)]}{' ' + ref if ref else ''} {where}{word}"


def _place_line(p, ctx_link, fbs: Mapping, now: Optional[Mapping], cuts: Mapping, current: Mapping,
                with_state: bool = False) -> str:
    """按特征分组里的一处:_place_ref 加这一行的字;用户自己挑的反馈(进「因它失败」的那种)再写行首与状态。"""
    text = f"- {_place_ref(p, ctx_link, current, with_state)}：「{p.line_text.strip()}」"
    if p.counted_as == FAILED:
        fb = fbs[p.record.rid]
        if fb.get("lines"):
            text += f"；行首：{_line_heads(fb, fb['lines'][p.line - 1], cuts)}"
        text += "；" + (_status_text(now[p.record.rid]) if now is not None else "没比")
    return text


def _line_heads(fb: Mapping, line: Mapping, cuts: Mapping) -> str:
    """一条反馈一行的行首:挂的 node(对着切法记录的写你的段或否认)、现象时段;都没有写「没挂」。"""
    mine = _cuts_of(fb, cuts)
    hd = [f"`{b['node']}`" + (f"（你的段 {_span(*cut_span(c))}）" if c is not None and not c.get("deny")
                               and cut_span(c) else "（否认）" if c is not None and c.get("deny") else "")
          for b in line.get("nodes") or () for c in [heads.block_cut(b, mine, heads.record_day(fb))]]
    if line.get("stretch"):
        hd.append(f"现象时段 {_stretch_text(line['stretch'])}")
    return "、".join(hd) or "没挂"


def _still(fb_ids, now: Optional[Mapping], unit: str = "条") -> str:
    """几条用户自己挑的反馈(编号)里还在买、还没评几条(没比时为空)。"""
    if now is None or not fb_ids:
        return ""
    still, unjudged = sum(now[i] == "matched" for i in fb_ids), sum(now[i] == "unjudged" for i in fb_ids)
    return f"，还在买 {still} {unit}" + (f"，还没评 {unjudged} {unit}" if unjudged else "")


def _rank(fb_ids, now: Optional[Mapping]) -> int:
    """按几条反馈的状态排前后(_issue_rank;没比时都排在一档)。"""
    return _issue_rank([now[i] for i in fb_ids]) if now is not None else 2


def _digest_features(state: Mapping, pattern: str, shown: set, *, history: Optional[Mapping] = None,
                     ctx_link=None, now: Optional[Mapping] = None, cuts: Optional[Mapping] = None,
                     dates: Optional[Mapping] = None) -> list[str]:
    """「按特征分组」一节(feature_checks.by_feature,口径见它的模块说明「按特征分组的口径」):每个被引用的特征一组,
    带三种次数、定义原文(「定义」一节已经列过的只写见上)、主动引用与自动匹配分开列的各处,negative sample 原话与
    盲看标记原话里的另列;随后没接上的主动引用(按字成组)、带 lines 的 feedback 里按行成组的行(同 heads.group_places 的组)、
    两种对不上、重名的特征。有 feedback 还在买的组排前(同 issue 一节)。shown 是「定义」一节列过的特征(这个
    pattern 用到的);只在别的特征的定义、框的 note 里被引用的特征只在这里看得到定义。
    history 是名字历史 by_name;ctx_link(股票, 日期) 给链接(None 不带链接);now 是 {用户自己挑的反馈编号: 改之前那一版
    的状态}(None = 没比);cuts 是 match.pattern_cuts 的切法记录;dates 是 {股票: 交易日},核只给了起点的例图用。"""
    cuts = cuts or {}
    bf = by_feature(state, pattern, history=history, dates=dates)
    samples, feedback = _pattern_objects(state, pattern)
    fbs = {i: f for i, f in feedback.items() if own_feedback(f)}
    current = {f["id"]: f["name"] for f in state["features"]}
    records = {**samples, **feedback}

    def place(p, with_state: bool = False) -> str:
        return _place_line(p, ctx_link, fbs, now, cuts, current, with_state)

    lines = ["## 按特征分组", "",
             "读这个 pattern 的 feedback 原话、sample 原话、pattern 定义，全部特征的定义（写到它自己的不算），这个 pattern "
             "的 sample 收的框的 note；认法和页面画线同一条（只认现在的名字，主动引用写着旧名的照名字历史认；退出的、自动"
             "匹配关着的特征没标的字不算）。每处写明记录种类、主动引用还是自动匹配。",
             "三种次数各算各的、互不相加：样本上有它（positive sample 收的框直接框它或属性标「是」，按框数）、因它失败"
             "（feedback 原话引用了它，按 feedback 条数）、sample 原话里说到（positive sample 原话引用了它，按 sample 数）。"
             "pattern 定义、特征定义、框的 note 里的引用只列出、不进任何次数；negative sample 原话、盲看标记原话里的引用"
             "单列，也不进次数。",
             ""]
    if not bf.groups:
        lines += ["没有哪个特征被引用。", ""]
    for g in sorted(bf.groups, key=lambda g: _rank(g.failed, now)):
        ids = "、".join(f"`{f}`" for f in g.fids)
        lines.append(f"### {ids} {g.name}" + ("（重名的几条并在这一组）" if len(g.fids) > 1 else ""))
        boxes = f"样本上有它 {len(g.boxes)} 个框" + (f"（{'、'.join(g.boxes)}）" if g.boxes else "")
        lines.append(f"- 次数：{boxes}；因它失败 {len(g.failed)} 条 feedback{_still(g.failed, now)}；"
                     f"sample 原话里说到 {len(g.said)} 个 sample")
        if g.boxes_no:
            lines.append(f"- positive sample 收的框里属性标「否」（没有它）：{'、'.join(g.boxes_no)}")
        if g.neg_boxes:
            lines.append(f"- 只在 negative sample 收的框里有它（单列，不进次数）：{'、'.join(g.neg_boxes)}")
        for fid, definition in g.definitions:
            head = "- 定义" + (f"（`{fid}`）" if len(g.fids) > 1 else "")
            lines += [f"{head}：见上「定义」一节"] if fid in shown else [f"{head}：", *_quoted(definition, "  ")]
        main = [p for p in g.places if not p.aside]
        for title, state_ in (("主动引用", MARKED), ("自动匹配", AUTO_MATCHED)):
            ps = [p for p in main if p.state == state_]
            if ps:
                lines += [f"- {title}（{len(ps)} 处）：", *["  " + place(p) for p in ps]]
        aside = [p for p in g.places if p.aside]
        if aside:
            lines += [f"- 单列（negative sample 原话、盲看标记原话、题带出的作答，不进次数；{len(aside)} 处）：",
                      *["  " + place(p, True) for p in aside]]
        lines += _apart_nodes(g.places, records)
        lines.append("")

    if bf.unlinked:
        lines += ["### 没接上的主动引用", "",
                  "字不是哪个特征现在的名字、名字历史里也认不出唯一一个的主动引用：按字成组，逐处列出；不进任何特征的组，"
                  "也不进三种次数，照各处的记录种类读。有 feedback 还在买的组排前。", ""]
        unlinked = sorted(bf.unlinked, key=lambda u: _rank(_failed_ids(u[2]), now))
        for text, fids, ps in unlinked:
            why = (f"旧名，指向不止一个特征：{'、'.join(f'`{f}`' for f in fids)}" if fids
                   else "还没有特征记录，或叫过这个名字的特征已删")
            kinds = "、".join(f"{k} {n} 处" for k, n in _counted_kinds(ps))
            failed = _failed_ids(ps)
            still = f"；feedback {len(failed)} 条{_still(failed, now)}" if failed else ""
            lines += [f"#### 「{text}」：{why}；{len(ps)} 处（{kinds}）{still}", *[place(p) for p in ps], ""]

    lines += _line_groups(fbs, state["features"], history, now=now, ctx_link=ctx_link, cuts=cuts)

    lines += ["### 对不上：positive sample 原话说到、它收的框里没有", ""]
    if bf.unboxed:
        for u in bf.unboxed:
            r, g = u.sample, u.group
            no = f"（属性标「否」：{'、'.join(u.boxes_no)}）" if u.boxes_no else ""
            lines.append(f"- {_day_ref(r.symbol, r.start, r.end, ctx_link)} {r.rid} 的原话引用了「{g.name}」，"
                         f"它收的框里没有直接框它、属性也没标「是」{no}")
    else:
        lines.append("没有。")
    lines += ["", "### 对不上：feedback 原话或 positive sample 原话引用了 X、X 的定义把这一天列为不算", ""]
    if bf.excluded_days:
        for e in bf.excluded_days:
            ex = e.example
            day = _span(ex.start, ex.end) if ex.end else f"{ex.start} 起"
            tail = "" if e.checked else "（核不了：例图只给了起点，读不到这只股票的交易日）"
            lines.append(f"- {_place_ref(e.place, ctx_link, current, True)}；`{e.fid}` {current[e.fid]} 的定义"
                         f"「例图（不算）」有 {ex.symbol} {day}{tail}")
    else:
        lines.append("没有。")
    lines.append("")
    if bf.duplicates:
        lines += ["### 重名的特征", "",
                  *[f"- 「{name}」：{'、'.join(f'`{f}`' for f in fids)}（引用认成同名的几条一起，各组里并在一起列）"
                    for name, fids in bf.duplicates], ""]
    return lines


def _apart_nodes(places, records: Mapping) -> list[str]:
    """一个特征的各处引用(feedback 原话、sample 原话里的)挂在不同 node 上时,点出来:按行首挂的 node 分开列各处,提醒
    看图是不是同一件事、两种样子就出反方向题(.scratch/feature-unification/spec.md 第 11 节 R7、FU-V9)。没挂 node 的
    处不算;各处挂的 node 都一样、或只有一种时不出。records 是这个 pattern 的反馈与样本。"""
    by_nodes: dict = {}
    for p in places:
        rec = records.get(p.record.rid) if p.record.kind in ("feedback", "sample") else None
        rows = (rec or {}).get("lines") or ()
        nodes = tuple(sorted({b["node"] for b in rows[p.line - 1].get("nodes") or ()})) if p.line <= len(rows) else ()
        if nodes:
            by_nodes.setdefault(nodes, []).append(f"{p.record.rid} 第 {p.line} 行")
    if len(by_nodes) < 2:
        return []
    return ["- 各处挂的 node 不同：" + "；".join(f"{'、'.join(f'`{n}`' for n in nodes)}（{'、'.join(dict.fromkeys(ps))}）"
                                       for nodes, ps in by_nodes.items())
            + "。看图是不是同一件事；是两种样子就出反方向题，不自己拆开或合并"]


def _failed_ids(ps) -> tuple:
    """几处引用里进「因它失败」的那些所在的 feedback 编号(不重复,按先后)。"""
    return tuple(dict.fromkeys(p.record.rid for p in ps if p.counted_as == FAILED))


def _counted_kinds(ps) -> list:
    """一组处按记录种类数:[(记录种类的说法, 处数)],按第一次出现的先后。"""
    out: dict = {}
    for p in ps:
        k = _PLACE_KIND[(p.record.kind, p.record.source)]
        out[k] = out.get(k, 0) + 1
    return list(out.items())


def _line_groups(fbs: Mapping, features, history: Optional[Mapping], *, now: Optional[Mapping], ctx_link,
                 cuts: Mapping) -> list:
    """带 lines 的用户自己挑的反馈里按行成组的行(heads.group_places 的那一半,version_diff「各组现在」的组名同它):一处接上了
    特征的引用都没有的行——没有引用,或只有没接上的主动引用;共享的一行以共享标识为名,不共享的是 <反馈编号>/<行号>。
    每组写几处、还在买几处,各处写行号、这一行的字与行首、状态。没有就不出。features、history 是认引用用的特征清单与
    名字历史。"""
    groups = [(name, [(rid, k) for rid, k, _ in places]) for name, places in heads.group_places(fbs, features, history)
              if all(k is not None and n is None for _, k, n in places)]
    if not groups:
        return []
    out = ["### 按行成组的行", "",
           "带 lines 的 feedback 里一处接上了特征的引用都没有的行（没有引用，或只有没接上的主动引用），按行成组：共享的一行"
           "以共享标识为名，不共享的是 `<反馈编号>/<行号>`。",
           ""]
    for name, places in groups:
        ids = list(dict.fromkeys(rid for rid, _ in places))
        out.append(f"#### `{name}`（{len(ids)} 处{_still(ids, now, '处')}）")
        for rid, k in places:
            fb = fbs[rid]
            line = fb["lines"][k - 1]
            status = _status_text(now[rid]) if now is not None else "没比"
            out.append(f"- {_day_ref(fb['symbol'], fb['start'], fb['end'], ctx_link)} {rid} 第 {k} 行："
                       f"「{heads.line_text(line)}」；行首：{_line_heads(fb, line, cuts)}；{status}")
        out.append("")
    return out


def _digest_unlinked(state: Mapping, m: Optional[Mapping]) -> list[str]:
    """「提到特征名、没引它任何一条的条件」一节(K6,feature_checks.unlinked_mentions):只看定义是四段写法、有条目
    可引的特征。"""
    from path2_web.annotation.feature_checks import unlinked_lines, unlinked_mentions
    lines = ["## 提到特征名、没引它任何一条的条件", ""]
    if m is None or m["session_problem"] is not None:
        return lines + ["没有 mapping 或会话段读不到，没核。", ""]
    hits = unlinked_mentions(state["features"], m)
    if not hits:
        return lines + ["没有。", ""]
    return lines + ["mapping 说明、账本条件行提到了下面这些特征，却没引它们任何一条（定义改了时，四项核对靠引用找得到"
                    "用它的条件）：", *unlinked_lines(hits), ""]


def _digest_mapping(m: Optional[Mapping], read: Optional[Mapping] = None, pattern: Optional[str] = None) -> list[str]:
    """「mapping」与「账本」两节:app 名、notes、mapping 与会话段的问题;账本现在的值(_ledger:条件、现在作数的原因
    标签、他说的只管一处的值、待办)。read 是定格时的标注读结果(他在页面上的作答和账本里的取晚的)。"""
    if m is None:
        return ["## mapping", "", "还没有 app，也没有 mapping。", "", "## 账本", "", "还没有 app，没有账本。", ""]
    lines = ["## mapping", "", f"- app：`{m['app']}`"]
    if m["notes"]:
        lines += ["- notes：", *[f"  - `{k}`：{_one_line(v)}" for k, v in m["notes"].items()]]
    else:
        lines.append("- notes：没有")
    if m["problem"] is not None:
        lines.append(f"- mapping 的问题（有问题的 mapping，compare 用不了）：{m['problem']}")
    if m["session_problem"] is not None:
        lines.append(f"- 会话段的问题：{m['session_problem']}")
    lines += ["", "## 账本", ""]
    if m["session_problem"] is not None:
        return lines + ["会话段读不到，账本当作空的；先修好再记账。", ""]
    session, tags, _, conds = _ledger(m["session"], read, pattern)
    try:
        conv = L.read_session(m["session"]).conversion
    except L.LedgerError:
        conv = None
    if conv is not None:
        lines.append(f"账本是旧格式：下面是转成新形状后现在的值，旧账本的流水文字不当现在的值；待迁移那一组（他的话）"
                     f"{len(conv.to_migrate)} 句。")
    if conds:
        lines += [f"conditions（{len(conds)} 条）：",
                  *[f"- `{c['where']}` ← {'、'.join(c.get('from') or ()) or '（没写来源）'}：{_cond_text(c) or '（没写）'}"
                    for c in conds]]
    else:
        lines.append("conditions：没有。")
    if tags:
        lines += [f"tags（{len(tags)} 条）：", *[f"- {fid} `{tag}`" for fid, tag in tags.items()]]
    else:
        lines.append("tags：没有。")
    values = L.now(session, L.page_values(read, pattern) if read is not None else {})
    said = sorted((k, v) for k, v in values.items() if not k.startswith(("days ", "answer ")))
    if said:
        lines += [f"他说的（只管一处的值，现在的，{len(said)} 处）：",
                  *[f"- {k} = {v.value}" + (f"「{_short(v.quote)}」" if v.quote else "") for k, v in said]]
    todos = (session.get("user") or {}).get("todos") or []
    if todos:
        lines += [f"待办（{len(todos)} 条）：", *[f"- {t['id']}（{t['when']}" + (f"，只做一件事：{t['single_task']}"
                                                                           if t.get("single_task") else "")
                                                  + f"）：{_short(t['what'])}" for t in todos]]
    return lines + [""]


_MARK_CHANGES = ("atom_added", "atom_removed", "exit_added", "exit_removed")
_RENAME_PLACES = (("feedback", "feedback 原话"), ("sample", "sample 原话"), ("pattern_definition", "pattern 定义"))


def _exit_text(c: Mapping) -> str:
    """一处退出的增删(changes.py 模块说明「退出、自动匹配开关……」)写成一句:退出 / 恢复了哪几个字,原来是什么。"""
    if c["change"] == "exit_added":
        was = "原来是主动引用" if c.get("prior") == "atom" else "原来是自动匹配或普通的字"
        text = f"退出一处「{c['new']}」（{was}，从此当普通的字）"
    else:
        back = "恢复成主动引用" if c.get("prior") == "atom" else "恢复后照名字认"
        text = f"恢复一处「{c['old']}」（{back}）"
    return text + (f"，那一行：{_one_line(c['in_line'])}" if "in_line" in c else "")


def _mark_change_text(c: Mapping) -> str:
    """原子与退出的增删(反馈、样本逐行的,pattern 定义里的)写成一句。"""
    if c["change"] == "atom_added":
        return f"主动引用加了「{c['new']}」"
    if c["change"] == "atom_removed":
        return f"主动引用少了「{c['old']}」"
    return _exit_text(c)


def _feature_change_lines(changes: list[Mapping]) -> list[str]:
    """一个特征的几条变化(changes.feature_changes)写成的细节行:改名写从什么改成什么、这个 pattern 里换了几处主动
    引用;自动匹配开关写开关;definition 一条写改前改后全文,定义的其余各条写哪一段第几条、改前改后的措辞(出处、
    会话加那几行并成一行);文字之外的退出写哪几个字、哪一行。新建、删除只在头一行的改动名里。"""
    def quoted_line(text: Optional[str]) -> str:
        return "（没有）" if text is None else f"「{'；'.join(text.splitlines())}」"

    out: list[str] = []
    for c in changes:
        ch = c["change"]
        if ch in ("added", "removed"):
            continue
        if ch == "name":
            places = c.get("places") or {}
            n = sum(places.values())
            spread = "、".join(f"{word} {places[k]}" for k, word in _RENAME_PLACES if places.get(k))
            out.append(f"  - 改名：「{c['old']}」→「{c['new']}」；" + (
                f"这个 pattern 里一起换了 {n} 处主动引用的字（{spread}），这几处不再逐条报原话改过" if n
                else "这个 pattern 里没有一起换字的主动引用"))
        elif ch == "auto_match":
            out.append("  - 自动匹配：开着 → 关着（没标的字不再算引用它，亲手标的照算）" if not c["new"]
                       else "  - 自动匹配：关着 → 开着（没标、和名字一字不差的字又算引用它）")
        elif ch == "definition":
            out += ["  - 改前：", *_quoted(c["old"], "    "), "  - 改后：", *_quoted(c["new"], "    ")]
        elif ch in ("exit_added", "exit_removed"):
            out.append(f"  - 定义里{_exit_text(c)}")
        else:
            out.append(f"  - `{ch}` {c['part']}：{quoted_line(c['old'])} → {quoted_line(c['new'])}")
    return out


def _bare_new_features(by_obj: Mapping) -> list[str]:
    """新建、只有名字(没写定义、别的什么都没变)的特征:编号,按变化里的次序。会话摘要把它们并成一行。"""
    return [oid for (kind, oid), cs in by_obj.items() if kind == "feature" and [c["change"] for c in cs] == ["added"]]


def _digest_changes(state_prev: Optional[Mapping], state: Mapping, pattern: str, std_items=()) -> list[str]:
    """「上一轮以来的变化」一节:pattern_changes 的结果,同一个对象的几条并成一行;特征另带细节行(改名与一起换了几处
    主动引用、自动匹配开关、定义改前改后全文与改了哪一段第几条、定义上的退出),新建的只有名字的特征并成一行;
    pattern 定义里引用与退出的增删、反馈与样本文字之外的退出另带细节行;会话代写的那几批(kind drafted)按起草题各一行,
    写明代写了哪个定义;没有上一轮时注明。std_items 是两次定格之间旧反馈标准化那一批的项
    (standardized.change_items),各写成一行排在最前;state_prev 已经过 standardized.as_standardized,那一批的结构
    改动不再逐条报。"""
    lines = ["## 上一轮以来的变化", ""]
    if state_prev is None:
        return lines + ["没有上一轮的定格（第一轮），不比。", ""]
    lines += [f"- 旧反馈换成新写法，你 {c['date']} 认的表（批次 `{c['id']}`，"
              f"表 `{c['table']}`）：换了 {len(c['records'])} 条（{'、'.join(c['records'])}）；这一批只加结构、原话不变，"
              "不当成你改了意见；之后每处照新写法读" for c in std_items]
    by_obj: dict = {}
    for c in pattern_changes(state_prev, state, pattern):
        by_obj.setdefault((c["kind"], c["id"]), []).append(c)
    if not by_obj:
        return lines + ([""] if std_items else ["没有变化。", ""])
    where = {}
    for st in (state_prev, state):       # 后读的新状态盖掉旧的
        where.update({("feature", f["id"]): f["name"] for f in st["features"]})
        for c in st["charts"]:
            where.update({("sample", s["id"]): f"{c['symbol']} {s['date']}" for s in c["samples"]})
            where.update({("box", b["id"]): f"{c['symbol']} {_span(b['start'], b['end'])}" for b in c["boxes"]})
            where.update({("feedback", f["id"]): f"{c['symbol']} {_span(f['start'], f['end'])}"
                          for f in c.get("feedback", ())})
            where.update({("annotated_cut", x["id"]): f"{c['symbol']} `{x['node']}`" for x in c.get("annotated_cuts", ())})
    bare = _bare_new_features(by_obj)
    if bare:
        lines.append(f"- 新建了 {len(bare)} 个只有名字的特征（没写定义，别的也没改）："
                     + "、".join(f"`{oid}` {where.get(('feature', oid), '')}".rstrip() for oid in bare))
    for (kind, oid), changes in by_obj.items():
        if kind == "feature" and oid in bare:
            continue
        if kind == "drafted":          # 会话代写的那一批:不是他的改动,写明代写了哪个定义
            what = "、".join(dict.fromkeys(
                (f"pattern `{x['of']}`" if x["target"] == "pattern"
                 else f"特征 `{x['of']}`" + (f" {where[('feature', x['of'])]}" if ("feature", x["of"]) in where else ""))
                for x in changes))
            lines.append(f"- 会话代写（起草题 `{oid}`）：{what} 的定义")
            continue
        at = f"（{where[(kind, oid)]}）" if (kind, oid) in where else ""
        plain = [x for x in changes if "line" not in x]
        names = "、".join(f"`{ch}`" for ch in dict.fromkeys(x["change"] for x in plain)) or "逐行的改动见下"
        lines.append(f"- {kind} `{oid}`{at}：{names}")
        if kind == "feature":
            lines += _feature_change_lines(changes)
        elif kind == "annotated_cut":
            lines += _cut_change_lines(plain)
        elif kind == "issue":
            lines += [f"  - 共享的一行各处一起改了，改过的几处：{'、'.join(x['places'])}" for x in plain]
        elif kind == "pattern":
            lines += [f"  - 定义里{_mark_change_text(x)}" for x in plain if x["change"] in _MARK_CHANGES]
        elif kind in ("feedback", "sample"):
            lines += [f"  - 文字之外{_exit_text(x)}" for x in plain if x["change"] in _MARK_CHANGES]
        lines += _line_change_lines([x for x in changes if "line" in x])
    return lines + [""]


def _line_change_lines(changes: list[Mapping]) -> list[str]:
    """一条反馈或样本逐行的变化(changes.py 模块说明「行」)写成的细节行。"""
    out = []
    for c in changes:
        at = f"第 {c['line']} 行" + (f"（原第 {c['was']} 行）" if "was" in c else "")
        node = f"（`{c['node']}`）" if c.get("node") and c["change"] not in ("node_added", "node_removed") else ""
        ch = c["change"]
        if ch in ("text", "line_added", "line_removed", "atom_added", "atom_removed"):
            body = (f"「{c['old']}」→「{c['new']}」" if ch == "text" else f"「{c.get('new', c.get('old'))}」")
        elif ch in ("exit_added", "exit_removed"):
            body = _exit_text(c)
        elif ch in ("node_added", "node_removed"):
            body = f"`{c['node']}`"
        elif ch == "to_stretch":
            body = f"切法记录 {c['cut']} 的段转成了这一行的现象时段 {_stretch_text(c['new'])}"
        else:
            body = f"{_value_text(c.get('old'))} → {_value_text(c.get('new'))}"
        out.append(f"  - {at} `{ch}`{node}：{body}")
    return out


def _cut_change_lines(changes: list[Mapping]) -> list[str]:
    """一份切法记录的变化写成的细节行:新增、删除写是哪一种(删掉的若是转成了时段,指回那一行);start、end 写改前
    改后与认可没有;其余字段写改前改后。"""
    out = []
    for c in changes:
        if c["change"] in ("added", "removed"):
            moved = f"（转成了 {'、'.join(c['to_stretch'])} 的现象时段）" if c.get("to_stretch") else ""
            out.append(f"  - {_CUT_FORM[c['form']]}，`{c['node']}`{moved}")
            continue
        agree = "（认可：等于见到的段这一头）" if c.get("agree") else ""
        out.append(f"  - `{c['change']}`：{_value_text(c['old'])} → {_value_text(c['new'])}{agree}")
    return out


def _target_text(fb: Mapping, buys: Optional[AppBuys] = None, cuts: Optional[list] = None) -> str:
    """一处反馈的 target,带上写反馈时存下的基准 event 起止(有 reference 的,三种反馈都写);整族另写起点,没存起止的
    注明(整族反馈没存起止就判不了同一次形状;一天、一段的没存是常态,不写)。

    存下的段是写反馈那天页面上的切法,不是 app 改之前这一版的切法——两者常常不同(app 改过认法、这一次形状挪了
    几根),拿前者当这一版的段去量、去举例,事实就错了。所以给了 buys(round 文件里改之前的买点)时,并排写出改之前
    那一版同一次形状的基准 event 起止:在买的取同一次形状上的 hit(match.same_shape_hits,并上切法记录 cuts);一个都
    不买时取和认同一次形状用的起止共用 K 线的全部基准 event(buys.ref_spans);和存下的不一样就标「已挪动」,
    认不出就写明。"""
    ref = fb.get("reference")
    stored = (f"写反馈时存下的基准 {ref['node']}：{'、'.join(_span(a, b) for a, b in ref['spans'])}"
              "（那天页面上的段，不是这一版的切法）" if ref else None)
    if fb["target"] == "family":
        parts = [f"起点 {fb['family_start']}", stored or "没存基准 event 起止"]
    else:
        parts = [stored] if stored else []
    if ref and buys is not None:
        parts.append(_now_shape_text(fb, ref, buys, cuts))
    return f"`{fb['target']}`" + (f"（{'，'.join(parts)}）" if parts else "")


def _now_shape_text(fb: Mapping, ref: Mapping, buys: AppBuys, cuts: Optional[list]) -> str:
    """改之前那一版同一次形状的基准 event 起止(说法见 _target_text)。"""
    node = buys.reference or ref["node"]
    if buys.reference is None or ref.get("node") != buys.reference:
        return f"改之前那一版的基准 node 是 {buys.reference or '（没声明）'}，和存下的 {ref.get('node')} 对不上"
    spans = sorted({sp for i in match.same_shape_hits(fb, buys, cuts) for sp in buys.hits[i].spans})
    if not spans:
        shape = match.reference_spans_with_cuts(fb, buys, cuts) or []
        spans = sorted({sp for sp in buys.ref_spans if any(match._overlaps(sp, b) for b in shape)})
    if not spans:
        return f"改之前那一版认不出同一次形状的 {node}"
    moved = sorted(tuple(x) for x in ref["spans"]) != [tuple(x) for x in spans]
    return (f"改之前那一版同一次形状的 {node}：{'、'.join(_span(a, b) for a, b in spans)}"
            + ("，已挪动" if moved else ""))


# 摘要里一处反馈按天拆开的买点日(match.feedback_check 的五组;in_range 一组总是写,其余有日子才写)
_DAY_GROUPS = (("in_range", "范围里在买"), ("upheld", "你说过还算、还在买"),
               ("unjudged", "同一次形状上还没评"), ("cleared", "你说过不算、不计"),
               (match.POS_SAMPLE, "是你的正样本、按不算算"))


def _digest_place(fb: Mapping, link: str, status: str, tag: Optional[str], buys: Optional["AppBuys"],
                  verdict: Optional[Mapping], pos_days, pos_samples: list, since: Optional[str],
                  cuts: Optional[list] = None) -> str:
    """issue 里的一处:链接、target、状态、标签、按天拆开的买点日、范围里用户的正样本、编号与相对上一轮的变化。
    存了基准 event 起止的(整族都存,一天、一段的看写入时带没带)另写起止,整族另写起点。买点日照判法
    match.feedback_check 拆成五组(按这条反馈的逐天判断 verdict、这只股票上用户的正样本日 pos_days,认同一次形状时
    并上这只股票上的切法记录 cuts):
    范围里在买的(总是写,用户说过不算的不在里面)、说过还算的、同一次形状上还没评的、说过不算的、
    同一次形状上正好是正样本日的(按不算算),不另算。"""
    target = _target_text(fb, buys, cuts)
    parts = [f"[{fb['symbol']} {_span(fb['start'], fb['end'])}]({link}) {target} {status}"]
    if tag is not None:
        parts[0] += f"，标签 `{tag}`" + ("（挂了它不算朱红）" if tag == mapping_mod.TAG_REDEFINED else "")
    if buys is not None:
        days = match.feedback_check(fb, buys, verdict, pos_days=pos_days, cuts=cuts)[1]
        for key, text in _DAY_GROUPS:
            if days[key] or key == "in_range":
                parts.append(f"{text} {len(days[key])} 天" + (f"：{'、'.join(days[key])}" if days[key] else ""))
    if pos_samples:
        parts.append("范围里你的正样本：" + "、".join(f"{s['date']}（{s['id']}）" for s in pos_samples))
    return "  - " + "；".join(parts) + f"（{fb['id']}{'，' + since if since else ''}）"


def _digest_issues(ctx_link, picked: Mapping, f_prev: Optional[Mapping], samples: Mapping, buys: Mapping,
                   has_app: bool, m: Optional[Mapping], cuts: Optional[Mapping] = None, *,
                   ledger: tuple, runs: Optional[Mapping] = None, no_run: str = NO_RUN) -> list[str]:
    """「issue」一节:picked 的反馈按 issue 分组(_issue_groups),每组的 nodes、note 全文、账本里指着它的条件
    (ledger 是 _ledger 的结果:账本现在的值;要重译的译法另在「要重译」一节)、
    各处的状态与按天拆开的买点日。有处还在买的组在前,有还没评或 lost 的其次。answer、dag 不输出。末尾是
    「还没评的日子」与「还算与正样本冲突的日子」(按改之前的买点):出题问用户逐天判断时
    照它写题目正文;正样本日不出题。正样本日取这一轮定格时的标注里的正样本,并进账本里他在对话里对整天说的判断(samples 由调用方经 ledger.merge_samples 并好);cuts 是同一份标注里这个 pattern 的
    切法记录(match.pattern_cuts 的结果),判法认同一次形状时并上。runs、no_run 同 _unjudged_section(逐天材料的条件格与
    事实)。"""
    lines = ["## issue", ""]
    if not picked:
        return lines + ["这个 pattern 还没有反馈。", ""]
    _, tags, verdicts, conds = ledger
    pos_map, cuts = _pos_samples(samples), cuts or {}

    def status_of(fb: Mapping) -> str:
        return _fb_status(fb, buys, verdicts, pos_map, cuts) if has_app else "na"

    def status_text(s: str) -> str:
        return ("读不到行情" if has_app else "没比") if s == "na" else f"`{s}`"

    now = {fid: status_of(fb) for fid, fb in picked.items()}
    groups = sorted(_issue_groups(picked), key=lambda g: (_issue_rank([now[i] for i in g[1]]), g[0]))
    n_still, n_lost = sum(s == "matched" for s in now.values()), sum(s == "lost" for s in now.values())
    n_unjudged = sum(s == "unjudged" for s in now.values())
    lines.append(f"共 {len(groups)} 个 issue、{len(picked)} 处；" +
                 (f"还在买 {n_still} 处、还没评 {n_unjudged} 处、基准 node 对不上 {n_lost} 处。" if has_app
                  else "还没有 app，状态没比。"))
    lines.append("")
    for name, ids in groups:
        first = picked[ids[0]]
        still, unjudged = sum(now[i] == "matched" for i in ids), sum(now[i] == "unjudged" for i in ids)
        counts = f"，还在买 {still} 处" + (f"，还没评 {unjudged} 处" if unjudged else "") if has_app else ""
        lines.append(f"### `{name}`（{len(ids)} 处{counts}）")
        nodes = first.get("nodes") or []
        lines.append("- 落在：" + ("、".join(nodes) if nodes else "没点 node"))
        lines += _note_block(first)
        mine = _conds_from(conds, ids)
        lines.append("- 账本：" + ("；".join(f"`{c['where']}`（{_cond_text(c) or '没写'}）" for c in mine)
                                   if mine else "还没有条件"))
        lines.append("- 各处：")
        for fid in ids:
            fb = picked[fid]
            pos = sorted((s for s in samples.values() if s["symbol"] == fb["symbol"] and s["judgment"] == "pos"
                          and fb["start"] <= s["date"] <= fb["end"]), key=lambda s: (s["date"], s["id"]))
            since = None
            if f_prev is not None:
                was = f_prev.get(fid)
                if was is None:
                    since = "上一轮之后新标的"
                elif any(part(was) != part(fb) for _, part in _REWRITE_PARTS):
                    since = "内容改过" + ("，以前的逐天判断照旧保留" if _said(verdicts.get(fid)) else "")
            lines.append(_digest_place(fb, ctx_link(fb["symbol"], fb["start"]), status_text(now[fid]),
                                       tags.get(fid), buys.get(fb["symbol"]) if has_app else None,
                                       verdicts.get(fid), pos_map.get(fb["symbol"]), pos, since,
                                       cuts.get(fb["symbol"])))
        lines.append("")
    if has_app:
        order = [fid for _, ids in groups for fid in ids]
        lines += _unjudged_section(ctx_link, picked, buys, verdicts, conds, m["reference"] if m else None, order,
                                   pos_map, cuts, runs, no_run, (m or {}).get("notes"))
        lines += _conflict_section(ctx_link, picked, buys, verdicts, order, pos_map)
    return lines


def _note_block(fb: Mapping) -> list[str]:
    """issue 一节里一组的 note:旧反馈的多行 note(note_lines.old_note_lines)逐行标出行号(账本里记读法按它);其余
    逐行引用原文。原文都不改字。"""
    rows = old_note_lines(fb)
    if not rows:
        return ["- note：", *_quoted(fb.get("note"), "  ")]
    return [f"- note（{len(rows)} 行，逐行标出行号）：",
            *[f"  - 第 {k} 行 > {text}" for k, text in rows]]


def _digest_samples(ctx_link, samples: Mapping, boxes: Mapping, features: Mapping, buys: Mapping,
                    has_app: bool) -> list[str]:
    """「样本」一节:这个 pattern 的全部样本,和 app 相反的排前;每张带 note、结论和它收的成员框(要重译的读法另在
    「要重译」一节)。samples 并进了他在对话里对整天说的判断(ledger.merge_samples):那几张不带 note 与框,写他的原话
    和它盖掉的页面样本;被它盖掉的页面样本不再单列。"""
    lines = ["## 样本", ""]
    if not samples:
        return lines + ["这个 pattern 还没有样本。", ""]
    verdicts = {sid: (_verdict(s, buys) if has_app else None) for sid, s in samples.items()}
    agree = {sid: (v[1] if v is not None else None) for sid, v in verdicts.items()}
    n = {k: sum(a is k for a in agree.values()) for k in (True, False, None)}
    lines.append(f"共 {len(samples)} 张：一致 {n[True]}、相反 {n[False]}、没比 {n[None]}"
                 + ("。" if has_app else "（还没有 app）。"))
    lines.append("")
    for sid in sorted(samples, key=lambda i: (_VERDICT_ORDER[agree[i]], samples[i]["symbol"], samples[i]["date"], i)):
        s, v = samples[sid], verdicts[sid]
        mark = f"**{_VERDICT[False]}**" if agree[sid] is False else _VERDICT[agree[sid]]
        match_text = f"，`{v[0]}`" if v is not None else ""
        lines.append(f"- {mark} [{s['symbol']} {s['date']}]({ctx_link(s['symbol'], s['date'])}) "
                     f"{_JUDGMENT[s['judgment']]}{match_text}（{sid}）")
        if L.is_said(sid):
            covers = "；盖掉页面上的 " + "、".join(f"`{c}`" for c in s["covers"]) if s.get("covers") else ""
            lines.append(f"  - 对话里说的（{s.get('at') or '时刻没记'}）：「{_one_line(s.get('quote') or '')}」{covers}")
            continue
        if (s.get("note") or "").strip():
            lines.append(f"  - note：{_one_line(s['note'])}")
        if not s["members"]:
            lines.append("  - （没收框）")
        for bid in s["members"]:
            box = boxes.get(bid)
            if box is None or box["symbol"] != s["symbol"]:
                lines.append(f"  - 框 `{bid}`（不在这只股票上）")
                continue
            text = f"  - 框 `{bid}` {_feature_name(features, box['feature'])} {_span(box['start'], box['end'])}"
            if box.get("attrs"):
                text += "；属性：" + "、".join(f"{_feature_name(features, k)} {'是' if x else '否'}"
                                               for k, x in box["attrs"].items())
            if (box.get("note") or "").strip():
                text += f"；note：{_one_line(box['note'])}"
            lines.append(text)
    return lines + [""]


# ───────────────── 摘要:一行一行的原话、行首、切法记录(原子反馈 spec 第 12 节「摘要（每轮读齐输入）多出的」) ─────────────────
# 只在标注里有带 lines 的记录或切法记录时才出;没有这两样的标注上,摘要里没有这几节。

_SEEN_FROM = {"hit": "这一处的 hit", "candidate": "没成买点的候选", "old": "写反馈那一版存下的段（`old`）"}
_CUT_FORM = {"cut": "切法", "deny": "否认", "add": "补认"}
_CHECK_SHAPE = {"ref": "按存下的基准 event 起止认出同一次形状", "overlap": "按这个 node 的事件和你那段共用 K 线认出同一次形状",
                None: "认不出同一次形状"}


def _spans_text(spans) -> str:
    """几段日期写成「起～止、起～止」。"""
    return "、".join(_span(a, b) for a, b in spans)


def _stretch_text(st: Optional[Mapping]) -> str:
    """现象时段写成「起～止」或「起 起到当天」;没有写「（没有）」。"""
    if not st:
        return "（没有）"
    return f"{st['start']} 起到当天" if st.get("to_day") else _span(st["start"], st["end"])


def _value_text(v) -> str:
    """变化里的一个旧值或新值:日期段、现象时段、真假、字串照样子写。"""
    if v is None:
        return "（没有）"
    if isinstance(v, bool):
        return "是" if v else "否"
    if isinstance(v, dict):
        return _stretch_text(v)
    if isinstance(v, list):
        return _spans_text(v) if v and isinstance(v[0], list) else (_span(*v) if len(v) == 2 else str(v)) if v else "（空）"
    return str(v)


def _bars_diff(d: Optional[int]) -> str:
    """cut_check 报的差几根;算不出(不在窗口交易日里)时如实写。"""
    return "差几根算不出（不在窗口交易日里）" if d is None else f"差 {d} 根"


def _cut_end_text(cut: Mapping, key: str) -> str:
    """切法记录的一头:没动 / 认可 / 拨到哪天(连同见到的段这一头;各段这一头不同时如实列出)。"""
    word = "起点" if key == "start" else "终点"
    if key not in cut:
        return f"{word}没动"
    ends = heads.seen_ends(cut, key)
    v = cut[key]
    if heads.agrees(cut, key):
        return f"{word}认可（{v}，等于见到的段这一头）"
    return f"{word}拨到 {v}（见到的段这一头：{'、'.join(ends) or '没有'}）"


def _cut_said(cut: Mapping) -> str:
    """一份切法记录说了什么(用户的陈述,不判对错)。"""
    if cut.get("deny"):
        return f"否认（这里根本不该有）：见到的段 {_spans_text(cut['seen'])}"
    if cut.get("add"):
        said = "补认 " + (_span(cut["start"], cut["end"]) if "start" in cut else "（没带日期）")
        return said + (f"（样本日 {cut['sample_date']} 的正样本说的）" if "sample_date" in cut else "")
    user = cut_span(cut)
    return f"你的段 {_span(*user)}：{_cut_end_text(cut, 'start')}；{_cut_end_text(cut, 'end')}"


def _no_events(buys: Optional[AppBuys], has_app: bool) -> Optional[str]:
    """改之前那一版这只股票为什么没有各 node 的事件可比:还没有 app / 读不到行情 / round 文件里没存;有就是 None。"""
    if not has_app:
        return "还没有 app，没比"
    if buys is None:
        return "这只股票读不到行情，没比"
    if not buys.node_names:
        return ("核不了：round 文件里这只股票没存各 node 的事件（定格时这只股票没有行首、切法记录，"
                "或这份 round 文件定格时还不存各 node 的事件）")
    return None


def _check_text(cut: Mapping, buys: Optional[AppBuys], has_app: bool) -> str:
    """一份切法记录在改之前那一版的事实(cut_check.check_cut;round 文件里没存各 node 的事件就核不了)。"""
    why = _no_events(buys, has_app)
    if why is not None:
        return why
    r = check_cut(cut, buys)
    parts = [f"`{r['kind']}`" if r["kind"] else "核不了（不带日期的补认，认不出同一次形状）",
             f"{_CHECK_SHAPE[r['shape']]}（{len(r['hits'])} 个 hit）"]
    for key, word in (("start", "起点"), ("end", "终点")):
        e = r["ends"].get(key)
        if e is None:
            continue
        rows: dict = {}
        for x in e["app"]:
            rows.setdefault((x["day"], x["diff"], x["hit"] is None), []).append(x)
        apps = "、".join(f"{day}（{_bars_diff(diff)}，" + ("候选、不在 hit 里" if cand else f"{len(xs)} 个 hit") + "）"
                         for (day, diff, cand), xs in rows.items())
        parts.append(f"{word}：你 {e['user']}，app {apps or '没有可比的事件组'}" + ("；各 hit 不同" if e["varied"] else ""))
    if r["deny"] is not None:
        ev = r["deny"]["events"]
        parts.append("这一版和否认那段共用 K 线的事件：" + (_spans_text(ev) if ev else "没有")
                     + (("，有越出那段的" if r["deny"]["exceeded"] else "，都没越出那段") if ev else ""))
    else:
        parts.append(f"和你那段共用 K 线的事件组 {r['overlaps']} 组" + ("，整个落在一组里" if r["inside"] else ""))
    return "；".join(parts)


def _lined_records(samples: Mapping, feedback: Mapping) -> list[tuple[str, Mapping]]:
    """这个 pattern 带 lines 的记录:[(种类说法, 记录)],按(股票、反馈这种记录在前、起点、编号)排。种类说法:
    feedback_kind 的三种(反馈 / 答「是」的作答 / 盲看标记)、正样本 / 负样本。"""
    out = [(feedback_kind(f), f) for f in feedback.values() if f.get("lines")]
    out += [(_JUDGMENT[s["judgment"]], s) for s in samples.values() if s.get("lines")]
    return sorted(out, key=lambda kr: (kr[1]["symbol"], "start" not in kr[1],
                                       kr[1].get("start") or kr[1].get("date"), kr[1]["id"]))


def feedback_kind(f: Mapping) -> str:
    """一条反馈这种记录给会话看的种类说法:盲看标记(store.blind_mark)/ 反馈(他的反馈,store.own_feedback)/
    答「是」的作答(其余:题带出的作答里答「是」的)。"""
    return "盲看标记" if blind_mark(f) else "反馈" if own_feedback(f) else "答「是」的作答"


def _record_near(rec: Mapping) -> tuple:
    """一条记录的日期范围:反馈是 [start, end],样本是样本日那一天。"""
    return (rec["start"], rec["end"]) if "start" in rec else (rec["date"], rec["date"])


def _cuts_of(rec: Mapping, cuts: Mapping) -> list:
    """这条记录所在股票上能被它的行首对上的切法记录:同一只股票、这个 pattern(反馈另要同一个 app)。"""
    return [c for c in cuts.get(rec["symbol"], ()) if "app_id" not in rec or c["app_id"] == rec["app_id"]]


def _block_span(block: Mapping, cut: Optional[Mapping]) -> Optional[tuple]:
    """行首挂的一个 node 在对照原话日期时用的段:对上的切法记录有用户那段(不是否认)就用它,否则用见到的段的外包络。"""
    if cut is not None and not cut.get("deny") and cut_span(cut) is not None:
        return cut_span(cut)
    return heads.hull(tuple(sp) for sp in block.get("seen") or ())


def _block_text(block: Mapping, cut: Optional[Mapping], add: Optional[Mapping]) -> str:
    """行首挂的一个 node:见到的段、从哪来、对应的基准 event 起止、对着的切法记录说了什么(cut 是拨过 / 认可 / 否认的
    那份,add 是补认那份,heads.block_cuts;两份都有时都列)。"""
    seen = block.get("seen") or []
    text = f"`{block['node']}` " + (f"见到的段 {_spans_text(seen)}" if seen else "这一处没有这个 node 的事件（`none`）")
    extra = []
    if block.get("seen_from"):
        extra.append(f"来自{_SEEN_FROM.get(block['seen_from'], block['seen_from'])}")
    if block.get("ref"):
        extra.append(f"属于基准 event 起止 {_span(*block['ref'])}")
    extra.append(f"取于 app 版本 {block['ver']}")
    text += f"（{'，'.join(extra)}）"
    said = [f"切法记录 {c['id']}：{_cut_said(c)}" for c in (cut, add) if c is not None]
    return text + (" → " + "；".join(said) if said else " → 两头没动")


def _against_text(said: Mapping, what: str, span: tuple, bars: heads.Bars) -> str:
    """原话里的一个日子或一段对行首里一段的对照(heads.against)写成一句。"""
    r = heads.against(said, span, bars)
    if said["start"] == said["end"]:
        pos = "在段里" if r["inside"] else f"在段前 {r['before']} 根" if r["before"] else f"在段后 {r['after']} 根"
        return f"对 {what} {_span(*span)}：{pos}"
    return (f"对 {what} {_span(*span)}：起点差 {r['start_diff']} 根、终点差 {r['end_diff']} 根（原话减行首，原话晚为正），"
            f"盖住行首这一段 {r['covers']}/{r['total']} 根")


def _line_dates(rec: Mapping, line: Mapping, blocks: list, bars: heads.Bars) -> list[str]:
    """一行原话里的日期和这一行行首的段逐头对照(只做日期运算;读成位置还是切法由会话判)。"""
    said = heads.text_dates(heads.line_text(line), _record_near(rec), last=TRAIN_END)
    odd = heads.odd_dates(heads.line_text(line))
    if not said:
        return [f"  - 原话里像日期、没按日期认的写法：{'、'.join(f'「{x}」' for x in odd)}（只认 YYYY-MM-DD 与 MM-DD，"
                "这几处没对照，自己看）"] if odd else []
    heads_ = [(f"`{b['node']}` " + ("你的段" if cut is not None and not cut.get("deny") else "见到的段"), sp)
              for b, cut in blocks for sp in [_block_span(b, cut)] if sp is not None]
    if line.get("stretch"):
        st = line["stretch"]
        heads_.append(("现象时段", heads.stretch_span(st, rec.get("end", st["start"]))))
    out = ["  - 原话里的日期对行首（只按日期算；是位置还是切法由你判）："]
    for d in said:
        guess = "（年份按这一处推的）" if d["guessed"] else ""
        what = f"「{d['raw']}」= {_span(d['start'], d['end'])}{guess}"
        if not heads_:
            out.append(f"    - {what}：这一行行首没有段可比")
        elif not bars:
            out.append(f"    - {what}：这只股票 round 文件里没有交易日，只列日期：行首 "
                       + "、".join(f"{w} {_span(*sp)}" for w, sp in heads_))
        else:
            out.append(f"    - {what}：" + "；".join(_against_text(d, w, sp, bars) for w, sp in heads_))
    if odd:
        out.append(f"    - 像日期、没按日期认的写法：{'、'.join(f'「{x}」' for x in odd)}（只认 YYYY-MM-DD 与 MM-DD，"
                   "这几处没对照，自己看）")
    return out


def _landing_text(r: Mapping) -> str:
    """现象时段在一个买点日上的落点(heads.landing)写成一句。"""
    if r["visible"] is None:
        return f"整段在这天之后（当天看不到 {r['after']} 根）"
    text = f"截到当天 {_span(*r['visible'])}" + (f"，之后 {r['after']} 根当天看不到" if r["after"] else "")
    nodes = " + ".join(f"`{n['node']}` {n['count']} 根（{_span(*n['span'])}）" for n in r["nodes"])
    text += f"；落在 {nodes}" if nodes else "；一根也不落在这一次的各段里"
    text += f"；这一次各段之外 {r['outside']} 根"
    if r["others"]:
        text += "，那几天 app 认出的别的事件：" + "、".join(f"`{o['node']}` {_span(*o['span'])}" for o in r["others"])
    return text


def _line_landing(fb: Mapping, line: Mapping, buys: Optional[AppBuys], verdicts: Mapping, pos_map: Mapping,
                  cuts: Mapping, has_app: bool, version: str = "改之前那一版") -> list[str]:
    """这一行的现象时段在 buys 那一版(version 是它的说法,摘要里是改之前那一版)、逐个买点日的落点
    (heads.landing;只做日期与根数运算,标会话读出)。"""
    st = line.get("stretch")
    if not st or "start" not in fb:
        return []
    head = f"  - 现象时段的落点（{version}，会话读出）："
    why = _no_events(buys, has_app)
    if why is not None:
        return [head + why]
    bars, mine = heads.Bars(buys.dates), cuts.get(fb["symbol"])
    days = match.feedback_check(fb, buys, verdicts.get(fb["id"]), pos_days=pos_map.get(fb["symbol"]), cuts=mine)[1]
    buy_days = sorted({d for v in days.values() for d in v})
    shape = set(match.same_shape_hits(fb, buys, mine))
    out = [head]
    for t in buy_days:
        hits = [h for i, h in enumerate(buys.hits) if t in h.buy_days and (fb["start"] <= t <= fb["end"] or i in shape)]
        done = []
        for h in hits:
            if h.nodes in done:
                continue
            done.append(h.nodes)
            span = heads.stretch_span(st, t)
            out.append(f"    - 买点日 {t}：" + _landing_text(heads.landing(span, t, h, buys.node_spans, buys.node_names, bars)))
            user = heads.hit_user_spans(h, mine or ())
            if user:
                out.append("      - 按你的切法：" + _landing_text(heads.landing(span, t, h, buys.node_spans,
                                                                                 buys.node_names, bars, user)))
    if not buy_days:
        span = heads.stretch_span(st, fb["end"])
        ev = [(n, sp) for n in buys.node_names for sp in buys.node_spans.get(n, ()) if heads.overlap(sp, span)]
        out[0] += (f"这一处在{version}没有买点日；和现象时段共用 K 线的事件：" +
                   ("、".join(f"`{n}` {_span(*sp)}" for n, sp in ev) if ev else "没有"))
    return out


def _digest_lines(ctx_link, samples: Mapping, feedback: Mapping, buys: Mapping, verdicts: Mapping, pos_map: Mapping,
                  cuts: Mapping, has_app: bool, features, history: Optional[Mapping]) -> list[str]:
    """「逐行的行首」一节:这个 pattern 带 lines 的每条记录,逐行列出原话、引用与引用之外的字、行首(挂的 node 与
    对着的切法记录、现象时段)、共享标识与出处、原话日期与行首的逐头对照、现象时段逐买点日的落点。没有就不出这一节。
    引用照 feature_checks.record_places 认(features、history 是这一轮定格时的特征清单与名字历史),号按这一行里的
    位置数。"""
    recs = _lined_records(samples, feedback)
    if not recs:
        return []
    lines = ["## 逐行的行首", "",
             "带 lines 的记录逐行列出（行号就是账本里记读法用的 `<记录编号>/<行号>` 的行号；引用按这一行里的位置编号，"
             "主动引用、自动匹配一起数，没接上的主动引用也占号，退出的不占号）。"
             "行首里没动的那一头跟着 app 走；拨过、认可、否认、补认都在对着的切法记录里。", ""]
    for kind, rec in recs:
        places = feature_checks.record_places("sample" if "date" in rec else "feedback", rec["id"], rec, features,
                                              history)
        near = _record_near(rec)
        lines.append(f"### {rec['id']}（[{rec['symbol']} {_span(*near)}]({ctx_link(rec['symbol'], near[0])})，{kind}）")
        b = buys.get(rec["symbol"])
        bars = heads.Bars(b.dates if b is not None else ())
        mine = _cuts_of(rec, cuts)
        for k, line in enumerate(rec["lines"], 1):
            lines.append(f"- 第 {k} 行：" + (f"「{heads.line_text(line)}」" if line.get("body") else "（只拨不写，没有字）"))
            here = [p for p in places if p.line == k]
            if here:
                rest = feature_checks.outside_text(heads.line_text(line), here)
                lines.append(f"  - 引用：{_mention_words(here)}；引用之外的字："
                             + (f"「{rest}」" if rest.strip() else "没有"))
            day = heads.record_day(rec)
            blocks = [(blk, heads.block_cut(blk, mine, day)) for blk in line.get("nodes") or ()]
            said = [_block_text(blk, *heads.block_cuts(blk, mine, day)) for blk, _ in blocks]
            lines.append("  - 行首：" + ("；".join(said) if said else "没挂 node"))
            if line.get("stretch"):
                lines.append(f"  - 现象时段：{_stretch_text(line['stretch'])}")
            more = ([f"共享标识 `{line['issue']}`"] if line.get("issue") else []) + \
                   ([f"挑来自 {line['from']}"] if line.get("from") else [])
            if more:
                lines.append("  - " + "；".join(more))
            lines += _line_dates(rec, line, blocks, bars)
            if kind in ("反馈", "盲看标记"):
                lines += _line_landing(rec, line, b, verdicts, pos_map, cuts, has_app)
        lines.append("")
    return lines


def _hanging_lines(cut: Mapping, symbol: str, recs: list) -> list[str]:
    """挂着这份切法记录(在股票 symbol 上)的行:「<记录编号> 第 k 行」(行首挂的这个 node 对得上它的)。"""
    return [f"{rec['id']} 第 {k} 行" for _, rec in recs if rec["symbol"] == symbol
            and ("app_id" not in rec or rec["app_id"] == cut["app_id"])
            for k, line in enumerate(rec["lines"], 1)
            if any(heads.block_hits_cut(b, cut, heads.record_day(rec)) for b in line.get("nodes") or ())]


def _digest_cuts(cuts: Mapping, samples: Mapping, feedback: Mapping, buys: Mapping, has_app: bool,
                 conds: list) -> list[str]:
    """「切法记录」一节:这个 pattern 的全部切法记录(含不挂反馈、不挂样本的),按股票 × node 排,每份列出说了什么、
    写下时见到的段、挂着它的行、改之前那一版的状态、账本里这个 node 的切法行;末尾是每次形状的切法汇总与两两之间的
    边界关系(只按日期算)。没有切法记录就不出这一节。"""
    if not cuts:
        return []
    recs = _lined_records(samples, feedback)
    lines = ["## 切法记录", "",
             "这个 pattern 的全部切法记录，按股票 × node 排。「改之前那一版」照每版核对的事实写（差几根 = app 减你的，"
             "负数是 app 早；归类名照原样）；算不算对上由你按这一头是谁定的判。", ""]
    checks: dict = {}
    for sym in sorted(cuts):
        lines.append(f"### {sym}")
        b = buys.get(sym)
        for c in cuts[sym]:
            lines.append(f"- `{c['node']}` {c['id']}：{_cut_said(c)}")
            wrote = [f"见到的段 {_spans_text(c['seen'])}（app 版本 {c['app_ver']}）" if c["seen"] else "没绑事件组"]
            if c.get("ref"):
                wrote.append(f"这次形状的基准 event 起止 {_span(*c['ref'])}")
            if c.get("note"):
                wrote.append(f"你写的一句「{c['note']}」")
            lines.append("  - 写下时：" + "；".join(wrote))
            hang = _hanging_lines(c, sym, recs)
            if "sample_date" in c:            # 补认记下了说它的那个正样本
                lines.append(f"  - 来源与挂着它的行：样本日 {c['sample_date']} 的正样本上补的（记录里存着）；挂着它的行：" +
                             ("、".join(hang) if hang else "没有（那个样本已删，或那一行已不挂这个 node）"))
            elif c.get("add"):                # 补认只在正样本上新补;这份没记样本日,只能按同一次形状认
                lines.append("  - 来源与挂着它的行（这份补认没记样本日，只能按挂着它的行推）：" +
                             ("从这几行的行首补的：" + "、".join(hang) if hang else
                              "没有：挂它的那一行已删或不再挂这个 node，或它连基准 event 起止也没带，哪一行都认不回"))
            else:
                lines.append("  - 来源与挂着它的行（记录里不存它从哪起，只能按挂着它的行推）：" +
                             ("从这几行的行首拨的：" + "、".join(hang) if hang else
                              "不挂反馈、不挂样本：从副图 band 上起的，或挂它的反馈已删"))
            lines.append("  - 改之前那一版：" + _check_text(c, b, has_app))
            if has_app and b is not None and b.node_names:
                checks[c["id"]] = check_cut(c, b)
            rows = [r for r in conds if r.get("where") == f"{c['node']}.cut"]
            lines.append(f"  - 账本里 `{c['node']}.cut` 的切法条件：" +
                         ("；".join(f"「{_cond_text(r) or '没写'}」" for r in rows) + "（全文见「账本」一节）" if rows else "没有"))
        lines.append("")
    lines += ["### 每次形状的切法汇总", ""]
    shown = 0
    for sym in sorted(cuts):
        b = buys.get(sym)
        bars = heads.Bars(b.dates if b is not None else ())
        for group in heads.shape_groups(cuts[sym], checks):
            if len(group) < 2:
                continue
            shown += 1
            ref = next((c["ref"] for c in group if c.get("ref")), None)
            lines.append(f"- {sym} " + (f"基准 event 起止 {_span(*ref)} 那次形状" if ref else "同一次形状") + "："
                         + "、".join(f"{c['id']} `{c['node']}` {_CUT_FORM[heads.cut_form(c)]}"
                                     + (f" {_span(*cut_span(c))}" if cut_span(c) else "") for c in group))
            if not bars:
                lines.append("  - 这只股票 round 文件里没有交易日，两两之间的关系算不出")
                continue
            for pr in heads.shape_pairs(group, bars):
                rel = pr["rel"]
                how = {"overlap": f"重叠 {rel['count']} 根", "adjoin": "相接（后一段起点是前一段终点的下一根）",
                       "gap": f"中间空着 {rel['count']} 根"}[rel["kind"]]
                lines.append(f"  - `{pr['a']['node']}` 与 `{pr['b']['node']}`：{how}；起点差 {rel['start_diff']} 根、"
                             f"终点差 {rel['end_diff']} 根（哪两头该是同一条边界由你按拓扑判）")
    if not shown:
        lines.append("每次形状上都只有一份切法记录，没有两头可比。")
    return lines + [""]


def _digest_pos_conflicts(ctx_link, samples: Mapping, picked: Mapping, cuts: Mapping) -> list[str]:
    """「正样本冲突候选」一节(heads.pos_conflicts):你的正样本日(并进了对话里对整天说的正判断,ledger.merge_samples)
    落进了你给的段(切法记录的段、现象时段)的。只在有切法记录或现象时段时才出这一节。"""
    stretches: dict = {}
    for fid, fb in picked.items():
        for k, line in enumerate(fb.get("lines") or (), 1):
            if line.get("stretch"):
                stretches.setdefault(fb["symbol"], []).append((fid, k, line["stretch"], fb["end"]))
    if not cuts and not stretches:
        return []
    found = []
    for sym in sorted(set(cuts) | set(stretches)):
        pos = [s for s in samples.values() if s["symbol"] == sym and s["judgment"] == "pos"]
        found += heads.pos_conflicts(pos, cuts.get(sym, []), stretches.get(sym, []))
    lines = ["## 正样本冲突候选", ""]
    if not found:
        return lines + ["没有：你的正样本日都不在你给的段（切法记录的段、现象时段）里。", ""]
    lines.append("你的正样本日落进了你给的段的，逐个列出（只按日期算；那天按拓扑还能不能买、算不算冲突由会话判）：")
    for x in found:
        s = x["sample"]
        if x["what"] == "stretch":
            what = f"{x['source'][0]} 第 {x['source'][1]} 行的现象时段 {_span(*x['span'])}"
        else:
            c = x["source"]
            what = f"{c['id']} `{c['node']}` " + {"cut": "你的段", "deny": "否认的那段", "add": "补认的那段"}[x["what"]] \
                   + f" {_span(*x['span'])}"
        lines.append(f"- [{s['symbol']} {s['date']}]({ctx_link(s['symbol'], s['date'])}) {s['id']} 落进 {what}")
    return lines + [""]


def _digest_retranslate(session: Mapping, state: Mapping, pattern: str, history: Optional[Mapping]) -> list[str]:
    """「要重译」一节:账本里出处变了的译法(条件读定义的那一句、对他某一行话取的读法;retranslate.stale,按这一轮
    定格时的标注比)。这一轮照现在的字重记,下一轮就不再出现;没有就不出这一节。"""
    items = retranslate.stale(session, state, pattern, history)
    if not items:
        return []
    return ["## 要重译", "", "出处变了，旧译法不再照着读；照现在的字重译、重记（不改 app 的也重记一次）：",
            *retranslate.lines(items), ""]


def round_digest(pattern: str, round_path, link_base: Optional[str] = None, *,
                 cfg: Optional[dict] = None, registry=None, mapping_file=None) -> str:
    """这一轮的输入摘要:会话动手之前要看的东西,一次读齐,返回 Markdown(给会话读,不直接给用户)。

    固定在 start_round 之后、改 app 之前调。pattern 须与 round 文件一致;round_path 是 start_round 写的文件;
    link_base 是落在 compare 的链接前缀(缺省 `http://localhost:<配置的 frontend_port>/`)。

    口径:标注取这一轮定格时的(read_annotations(as_of=round 文件里新快照的 seen)),定格之后用户再改的不进来;
    反馈状态与样本结论一律用 round 文件里存的买点算(改之前的 app)——所以改完 app 之后再调,状态也不变(看改后的
    用 version_diff)。唯一重跑 app 的是「还没评的日子」的条件格与事实(要事件上的字段,round 文件里没有):
    只跑有还没评日子的反馈所在的股票,且只在 app 自定格以来没改过(版本指纹和 round 文件的相同,现在的 app 就是
    改之前那一版)时算;改过就写明算不了(NO_RUN_CHANGED),不拿新版的读数配旧版的日子。

    各节:
    - 定义:pattern 定义原文;这个 pattern 此刻用到的特征(feature_checks.used_features,口径见它的模块说明「用到」:
      mapping、样本收的框与属性、pattern 定义、样本原话、反馈原话五个来源),各带编号、名字、用在哪几处、定义原文、
      对到的 node,分对到 node 的、还没对到 node 的(只在反馈原话、负样本原话里用到的不进这张清单)、只在反馈原话、
      负样本原话里用到的三组;会话每轮都读这一节,别的特征用到才读;
    - 按特征分组(feature_checks.by_feature,口径见它的模块说明「按特征分组的口径」):这个 pattern 用户写的五种文字
      (feedback 原话、sample 原话、pattern 定义、全部特征的定义、样本收的框的 note)里每个被引用的特征一组,带三种
      次数(样本上有它、因它失败、sample 原话里说到,各算各的)、定义原文、主动引用与自动匹配分开列的各处(记录种类、
      第几行、写的是旧名的标出;用户自己挑的反馈另写行首与状态),负样本原话、盲看标记原话里的单列;随后没接上的
      主动引用(按字成组)、带 lines 的反馈里没有引用的行(按行成组)、两种对不上(正样本原话说到、它收的框里没有;
      原话引用了 X、X 的定义把这一天列为不算)、重名的特征;
    - mapping:app 名、notes、mapping 自身的问题、会话段的问题;
    - 账本:账本现在的值(_ledger,旧格式在内存里转好):条件(读定义的哪一句、读哪一段、门槛、理由)、现在作数的原因
      标签、他说的只管一处的值(逐天与答题之外的,和定格时页面上的取晚的)、待办;
    - 要重译:出处变了的译法(条件读定义的那一句他改了、读法所指的那一行改了字;retranslate.stale,按定格时的标注
      比);照现在的字重记一次就不再出现,没有就不出这一节;
    - 提到特征名、没引它任何一条的条件(K6,feature_checks.unlinked_mentions);
    - 上一轮以来的变化:pattern_changes(上一轮定格的状态 → 这一轮定格的状态),含全部特征的定义改动(改前改后
      全文、改了哪一段第几条)、特征的新建(只有名字的并成一行)与删除、改名(一次改名一项:从什么改成什么、这个
      pattern 里换了几处主动引用,那几处不再逐条报原话改过)、自动匹配开关、退出的增删(行里的、文字之外的)、
      pattern 定义里引用的增删、逐行的行首与原话(第几行、改前改后)、共享的一行各处一起改了哪几处、切法记录的增删改
      (start、end 写认可没有;转成现象时段删掉的那份指回那一行),没有上一轮时注明;
    - issue:来源是 picked 的反馈按 issue 分组(带同一个 issue 值的为一组,不带的各自一组、用反馈编号当名字)。
      每组:nodes、note 全文(旧反馈的 note 有几行时逐行标出行号)、账本里 from 含它任一处编号的
      条件(现在的值写成一句);各处:链接、
      target(写反馈时存下的基准 event 起止,并排写改之前那一版同一次形状的基准 event 起止,不同标「已挪动」)、
      状态、会话标签、按天拆开的买点日(判法 feedback_check 的五组:范围里在买、说过还算、同一次形状上还没评、说过不算、同一次形状上是
      用户正样本日的)、范围里用户自己的正样本、编号、相对上一轮是新标的还是内容(note、点出的 node、issue)改过。
      有处还在买的组在前,有还没评或 lost 的其次。末尾「还没评的日子」(逐天材料,条件格与事实照上面「口径」算,
      按字面读那一格问到那一轮再判;正样本日照列、不出题)
      与「还算与正样本冲突的日子」;
    - 以下三节只在标注里有带 lines 的记录或切法记录时才出(没有这两样的标注上没有这几节),事实都用 round 文件里改
      之前那一版的事件算(round 文件里这只股票没存各 node 的事件时写「核不了」),只做日期、K 线根数和 node 名的
      运算(heads.py),不认事件类型、不判对错:
      - 逐行的行首(有带 lines 的记录时):反馈、盲看标记、样本逐行写原话、引用与引用之外的字、行首挂的 node(见到的段、
        从哪来、对应的基准 event 起止、app 版本)与对着的切法记录说了什么(拨过 / 认可 / 否认的那份与补认那份都列,
        heads.block_cuts)、现象时段、共享标识与出处;原话里的日期和这一行行首的段逐头对照(heads.text_dates /
        against);反馈的现象时段逐个买点日的落点(截到当天、落在这一次各 node 几根、各段之外几根与那几天别的事件,
        有切法记录的按用户的段再算一遍;heads.landing);
      - 切法记录(有切法记录时):按股票 × node 排,含不挂反馈、不挂样本的;每份写说了什么(拨过 / 认可 / 否认 /
        补认)、写下时见到的段与 app 版本、ref、note、挂着它的行、改之前那一版的事实(cut_check.check_cut)、账本里
        这个 node 的 `<node>.cut` 条件;末尾「每次形状的切法汇总」:同一次形状上有两份以上的,两两之间重叠 / 相接 /
        空档几根、起点终点各差几根(heads.shape_groups / shape_pairs);
      - 正样本冲突候选(有切法记录或现象时段时):用户自己的正样本日(含他在对话里对整天说的正判断)落进切法记录的段
        或现象时段的(heads.pos_conflicts);
    - 样本:这个 pattern 的全部样本(并进他在对话里对整天说的判断,ledger.merge_samples;被更晚的对话值盖掉的页面
      样本不列),和 app 相反的(正样本没买到、负样本买了)排前;每张:结论(一致 / 相反 / 没比)、链接、judgment、
      match、编号、note,以及它收的成员框(编号、特征名、起止、属性、note);对话里说的那几张写原话、时刻和它盖掉的
      页面样本,没有 note 与框;
    - 没比的:读不到行情的股票。
    反馈记录里若带着 answer、dag(见 store 模块说明「反馈」),这里不输出:它们不表示任何意思,不拿来分类。

    round 文件是在还没有 app 时定格的(app_id 为 None):照出定义、变化、样本,状态与结论都写「没比」(建好 app
    之后各样本的结论看 version_diff 的第一版);这时若已经建好了 mapping,mapping 与账本两节照它现在的
    样子出。不写 mapping、不写标注。

    mapping_file:给了就读这份 mapping 文件(同一个 app 换一份 mapping,如在副本上试跑),mapping、账本两节都照它;app 仍由注册表里写这个 pattern 的那份 mapping 找(找不到 → ValueError)。
    """
    cfg = load_config() if cfg is None else cfg
    registry = _registry() if registry is None else registry
    rnd = _read_round(pattern, round_path)
    link_base = _link_base(cfg, link_base)
    found = _find_mapping(pattern, registry)
    m = found[0] if found is not None else None
    if mapping_file is not None:
        if found is None:
            raise ValueError(f"没有哪个已注册 app 的 mapping.yaml 写了 pattern {pattern!r}:读不了 {mapping_file}")
        m = mapping_mod._read_one(m["app"], found[1], path=Path(mapping_file))
        if m is None:
            raise ValueError(f"mapping 文件不存在: {mapping_file}")
    prev, snap = rnd["prev"], rnd["snapshot"]
    has_app = rnd["app_id"] is not None

    read = read_annotations(cfg, as_of=snap["seen"])
    state = read["state"]
    session = (m or {}).get("session") or {}          # 会话段写坏时 mapping 读出的 session 就是 None
    # 两次定格之间写进去的旧反馈标准化那一批:上一轮的标注先换成那一批写之后的样子,结构改动不读成用户改了意见
    state_prev, std = (standardized.prior_state(cfg, prev["seen"], snap["seen"]) if prev else (None, []))
    samples, feedback = _pattern_objects(state, pattern)
    picked = {i: f for i, f in feedback.items() if own_feedback(f)}
    f_prev = None
    if state_prev is not None:      # 改名一起换的主动引用先换进上一轮的标注,不读成「内容改过」(changes.renamed_old)
        f_prev = {i: f for i, f in _pattern_objects(renamed_old(state_prev, state, pattern)[0], pattern)[1].items()
                  if own_feedback(f)}
    boxes = {b["id"]: {**b, "symbol": c["symbol"]} for c in state["charts"] for b in c["boxes"]}
    features = {f["id"]: f for f in state["features"]}
    buys = {s: AppBuys.from_dict(d) for s, d in rnd["buys"].items()}

    def link(symbol: str, date: str) -> str:
        return _link(link_base, pattern, symbol, date)

    head = [f"# {pattern} 这一轮的输入", "",
            f"- 口径：这一轮定格时的标注（定格于 {snap.get('at', '?')}）配改 app 之前的买点；"
            "定格之后用户再改的标注、改完 app 之后的买点都不在这里"]
    if has_app:
        head.append(f"- app：`{rnd['app_id']}`")
    else:
        head.append("- app：定格时还没有 app，没有买点可比，下面的状态、结论都是「没比」")
    head.append("- 上一轮：" + (f"有定格（{prev.get('at', '日期没记')}）" if prev else "没有（第一轮）"))
    if rnd["unavailable"]:
        head.append(f"- 读不到行情、没比的股票：{'、'.join(sorted(rnd['unavailable']))}")
    if read["conflicts"] or read["violations"]:
        head.append(f"- 标注里有 {len(read['conflicts'])} 条冲突、{len(read['violations'])} 条违规"
                    "（read_annotations 的 conflicts、violations），先看一眼")
    if not read["fingerprint"]["consistent"]:
        head.append("- 标注记下的数据指纹和本机的训练段副本对不上（或本机读不到指纹）")
    if m is not None and m["session_problem"] is None:
        written = (m["session"] or {}).get("snapshot") or {}
        if (written.get("seen"), written.get("samples")) != (snap["seen"], snap["samples"]):
            head.append(f"- 注意：{m['app']} 的 mapping.yaml 里的定格不是这一轮开头那份，先写上")
    head.append("")

    tail = ["## 没比的", ""]
    if not has_app:
        tail.append("还没有 app，全部没比。")
    elif rnd["unavailable"]:
        tail += [f"- {sym}：{why}" for sym, why in sorted(rnd["unavailable"].items())]
    else:
        tail.append("没有读不到行情的股票。")
    cuts = match.pattern_cuts(state, pattern)
    ledger = _ledger(session, read, pattern)
    led_session, _, verdicts, conds = ledger
    merged_samples = L.merge_samples(samples, session, read, pattern)     # 并进他在对话里对整天说的判断(正负都有)
    pos_map = _pos_samples(merged_samples)
    now = {fid: (_fb_status(fb, buys, verdicts, pos_map, cuts) if has_app else "na") for fid, fb in picked.items()}
    history = read["name_history"]["by_name"]
    uses = feature_checks.used_features(state, pattern, m, history=history)
    # 逐天材料的条件格与事实要跑 app:日子取自 round 文件里改之前的买点,所以只在 app 自定格以来没改过时用现在的
    # app 算(它就是改之前那一版);改过就不混算,写明算不了
    runs, no_run = {}, NO_RUN
    if has_app and found is not None and m is not None:
        if app_ver(found[1]) == rnd["app_ver"]:
            runs = _day_runs(found[1], cfg, _unjudged_symbols(picked, buys, verdicts, pos_map, cuts), m["reference"])
        else:
            no_run = NO_RUN_CHANGED
    return "\n".join(head + _digest_definitions(state, pattern, m, uses)
                     + _digest_features(state, pattern, set(uses), history=history, ctx_link=link,
                                        now=now if has_app else None, cuts=cuts,
                                        dates={sym: b.dates for sym, b in buys.items()})
                     + _digest_mapping(m, read, pattern) + _digest_retranslate(led_session, state, pattern, history)
                     + _digest_unlinked(state, m)
                     + _digest_changes(state_prev, state, pattern, standardized.change_items(std, pattern))
                     + _digest_issues(link, picked, f_prev, merged_samples, buys, has_app, m, cuts, ledger=ledger,
                                      runs=runs, no_run=no_run)
                     + _digest_lines(link, samples, feedback, buys, verdicts, pos_map, cuts, has_app,
                                     features=state["features"], history=history)
                     + _digest_cuts(cuts, samples, feedback, buys, has_app, conds)
                     + _digest_pos_conflicts(link, merged_samples, picked, cuts)
                     + _digest_samples(link, merged_samples, boxes, features, buys, has_app) + tail)
