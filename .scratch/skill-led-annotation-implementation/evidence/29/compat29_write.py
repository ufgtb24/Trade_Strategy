"""用新代码(本票分支)写一份轮次目录:开轮记号 + 等回话记号,另一 pattern 只有旧代码出口留下的等回话记号。"""
import datetime as dt, sys
from pathlib import Path
from path2_web.annotation import round_step as S
print("new code:", S.__file__)
rounds = Path(sys.argv[1])
T0 = dt.datetime(2026, 12, 16, 1, 0, 0, tzinfo=dt.timezone.utc)
S.mark_opened(rounds, "p", machine="pc", now=T0)
S.mark_waiting(rounds, "p", "pc-20261216T010030.000Z", machine="pc", now=T0 + dt.timedelta(seconds=30))
print("new status p:", S.status(rounds, "p"), S.words_of(S.status(rounds, "p")))
for f in sorted((rounds / "p").iterdir()):
    print("---", f.name); print(f.read_text(encoding="utf-8"), end="")
