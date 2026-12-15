"""SL-V10 的取证脚本:把 spec 列的那几组旧话、新话按新办法挂一遍,看每组的两句落不落进同一个比较范围。

只读拷贝:第 1、2 个参数是真标注目录与 new_step 的 mapping.yaml 的拷贝(先拷到临时目录再给),第 3 个参数是输出目录
(建一份副本、写各组的命令打印与 summary.json)。真标注、真账本、主目录的轮次目录都不碰。

做法:新话过新办法(有特征名的脚本配,没有的照盲判的挂法);旧话放在新流程下它该住的地方,它在哪个范围由同一套挂法
现算(没特征名的旧话另交盲判核一遍,结果在 sl-v10.md)。
- 在副本上摆出「新话说出那一刻」的样子:旧句放在新流程下它该住的地方——
  · 「派发」的定义去掉由 IXHL 07-25、CAPR 12-05 两句新话写进去的反证 1 与两张不算的例图(这两句是被考的新话);
  · pattern 定义去掉 11-17 那句「我的本意是……」(被考的新话),加上迁移会搬进 pattern 定义的两句旧话:阶跃六条
    (他 11-16 同意记下)、「高位派发」退出机制(他 11-16 说的);
  · 账本换成新格式:旧账本在内存里转好的样子,另把 QBTS 05-08、05-09 改回「skill 判的还算」(新话说出前的样子),
    条件 plateau.no_overhead 的理由照 11-16 当轮报告的写法(「上方没有近期前高压着」,用价格版);
  · 他在题里同意价格版那次,摆成一道 reading 题(贴着 f-pc-90 那张图)和他点的 a,存进副本的轮次目录与标注。题面照
    11-16 当轮的材料与 questions.md 的写法:关于哪件事用他 f-pc-90 的原话,两个选项是当时讨论的价格版与涨幅版;
- 每句新话跑 attach.py 的命令外壳(没点名特征的,照盲判的结果带 --pattern / --feature),打印存进输出目录;
- 再用 path2_web/annotation/attach.py 直接查:旧句那一条在不在新话的比较范围里。
没点名特征、要会话判挂哪的句子,判法来自另派的盲判代理(结果写在 sl-v10.md),这里照它给的挂法跑。
"""
from __future__ import annotations

import datetime as dt
import io
import json
import shutil
import sys
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))

from path2_web.annotation import attach as A                    # noqa: E402
from path2_web.annotation import ledger as L                    # noqa: E402
from path2_web.annotation import questions as Q                 # noqa: E402
from path2_web.annotation import store                          # noqa: E402

P = "new_step"
UTC = dt.timezone.utc

# 被考的新话(照原样)
G1_NEW = ("但事实上，我认为这两天「不算」放量不够，甚至不算 step 阶段的问题，你不该替我回答」「「阶跃放量不够」是一个 setback "
          "毛病，不是 invalidate 毛病，05-08→05-09 位于后发生的 new_plat 阶段，应该能覆盖先发生的 step 阶段的「放量不够」问题")
G2_NEW = ("「上方有前高」针对的是对阶跃冲高是否合格的判断」「我的本意是：如果这次阶跃(机构大局买入)不是近期最强势的走势，本次 step 的"
          "最高点依旧被前高压制，说明这次的行情不会太好，因为前期才跌下来，机构可能才从这只股票上赚过钱离场，而且底部吸筹肯定不足。")
G3_NEW = "阶跃后停两天、最高价没过阶跃最高，接着猛涨创新高的，这几根接进阶跃、阶跃收在最高点"
G4_NEW = "IXHL 07-25 不算派发，跌幅不够而且，当天是一个阳线，说明有稳住的可能性(不看未来)"
G5_NEW = "CAPR 12-05 也不算派发，跌幅相对于涨幅还是比较小的，而且可以看到当天阳线，且 close 大于前一日，这些都是稳住的迹象"
G6_NEW = "慢慢吐回大半（派发第 2 种）在 new_step 里算暂时利空，由「回吐比例不大」那条管，涨回来同一次照样买；派发作废仍只管几天之内吐回大半的"

