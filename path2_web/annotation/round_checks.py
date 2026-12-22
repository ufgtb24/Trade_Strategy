"""轮次检查:annotation-round 一轮里答案只取决于磁盘状态的几样,由本模块计算。skill 脚本 `round_state.py`(开头判断)
和 `check.py selfcheck`(改完 app 的自查)是它的命令行外壳;交还前的检查在 path2_web/annotation/backlog.py。

为什么要有它
------------
这些步骤以前由会话照 skill 的文字规则手做,会漏、会凭压缩后的印象做。答案唯一的,每次照同一个做法算;会话只做翻译、
出题这类判断。检查的结果只有两种:通过;或者列出不通过的每一项,每项一句业务话。没有放行开关:是这一轮漏做的,
会话补上重跑到通过;会话认为是这里错了,把受影响的那一处挪出这一轮(path2_web/annotation/move_out.py:记一条毛病、
页面上贴旁注),其余照常走,不停下来等修。

各项
----
- 开头判断 opening(pattern) / resume(round 文件):新开还是续跑、续跑从四步里的哪一步接、先修什么、要问用户什么,
  算成一行结论(新开一轮 / 续跑第几步 / 先修哪一处 / 问用户什么 / 停下告诉用户什么)和判断依据;SKILL 只写照结论
  怎么办。开着的轮与现在第几步照 path2_web/annotation/round_step.py 认(磁盘上记的步)。只读,不写任何文件。
- 自查 self_check(改完 app 之后):app 的测试、app 注册上了且 mapping 与会话段没问题、在一只有正样本的股票上跑看图脚本;
  另打印 app 声明里两样写错不报错的(discovery.declaration_notes):参数默认值和 yaml 不一样、目录名和 pattern_id 不同,不拦;
  再照列「还没对到 node 的特征」(feature_checks.unmapped_features,同摘要「定义」一节),不拦:没有记「这一轮
  不对它」的地方,拦下只会逼会话随手对一个 node;会话每轮读摘要时照它说得出这一轮拿它做什么(SKILL 第 2 步「读齐输入」)。
- 各轮的文件:round_key(按「日期、当天第几轮」排)、load_round、round_files、unreadable_rounds;pending_cuts(账本里待
  实施的改切法,开头判断据此给「新开一轮（只改切法）」)。

各轮的文件(都在 round 文件所在的目录,名字由 round 文件去掉 .json 起)
-------------------------------------------------------------------
- `<R>.json` round 文件(revision.start_round 写)。各轮目录里只该有 round 文件:有读不出、或不是定格写的 .json 时,
  读各轮的函数报 CheckError,开头判断给「停下告诉用户」;
- `<R>.mapping-before.yaml` 定格前存下的 mapping 原样(ledger.freeze_round 写);
- `<R>.handback.md` 交还那几句(backlog.py 存,有它 = 这一轮交还了);一轮走到哪一步记在 `<R>.steps.yaml`(round_step.py);
  早先几轮走完时存的是 `<R>.report.md`(round_step.closing 只看它在不在);
- `opened.yaml` 开轮记号(round_step.py):记了开轮、还没定格;定格时去掉。

各函数都接受显式的路径(round 文件、mapping 文件),cfg、registry 缺省同 revision。
"""
from __future__ import annotations

import importlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Mapping, Optional

import yaml

from path2_web import mapping as mapping_mod
from path2_web.annotation import ledger as L
from path2_web.annotation import revision, round_step, store
from path2_web.annotation.feature_checks import unmapped_features
from path2_web.annotation.ledger import before_path, snapshot_problem
from path2_web.annotation.tool_bugs import DIR_NAME as BUGS_DIR
from path2_web.discovery import declaration_notes
from path2_web.app_run import AppBuys


class CheckError(ValueError):
    """要核对的东西读不出(文件不存在、格式不对、分不清是哪个 app):命令行打印成一句话。"""


@dataclass
class Outcome:
    """一项检查的结果:problems 为空即通过;info 是通过与否都打印的说明。"""
    problems: list = field(default_factory=list)
    info: list = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.problems


# ───────────────────────── 各轮的文件 ─────────────────────────
def round_key(f: Path):
    """round 文件按「日期、当天第几轮」排(第 10 轮排在第 9 轮后面)。"""
    date, _, n = Path(f).stem.rpartition("-")
    return (date, int(n)) if n.isdigit() else (Path(f).stem, 0)


