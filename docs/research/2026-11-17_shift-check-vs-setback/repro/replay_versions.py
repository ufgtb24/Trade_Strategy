"""重放 new_step 三个版本的买点（研究用，只读；不改正式代码、不碰标注目录）。

做什么
------
用 `git show <提交>:path2_apps/new_step/<文件>` 把第 1、2、3 版 new_step 的全部 .py 和 params.yaml 取到一个临时目录，
各自成一个包（new_step_v1 / v2 / v3；包内 import 全是相对的，包名不影响），配**现在的** path2 跑
（739a2cf 以来 path2/ 只改过 GLOSSARY.md），用现在的 path2_web/app_run.py 的 run_app + app_buys(reference='step')
取每只股票的 AppBuys（含每个 hit 的阶跃起止、买点日，以及全部阶跃 event 的起止）。

三道闸（任一不过就退出码 1）：
1. 三个包的 app_ver 应为 1afa716bc5248d4b / e325b38dcfc46d86 / 32dd64edf923d266；
2. 第 1、2 版在 round 文件那 13 只股票上重放出的 families 与 outputs/annotation_rounds/new_step/2026-11-16-1.json、
   -2.json 里存的逐字相同；
3. 4 条整族反馈在第 1 版重放出的「这一族」（起点 = family_start 的 hit）阶跃起止，等于标注里存下的 reference.spans。

输出：repro/replay.json = {versions: {v1: {commit, app_ver}, …}, dates: {股票: [交易日…]},
buys: {v1: {股票: AppBuys.to_dict() 去掉 dates}, …}, hit_starts: {v1: {股票: [每个 hit 的起点日…]}, …}}
（hit_starts 与 buys[v][股票]['hits'] 一一对应，按 res.hits 的先后）。

用法（repo 根目录）：uv run python docs/research/2026-11-17_shift-check-vs-setback/repro/replay_versions.py
行情：经 run_app 读 datasets/pkls_until_20251231（训练段副本），不读 datasets/pkls。
"""
from __future__ import annotations

import importlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT))

from path2_web.app_run import run_app, app_buys          # noqa: E402
from path2_web.app_version import app_ver               # noqa: E402
from path2_web.config import load_config                # noqa: E402
from path2_web.data import TRAIN_END                    # noqa: E402
from path2_web.annotation.store import read_annotations  # noqa: E402
from path2_web.annotation import revision as rv          # noqa: E402

VERSIONS = {  # 版本 → (提交, 应得的 app_ver)
    "v1": ("739a2cf", "1afa716bc5248d4b"),   # 写 10 条反馈时的版本；第 1 轮定格（-1.json）
    "v2": ("9b2a5e6", "e325b38dcfc46d86"),   # 第 1 轮改版后；第 2 轮定格（-2.json）
    "v3": ("e0a6c9c", "32dd64edf923d266"),   # 第 2 轮改版后 = 现在工作区
}
ROUND_FILES = {"v1": "outputs/annotation_rounds/new_step/2026-11-16-1.json",
               "v2": "outputs/annotation_rounds/new_step/2026-11-16-2.json"}
FILES = ("__init__.py", "dag_spec.py", "params.py", "params.yaml", "plateau.py")
REFERENCE = "step"
FIRST_DAY, LABEL_HORIZON = "1900-01-01", 20


def extract(tmp: Path, ver: str, commit: str) -> Path:
    pkg = tmp / f"new_step_{ver}"
    pkg.mkdir(parents=True)
    for f in FILES:
        data = subprocess.run(["git", "show", f"{commit}:path2_apps/new_step/{f}"], cwd=ROOT,
                              check=True, capture_output=True).stdout
        (pkg / f).write_bytes(data)
    return pkg


def main() -> int:
    cfg = load_config()
    st = read_annotations(cfg)["state"]
    _, fbs = rv._pattern_objects(st, "new_step")
    rounds = {v: json.load(open(ROOT / p)) for v, p in ROUND_FILES.items()}
    symbols = sorted(set(rounds["v1"]["buys"]) | set(rounds["v2"]["buys"]) | {f["symbol"] for f in fbs.values()})
    ok = True
    out = {"versions": {}, "dates": {}, "buys": {}, "hit_starts": {}}
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        sys.path.insert(0, str(tmp))
        for ver, (commit, want) in VERSIONS.items():
            extract(tmp, ver, commit)
            mod = importlib.import_module(f"new_step_{ver}.dag_spec")
            got = app_ver(mod)
            print(f"[闸1] {ver} {commit} app_ver={got} 应为 {want}: {'过' if got == want else '不过'}")
            ok &= got == want
            out["versions"][ver] = {"commit": commit, "app_ver": got}
            params = mod.load_params()
            out["buys"][ver], out["hit_starts"][ver] = {}, {}
            for sym in symbols:
                res, win, meta = run_app(mod, cfg, sym, FIRST_DAY, TRAIN_END, params, LABEL_HORIZON)
                b = app_buys(res, win, meta["end_node"], reference=REFERENCE)
                d = b.to_dict()
                out["dates"].setdefault(sym, d.pop("dates"))
                d.pop("dates", None)
                out["buys"][ver][sym] = d
                day = list(out["dates"][sym])
                out["hit_starts"][ver][sym] = [str(win["date"].iloc[h.start_idx])[:10] for h in res.hits]
    # 闸 2：families 与 round 文件逐字相同
    for ver, rnd in rounds.items():
        bad = [s for s, b in rnd["buys"].items()
               if {k: list(v) for k, v in b["families"].items()} != out["buys"][ver][s]["families"]]
        print(f"[闸2] {ver} 对 {ROUND_FILES[ver]}：{len(rnd['buys'])} 只，families 不同的 {bad or '无'}")
        ok &= not bad
    # 闸 3：4 条整族反馈的第 1 版阶跃起止 = 存下的 reference.spans
    for fid, fb in sorted(fbs.items()):
        if fb["target"] != "family":
            continue
        b, starts = out["buys"]["v1"][fb["symbol"]], out["hit_starts"]["v1"][fb["symbol"]]
        spans = sorted({tuple(sp) for h, s in zip(b["hits"], starts) if s == fb["family_start"] for sp in h["spans"]})
        stored = sorted(tuple(sp) for sp in fb["reference"]["spans"])
        print(f"[闸3] {fid} {fb['symbol']} 重放 {spans} 存下 {stored}: {'过' if spans == stored else '不过'}")
        ok &= spans == stored
    (HERE / "replay.json").write_text(json.dumps(out, ensure_ascii=False, indent=0) + "\n", encoding="utf-8")
    print("写出", HERE / "replay.json", "；三道闸", "全过" if ok else "有不过")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
