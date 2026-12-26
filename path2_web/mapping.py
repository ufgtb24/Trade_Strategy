"""compare 用的 mapping 文件(暂行的最小形式):会话为验证 V-S1 手工写,说明一个标注里的 pattern 用哪个 app、
app 的哪个 node 认用户的哪个特征,另可附几句给用户看的说明(notes)。不写特征的级。

为什么放在 app 目录里
--------------------
mapping 随 app 进 git,不进标注文件:标注文件只由工具写,会话不写;app 改版时 mapping 跟着改。

文件位置与格式
--------------
`path2_apps/<app>/mapping.yaml`,和这个 app 的 `dag_spec.py` 在同一个目录。有这个文件,这个 app 就是文件里
那个 pattern 的 app;一个 app 最多对一个 pattern。

    # compare 用的 mapping(暂行)
    pattern: 放量突破          # 标注里的 pattern 名,和顶栏 pattern 下拉里的一字不差
    reference: bo             # 基准 node:这个 pattern 的「这一次」以哪一段为准(必有)
    features:                 # 特征编号: 认它的 node(app 的 node_id)
      w-pc-3: bo
      w-pc-7: tb_seg
      w-pc-9: bo
    feature_wheres:           # 可选。特征编号: 认它的那条 where(node.where 名);不写的就是上面那个 node 本身认它
      w-pc-9: bo.vol_big
    notes:                    # 可选。node 或 node.where 名: 一句给用户看的话
      bo: 放量突破那一根
      bo.vol_big: 放量

- reference(必有)是这个 app 的基准 node(path2/GLOSSARY.md 的 reference node):node_id,判据是依赖关系——它挪了,
  其余各段都得跟着挪;可以是不参与求解的子 node(new_step 的 step 是 plateau 的子段),但只能是独立 node 或
  独立 node 的直接子结构 node(单股预览的序列化只挖一级子段,页面看不到更深的,前后端取基准 event 都只到这一级)。
  整族反馈写下时存这一族基准 event 的起止,判状态时比当前 app 的基准 event 和它有没有共用 K 线
  (path2_web/annotation/match.py 的 feedback_status)。后端只比日期,不认它是哪种走势;
- 特征编号是词表里的编号(`w-<机器名>-<n>`),不是特征名:用户改特征名不影响 mapping。会话从
  `path2_web.annotation.store.read_annotations(load_config())["state"]["features"]` 查编号;
- 一个特征只对一个 node;几个特征可以对同一个 node;
- feature_wheres(可选)把两种「认」分开:说一段走势的特征,node 找到的就是它(plateau 找的就是「站上新平台」),只写
  features;说某一段的性质的特征(「放量」「稳定」),认它的是一条 where,node 只是它说的那一段,没满足的也还是这个
  node 的 event,features 写那一段,这里再写那条 where。where 可以挂在别的 node 上(new_step 的「稳定」说的是 new_plat
  那一段,where 挂在父 node 上:plateau.settled)。键要在 features 里,值是 dag 里有的 `node_id.where 名`;
- mapping 只决定行名后面写什么,不决定画不画:compare 的副图就是主视图那张,app 的每个 node 照常各占一条 band;所在的组
  (根 node 和它的子 node)里没有 node 写进 features 的,band 表头挂 app_only;
- notes 只是附注,不影响谁认哪个特征:界面上 where 名、node 名是 app 的英文标识符,用户对不上自己定义里的词,
  notes 用用户定义里的原话(或一句只描述 app 当前做法的话)写给它们,前端在 compare 的 diagnose 与框的 level 行里
  node 名、条件名旁显示。
  键是 node_id(说这个 node),或 `node_id.where 名`(说这个 node 上的一条 where;where 名即 NodeSpec.where
  的 clause_id,同名 where 挂在几个 node 上时各写各的)。不写数字(实测值、门槛),说明里只给类别。

会话段(可选,顶层键 session):会话的账本,由会话经 path2_web/annotation/ledger.py 写(它要求会话段是文件里最后
一个顶层键),后端原样带给前端(纯投影,同 notes)。有两种格式:
- 新格式(有 format 键):只存现在的值,形状、取值和形状检查都在 path2_web/annotation/ledger.py 的模块说明与
  shape_problems,本模块只把检查转给它;
- 旧格式(没有 format 键):下面这四块。读的人要「现在的值」(逐天判断、原因标签)时一律经 ledger.read_session,两种
  格式都读成新形状。

    session:
      snapshot:                 # 每轮开头定格
        seen: {pc: 171, upc: 0} # 每台机器从 1 起连续到齐的最大批次序号(读标注结果的 machines[机器].through)
        samples: [s-pc-3, s-pc-9]   # 这个 pattern 当时的样本编号
        at: "2026-11-10"        # 可选:定格那天(现实日期,不是行情日期;不加引号也行,带出时转成字符串)
      conditions:               # 由反馈、负样本 note、盲看理由推出的条件
        - {where: plateau.no_chase, from: [f-pc-1], state: "unmeasured 2026-11-10 用户同意新加"}   # state 见下
      tags:                     # 还红着或 lost 的反馈的原因标签
        f-pc-1: for_tuning
      verdicts:                 # 用户对反馈逐天说的「还算」「不算」(只记用户的话)
        f-pc-92: {upheld: [2025-05-08, 2025-05-09], cleared: []}

- 四个子键都可省;snapshot 写了就必须有 seen({机器名: 非负整数})和 samples(编号数组);conditions 每项恰好
  where(非空字符串)、from(编号数组)、state(字符串)三个键。state 以一个开头词起头,后面跟日期和理由;开头词共
  九个(from_definition / from_choice / by_session / unmeasured / for_tuning / declined / not_worth / noted /
  pending),表和各自的意思在 path2_web/annotation/ledger.py 的 HEADS,由会话账本的写入模块校验,本模块不校验
  (形状检查里 state 只要是字符串);tags 是 {反馈编号: 标签},标签取 SESSION_TAGS
  之一:unhandled 还没处理 / for_tuning 留给调参 / not_worth 量过不值得加 / hindsight 当天看不出(事后才看得出) /
  accepted 用户说过接受 / redefined 定义改过(挂了它的反馈不再算朱红,见 path2_web/annotation/match.py 的 is_red);
- verdicts 是 {反馈编号: {upheld: [日期], cleared: [日期]}}:用户对这条反馈逐天下的判断,upheld 是「还算」(这天 app
  在买就还算这条的错),cleared 是「不算」(这天不计)。两个键都可省(省了当空);日期写 YYYY-MM-DD,加不加引号都行
  (不加引号被 YAML 读成日期,带出时转成字符串);同一天不能既 upheld 又 cleared。它只决定反馈的颜色(判法见
  path2_web/annotation/match.py 的 feedback_check),不进 app 的条件;
- 形状问题只记进 session_problem(一句英文;悬停用的两版在 session_problem_bi),不进 problem:会话段写坏了
  不影响 compare 用这个 mapping;
  这时 session 为 None。没写会话段时 session、session_problem 都是 None;
- 反馈编号、样本编号在不在标注里由前端核对(后端不读标注);where 不对着 dag 查(推出的条件可能还没写进 app)。

compare 怎么用它(前端):当前 pattern 恰好有一个没有问题的 mapping 时,`compare` / `app` 两档可用;
compare 的用户区只有这张图上画过框的特征轨,map 了的轨标题写 `→ node`(由 where 认的后面再写 where);
样本、框和 app 怎么对、认没认出,按样本日 / 框终点那天配对那一格读(path2_web_ui/src/stores/compare.ts)。
app 模式与 compare 的 band 表头都在 node 名后写对到它的特征名,由 where 认的写在 where 后面。

读的时候查出来的问题(problem,一句英文;悬停用的两版在 problem_bi;有问题的 mapping 不能用:compare 叠加与反馈状态
都停用):
- 文件读不懂、pattern 不是非空字符串、features 不是「字符串 → 字符串」;
- 没写 reference、reference 不是非空字符串,或它指的 node 不在这个 app 的 dag 里(含指向子结构 node 的子 node);
- features 里的 node 不在这个 app 的 dag 里;
- feature_wheres 不是「字符串 → 字符串」,键不在 features 里,或值不是 dag 里有的 `node_id.where 名`;
- notes 不是「非空字符串 → 非空字符串」,或键指向 dag 里没有的 node / 那个 node 上没有的 where;
- 两个 app 的 mapping 写了同一个 pattern(哪个都不能用,删掉一个)。
特征编号在不在词表里由前端核对(后端不读标注)。

app 要在注册表里(path2_web.discovery):后端启动之后新写的 app,重启后端才认得——用户平常开着的后端随 .py 改动
自动重启,新 app 写完刷新页面就认得;在调试模式下开的后端不会自动重启,要手动重启一次。mapping 文件每次请求都重读。
"""
from __future__ import annotations

