"""从这一版 app 在训练段全池的买点里,抽几个用户没标过的给他看(annotation-round skill 用)。

    uv run python .claude/skills/annotation-round/scripts/pool_sample.py <P>            # 抽,或打印这一版已抽的
    uv run python .claude/skills/annotation-round/scripts/pool_sample.py <P> --n 10

做什么
------
1. 找写了 pattern <P> 的 app,算它的版本指纹(app_ver:改任何 .py 或默认参数文件都会变,改 mapping.yaml 不变)。
2. `outputs/annotation_rounds/<P>/pool/` 下已有这一版指纹的那份 → 不重抽,原样打印,退出。
   所以压缩、中断后重跑本命令就是续上。
3. 否则用这一版 app 跑一遍训练段全池(行情只读训练段副本,即配置里的 view_dataset_dir;几分钟),取全部买点日,
   去掉:有这个 pattern 的样本、反馈(任何来源)或切法记录的股票(都算标过:他已经看着 app 在这只股票上的结果
   写过东西)、以前各份抽过的股票。打乱后每只股票最多取一天,取够 n 个。
4. 每个抽中的日子再用 compare 同一个跑法(run_app + app_buys)核一遍确是买点日,不是的换下一个。
5. 写一份 `pool/<今天>-<指纹>.yaml`,打印链接。问他的题由会话挑几个摆到页面上,他的回答在题那边(questions.py),
   不记在这里。

不写别的文件,不读、不存后续收益(全池扫描算出的收益列直接丢掉)。抽几个是默认值,待验证。

yaml 的形状
-----------
    pattern: <P>
    app: <app 名>
    app_ver: <指纹>
    made: 'YYYY-MM-DD'
    scan: {start, end, stocks, errors, buy_stocks, buy_days}
    excluded: {annotated: 只数, sampled_before: 只数}
    samples:
      - {symbol: XXX, date: 'YYYY-MM-DD', link: '...'}

旧的抽样文件里每个买点另有 answer(yes 是你要的样子 / no 不是 / unsure 看不准)和 note(他附的原话):他当时看过答的,打印时照样
列出,不往里写。没加引号的 yes / no 读出来是真假值,照「是」「不是」认。
"""
from __future__ import annotations

import argparse
import datetime as dt
import os
import random
import sys
from pathlib import Path

import yaml

REREAD = "规则：上下文压缩过或记不清时，重读 .claude/skills/annotation-round/SKILL.md 与当前这一步标着「先读」的 reference"
ANSWERS = {"yes": "是", "no": "不是", "unsure": "看不准", True: "是", False: "不是"}


def _pool_files(pool_dir: Path) -> list[tuple[Path, dict]]:
    out = []
    for f in sorted(pool_dir.glob("*.yaml")) if pool_dir.is_dir() else []:
        with open(f, encoding="utf-8") as fh:
            out.append((f, yaml.safe_load(fh) or {}))
    return out


def _said(x: dict) -> str:
    """旧抽样文件里他对这个买点的回答(带附的原话);没有为空。"""
    ans = ANSWERS.get(x.get("answer"))
    return "" if ans is None else f"{ans}（{x['note']}）  " if x.get("note") else f"{ans}  "


def _show(path: Path, doc: dict, fresh: bool) -> str:
    s = doc.get("scan") or {}
    ex = doc.get("excluded") or {}
    lines = [f"# {'新抽' if fresh else '这一版已经抽过,不重抽'}: {path}",
             f"# app {doc.get('app')} 版本 {doc.get('app_ver')};全池 {s.get('stocks')} 只(读不出 {s.get('errors')} 只),"
             f"有买点的 {s.get('buy_stocks')} 只、买点日 {s.get('buy_days')} 个;"
             f"避开有标注的 {ex.get('annotated')} 只、以前抽过的 {ex.get('sampled_before')} 只"]
    lines += [f"{i}. {x['symbol']} {x['date']}  {_said(x)}{x['link']}" for i, x in enumerate(doc.get("samples") or [], 1)]
    return "\n".join(lines)


def _annotated_symbols(cfg: dict, pattern: str) -> set:
    from path2_web.annotation.heads import cut_symbols
    from path2_web.annotation.store import read_annotations
    state = read_annotations(cfg)["state"]
    out = cut_symbols(state, pattern)
    for c in state["charts"]:
        if any(s["pattern"] == pattern for s in c["samples"]) or \
                any(f["pattern"] == pattern for f in c.get("feedback", [])):
            out.add(c["symbol"])
    return out


