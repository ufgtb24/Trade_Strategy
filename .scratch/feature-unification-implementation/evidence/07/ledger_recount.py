"""票 07 的两项核对，都在真账本的拷贝上跑（不碰 path2_apps/ 与 outputs/ 下的原件）：

1. D27 重数：账本里旧写法的存量——条件行里的「出自原子」（用账本自己的识别函数 atom_sources 逐行认，函数已删时
   退回原始搜「出自原子「」）、升级题组名里的 atom:（decisions 认出的 escalation 的 ids）。
2. 现有账本读得出、逐字不变：每份拷贝读前读后的 sha256 相同；会话段每一行经各识别函数认出的结果写成 JSON，
   改前、改后各跑一次，两份逐项比（--compare）。只比两版都有的识别函数。

用法（在仓库根目录）：
    uv run python <本文件> <拷贝目录> --out <结果.json>
    uv run python <本文件> --compare <改前.json> <改后.json>
拷贝目录里放 mapping.yaml 与定格前存下的 *.mapping-before.yaml 的拷贝。
"""
from __future__ import annotations

import argparse
import dataclasses
import hashlib
import json
import sys
from pathlib import Path

import yaml

RECOGNIZERS = ("head_of", "decisions", "cites", "readings", "cut_refs", "reads", "renames_in", "standardizations_in",
               "atom_sources", "feature_sources")


def _plain(x):
    """识别结果(数据类、元组)转成能写进 JSON、能逐项比的普通值。"""
    if dataclasses.is_dataclass(x):
        return {k: _plain(v) for k, v in dataclasses.asdict(x).items()}
    if isinstance(x, (list, tuple)):
        return [_plain(v) for v in x]
    return x


def scan(folder: Path) -> dict:
    """逐份读拷贝目录里的账本:读前读后的 sha256、各行经现有识别函数认出的结果、两样旧写法的存量。"""
    from path2_web.annotation import ledger as L
    out = {"files": {}}
    for f in sorted(folder.iterdir()):
        before = hashlib.sha256(f.read_bytes()).hexdigest()
        data = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
        rows = ((data.get("session") or {}).get("conditions")) or []
        per_row, atom_n, raw_n, esc_atom = [], 0, 0, []
        for r in rows:
            state = r.get("state")
            got = {name: _plain(getattr(L, name)(state)) for name in RECOGNIZERS if hasattr(L, name)}
            per_row.append({"where": r.get("where"), "from": r.get("from"), "got": got})
            if hasattr(L, "atom_sources"):
                atom_n += len(L.atom_sources(state))
            raw_n += (state or "").count("出自原子「")
            esc_atom += [i for d in L.decisions(state) if d.kind == "escalation" for i in d.ids if i.startswith("atom:")]
        after = hashlib.sha256(f.read_bytes()).hexdigest()
        out["files"][f.name] = {"sha256": before, "unchanged_by_reading": before == after, "rows": len(rows),
                                "atom_sources": atom_n if hasattr(L, "atom_sources") else None,
                                "raw_atom_mark": raw_n, "escalation_atom_groups": esc_atom, "per_row": per_row}
    return out


def compare(a: dict, b: dict) -> int:
    """改前、改后两份 scan 结果逐份、逐行、逐个两版都有的识别函数比;有不同返回 1。"""
    bad = 0
    for name, fa in a["files"].items():
        fb = b["files"].get(name)
        if fb is None or fa["sha256"] != fb["sha256"]:
            print(f"{name}: 拷贝不同或缺失")
            bad += 1
            continue
        common = None
        for i, (ra, rb) in enumerate(zip(fa["per_row"], fb["per_row"]), 1):
            keys = sorted(set(ra["got"]) & set(rb["got"]))
            common = keys
            for k in keys:
                if ra["got"][k] != rb["got"][k]:
                    print(f"{name} 第 {i} 行 {k} 改前改后不同")
                    bad += 1
        print(f"{name}: {fa['rows']} 行，逐项比了 {common}，读前读后 sha256 相同={fb['unchanged_by_reading']}")
    print("全部相同" if not bad else f"{bad} 处不同")
    return 1 if bad else 0


def main() -> int:
    """命令行:给拷贝目录就重数(--out 存 JSON),给 --compare 就比两份 JSON。"""
    p = argparse.ArgumentParser()
    p.add_argument("folder", nargs="?")
    p.add_argument("--out")
    p.add_argument("--compare", nargs=2)
    a = p.parse_args()
    if a.compare:
        x, y = (json.loads(Path(f).read_text(encoding="utf-8")) for f in a.compare)
        return compare(x, y)
    res = scan(Path(a.folder))
    for name, f in res["files"].items():
        print(f"{name}: sha256 {f['sha256']}，{f['rows']} 行；atom_sources 认出 {f['atom_sources']}，"
              f"原始搜「出自原子「」{f['raw_atom_mark']}，升级题组名 atom: {len(f['escalation_atom_groups'])}")
    if a.out:
        Path(a.out).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(Path.cwd()))
    raise SystemExit(main())