import datetime as dt
from pathlib import Path

import yaml

from path2_web.tip_text import bi

MAPPING_FILE = "mapping.yaml"

# 会话段 tags 的原因标签(暂名,待用户认)和各用在哪;ledger.py tag --help 与交还前的检查照它打印。TAG_REDEFINED 由反馈的
# 朱红判法读(path2_web/annotation/match.py 的 is_red),只在这里写一处。
TAG_REDEFINED = "redefined"
TAG_USE = {
    "unhandled": "还没处理,含他选了「先放着」的、这一版改了但还在买的",
    "for_tuning": "条件已有,只差门槛",
    "not_worth": "量过不值得加",
    "hindsight": "当天看不出(事后才看得出)",
    "accepted": "他说过这种可以买",
    TAG_REDEFINED: "他说这条不再作数(挂了它的不再算红;要他现在说着 counts 为 no)",
}
SESSION_TAGS = tuple(TAG_USE)
# 会话段 verdicts 每条反馈下的两个键:用户说「还算」/「不算」的日子。反馈的判法(path2_web/annotation/match.py)读它们。
VERDICT_UPHELD = "upheld"
VERDICT_CLEARED = "cleared"
_VERDICT_KEYS = {VERDICT_UPHELD, VERDICT_CLEARED}
_SESSION_KEYS = {"snapshot", "conditions", "tags", "verdicts"}
_SNAPSHOT_KEYS = {"seen", "samples", "at"}
_CONDITION_KEYS = {"where", "from", "state"}