# 旧话(搬进副本的那几句)
G2_OLD = "阶跃前约三个月内有高过当天收盘的前高就先不买，越过前高或前高移出三个月后照买"
G3_OLD = "阶跃是一串 K 线；最高价回落即完成；同一起点只留一个；停顿后够猛创新高算续上；抬高按收盘；起点沿最高价抬高往前找"
G6_OLD2 = "我觉得与其判断波动小，不如加一个 invalidation 的「高位派发」退出机制"
PATTERN_BEFORE = ("类似于跃迁函数走势，一根或者几根大幅上涨的强势K线比左右两侧的波动率都高，右侧在企稳后站上新平台。构成跃迁函数的竖线"
                  "相比于两侧非常强势，大涨幅，放量。\n注意新平台要相对于阶跃阶段出现明显的成交量缩小迹象")

# 每组:新话、挂法(named = 脚本按名字配;pattern / feature:X = 盲判的结果)、--place、旧句在副本里的认法(住处, 位置含的字)
GROUPS = [
    ("G1 QBTS 05-08、05-09", G1_NEW, "named", ["days f-pc-92 2025-05-08", "days f-pc-92 2025-05-09"],
     [("place", "days f-pc-92 2025-05-08")]),
    ("G2 上方有前高", G2_NEW, "pattern", [],
     [("said", "answer "), ("skill", "条件 plateau.no_overhead")]),
    ("G3 GOVX 等切法后来加的", G3_NEW, "pattern", [], [("pattern_definition", G3_OLD[:12])]),
    ("G4 IXHL 07-25 不算派发", G4_NEW, "named", [],
     [("feature_definition", "「派发」都要有 1"), ("feature_definition", "「派发」有一种就算 1"), ("page", "f-pc-94")]),
    ("G5 CAPR 12-05 不算派发", G5_NEW, "named", [], [("page", "f-pc-104")]),
    ("G6 慢慢吐回大半算暂时利空", G6_NEW, "named", [],
     [("feature_definition", "「派发」有一种就算 2"), ("pattern_definition", G6_OLD2[:12])]),
    ("G7 派发释义下意思相同的两处出处", G2_NEW, "pattern", [],
     [("feature_definition", "「派发」释义"), ("page", "f-pc-108（JZ 2023-02-17～2023-03-08）第 2 行")]),
]


def _trim_dist(definition: str) -> str:
    """「派发」的定义去掉反证一段与 IXHL 07-25、CAPR 12-05 两张不算的例图。"""
    out, skip = [], False
    for line in definition.split("\n"):
        s = line.strip()
        if s.startswith("反证"):
            skip = True
            continue
        if skip and (s.startswith("例图") or s.startswith("都要有") or s.startswith("有一种就算") or s.startswith("辅证")):
            skip = False
        if skip or s in ("IXHL 2025-07-25", "CAPR 2025-12-05"):
            continue
        out.append(line)
    return "\n".join(out)


