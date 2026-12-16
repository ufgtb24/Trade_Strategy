"""旧代码的出口只去掉开轮记号、留下等回话记号;新代码下一次开轮时它不作数。"""
import datetime as dt, sys
from pathlib import Path
from path2_web.annotation import round_step as S
rounds = Path(sys.argv[1])
print("new status after old exit:", S.status(rounds, "p"))
S.mark_opened(rounds, "p", machine="pc", now=dt.datetime(2026, 12, 16, 2, 0, 0, tzinfo=dt.timezone.utc))
print("new status after reopening:", S.status(rounds, "p"))