def mapping_path(mod) -> Path:
    """app 的 mapping 文件:和注册表里的 app 模块(path2_apps/<app>/dag_spec.py)在同一个目录。"""
    return Path(mod.__file__).parent / MAPPING_FILE


def _spec(mod):
    """按当前参数文件建这个 app 的 pattern 声明。"""
    load = getattr(mod, "load_params", None)
    return mod.build_pattern(load()) if callable(load) else mod.PATTERN_DAG


def node_ids(mod) -> tuple:
    """app 的全部 node 名(含子结构 node),按拓扑里的先后。"""
    return tuple(_dag_index(_spec(mod)))


def _dag_index(spec) -> dict[str, set[str]]:
    """app 的 dag:全部 node_id(含子结构 node)→ 这个 node 上 where 的名字。"""
    out: dict[str, set[str]] = {n.node_id: set() for n in spec.to_topology().nodes}
    for n in getattr(spec, "nodes", ()):
        if n.node_id in out:
            out[n.node_id] = {cid for cid, _ in getattr(n, "where", ())}
    return out


def _reference_nodes(spec) -> set[str]:
    """能当基准 node 的:独立 node(没有 produced_by),以及独立 node 的直接子结构 node(模块说明「reference」)。"""
    by_id = {n.node_id: n for n in getattr(spec, "nodes", ())}

    def independent(nid) -> bool:
        return nid in by_id and getattr(by_id[nid], "produced_by", None) is None
    return {nid for nid, n in by_id.items() if independent(nid) or independent(getattr(n, "produced_by", None))}


def _reference(app: str, raw, spec) -> tuple[str | None, dict | None]:
    """mapping 的 reference:(合格时的 node_id,否则 None;问题的两版 bi,合格时 None)。"""
    ref = raw.get("reference") if isinstance(raw, dict) else None
    if not isinstance(ref, str) or not ref.strip():
        return None, bi("reference must name the reference node of the app (a node_id)",
                        "reference 要写这个 app 的 reference node（一个 node_id）")
    if ref not in _reference_nodes(spec):
        return None, bi(f"reference node not in app {app} (or nested too deep): {ref}",
                        f"reference node 不在 app {app} 里（或嵌套太深）：{ref}")
    return ref, None