def load_round(round_path, pattern: Optional[str] = None) -> dict:
    """读 round 文件;不存在、读不出、不是定格写的、pattern 对不上 → CheckError。"""
    p = Path(round_path)
    try:
        rnd = json.loads(p.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise CheckError(f"round 文件不存在: {p}") from None
    except (OSError, ValueError) as e:
        raise CheckError(f"round 文件读不出: {p}({type(e).__name__})") from None
    if not isinstance(rnd, dict) or rnd.get("format") not in revision.ROUND_FORMATS:
        raise CheckError(f"不是定格写的 round 文件: {p}")
    if pattern is not None and rnd.get("pattern") != pattern:
        raise CheckError(f"round 文件 {p.name} 是 pattern {rnd.get('pattern')!r} 的,不是 {pattern!r}")
    return rnd


def unreadable_rounds(folder) -> list[Path]:
    """folder 里读不出、或不是定格写的 .json(各轮目录里只该有 round 文件)。"""
    folder = Path(folder)
    out = []
    for f in sorted(folder.glob("*.json"), key=round_key) if folder.is_dir() else []:
        try:
            rnd = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            out.append(f)
            continue
        if not isinstance(rnd, dict) or rnd.get("format") not in revision.ROUND_FORMATS:
            out.append(f)
    return out


def round_files(folder, pattern: str) -> list[Path]:
    """folder 里这个 pattern 的 round 文件(定格写的、pattern 相同),按 round_key 排。有读不出、或不是定格写的
    .json → CheckError(不静默跳过:跳过一轮,数各轮的就会拿错「下一轮」)。"""
    folder = Path(folder)
    bad = unreadable_rounds(folder)
    if bad:
        raise CheckError(f"各轮目录 {folder} 里有读不出、或不是定格写的 round 文件: {'、'.join(f.name for f in bad)}")
    out = []
    for f in folder.glob("*.json") if folder.is_dir() else []:
        rnd = json.loads(f.read_text(encoding="utf-8"))
        if rnd.get("pattern") == pattern:
            out.append(f)
    return sorted(out, key=round_key)


_EMPTY = {"format": L.FORMAT}


def _session_of(session) -> tuple[dict, Optional[str]]:
    """会话段原样(两种格式都行)→ (新形状, 问题);读不出 → (空账本, 一句说明)。"""
    if session is not None and L.format_of(session) == "legacy":
        problem = mapping_mod._session_problem(session)
        if problem is not None:
            return dict(_EMPTY), problem
    try:
        return L.read_session(session).session, None
    except L.LedgerError as e:
        return dict(_EMPTY), str(e)


def _current(pattern: str, registry, mapping_file=None) -> tuple[Optional[dict], object]:
    """写了这个 pattern 的已注册 app:(mapping 读出的结果, app 模块);没有 → (None, None)。mapping_file 给了就读
    它(试跑用:同一个 app,换一份 mapping 文件)。几个 app 写了它 → CheckError。"""
    try:
        found = revision._find_mapping(pattern, registry)
    except ValueError as e:
        raise CheckError(str(e)) from None
    if found is None:
        return None, None
    m, mod = found
    if mapping_file is not None:
        m = mapping_mod._read_one(m["app"], mod, path=Path(mapping_file))
        if m is None:
            raise CheckError(f"mapping 文件不存在: {mapping_file}")
    return m, mod


def _cfg(cfg):
    from path2_web.config import load_config
    return load_config() if cfg is None else cfg


def _defaults(cfg, registry):
    return _cfg(cfg), (revision._registry() if registry is None else registry)


def _state_history_at(cfg, seen) -> tuple[dict, dict]:
    """那组序号时的标注状态与名字历史 by_name(认写着旧名的主动引用要用,同摘要)。"""
    read = revision.read_annotations(cfg, as_of=seen)
    return read["state"], read["name_history"]["by_name"]


def _picked(state: Mapping, pattern: str) -> tuple[dict, dict]:
    samples, fbs = revision._pattern_objects(state, pattern)
    return samples, {i: f for i, f in fbs.items() if store.own_feedback(f)}


# ───────────────────────── 账本里待实施的改切法 ─────────────────────────
def pending_cuts(session: Optional[Mapping]) -> list[str]:
    """账本里待实施的改切法:要单独一轮改切法的待办(single_task 为 cut,ledger.single_tasks)的编号。session 是新形状
    (_session_of 读出的)。开头判断据此判「只改切法」的一轮。旧账本里开头词 pending 的 `<node>.cut` 行,读的时候转成的
    就是这种待办。"""
    return [tid for tid, task in L.single_tasks(session or {}) if task == "cut"]


# ───────────────────────── 自查(改完 app 之后) ─────────────────────────
def _tail(text: str, n: int = 8) -> str:
    lines = [l for l in (text or "").splitlines() if l.strip()]
    return "\n".join("    " + l for l in lines[-n:])


# check: verdict
def self_check(pattern: str, round_path, *, run_tests: Callable, run_look: Optional[Callable], cfg=None, registry=None,
               mapping_file=None) -> Outcome:
    """改完 app 的自查,依次:这个 app 的测试(run_tests(app 目录名) → (过没过, 输出));app 注册上了、mapping 与会话段
    都没问题;在一只有正样本的股票上跑看图脚本(run_look(app, 股票, 日期) → (跑没跑通, 输出);None 就不跑:交还前的检查
    带上自查时不跑它,看图脚本自己坏了会话修不了,不该挡着交还)。另把这一轮标注里「还没对到 node 的特征」
    (feature_checks.unmapped_features,同摘要)与声明里写错不报错的两样(discovery.declaration_notes)照列进 info,不拦
    (模块说明「各项」)。"""
    cfg, registry = _defaults(cfg, registry)
    rnd = load_round(round_path, pattern)
    out = Outcome()
    m, mod = _current(pattern, registry, mapping_file)
    if m is None:
        out.problems.append(f"没有已注册的 app 写 pattern {pattern}(app 没注册上,或 mapping.yaml 读不出):"
                            "跑 round_state.py 看总览")
        return out
    app_dir = Path(mod.__file__).parent.name
    ok, text = run_tests(app_dir)
    if ok:
        out.info.append(f"app 的测试过了(tests/path2_apps/{app_dir})")
    else:
        out.problems.append(f"app 的测试没过(tests/path2_apps/{app_dir}):\n{_tail(text)}")
    out.info += declaration_notes(mod, app_dir)
    if m["problem"] is not None:
        out.problems.append(f"mapping.yaml 有问题(compare 用不了):{m['problem']}")
    if m["session_problem"] is not None:
        out.problems.append(f"mapping.yaml 的会话段读不出:{m['session_problem']}")
    state, history = _state_history_at(cfg, rnd["snapshot"]["seen"])
    samples, _ = _picked(state, pattern)
    buys = {s: AppBuys.from_dict(d) for s, d in rnd["buys"].items()}
    pos = sorted((s for s in samples.values() if s["judgment"] == "pos"),
                 key=lambda s: (revision._verdict(s, buys) != ("matched", True), s["symbol"], s["date"], s["id"]))
    if not pos:
        out.info.append("这个 pattern 没有正样本,看图那一项跳过")
    elif run_look is not None:
        s = pos[0]
        ok, text = run_look(m["app"], s["symbol"], s["date"])
        if ok:
            out.info.append(f"看图脚本在 {s['symbol']} {s['date']}(正样本 {s['id']})上跑通了")
        else:
            out.problems.append(f"看图脚本在 {s['symbol']} {s['date']}(正样本 {s['id']})上跑不通:\n{_tail(text)}")
    unmapped = unmapped_features(state, pattern, m, history=history)
    if unmapped:
        out.info.append("还没对到 node 的特征(不拦;这一轮拿它们做什么,照读齐输入说得出):"
                        + "、".join(f"{w}({name})" for w, name in unmapped.items()))
    out.info += _snapshot_not_written(pattern, round_path, rnd, m)
    return out


def _snapshot_not_written(pattern: str, round_path, rnd: Mapping, m: Mapping) -> list[str]:
    """会话段里没有这一轮的快照时(还没有 app 的一轮建好第一版之后,账本刚有),给一句怎么写;有就不提。"""
    written = (m["session"] or {}).get("snapshot") or {}
    snap = rnd["snapshot"]
    if m["session_problem"] is not None or (written.get("seen"), written.get("samples")) == (snap["seen"], snap["samples"]):
        return []
    return [f"这一轮的快照还没写进账本:跑 ledger.py {pattern} snapshot {_shown(Path(round_path))}"]


# ───────────────────────── 开头判断 ─────────────────────────
@dataclass
class Opening:
    conclusion: str
    basis: list = field(default_factory=list)


def disk_mappings(apps_pkg: Optional[str]) -> dict:
    """app 包目录下每个 `<目录>/mapping.yaml` 写的 pattern 名:{目录名: (文件路径, pattern 或 None)}。"""
    out = {}
    if not apps_pkg:
        return out
    try:
        roots = importlib.import_module(apps_pkg).__path__
    except Exception:
        return out
    for root in roots:
        for f in sorted(Path(root).glob(f"*/{mapping_mod.MAPPING_FILE}")):
            try:
                raw = yaml.safe_load(f.read_text(encoding="utf-8"))
            except (OSError, yaml.YAMLError):
                raw = None
            pat = raw.get("pattern") if isinstance(raw, dict) else None
            out[f.parent.name] = (f, pat if isinstance(pat, str) and pat.strip() else None)
    return out


def _unregistered(registry, mappings: list, disk: Mapping) -> list:
    """磁盘上写了 mapping、却不属于任何已注册 app 的目录:[(目录名, 文件, pattern 或 None)]。"""
    known = {mapping_mod.mapping_path(registry.get(m["app"])).resolve() for m in mappings}
    return [(d, Path(f), pat) for d, (f, pat) in sorted(disk.items()) if Path(f).resolve() not in known]


def _why_unregistered(registry, d: str) -> str:
    errs = registry.errors() if hasattr(registry, "errors") else {}
    return f"原因:{errs[d]}" if d in errs else "注册表没给原因:这个目录的 app 没被认出来"


def _mapping_file_of(registry, m: Mapping) -> str:
    return str(mapping_mod.mapping_path(registry.get(m["app"])))


def _snapshot_stuck(registry, m: Mapping) -> Optional[str]:
    """mapping 写不进快照时的结论(同定格前的那道拦,ledger.snapshot_problem);写得进为 None。"""
    path = _mapping_file_of(registry, m)
    problem = snapshot_problem(path)
    return None if problem is None else f"先修 {path}：{problem}；修完重跑本命令"


def _pool_status(rounds_dir: Path, pattern: str, mod) -> str:
    ver = revision.app_ver(mod)
    folder = rounds_dir / pattern / "pool"
    for f in sorted(folder.glob("*.yaml")) if folder.is_dir() else []:
        try:
            doc = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
        except (OSError, yaml.YAMLError):
            continue
        if doc.get("app_ver") == ver:
            xs = doc.get("samples") or []
            done = sum(x.get("answer") is not None for x in xs)      # 只有旧的抽样文件里记着他的回答
            return f"这一版已经抽过 {len(xs)} 个" + (f"、答了 {done} 个" if done else "")
    return "这一版还没抽"


def _next_round(rounds_dir: Path, pattern: str, today: str) -> Path:
    folder = rounds_dir / pattern
    ns = [round_key(f)[1] for f in folder.glob(f"{today}-*.json")] if folder.is_dir() else []
    return folder / f"{today}-{max(ns, default=0) + 1}.json"


def _shown(p: Path) -> str:
    try:
        return str(Path(p).resolve().relative_to(Path.cwd()))
    except ValueError:
        return str(p)


def _question_counts(cfg, rounds_dir: Path, pattern: str, stem: str,
                     session=None) -> tuple[Optional[list], Optional[int], str]:
    """答题那一块:(这个 pattern 还摆着没答的题, 这一轮摆过的道数, 给判断依据的一行)。数法同 questions.py open:页面上
    答了的、会话在对话里替他记进账本(session,会话段原样)的都算答过;标注或题读不出时前两样都为 None、那一行写原因。"""
    from path2_web.annotation import questions as Q            # 推迟导入:questions 经 draft 一路引到这里会成环
    try:
        reading = Q.read(rounds_dir, pattern)
        waiting = Q.unanswered(reading.questions, Q.current_answers(revision.read_annotations(cfg), session, pattern,
                                                                    reading.questions))
    except (OSError, ValueError) as e:
        return None, None, f"答题那一块读不出({type(e).__name__}: {e})"
    placed = sum(q.get("round") == stem for q in reading.questions) + sum(q.get("round") == stem for q, _ in reading.ended)
    line = f"答题那一块:这个 pattern 还摆着 {len(waiting)} 道没答;这一轮摆过 {placed} 道"
    if reading.unreadable:
        line += f";读不出的题文件 {len(reading.unreadable)} 个"
    return waiting, placed, line


ONE_THING = {"cut": "只改切法", "tuning": "只调参"}     # 只做一件事的一轮:round 文件 backlog.single_task → 结论里的说法
WAIT_IF_ABOUT_IT = "其中有问这件事本身的,先等他答;都不是才接着往下做"      # 只做一件事的一轮,页面上还有没答的题时
ONE_THING_RULES = "references/other-rounds.md「只做一件事的一轮」"
NO_APP_RULES = "references/other-rounds.md「还没有 app 的新 pattern」"


def _step_conclusion(R: Path, st: "round_step.Status", waiting: Optional[list], placed: Optional[int],
                     app_note: str, task: Optional[str] = None, no_app: bool = False) -> str:
    """开着的一轮照步记录给的续跑结论(四步见 SKILL.md「一轮四步」;app_note 是 app 现在的样子,接在后面)。task 是
    这一轮只做的那件事(定格时记进 round 文件),no_app 是定格时还没有 app:这两种的出题、改版和平常的一轮不同
    (references/other-rounds.md),各写各的,免得续跑的会话照平常的一轮挑图、照答了的题改 app。"""
    r = _shown(R)
    only = f"这是{ONE_THING.get(task, task)}的一轮,照 {ONE_THING_RULES}" if task else ""
    if st.step == 2:
        done = "答题那一块读不出,先弄清楚" if placed is None else f"这一轮已摆 {placed} 道"
        again = "摆过的不重摆;还没摆的摆之前先过事实核对"
        what = (f"{only},已定格,从读齐输入接着;不挑图、不加新题({done})" if task else
                f"已定格,从读齐输入接着看他的样本和框;不挑图,只问方向题({done},{again})" if no_app else
                f"已定格,从读齐输入接着挑图、出题({done},{again})")
        return (f"续跑第 2 步（出题中）：{what};题摆好先记 round_step.py asked {r},再照它打印的写开轮那条消息"
                + app_note)
    if st.step == 3 and waiting == [] and (task or placed == 0):      # 这一步的两种说法同 round_step.py asked 打印的
        return (f"停在第 3 步（答题）：没有要他先答的题,不用等他:记 round_step.py answered {r} 往下做"
                + (f";{only}" if task else "") + app_note)
    if st.step == 3 and waiting and task:
        from path2_web.annotation import questions as Q        # 推迟导入:同 _question_counts
        return (f"停在第 3 步（答题）：{only};页面上还有 {len(waiting)} 道没答:{Q.listed(waiting)}。"
                f"{WAIT_IF_ABOUT_IT};要等他的,开轮那条消息还没发就重跑 round_step.py asked {r}、照它打印的补发;往下做之前记 "
                f"round_step.py answered {r}" + app_note)
    if st.step == 3:
        left = "答题那一块读不出,先弄清楚" if waiting is None else f"这个 pattern 还有 {len(waiting)} 道没答"
        return (f"停在第 3 步（答题）：题已摆好,{left};开轮那条消息还没发的,重跑 round_step.py asked {r}、照它打印的"
                "补发;发过了就没有要你做的,等他说「答完了」「先改吧」,"
                f"再记 round_step.py answered {r}" + (f";{only}" if task else "") + app_note)
    if st.last == round_step.REVISED:
        return (f"续跑第 4 步末尾（改版中）：app 已改完、账已记、说明已贴,跑交还前的检查(check.py handback {r}),全过带 --text "
                "存下交还那几句再交还" + (f";{only}" if task else "") + app_note)
    what = (f"{only},从断处接着把这件事做完;答了的题和他自己标的改动留到下一轮(问这件事本身的题除外)" if task else
            "照他的样本、定义和答了的题接着建第一版 app" if no_app else
            "从读回回答接着改,对照这一轮答了的题和他自己标的改动逐条看 app 改完没有")
    return f"续跑第 4 步（改版中）：{what};改完、记完账、贴完说明记 round_step.py revised {r}" + app_note


def resume(round_path, *, cfg=None, registry=None, disk=None) -> Opening:
    """开着的一轮从哪一步接着做,或先修哪一处 / 停下告诉用户什么。步照磁盘上记的认(path2_web/annotation/round_step.py:
    定格了没记过是第 2 步出题中,记了 asked 是第 3 步答题,记了 answered / revised 是第 4 步改版中)。依次看:交还了没有、mapping 读不读得出、app 注册上没有、pattern 名对不对得上、会话段、写不写得进
    快照、快照写没写;都没事就照步给结论,后面接 app 现在的样子(定格时有没有 app、版本指纹变没变)。app 只在改版中
    改:还没到改版、app 却已改过或建出来,结论末尾点出来。答题那一块(questions.py)的道数进判断依据。只读。"""
    cfg, registry = _defaults(cfg, registry)
    R = Path(round_path)
    rnd = load_round(R)
    P = rnd["pattern"]
    basis = [f"round 文件 {R.name}(pattern {P},定格于 {rnd['snapshot'].get('at', '?')};定格时 app "
             f"{rnd['app_id'] or '没有'})"]
    done = round_step.closing(R)
    if done is not None:
        return Opening(f"这一轮已经交还（{done.name} 已存下）：跑不带参数的 round_state.py 看下一步", basis)
    st = round_step.status_of(R)
    basis.append(f"这一轮的记号:{st.last or '还没记过'}(第 {st.step} 步,共 {round_step.TOTAL} 步)")
    basis.append(round_step.heading(R.parent.parent, P))
    basis += st.problems
    mappings = mapping_mod.read_mappings(registry)
    mine = [m for m in mappings if m["pattern"] == P]
    waiting, placed, q_line = _question_counts(cfg, R.parent.parent, P, R.stem, mine[0]["session"] if mine else None)
    basis.append(q_line)
    revising = st.step == 4
    task = (rnd.get("backlog") or {}).get("single_task")
    disk = disk_mappings(getattr(registry, "apps_pkg", None)) if disk is None else disk
    if not mine:
        unreadable = [m for m in mappings if m["pattern"] is None]
        if unreadable:
            return Opening("先修 " + ";".join(f"{_mapping_file_of(registry, m)}(读不出它对哪个 pattern:{m['problem']})"
                                              for m in unreadable)
                           + "：只动这个文件、修到读得出,再重跑本命令往下对", basis)
        hits = [(d, f, pat) for d, f, pat in _unregistered(registry, mappings, disk) if pat in (P, None)]
        if hits:
            d, f, pat = hits[0]
            why = _why_unregistered(registry, d)
            if revising:
                return Opening(f"续跑第 4 步（改版中）：app 是这一轮改到一半、导入不了(目录 {d},{why}),按报错修到能导入,"
                               "再接着改,修好后重跑本命令", basis)
            return Opening(f"停下告诉用户：目录 {d} 的 app 没注册上({why})。这一轮还没到改版、没动过 app,"
                           "不是你改坏的", basis)
        if rnd["app_id"] is not None:
            same = [m for m in mappings if m["app"] == rnd["app_id"]]
            if same and same[0]["pattern"] is not None:
                return Opening(f"先修 {_mapping_file_of(registry, same[0])}：pattern 那一行写的是 {same[0]['pattern']!r},"
                               f"改回这一轮的 {P!r}(只改这一行),再重跑本命令", basis)
            return Opening(f"停下告诉用户：定格时的 app {rnd['app_id']} 现在找不到了(mapping.yaml 删了,或 app 目录"
                           "改了名、挪走了)", basis)
        return Opening(_step_conclusion(R, st, waiting, placed, f";定格时还没有 app,第一版 app 还没建:照 {NO_APP_RULES}", task, no_app=True), basis)
    if len(mine) > 1:
        return Opening(f"停下告诉用户：pattern {P} 被几个 app 的 mapping 写了({'、'.join(m['app'] for m in mine)}),"
                       "由他定留哪个", basis)
    m = mine[0]
    mod = registry.get(m["app"])
    if m["session_problem"] is not None:
        return Opening(f"先修 {_mapping_file_of(registry, m)} 的会话段(只动 session 段)：{m['session_problem']};"
                       "修完重跑本命令", basis)
    stuck = _snapshot_stuck(registry, m)      # 快照写好了也查:之后记账同样要它
    if stuck is not None:
        return Opening(stuck, basis)
    written = (m["session"] or {}).get("snapshot") or {}
    snap = rnd["snapshot"]
    if (written.get("seen"), written.get("samples")) != (snap["seen"], snap["samples"]):
        # 改版中 mapping 可能已动过;定格时还没有 app 的没有原样可存(backlog._before_of 按空账本算)
        save = " --save-before" if rnd["app_id"] is not None and not revising and not before_path(R).is_file() else ""
        return Opening(f"先补写快照：ledger.py {P} snapshot {_shown(R)}{save},再重跑本命令", basis)
    if rnd["app_id"] is None:
        note = (";第一版 app 已经建出来,对照答了的题、他放的样本和说的定义看建得对不对" if revising else
                ";注意:还没到改版,第一版 app 却已经建出来了,先弄清是谁建的")
        return Opening(_step_conclusion(R, st, waiting, placed, note, task, no_app=True), basis)
    same_fp = revision.app_ver(mod) == rnd["app_ver"]
    basis.append(f"现在 app {m['app']},指纹{'没变' if same_fp else '变了'}")
    if revising:
        note = ";app 已经改过(指纹变了)" if not same_fp else ";app 还没改过(指纹没变)"
    else:
        note = "" if same_fp else ";注意:还没到改版,app 却已经改过(指纹变了),先弄清是谁改的"
    return Opening(_step_conclusion(R, st, waiting, placed, note, task), basis)


def opening(pattern: Optional[str] = None, *, cfg=None, registry=None, rounds_dir, disk=None,
            today: Optional[str] = None) -> Opening:
    """开头判断:新开一轮、续跑(带上 resume 的结论)、先修哪一处,或问用户 / 告诉用户什么。依次看:哪个 pattern、
    各轮目录读不读得出、有没有没走完的一轮、mapping 读不读得出、app 注册上没有、几个 app 写同一个 pattern、会话段、
    写不写得进快照(同定格前那道拦:会话段不是最后一个顶层键之类,ledger.snapshot_problem)、
    会话段有快照却没有 round 文件、pattern 改没改名、有反馈却找不到 app、还没有 app;新开一轮时账本里有开头词
    pending 的 `<node>.cut` 行(用户选了改切法、还没实施),这一轮只改切法、不看没标过的股票。只读。
    pattern 不给时,标注里只有一个 pattern 就是它。today 缺省今天(只用来起下一轮 round 文件的名字)。
    没走完的一轮 = 开着的轮(还没交还,round_step.closing)。新开的结论照 SKILL.md 第 2 步的
    先后:先记开轮、记话,再定格,定格后才挑图;记了开轮、还没定格的(round_step 的开轮记号),结论照旧是新开的做法,
    判断依据多一行(记过的不重做;还在等他对工具修改回话时再多一行)。"""
    import datetime as dt
    cfg, registry = _defaults(cfg, registry)
    rounds_dir = Path(rounds_dir)
    today = today or dt.date.today().isoformat()
    r = revision.read_annotations(cfg)
    state = r["state"]
    patterns = [p["name"] for p in state["patterns"]]
    counts: dict = {}
    for c in state["charts"]:
        for i, key in enumerate(("samples", "feedback")):
            for o in c.get(key) or []:
                counts.setdefault(o.get("pattern"), [0, 0])[i] += 1
    basis: list[str] = []
    # 1. 哪个 pattern
    if pattern is None:
        if len(patterns) != 1:
            return Opening("问用户：" + (f"标注里有 {len(patterns)} 个 pattern({'、'.join(patterns)}),这次要处理哪个"
                                       if patterns else "标注里还没有 pattern,这次要处理哪个"), basis)
        pattern = patterns[0]
        basis.append(f"标注里只有一个 pattern:{pattern}")
    elif pattern not in patterns and pattern not in counts:
        return Opening(f"问用户：标注里没有叫 {pattern} 的 pattern(有:{'、'.join(patterns) or '没有'}),是哪个", basis)
    n_s, n_f = counts.get(pattern, [0, 0])
    basis.append(f"pattern {pattern}:样本 {n_s}、反馈 {n_f}")
    mappings = mapping_mod.read_mappings(registry)
    disk = disk_mappings(getattr(registry, "apps_pkg", None)) if disk is None else disk
    lost = _unregistered(registry, mappings, disk)
    mine = [m for m in mappings if m["pattern"] == pattern]
    folder = rounds_dir / pattern
    bad = unreadable_rounds(folder)
    if bad:
        return Opening(f"停下告诉用户：这个 pattern 的各轮目录({_shown(folder)})里有读不出、或不是定格写的 round 文件"
                       f"({'、'.join(f.name for f in bad)}),分不清有没有没走完的一轮;不定格、不续跑,也不自己删改它", basis)
    rounds = round_files(folder, pattern)
    basis.append(f"各轮:{'、'.join(f.stem + ('' if round_step.closing(f) else '(没走完)') for f in rounds) or '还没有跑过'}")
    # 2. 有没走完的一轮
    unfinished = [f for f in rounds if round_step.closing(f) is None]
    if len(unfinished) > 1:
        return Opening(f"停下告诉用户：pattern {pattern} 有 {len(unfinished)} 轮都没走完({'、'.join(f.name for f in unfinished)}),"
                       "定格命令不让开新的一轮", basis)
    if unfinished:
        res = resume(unfinished[0], cfg=cfg, registry=registry, disk=disk)
        return Opening(f"续跑 {_shown(unfinished[0])}——{res.conclusion}", basis + res.basis)
    basis += _opened_lines(rounds_dir, pattern)
    basis.append(round_step.heading(rounds_dir, pattern))
    # 3. 已注册 app 的 mapping 读不出 pattern
    unreadable = [m for m in mappings if m["pattern"] is None]
    if unreadable:
        return Opening("先修 " + ";".join(f"{_mapping_file_of(registry, m)}(读不出它对哪个 pattern:{m['problem']})"
                                          for m in unreadable)
                       + "：只动这个文件、修到读得出,再重跑本命令从头对。没修好之前不往下,更不能当成还没有 app", basis)
    # 4. 磁盘上有 mapping、app 没注册上
    for d, f, pat in lost:
        if pat in (pattern, None):
            what = f"写的正是 {pattern}" if pat == pattern else "读不出,可能写的就是它"
            return Opening(f"停下告诉用户：目录 {d} 的 app 没注册上({_why_unregistered(registry, d)}),它的 mapping.yaml "
                           f"{what}。这不是还没有 app:不定格,也不自己修;末尾写明回「好」你就修,他应了才修,只修到能导入、不改判定条件,"
                           "修完重跑本命令再定格,交还时告诉他「这一轮的对照是修过的那一版」", basis)
    # 5. 几个 app 写了这个 pattern
    if len(mine) > 1:
        return Opening(f"停下告诉用户：pattern {pattern} 被几个 app 的 mapping 写了({'、'.join(m['app'] for m in mine)}),"
                       "由他定留哪个", basis)
    if mine:
        m = mine[0]
        basis.append(f"app {m['app']}:mapping 问题 {m['problem']};会话段问题 {m['session_problem']}")
        # 6. 会话段写坏了
        if m["session_problem"] is not None:
            return Opening(f"先修 {_mapping_file_of(registry, m)} 的会话段(只动 session 段)：{m['session_problem']};"
                           "修完重跑本命令", basis)
        # 6'. 写不进快照(定格会拦下)
        stuck = _snapshot_stuck(registry, m)
        if stuck is not None:
            return Opening(stuck, basis)
        # 7. 会话段有快照、各轮目录里却没有 round 文件
        if not rounds and (m["session"] or {}).get("snapshot"):
            old = _old_name_unfinished(rounds_dir, patterns, m["app"])
            if old:
                return Opening(f"新开一轮，按「上一次没交过」办：上一轮是按旧名字记的({_shown(old[0])},没走完),接不上了;"
                               "交还时告诉他「上一次改到一半的那些,这次不能单独报」。" + _fresh(rounds_dir, pattern,
                                                                                    registry.get(m["app"]), today), basis)
            return Opening("问用户：上一次那一轮我有没有交还给你(会话段里有快照,各轮目录里却没有这个 pattern 的 round "
                           "文件:换过工作目录或清过 outputs)。交还过 → " + _fresh(rounds_dir, pattern, registry.get(m["app"]), today)
                           + ";没交还过 → 也新开一轮,交还时告诉他「上一次改到一半的那些,这次不能单独报」", basis)
        if m["problem"] is not None:
            basis.append(f"另记(不拦定格,改版中和 app 一起修):mapping 问题 {m['problem']}")
        if r["conflicts"] or r["violations"] or not r["fingerprint"]["consistent"]:
            basis.append(f"另记(交还时告诉他):标注冲突 {len(r['conflicts'])}、越界 {len(r['violations'])}、"
                         f"数据指纹一致 {r['fingerprint']['consistent']}")
        # 11. 新开一轮;账本里有待实施的改切法时,这一轮只改切法
        cut_rows = pending_cuts(_session_of(m["session"])[0])
        if cut_rows:
            basis.append(f"账本里有待实施的改切法：待办 {'、'.join(cut_rows)}")
            R = _shown(_next_round(rounds_dir, pattern, today))
            return Opening(f"新开一轮（只改切法）：{_open_first(rounds_dir, pattern)},再定格(freeze.py {pattern} {R} --single-task cut),"
                           f"不挑图,照 {ONE_THING_RULES}只改切法", basis)
        return Opening(_fresh(rounds_dir, pattern, registry.get(m["app"]), today), basis)
    # 8~10. 没有 mapping 写这个 pattern
    if n_f > 0:
        tail = (f"停下告诉用户：找不到 {pattern} 的 app(它有 {n_f} 条反馈,一定有过 app;mapping.yaml 可能被删了,"
                "app 目录可能挪走了)")
    else:
        tail = (f"新开一轮（还没有 app）：{_open_first(rounds_dir, pattern)},再定格(加 --no-app:freeze.py {pattern} "
                f"{_shown(_next_round(rounds_dir, pattern, today))} --no-app),照 {NO_APP_RULES}走,不挑图")
    strangers = [m for m in mappings if m["pattern"] is not None and m["pattern"] not in patterns]
    if strangers:
        s = strangers[0]
        return Opening(f"问用户：这个 pattern 是不是改过名字,原来叫 {s['pattern']}(app {s['app']} 的 mapping 写的是它)。"
                       f"是 → 把 {_mapping_file_of(registry, s)} 的 pattern 那一行改成 {pattern}(只动这一行),"
                       f"重跑本命令;不是 → {tail}", basis)
    return Opening(tail, basis)


def _opened_lines(rounds_dir: Path, pattern: str) -> list[str]:
    """记了开轮、还没定格时给判断依据的一行(结论照旧是新开的做法,记过的不重做);还在等他对工具修改回话时再加一行
    (round_step 的等回话记号:续跑的会话照它接着等他,不直接往下定格)。"""
    try:
        mark = round_step.pending_opened(rounds_dir, pattern)
    except ValueError as e:
        return [f"开轮记号 {round_step.OPENED_FILE} 读不出({e}):先弄清是谁写坏的,不要手修"]
    if mark is None:
        return []
    out = [f"开轮已记({mark['at']},{mark['machine']}),还没定格:这一轮已在第 2 步,记过的话不重做"]
    try:
        wait = round_step.pending_waiting(rounds_dir, pattern, mark)
    except ValueError as e:
        return out + [f"等回话记号 {round_step.WAITING_FILE} 读不出({e}):按没在等他算;先弄清是谁写坏的,不要手修"]
    if wait is not None:
        out.append(f"工具修改的说明 {wait['brief']} 已发给他、在等他回话(页头该他;每条消息开头说该他回话):他回了话"
                   f"跑 apply {wait['brief']};不跑 apply 就往下走时(他没表态,或没合之后他说照旧开)先跑 round_step.py replied {pattern}")
    return out


def _old_name_unfinished(rounds_dir: Path, patterns: list, app: str) -> list[Path]:
    """各轮目录里名字不在标注里的子目录(pattern 改名前的各轮;毛病记录的目录不算)下,定格时的 app 正是 app、
    又没走完的 round 文件。
    定格时的 app 相同,才说明那个旧名字就是这个 pattern 改名前的名字。"""
    out = []
    for d in sorted(x for x in rounds_dir.iterdir() if x.is_dir() and x.name not in (*patterns, BUGS_DIR)) \
            if rounds_dir.is_dir() else []:
        for f in sorted(d.glob("*.json"), key=round_key):
            try:
                rnd = json.loads(f.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if isinstance(rnd, dict) and rnd.get("app_id") == app and round_step.closing(f) is None:
                out.append(f)
    return out


def _open_first(rounds_dir: Path, pattern: str) -> str:
    """新开一轮在定格之前要做的(SKILL.md 第 2 步的先后):他说了开轮才往下(已经记过开轮的不用再说);记开轮,记下对话里
    还没记的话。"""
    first = f"先记开轮(round_step.py opened {pattern}),记下对话里还没记的话"
    try:
        if round_step.pending_opened(rounds_dir, pattern) is not None:
            return first
    except ValueError:                            # 记号读不出:依据里已经报了(_opened_lines)
        pass
    return ("他说了开轮才往下做；只打了命令、没说要做什么的，不开：告诉他现在到哪、还有几道题没答(questions.py open "
            f"{pattern})，想开就说「新一轮」。开的话{first}")


def _fresh(rounds_dir: Path, pattern: str, mod, today: str) -> str:
    R = _shown(_next_round(rounds_dir, pattern, today))
    return (f"新开一轮：{_open_first(rounds_dir, pattern)},再定格(freeze.py {pattern} {R});定格后挑图时看你没标过的股票"
            f"(pool_sample.py {pattern};{_pool_status(rounds_dir, pattern, mod)})")