def _is_buy_day(mod, cfg: dict, symbol: str, day: str, reference) -> bool:
    """compare 的跑法(与 version_diff 同一个):这只股票这一天是不是 app 的买点日。"""
    from path2_web.annotation.revision import FIRST_DAY, LABEL_HORIZON
    from path2_web.app_run import BarsUnavailable, app_buys, run_app
    from path2_web.data import TRAIN_END
    load = getattr(mod, "load_params", None)
    try:
        res, win, meta = run_app(mod, cfg, symbol, FIRST_DAY, TRAIN_END, load() if callable(load) else None,
                                 LABEL_HORIZON)
    except BarsUnavailable:
        return False
    buys = app_buys(res, win, meta["end_node"], reference=reference)
    return day in set(buys.buy_days)


def sample(pattern: str, n: int, rounds_dir: Path, workers: int) -> str:
    from path2_web.annotation.revision import _find_mapping, _link, _link_base, _registry
    from path2_web.app_version import app_ver
    from path2_web.config import load_config, train_segment
    from path2_web.eval_runner import _eval_core, _resolve_meta

    cfg = load_config()
    found = _find_mapping(pattern, _registry())
    if found is None:
        raise SystemExit(f"pattern {pattern!r} 还没有 app:不做这一步")
    m, mod = found
    ver = app_ver(mod)
    pool_dir = rounds_dir / pattern / "pool"
    old = _pool_files(pool_dir)
    for f, doc in old:
        if doc.get("app_ver") == ver:
            return _show(f, doc, fresh=False)

    start, end = train_segment(cfg)
    end_node, head = _resolve_meta(mod.__name__, None, None)
    scan = _eval_core(module_path=mod.__name__, start=start, end=end, horizons=(1,), end_node=end_node,
                      head_buffer_trading_days=head, param_overrides=None,
                      data_dir=cfg["view_dataset_dir"], workers=workers, ticker_regex=None)
    days = sorted({(r["symbol"], d) for r in scan["results"] for d in r["sample_dates"]})
    annotated = _annotated_symbols(cfg, pattern)
    before = {x["symbol"] for _, doc in old for x in (doc.get("samples") or [])}
    pool = [(s, d) for s, d in days if s not in annotated and s not in before]
    random.Random(int(ver, 16)).shuffle(pool)

    link_base, picked, used = _link_base(cfg, None), [], set()
    for s, d in pool:
        if len(picked) >= n:
            break
        if s in used or not _is_buy_day(mod, cfg, s, d, m["reference"]):
            continue
        used.add(s)
        picked.append({"symbol": s, "date": d, "link": _link(link_base, pattern, s, d)})

    meta = scan["meta"]
    doc = {"pattern": pattern, "app": m["app"], "app_ver": ver, "made": dt.date.today().isoformat(),
           "scan": {"start": start, "end": end, "stocks": meta["scanned"], "errors": meta["errors"],
                    "buy_stocks": len({s for s, _ in days}), "buy_days": len(days)},
           "excluded": {"annotated": len(annotated), "sampled_before": len(before - annotated)},
           "samples": picked}
    pool_dir.mkdir(parents=True, exist_ok=True)
    path = pool_dir / f"{doc['made']}-{ver}.yaml"
    with open(path, "x", encoding="utf-8") as fh:
        yaml.safe_dump(doc, fh, allow_unicode=True, sort_keys=False, width=1000)
    return _show(path, doc, fresh=True)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="从这一版 app 的全池买点里抽几个用户没标过的")
    ap.add_argument("pattern", help="标注里的 pattern 名")
    ap.add_argument("--n", type=int, default=10, help="抽几个(默认 10,待验证)")
    ap.add_argument("--rounds-dir", help="各轮文件的目录(试跑用;默认是仓库根下的 outputs/annotation_rounds)")
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 2))
    a = ap.parse_args(argv)
    root = Path(__file__).resolve().parents[4]
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    rounds = Path(a.rounds_dir).resolve() if a.rounds_dir else root / "outputs" / "annotation_rounds"
    os.chdir(root)      # 配置里的行情目录是相对仓库根的
    print(sample(a.pattern, a.n, rounds, a.workers))
    print(REREAD)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