def _note_key_ok(key: str, dag: dict[str, set[str]]) -> bool:
    """notes 的键:node_id,或 `node_id.where 名`。node_id 本身不含点时才能这样拆;先整串当 node_id 查。"""
    if key in dag:
        return True
    node, sep, where = key.partition(".")
    return bool(sep) and node in dag and where in dag[node]


def _str_list(v) -> bool:
    """非空字符串组成的数组(可以是空数组)。"""
    return isinstance(v, list) and all(isinstance(x, str) and x for x in v)


def _day(v) -> str | None:
    """verdicts 里的一天:YAML 读出的日期(不含时刻),或真实日期的 YYYY-MM-DD 字符串 → 字符串;别的为 None。"""
    if isinstance(v, dt.date) and not isinstance(v, dt.datetime):
        return v.isoformat()
    if isinstance(v, str) and len(v) == 10:
        try:
            return dt.date.fromisoformat(v).isoformat()
        except ValueError:
            return None
    return None


# check: verdict
def _verdicts_problem_bi(verdicts) -> dict | None:
    """会话段 verdicts 的形状问题(两版 bi,英文版即原来的一句英文);形状对时返回 None。规则见模块说明「会话段」。"""
    if not isinstance(verdicts, dict) or not all(isinstance(k, str) and k for k in verdicts):
        return bi("session.verdicts must map feedback ids to {upheld, cleared}",
                  "session.verdicts 要把 feedback 编号对到 {upheld, cleared}")
    for fid, v in verdicts.items():
        if not isinstance(v, dict) or not set(v) <= _VERDICT_KEYS:
            return bi(f"session.verdicts.{fid} must be a mapping with keys upheld / cleared",
                      f"session.verdicts.{fid} 要写成键值表，键只能是 upheld / cleared")
        for key, days in v.items():
            if not isinstance(days, list) or any(_day(d) is None for d in days):
                return bi(f"session.verdicts.{fid}.{key} must be a list of dates (YYYY-MM-DD)",
                          f"session.verdicts.{fid}.{key} 要写成日期的数组（YYYY-MM-DD）")
        both = sorted({_day(d) for d in v.get(VERDICT_UPHELD) or []} & {_day(d) for d in v.get(VERDICT_CLEARED) or []})
        if both:
            return bi(f"session.verdicts.{fid} has days both upheld and cleared: {', '.join(both)}",
                      f"session.verdicts.{fid} 里有的日子既 upheld 又 cleared：{', '.join(both)}")
    return None


