"""特征协议研究:用参照实现 chart_parents 算每张图上真实的框套框,并列出每个框的 feature、attrs、成员关系。

只读。交易日取 read_bars 的日期(同会话)。
运行:.venv/bin/python docs/research/2026-12-06_feature-as-protocol/repro/nesting_detail.py
"""
from path2_web import config
from path2_web.annotation.membership import chart_parents
from path2_web.annotation.store import read_annotations
from path2_web.data import read_bars
from path2_web.config import view_dataset_dir


def main():
    cfg = config.load_config()
    s = read_annotations(cfg)["state"]
    name = {f["id"]: f["name"] for f in s["features"]}.get
    for c in s["charts"]:
        if not c["boxes"]:
            continue
        df = read_bars(view_dataset_dir(cfg), c["symbol"])
        days = [str(d)[:10] for d in df.index] if df is not None else []
        par = chart_parents(c["boxes"], c["samples"], days)
        held = {}
        for x in c["samples"]:
            for b in x["members"]:
                held.setdefault(b, []).append(x["date"])
        print(f"== {c['symbol']}")
        for b in c["boxes"]:
            attrs = {name(k): v for k, v in (b.get("attrs") or {}).items()}
            p = par.get(b["id"])
            pf = None
            if p:
                pb = next(o for o in c["boxes"] if o["id"] == p)
                pf = f"{name(pb['feature'])} {pb['start']}~{pb['end']}"
            extra = ""
            if b.get("detach"):
                extra += " detach"
            if b.get("attach"):
                extra += f" attach={b['attach']}"
            print(f"  {b['id']} {b['start']}~{b['end']} [{name(b['feature'])}] attrs={attrs} "
                  f"⊂ {pf} 样本={held.get(b['id'], [])}{extra}")


if __name__ == "__main__":
    main()
