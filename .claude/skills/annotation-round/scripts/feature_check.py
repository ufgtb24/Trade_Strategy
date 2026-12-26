"""特征定义的两样核对:增删条目时的四项核对、例图考题(annotation-round 的只读工具;判法全在
path2_web/annotation/feature_checks.py,这里只是外壳)。

    uv run python .claude/skills/annotation-round/scripts/feature_check.py four <特征> --draft <新定义全文的文本文件>
    uv run python .claude/skills/annotation-round/scripts/feature_check.py four <特征> [--add <段>]... [--remove <条>]...
        [--reword <条>]... [--measure <条>]...
    uv run python .claude/skills/annotation-round/scripts/feature_check.py exam <特征> [--pattern <P>] [--open-days N]

- <特征>:名字或编号(w-…);<段> 是 都要有 / 有一种就算 / 辅证 / 反证;<条> 写成「有一种就算 1」这种。
- four:列出四项核对能列的东西(用到它的 pattern 定义、别的特征的定义(不认它自己的)、mapping 与账本条件行;提到它
  的用户原话;用到它的 pattern 的正样本与旧反馈;框与属性按作用的宽窄翻转)。写着旧名的主动引用照名字历史认。--draft 给新定义全文,和现在存着的定义求差得出改动(写特征定义
  之前用);要新建的特征(还不在标注里,写入脚本带 --new 的那种)也照 --draft 跑:草稿当它的定义、全部条目算新加;用户在页面上已经改了的,照「上一轮以来的变化」用 --add / --remove / --reword(原地改字,当删一条、加
  一条)/ --measure(这一条下的口径改了)写出改动。
- exam:拿每个 app 现在的字段,判这个特征定义里的每张例图(算的该认出、不算的不该认出),列出对不上的和判不了的。
  只看账本里引了这个特征条目的条件;--pattern 只跑那一个 pattern 的 app;--open-days 是只给了起点的例图查几个
  交易日(缺省 20,待验证)。跑的是现在工作区里的 app,行情只经 path2_web/app_run.py 读训练段副本、截到训练段
  末日。
- --mapping <pattern>=<mapping 文件>:直接给某个 pattern 的 mapping 文件(试跑用,可给几次);app 名取文件所在目录的
  名字(path2_apps/<app>/ 下的副本),exam 按它在注册表里找 app。

只读:不写标注、不写 mapping。读标注只经 read_annotations。找不到特征、参数写错时打印「读不出：…」并以 1 退出。
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

REREAD = "规则：上下文压缩过或记不清时，重读 .claude/skills/annotation-round/SKILL.md 与 references/market-behavior.md"


NEW_ID = "新建"          # 还没建的特征在四项核对里的编号(输出写「「名字」（新建）」)


class Refused(Exception):
    """读不出:消息是原因。"""


def _parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description="特征定义的四项核对与例图考题(只读)")
    ap.add_argument("--mapping", action="append", default=[], metavar="PATTERN=FILE",
                    help="直接给某个 pattern 的 mapping 文件(试跑用,可给几次)")
    ap.add_argument("--apps-pkg", default="path2_apps", help="app 所在的包(试跑用)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("four", help="增删条目时的四项核对")
    p.add_argument("feature", help="特征的名字或编号")
    p.add_argument("--draft", help="新定义全文所在的文本文件(和现在的定义求差)")
    p.add_argument("--add", action="append", default=[], metavar="段", help="加一条:都要有 / 有一种就算 / 辅证 / 反证")
    p.add_argument("--remove", action="append", default=[], metavar="条", help="删一条:「有一种就算 1」这种")
    p.add_argument("--reword", action="append", default=[], metavar="条", help="原地改了字的一条(当删一条、加一条)")
    p.add_argument("--measure", action="append", default=[], metavar="条", help="这一条下的口径加了、删了或改了")

    p = sub.add_parser("exam", help="例图考题")
    p.add_argument("feature", help="特征的名字或编号")
    p.add_argument("--pattern", help="只跑这个 pattern 的 app")
    p.add_argument("--open-days", type=int, default=None, help="只给了起点的例图查几个交易日(缺省 20)")
    return ap


# check: verdict
def _mappings(a, registry) -> list:
    """全部 app 的 mapping;--mapping 给了的 pattern 换成那份文件(试跑用:只读其中的 notes、features、feature_wheres、session,不做
    mapping 的形状检查,四项核对和考题也只用这几样)。"""
    import yaml
    from path2_web.mapping import read_mappings
    given = {}
    for arg in a.mapping:
        pattern, sep, path = arg.partition("=")
        if not sep or not pattern or not path:
            raise Refused(f"--mapping 要写成 <pattern>=<mapping 文件>：{arg!r}")
        try:
            raw = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
        except (OSError, yaml.YAMLError) as e:
            raise Refused(f"{path} 读不出：{type(e).__name__}") from e
        given[pattern] = {"app": Path(path).parent.name, "pattern": pattern, "notes": raw.get("notes") or {},
                          "features": raw.get("features") or {},
                          "feature_wheres": raw.get("feature_wheres") or {}, "session": raw.get("session"), "session_problem": None}
    out = [m for m in (read_mappings(registry) if registry is not None else []) if m["pattern"] not in given]
    return out + list(given.values())


# check: verdict
def _part(text: str) -> tuple:
    """「有一种就算 1」→ (段, 编号);带口径的不收(口径改了用 --measure 给它所在的那一条)。"""
    from path2_web.annotation.ledger_legacy import parse_part
    role, number, measure = parse_part(text)
    if measure is not None:
        raise Refused(f"这里只给条目「<段> <编号>」，口径改了用 --measure 给它所在的那一条：{text!r}")
    return role, number


# check: verdict
def _changes(a, feature: dict, draft: bool = True) -> list:
    """命令行给的改动:--draft 和现在存着的定义求差(draft=False 时不看它),再加上 --add / --remove / --reword /
    --measure;一样都没有 → Refused(只在 draft=True 时查)。"""
    from path2_web.annotation.feature_checks import Change, changes_from_definitions
    from path2_web.annotation.feature_definition import ROLES
    out = []
    if a.draft and draft:
        new = Path(a.draft).read_text(encoding="utf-8").rstrip("\n")
        out += changes_from_definitions(feature.get("definition"), new)
    for role in a.add:
        if role not in ROLES:
            raise Refused(f"--add 给段名：{' / '.join(ROLES)}；不是 {role!r}")
        out.append(Change("add", role))
    for text in a.remove:
        out.append(Change("remove", *_part(text)))
    for text in a.reword:
        role, number = _part(text)
        out += [Change("remove", role, number), Change("add", role, number)]
    for text in a.measure:
        out.append(Change("measure", *_part(text)))
    if not out and draft:
        raise Refused("没有改动：给 --draft，或 --add / --remove / --reword / --measure")
    return out


def _runner(mod, cfg):
    """run(symbol) → (spec, 全部事件, 每根 K 线的日期):全历史跑一次现在的 app(同 look.py)。"""
    import pandas as pd
    from path2_web.annotation.revision import FIRST_DAY, LABEL_HORIZON
    from path2_web.app_run import run_app
    from path2_web.data import TRAIN_END
    load = getattr(mod, "load_params", None)
    params = load() if callable(load) else None

    def run(symbol: str):
        res, win, _meta = run_app(mod, cfg, symbol, FIRST_DAY, TRAIN_END, params, LABEL_HORIZON)
        return res.spec, list(res.events), pd.to_datetime(win["date"]).dt.strftime("%Y-%m-%d").tolist()
    return run


# check: verdict
def run(a, cfg: dict | None = None, registry=None, runner=None) -> str:
    """跑一个子命令,返回要打印的 Markdown;读不出抛 Refused。registry 缺省现建注册表;runner(mod, cfg) 缺省见
    _runner(测试注入)。"""
    from path2_web.annotation import feature_checks as FC
    from path2_web.annotation.feature_definition import parse_definition
    from path2_web.annotation.ledger_legacy import find_feature
    from path2_web.annotation.store import read_annotations
    from path2_web.config import load_config
    cfg = cfg if cfg is not None else load_config()
    if registry is None:
        from path2_web.discovery import PatternRegistry
        registry = PatternRegistry(a.apps_pkg)
    read = read_annotations(cfg)
    state, history = read["state"], read["name_history"]["by_name"]
    mappings = _mappings(a, registry)
    if a.cmd == "four" and a.draft and not any(a.feature in (f["id"], f["name"]) for f in state["features"]):
        # 要新建的特征(写入脚本 --new 那种):还不在标注里,按草稿当它的定义,全部条目算新加;名字照样进找名字的索引
        draft = Path(a.draft).read_text(encoding="utf-8").rstrip("\n")
        feature = {"id": NEW_ID, "name": a.feature, "definition": draft}
        changes = FC.changes_from_definitions(None, draft) + _changes(a, feature, draft=False)
        if not changes:
            raise Refused("草稿里没有条目：新建的特征按草稿当定义，全部条目算新加")
        with_new = {**state, "features": [*state["features"], feature]}
        return "\n".join(FC.four_checks(with_new, feature, changes, mappings, history=history).lines())
    feature = find_feature(a.feature, state["features"])
    if a.cmd == "four":
        return "\n".join(FC.four_checks(state, feature, _changes(a, feature), mappings, history=history).lines())
    d = parse_definition(feature.get("definition"))
    name = f"「{feature['name']}」（{feature['id']}）"
    if not d.structured:
        raise Refused(f"特征{name}的定义不是四段写法，没有例图可考")
    open_days = a.open_days if a.open_days is not None else FC.OPEN_DAYS
    out = [f"# 例图考题：{name}", "",
           f"定义里有例图 {len(d.examples)} 张（算 {sum(e.counts for e in d.examples)}、"
           f"不算 {sum(not e.counts for e in d.examples)}）。跑的是现在工作区里的 app 和它现在的默认参数。", ""]
    if not d.examples:
        return "\n".join(out + ["没有例图，考题没法跑。"])
    ran = 0
    for m in mappings:
        if a.pattern and m["pattern"] != a.pattern:
            continue
        used, skipped = FC.deciders(feature["id"], m)
        if not used and not skipped:
            continue
        mod = registry.get(m["app"])
        if mod is None:
            out += [f"## app `{m['app']}`", "", "注册表里没有这个 app，考题没法跑。", ""]
            continue
        result = FC.exam(d, feature["id"], m, (runner or _runner)(mod, cfg), open_days=open_days)
        out += FC.exam_lines(feature["name"], feature["id"], m["app"], result, open_days)
        ran += 1
    if not ran:
        out.append("没有哪个 app 的账本引了这个特征的条目：考题没法跑（先在条件行上写明它对的是哪一条，见 ledger.md）。")
    return "\n".join(out)


def main(argv=None, cfg: dict | None = None, registry=None, runner=None) -> int:
    """命令行入口;cfg、registry、runner 缺省读网页那份配置、现建注册表、真跑 app(测试注入)。"""
    root = Path(__file__).resolve().parents[4]
    if str(root) not in sys.path:      # 从仓库根以外的目录调起时也找得到 path2_web
        sys.path.insert(0, str(root))
    a = _parser().parse_args(argv)
    try:
        print(run(a, cfg, registry, runner))
        code = 0
    except (Refused, OSError, ValueError) as e:      # 标注目录不存在(AnnotationDirMissing)、文本文件读不出
        print(f"读不出：{e}")
        code = 1
    print(REREAD)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