# check: verdict
def _session_problem_bi(session) -> dict | None:
    """会话段的形状问题(两版 bi,英文版即原来的一句英文);形状对时返回 None。规则见模块说明「会话段」:新格式
    (有 format 键)转给 path2_web/annotation/ledger.py 的 shape_problem_bi。"""
    if isinstance(session, dict) and "format" in session:
        from path2_web.annotation.ledger import shape_problem_bi
        return shape_problem_bi(session)
    if not isinstance(session, dict) or not set(session) <= _SESSION_KEYS:
        return bi("session must be a mapping with keys snapshot / conditions / tags / verdicts",
                  "session 要写成键值表，键只能是 snapshot / conditions / tags / verdicts")
    snap = session.get("snapshot")
    if snap is not None:
        if not isinstance(snap, dict) or not {"seen", "samples"} <= set(snap) <= _SNAPSHOT_KEYS:
            return bi("session.snapshot must have seen and samples (and optionally at)",
                      "session.snapshot 要有 seen 和 samples（at 可有可无）")
        seen = snap["seen"]
        if not isinstance(seen, dict) or not all(
                isinstance(k, str) and k and type(v) is int and v >= 0 for k, v in seen.items()):
            return bi("session.snapshot.seen must map machine names to batch numbers >= 0",
                      "session.snapshot.seen 要把机器名对到 >= 0 的批次序号")
        if not _str_list(snap["samples"]):
            return bi("session.snapshot.samples must be a list of sample ids",
                      "session.snapshot.samples 要写成 sample 编号的数组")
        if "at" in snap and not isinstance(snap["at"], (str, dt.date)):
            return bi("session.snapshot.at must be a date or a string", "session.snapshot.at 要写成日期或字符串")
    conds = session.get("conditions")
    if conds is not None:
        if not isinstance(conds, list) or not all(
                isinstance(c, dict) and set(c) == _CONDITION_KEYS and isinstance(c["where"], str)
                and c["where"].strip() and _str_list(c["from"]) and isinstance(c["state"], str) for c in conds):
            return bi("session.conditions must be a list of {where, from, state}",
                      "session.conditions 要写成 {where, from, state} 的数组")
    tags = session.get("tags")
    if tags is not None:
        if not isinstance(tags, dict) or not all(isinstance(k, str) and k for k in tags):
            return bi("session.tags must map feedback ids to tags", "session.tags 要把 feedback 编号对到原因标签")
        bad = sorted({str(v) for v in tags.values() if v not in SESSION_TAGS})
        if bad:
            return bi(f"session.tags has unknown tags: {', '.join(bad)}",
                      f"session.tags 里有不认识的原因标签：{', '.join(bad)}")
    verdicts = session.get("verdicts")
    if verdicts is not None:
        return _verdicts_problem_bi(verdicts)
    return None


# check: verdict
def _session_problem(session) -> str | None:
    """会话段的形状问题(一句英文,即 _session_problem_bi 的英文版);形状对时返回 None。
    会话账本的写入(path2_web/annotation/ledger.py)与开轮检查(path2_web/annotation/round_checks.py)读它。"""
    b = _session_problem_bi(session)
    return None if b is None else b["en"]


# check: none — 只是把一条问题记成原字段与两版,不判什么
def _set_problem(out: dict, key: str, b: dict) -> None:
    """记下一条问题:out[key] 是原字段(英文来源,取 b 的英文版),out[key + '_bi'] 是两版。"""
    out[key] = b["en"]
    out[f"{key}_bi"] = b