def build(src_ann: Path, src_map: Path, work: Path) -> tuple[dict, Path, Path]:
    """建副本:返回 (配置, mapping 副本, 轮次目录副本)。"""
    if work.exists():
        shutil.rmtree(work)
    ann, rounds = work / "annotations", work / "rounds"
    shutil.copytree(src_ann, ann)
    rounds.mkdir(parents=True)
    mp = work / "mapping.yaml"
    shutil.copy(src_map, mp)
    cfg = {"annotation_dir": str(ann), "machine": "pc"}
    read = store.read_annotations(cfg)
    revs, state = read["revs"], read["state"]
    dist = next(f for f in state["features"] if f["name"] == "派发")
    pat = next(p for p in state["patterns"] if p["name"] == P)
    q = Q.place(rounds, P, {"type": "reading",
                           "topic": "你写的「之前近期有较大的波动，甚至已经有大幅冲高回落……」怎么判",
                           "text": "前高拿什么比",
                           "options": [G2_OLD, "涨幅版：阶跃最猛的一根比之前约三个月里任何一根都猛才买"],
                           "recommendation": "a", "symbol": "IXHL", "date": "2025-08-29"}, machine="pc",
                now=dt.datetime(2026, 11, 16, 9, tzinfo=UTC))
    ops = [
        {"kind": "feature", "id": dist["id"], "base": revs["feature"][dist["id"]],
         "value": {**dist, "definition": _trim_dist(dist["definition"])}},
        {"kind": "pattern", "id": P, "base": revs["pattern"][P],
         "value": {**{k: v for k, v in pat.items() if k != "definition_lines"},
                   "definition": PATTERN_BEFORE + "\n" + G3_OLD + "\n" + G6_OLD2}},
        {"kind": "reply", "id": "r-pc-9001", "base": None,
         "value": {"id": "r-pc-9001", "pattern": P, "question": q["id"], "value": "choice", "option": "a"}},
    ]
    store.append_batch(cfg, ops, now=dt.datetime(2026, 12, 14, 23, tzinfo=UTC))
    led = L.load(mp)
    sess = json.loads(json.dumps(led.session))
    places = sess.setdefault("user", {}).setdefault("places", {})
    for d in ("2025-05-08", "2025-05-09"):
        places.pop(f"days f-pc-92 {d}", None)
    sess.setdefault("by_session", {}).setdefault("days", {})["f-pc-92"] = {
        d: {"value": "upheld", "at": "2026-11-17T00:00:00Z", "why": "他选「按当初点的阶跃来读，保持原版」推出"}
        for d in ("2025-05-08", "2025-05-09")}
    sess["by_session"]["conditions"]["plateau.no_overhead"]["why"] = "上方没有近期前高压着，用价格版：" + G2_OLD
    L.write_session(mp, sess, replace_legacy=True)
    return cfg, mp, rounds


def _cli():
    import importlib.util
    path = ROOT / ".claude/skills/annotation-round/scripts/attach.py"
    spec = importlib.util.spec_from_file_location("_ars_attach", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main() -> int:
    src_ann, src_map, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    cfg, mp, rounds = build(src_ann, src_map, out / "copy")
    cli = _cli()
    read = store.read_annotations(cfg)
    state, hist = read["state"], read["name_history"]
    led = L.load(mp)
    values = L.now(led.session, L.page_values(read, P))
    reading = Q.read(rounds, P)
    items = A.entries(state, P, session=led.session, values=values, questions=reading.questions,
                      history=hist["by_name"], gone=A.survivors(hist))
    summary = []
    for k, (name, new, how, place, olds) in enumerate(GROUPS, 1):
        args = [P, "--text", new, "--annotation-dir", cfg["annotation_dir"], "--mapping", str(mp), "--rounds-dir",
                str(rounds)]
        if how == "pattern":
            args.append("--pattern")
        for p in place:
            args += ["--place", p]
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = cli.main(args, cfg=cfg)
        (out / f"G{k}.txt").write_text(buf.getvalue(), encoding="utf-8")
        named = A.named(new, state["features"])
        if how == "named":
            scope = A.in_scope(items, [fid for n in named for fid in n.fids])
        else:
            scope = A.pattern_scope(items)
        rows = []
        for home, mark in olds:
            if home == "place":
                v = (led.by_session.get("days") or {}).get("f-pc-92", {}).get(mark.split(" ")[2])
                rows.append({"old": mark, "in_scope": v is not None and mark in place, "via": "同一处的键"})
                continue
            hit = [e.ref for e in scope if e.home == home and (mark in e.ref or mark in e.text)]
            rows.append({"old": f"{home}:{mark}", "in_scope": bool(hit), "via": hit})
        summary.append({"group": name, "exit": code, "how": how, "named": [n.name for n in named], "olds": rows})
    (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for s in summary:
        print(s["group"], s["how"], s["named"], [(r["old"][:40], r["in_scope"]) for r in s["olds"]])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
