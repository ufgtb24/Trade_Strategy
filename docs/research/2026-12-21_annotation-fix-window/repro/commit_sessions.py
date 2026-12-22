"""把 2026-12-17 之后动过标注工具的提交对回说这件事的对话：哪份记录的工具调用里写过这条提交的标题。只读。"""
import json,subprocess,glob,os,collections,datetime as dt
R='/home/yu/PycharmProjects/Trade_Strategy'
D=os.path.expanduser('~/.claude/projects/-home-yu-PycharmProjects-Trade-Strategy')
log=subprocess.run(['git','-C',R,'log','--since=2026-12-17','--date=iso','--format=%h\t%ad\t%s','--','path2_web','path2_web_ui','.claude/skills/annotation-round','.claude/skills/annotation-fix'],capture_output=True,text=True).stdout.splitlines()
subj={}
for l in log:
    h,d,t=l.split('\t'); subj[h]=(d,t)
hits=collections.defaultdict(set)
for f in glob.glob(D+'/**/*.jsonl',recursive=True):
    if os.path.getmtime(f)<dt.datetime(2026,12,17).timestamp(): continue
    s=os.path.relpath(f,D)[:8]
    for line in open(f,errors='replace'):
        if '"tool_use"' not in line or 'commit' not in line and 'merge' not in line: continue
        for h,(d,t) in subj.items():
            if t[:24] in line: hits[h].add(s)
for h,(d,t) in subj.items(): print(h,d[5:16],sorted(hits.get(h,[])),t[:60])