def _read_one(app: str, mod, path: Path | None = None) -> dict | None:
    """读一个 app 的 mapping 文件;没有文件返回 None。

    返回 {app, pattern, reference, features, feature_wheres, notes, problem, problem_bi, session, session_problem,
    session_problem_bi}(_bi 是悬停说明的两版,见 path2_web/tip_text.py;原字段为 None 时也为 None)。会话段和 reference 在
    任何别的检查之前读:pattern、features 等写坏了(problem 非空)也照样带出会话段与合格的 reference(会话的
    version_diff 不拦 problem,要靠它判整族反馈);会话段的问题只进 session_problem,reference 的问题进 problem
    (别的检查没先报问题时)。reference 不合格时为 None。
    path 缺省是这个 app 的 mapping 文件;会话账本的写入(path2_web/annotation/ledger.py)传它写好、还没换上去的
    临时文件,按同一套检查校验。"""
    path = mapping_path(mod) if path is None else Path(path)
    if not path.is_file():
        return None
    out = {"app": app, "pattern": None, "reference": None, "features": {}, "feature_wheres": {}, "notes": {}, "problem": None,
           "problem_bi": None, "session": None, "session_problem": None, "session_problem_bi": None}
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as e:
        _set_problem(out, "problem", bi(f"{MAPPING_FILE} cannot be read: {type(e).__name__}",
                                        f"{MAPPING_FILE} 读不出来：{type(e).__name__}"))
        return out
    session = raw.get("session") if isinstance(raw, dict) else None
    if session is not None:
        session_problem = _session_problem_bi(session)
        if session_problem is not None:
            _set_problem(out, "session_problem", session_problem)
        else:
            at = (session.get("snapshot") or {}).get("at")
            if isinstance(at, dt.date):   # 不加引号的 at: 2026-11-10 被 YAML 读成日期,转回字符串带出
                session = {**session, "snapshot": {**session["snapshot"], "at": at.isoformat()}}
            if session.get("verdicts") is not None:   # 不加引号的日期同样转回字符串,和买点日比得上
                session = {**session, "verdicts": {fid: {k: [_day(d) for d in days] for k, days in v.items()}
                                                   for fid, v in session["verdicts"].items()}}
            out["session"] = session
    spec = _spec(mod)
    out["reference"], ref_problem = _reference(app, raw, spec)
    pattern = raw.get("pattern") if isinstance(raw, dict) else None
    if not isinstance(pattern, str) or not pattern.strip():
        _set_problem(out, "problem", bi("pattern must be a non-empty string", "pattern 要写成非空字符串"))
        return out
    out["pattern"] = pattern
    feats = raw.get("features")
    if not isinstance(feats, dict) or not all(
            isinstance(k, str) and k and isinstance(v, str) and v for k, v in feats.items()):
        _set_problem(out, "problem", bi("features must map 特征 ids to node ids", "features 要把特征编号对到 node_id"))
        return out
    out["features"] = dict(feats)
    wheres = raw.get("feature_wheres")
    if wheres is not None and (not isinstance(wheres, dict) or not all(
            isinstance(k, str) and k and isinstance(v, str) and v for k, v in wheres.items())):
        _set_problem(out, "problem", bi("feature_wheres must map 特征 ids to node.where names",
                                        "feature_wheres 要把特征编号对到 node.where 名"))
        return out
    out["feature_wheres"] = dict(wheres or {})
    notes = raw.get("notes")
    if notes is not None and (not isinstance(notes, dict) or not all(
            isinstance(k, str) and k and isinstance(v, str) and v.strip() for k, v in notes.items())):
        _set_problem(out, "problem", bi("notes must map node ids or node.where names to non-empty text",
                                        "notes 要把 node_id 或 node.where 名对到非空的文字"))
        return out
    out["notes"] = dict(notes or {})
    if ref_problem is not None:
        _set_problem(out, "problem", ref_problem)
        return out
    dag = _dag_index(spec)
    unknown = sorted(set(feats.values()) - set(dag))
    if unknown:
        _set_problem(out, "problem", bi(f"node not in app {app}: {', '.join(unknown)}",
                                        f"node 不在 app {app} 里：{', '.join(unknown)}"))
        return out
    stray = sorted(k for k in out["feature_wheres"] if k not in feats)
    if stray:
        _set_problem(out, "problem", bi(f"feature_wheres has 特征 that features does not: {', '.join(stray)}",
                                        f"feature_wheres 里的特征没写进 features：{', '.join(stray)}"))
        return out
    gone = sorted({v for v in out["feature_wheres"].values() if v in dag or not _note_key_ok(v, dag)})
    if gone:
        _set_problem(out, "problem", bi(f"where not in app {app}: {', '.join(gone)}",
                                        f"where 不在 app {app} 里：{', '.join(gone)}"))
        return out
    bad = sorted(k for k in out["notes"] if not _note_key_ok(k, dag))
    if bad:
        _set_problem(out, "problem", bi(f"notes refer to nothing in app {app}: {', '.join(bad)}",
                                        f"notes 的键在 app {app} 里找不到：{', '.join(bad)}"))
    return out


def read_mappings(registry) -> list[dict]:
    """全部已注册 app 的 mapping 文件,按 app 名排:[{app, pattern, reference, features, feature_wheres, notes, problem,
    problem_bi, session, session_problem, session_problem_bi}](_bi 见 _read_one)。problem 为 None 才能用;两个 app 写了同一个
    pattern 时,两边都记上问题。
    session / session_problem 见模块说明「会话段」,与 problem 互不影响。"""
    out = [m for app in registry.ids() if (m := _read_one(app, registry.get(app))) is not None]
    by_pattern: dict[str, list[str]] = {}
    for m in out:
        if m["pattern"] is not None:
            by_pattern.setdefault(m["pattern"], []).append(m["app"])
    for m in out:
        others = [a for a in by_pattern.get(m["pattern"], []) if a != m["app"]]
        if others and m["problem"] is None:
            _set_problem(m, "problem", bi(f"pattern also mapped by app {', '.join(others)}",
                                          f"app {', '.join(others)} 的 mapping 也写了这个 pattern"))
    return out
