"""designer 指定的几条候选判法（研究用，只读），真数据 + 票 16 合成例子。

定义（designer 原文，日期按这只股票的交易日算，距离 = 交易日根数）：
- R = 反馈的 [start, end]；dist(d, R)：d 在 R 内为 0，在 R 后为 idx(d) - idx(end)，在 R 前为 idx(start) - idx(d)。
- 同一次形状 = 当前 app 的 hit 的基准 event 与反馈存下的 reference.spans 共用 K 线（match.same_shape_hits）。
- J0 = 现行 feedback_status。
- J1-date(N)：任一 hit 的任一买点日 d 有 dist(d, R) ≤ N → 红（不看形状，四种 target 一律适用）。
- J1-ref(N)：范围里有买点，或同一次形状的 hit 有买点日 d 且 dist(d, R) ≤ N → 红（只对 family；lost 判法不动：
  范围里没买点、又认不出同一次形状时照 J0 记 lost / unmatched）。
- J1-pos(N)：family 才算。旧位置 p_start = idx(start) - idx(旧基准 end)、p_end = idx(end) - idx(旧基准 end)，
  旧基准 end 取存下 spans 的最晚 end；对同一次形状的每个 hit，新位置 q = idx(d) - idx(该 hit 基准 event 的 end)
  （一个 hit 有几段基准 event 时取最晚的 end）；q ∈ [p_start - N, p_end + N] 或范围里有买点 → 红。
红 = M，不红 = ·；J1-ref / J1-pos 不红时写出 J0 的非 matched 状态（unmatched / lost）。

输入：repro/replay.json（第 2、3 版的 AppBuys，含每个 hit 的阶跃起止）；第 1、2 版另按 designer 要求直接读
outputs/annotation_rounds/new_step/2026-11-16-1.json、-2.json 的 families（只算 J1-date 与范围内买点）。
用法（repo 根目录）：uv run python docs/research/2026-11-17_shift-check-vs-setback/repro/designer_rules.py
输出 repro/designer_rules.md。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))

from path2_web.app_run import AppBuys, app_buys             # noqa: E402
from path2_web.annotation import match                      # noqa: E402
from trajectory import load                                 # noqa: E402

N_REAL = (1, 2, 3, 5, 10, 20)
N_SYN = (2, 5, 10)


class Judge:
    def __init__(self, fb, buys: AppBuys):
        self.fb, self.b = fb, buys
        self.idx = {d: i for i, d in enumerate(buys.dates)}
        self.rs, self.re = self.idx[fb["start"]], self.idx[fb["end"]]
        self.j0 = match.feedback_status(fb, buys)
        self.shape = set(match.same_shape_hits(fb, buys))
        self.in_range = [d for d in buys.buy_days if fb["start"] <= d <= fb["end"]]

    def dist(self, d):
        i = self.idx[d]
        return 0 if self.rs <= i <= self.re else (i - self.re if i > self.re else self.rs - i)

    def date(self, n):
        return any(self.dist(d) <= n for d in self.b.buy_days)

    def ref(self, n):
        if self.fb["target"] != "family":
            return None
        return bool(self.in_range) or any(self.dist(d) <= n for i in self.shape for d in self.b.hits[i].buy_days)

    def qs(self):
        """同一次形状上范围外的买点：[(日期, dist, q)]。"""
        out = []
        for i in sorted(self.shape):
            h = self.b.hits[i]
            e = self.idx[max(sp[1] for sp in h.spans)]
            out += [(d, self.dist(d), self.idx[d] - e) for d in h.buy_days if self.dist(d) > 0]
        return sorted(set(out))

    def pos_window(self):
        old_end = self.idx[max(sp[1] for sp in self.fb["reference"]["spans"])]
        return self.rs - old_end, self.re - old_end

    def pos(self, n):
        if self.fb["target"] != "family":
            return None
        if not self.fb.get("reference"):
            return bool(self.in_range)
        ps, pe = self.pos_window()
        return bool(self.in_range) or any(ps - n <= q <= pe + n for _, _, q in self.qs())


def cell(v, j0):
    if v is None:
        return "—"
    return "M" if v else ("·" if j0 == "matched" else f"·{'' if j0 == 'unmatched' else '(' + j0 + ')'}")


def real_rows(rp, picked, ver):
    ab = {s: AppBuys.from_dict({**b, "dates": rp["dates"][s]}) for s, b in rp["buys"][ver].items()}
    rows = []
    for fid, fb in sorted(picked.items(), key=lambda kv: (kv[1]["symbol"], kv[1]["start"])):
        rows.append((fid, fb, Judge(fb, ab[fb["symbol"]])))
    return rows


def synthetic_rows():
    REF = json.loads((ROOT / "tests/path2_web/fixtures/reference_examples.json").read_text(encoding="utf-8"))

    class _Ev:
        def __init__(self, node_id, s, e):
            self.node_id, self.start_idx, self.end_idx, self._slots = node_id, s, e, {}

        def child_slots(self):
            return self._slots

    a = REF["analysis"]
    evs = {e["instance_id"]: _Ev(e["node_id"], e["start_idx"], e["end_idx"]) for e in a["events"]}
    for e in a["events"]:
        evs[e["instance_id"]]._slots = {k: tuple(evs[i] for i in ids) for k, ids in (e.get("child_refs") or {}).items()}
    hits = [SimpleNamespace(start_idx=h["start_idx"], node_index={k: evs[i] for k, i in h["node_index"].items()})
            for h in a["hits"]]
    res = SimpleNamespace(hits=hits, events=tuple(evs[i] for i in a["top"]))
    win = pd.DataFrame({"date": pd.to_datetime(REF["days"])})
    out = []
    for c in REF["cases"]:
        buys = app_buys(res, win, REF["end_node"], reference=c["declared"])
        out.append((c, Judge({"id": "f-x", **c["feedback"]}, buys)))
    return out


def main():
    rp, picked = load()
    L = ["# designer 指定判法：J0 / J1-date / J1-ref / J1-pos", "",
         "由 `repro/designer_rules.py` 生成。M = 红（判没改好），· = 不红；不红时括号里写 J0 的第三态；— = 该判法不适用（point / range 只算 J0 与 J1-date）。", ""]
    for ver, title in (("v3", "第 3 版（现在工作区）"), ("v2", "第 2 版（参考）")):
        rows = real_rows(rp, picked, ver)
        L += [f"## 1. {title}：10 条反馈", "",
              "| 反馈 | J0 | J1-date " + " ".join(map(str, N_REAL)) + " | J1-ref " + " ".join(map(str, N_REAL))
              + " | J1-pos " + " ".join(map(str, N_REAL)) + " |", "|---|---|---|---|---|"]
        for fid, fb, j in rows:
            L.append(f"| {fb['symbol']} {fid} {fb['target']} | {j.j0} | "
                     + " ".join(cell(j.date(n), j.j0) for n in N_REAL) + " | "
                     + " ".join(cell(j.ref(n), j.j0) for n in N_REAL) + " | "
                     + " ".join(cell(j.pos(n), j.j0) for n in N_REAL) + " |")
        L.append("")
        if ver != "v3":
            continue
        L += ["## 2. 第 3 版每条反馈的买点位置", "",
              "| 反馈 | 范围里的买点 | 范围外最近的买点（dist，同形状？） | 同一次形状的全部范围外买点（日期 dist q） | J1-pos 的旧位置 [p_start, p_end] |",
              "|---|---|---|---|---|"]
        for fid, fb, j in rows:
            outs = [(j.dist(d), d) for d in j.b.buy_days if j.dist(d) > 0]
            near = min(outs) if outs else None
            near_shape = None
            if near:
                near_shape = any(near[1] in j.b.hits[i].buy_days for i in j.shape)
            shape_txt = ("是" if near_shape else "否") if fb["target"] == "family" else "不适用：没存阶跃"
            near_txt = f"{near[1]}（{near[0]}，{shape_txt}）" if near else "无"
            qs = " ".join(f"{d[5:]} {k} {q}" for d, k, q in j.qs()) or "无"
            pw = (f"[{j.pos_window()[0]}, {j.pos_window()[1]}]"
                  if fb["target"] == "family" and fb.get("reference") else "—")
            L.append(f"| {fb['symbol']} {fid} {fb['target']} | {' '.join(d[5:] for d in j.in_range) or '无'} | {near_txt} | {qs} | {pw} |")
        L.append("")
        L += ["## 5. 4 条整族反馈：只看范围 vs J0（第 2、3 版）", "", "| 反馈 | 版 | 只看范围 | J0 |", "|---|---|---|---|"]
        for v in ("v2", "v3"):
            for fid, fb, j in real_rows(rp, picked, v):
                if fb["target"] == "family":
                    L.append(f"| {fb['symbol']} {fid} | {v} | {'M' if j.in_range else '·'} | {j.j0} |")
        L.append("")

    # 3. 第 1、2 版：round 文件的 families
    L += ["## 3. 第 1、2 版（round 文件的族，只算 J1-date 与范围内买点）", ""]
    flagged = []
    for ver, path in (("v1", "outputs/annotation_rounds/new_step/2026-11-16-1.json"),
                      ("v2", "outputs/annotation_rounds/new_step/2026-11-16-2.json")):
        rnd = json.loads((ROOT / path).read_text(encoding="utf-8"))["buys"]
        L += [f"### {ver}（{path}）", "", "| 反馈 | 范围里的买点 | J1-date " + " ".join(map(str, N_REAL)) + " |", "|---|---|---|"]
        for fid, fb in sorted(picked.items(), key=lambda kv: (kv[1]["symbol"], kv[1]["start"])):
            b = rnd[fb["symbol"]]
            dates = b["dates"]
            idx = {d: i for i, d in enumerate(dates)}
            rs, re_ = idx[fb["start"]], idx[fb["end"]]
            day_fam = {}
            for fam, days in b["families"].items():
                for d in days:
                    day_fam.setdefault(d, []).append(fam)
            dist = {d: (0 if rs <= idx[d] <= re_ else (idx[d] - re_ if idx[d] > re_ else rs - idx[d])) for d in day_fam}
            inr = sorted(d for d, k in dist.items() if k == 0)
            L.append(f"| {fb['symbol']} {fid} | {' '.join(d[5:] for d in inr) or '无'} | "
                     + " ".join("M" if any(k <= n for k in dist.values()) else "·" for n in N_REAL) + " |")
            if not inr:
                for d, k in sorted(dist.items()):
                    if 0 < k <= 3:
                        flagged.append(f"{fb['symbol']} {fid} {ver}：{d}，dist {k}，族起点 {', '.join(day_fam[d])}")
        L.append("")
    L += ["范围里不买了、而 dist ≤ 3 处有买点的（第 1、2 版，round 文件）：", ""] + [f"- {x}" for x in flagged or ["无"]] + [""]
    v3 = []
    for fid, fb, j in real_rows(rp, picked, "v3"):
        if not j.in_range:
            for d in j.b.buy_days:
                if 0 < j.dist(d) <= 3:
                    fams = [s for s, h in zip(rp["hit_starts"]["v3"][fb["symbol"]], j.b.hits) if d in h.buy_days]
                    v3.append(f"{fb['symbol']} {fid} v3：{d}，dist {j.dist(d)}，族起点 {', '.join(sorted(set(fams)))}")
    L += ["第 3 版（重放）同样情形：", ""] + [f"- {x}" for x in v3 or ["无"]] + [""]

    # 8. 合成例子
    L += ["## 8. 票 16 合成例子（N = " + "、".join(map(str, N_SYN)) + "）", "",
          "| 例子 | 表里那行 | 应判 | J0 | J1-date " + " ".join(map(str, N_SYN)) + " | J1-ref " + " ".join(map(str, N_SYN))
          + " | J1-pos " + " ".join(map(str, N_SYN)) + " |", "|---|---|---|---|---|---|---|"]
    for c, j in synthetic_rows():
        L.append(f"| {c['name']} | {c['row']} | {c['expect']['status']} | {j.j0} | "
                 + " ".join(cell(j.date(n), j.j0) for n in N_SYN) + " | "
                 + " ".join(cell(j.ref(n), j.j0) for n in N_SYN) + " | "
                 + " ".join(cell(j.pos(n), j.j0) for n in N_SYN) + " |")
    L.append("")
    (HERE / "designer_rules.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
