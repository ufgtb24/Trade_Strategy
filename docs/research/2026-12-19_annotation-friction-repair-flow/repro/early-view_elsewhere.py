import sys,datetime as dt
from pathlib import Path
sys.path.insert(0,sys.argv[1])
sys.argv=[sys.argv[0]]
from split_segments import T, verbatim
PROJ=Path.home()/'.claude/projects'
tz=dt.datetime.now().astimezone().tzinfo
W=[('A005 出题','2026-12-11 11:41','2026-12-11 12:04'),('A006 改版','2026-12-12 01:13','2026-12-12 01:50'),('A057 开轮','2026-12-14 01:03','2026-12-14 01:19'),('B003 出题','2026-12-18 10:24','2026-12-18 10:38'),('B012 改版','2026-12-18 11:10','2026-12-18 11:43')]
for n,a,b in W:
    lo=dt.datetime.fromisoformat(a).replace(tzinfo=tz); hi=dt.datetime.fromisoformat(b).replace(tzinfo=tz)
    print('==',n,a,b[11:]); seen=set()
    for p in PROJ.glob('*/*.jsonl'):
        if p.stem[:8] in('918b8520','4dbc3b78') or dt.datetime.fromtimestamp(p.stat().st_mtime).astimezone()<lo: continue
        w=T._his_words(p,verbatim)
        if not w: continue
        for no,e in T._load(p):
            if no in w and e.get('uuid') not in seen:
                at=T._time(e.get('timestamp'))
                if at and lo<=at<=hi:
                    seen.add(e.get('uuid')); print('  ',at.strftime('%H:%M:%S'),p.parent.name[-22:],p.stem[:8],no,' / '.join(t for _,t in w[no]).replace('\n',' ')[:70])
