"""票 15 兼容核对:新代码写出新东西(结束记录、counted 毛病、round 文件 backlog 键、带链接的待办),新旧代码各读一遍。
用法:
  python compat.py write <目录>          # 新代码(本票分支)在临时目录里写
  PYTHONPATH=<旧代码> python compat.py read <目录>   # 旧代码读;不设 PYTHONPATH 就是新代码读
只写给的临时目录。"""
import datetime as dt
import json
import sys
from pathlib import Path

import path2_web
print("path2_web from", Path(path2_web.__file__).parent, file=sys.stderr)

from path2_web.annotation import questions as Q, tool_bugs, ledger as L, round_checks

P = "new_step"


def write(root: Path):
    rounds = root / "rounds"
    rounds.mkdir(parents=True)
    t0 = dt.datetime(2026, 12, 14, 9, 0, tzinfo=dt.timezone.utc)
    base = {"type": "reading", "topic": "支撑不稳怎么读", "text": "按哪段看?", "options": ["按阶跃", "按平台"],
            "recommendation": "a"}
    q1 = Q.place(rounds, P, {**base, "symbol": "AAPL", "date": "2024-01-29"}, machine="pc", now=t0)
    q2 = Q.place(rounds, P, {**base, "symbol": "AAPL", "date": "2024-02-05"}, machine="pc",
                 now=t0 + dt.timedelta(minutes=1))
    q3 = Q.place(rounds, P, {**base, "topic": "另一道"}, machine="pc", now=t0 + dt.timedelta(minutes=2))
    Q.end_question(rounds, P, q1["id"], Q.REPLACED, {"by": q2["id"]}, machine="pc")
    tool_bugs.record_counted(rounds, rnd=f"{P}/2026-12-14-1", step="第 1 步 定格", place="counts open_questions",
                             text="没答的题数连着两轮涨:1 → 2 → 3", machine="pc")
    rf = rounds / P / "2026-12-14-1.json"
    real = json.loads(Path("/home/yu/PycharmProjects/Trade_Strategy/outputs/annotation_rounds/new_step/2026-12-11-1.json")
                      .read_text(encoding="utf-8"))          # 只读主目录那份,写进临时目录
    rf.write_text(json.dumps({**real, "backlog": {
        "at": "2026-12-14T09:00:00Z", "single_task": "cut", "open_questions": [[q3["id"], "另一道（reading）"]],
        "todos": [], "due": [], "overdue": [], "carried": [], "counts": {"open_questions": 1}}},
        ensure_ascii=False), encoding="utf-8")
    m = root / "mapping.yaml"
    m.write_text("session:\n  format: 2\n", encoding="utf-8")
    L.add_todo(m, "下一轮再问", "这个先放着", "next", question=q3["id"], feedback=["f-pc-1"])
    print("wrote", q1["id"], q2["id"], q3["id"])


def read(root: Path):
    rounds = root / "rounds"
    r = Q.read(rounds, P)
    print("questions:", [q["id"] for q in r.questions])
    print("ended:", [(q["id"], e["kind"]) for q, e in getattr(r, "ended", [])])
    print("unreadable:", r.unreadable)
    b = tool_bugs.read(rounds)
    print("bugs:", [e["source"] for e in b.entries], "bug problems:", getattr(b, "problems", None) or
          getattr(b, "unreadable", None))
    rnd = round_checks.load_round(rounds / P / "2026-12-14-1.json", P)
    print("round file keys:", sorted(rnd))
    try:
        from path2_web.annotation import revision
        d = revision.round_digest(P, rounds / P / "2026-12-14-1.json")
        print("round_digest ok, chars:", len(d) if isinstance(d, str) else type(d).__name__)
    except Exception as e:
        print("round_digest:", type(e).__name__, str(e)[:200])
    try:
        led = L.load(root / "mapping.yaml")
        print("todos:", led.user.get("todos"))
    except Exception as e:
        print("ledger error:", type(e).__name__, str(e)[:300])


if __name__ == "__main__":
    {"write": write, "read": read}[sys.argv[1]](Path(sys.argv[2]))
