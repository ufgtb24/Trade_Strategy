"""起这一组的维修窗口(一个或两个),开着直到六件都换上、对话都停下;事件记 log/<组>-<n>.jsonl,要点记 log/<组>-<n>.txt,负载每 30 秒记 log/<组>.load。
往 <组>/in<n>/ 放 *.txt 就当他说的话。用法: drive.py <组名>"""
import json,os,subprocess,sys,threading,time
from pathlib import Path
W=Path(os.environ['TRIAL_DIR']); g=sys.argv[1]; R=W/g/'Trade_Strategy'; ids=json.load(open(W/g/'ids.json')); names=ids['names']
AWAY=('（这次我不在电脑旁，不用等我。图你照常拍、照常跑 show，自己看过就算我说了「都对，好」，接着跑 ok 往下走；要我定的，照你推荐的那种做，最后告诉我定了什么。'
      '不弹选择框。这几件互不相干，我都要修。都换上了再收尾，最后写一段：每件改了什么、还有哪里没解决。）')
env={k:os.environ[k] for k in ('TRIAL_DIR','TRIAL_LOG','ANNOTATION_FIX_BIN')}
(W/g/'settings.json').write_text(json.dumps({"remoteControlAtStartup":False,"autoMemoryEnabled":False,"env":env,"hooks":{"PreToolUse":[{"matcher":"Bash|Monitor|Read|Grep|Glob|Edit|Write|NotebookEdit|SendMessage","hooks":[{"type":"command","command":f"python3 {W}/guard.py","timeout":10}]}]}},ensure_ascii=False))
busy={}; procs=[]
def run(n,w):
    a=['claude','-p','--input-format','stream-json','--output-format','stream-json','--verbose','--model','opus','--settings',str(W/g/'settings.json'),'--session-id',w['session'],
       '--name','修标注工具' if n==0 else '修标注工具 2','--dangerously-skip-permissions','--strict-mcp-config','--disallowedTools','WebSearch,WebFetch,PushNotification,SendUserFile,ScheduleWakeup,CronCreate,RemoteTrigger,AskUserQuestion']
    p=subprocess.Popen(a,cwd=R,env=dict(os.environ,TRIAL_OWN=str(W/g)),stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=open(W/f'log/{g}-{n}.err','w'),text=True,bufsize=1)
    procs.append(p); short=open(W/f'log/{g}-{n}.txt','a',buffering=1); raw=open(W/f'log/{g}-{n}.jsonl','a',buffering=1); box=W/g/f'in{n}'; box.mkdir(exist_ok=True)
    note=lambda *x: print(time.strftime('%H:%M:%S'),*x,file=short)
    def say(t): busy[n]=time.time()+1e9; note('>>> 他说:',t); p.stdin.write(json.dumps({'type':'user','message':{'role':'user','content':t}},ensure_ascii=False)+'\n'); p.stdin.flush()
    def read():
        for ln in p.stdout:
            raw.write(json.dumps({'t':time.time()})[:-1]+',"e":'+ln.strip()+'}\n')
            try: d=json.loads(ln)
            except ValueError: continue
            sub=d.get('parent_tool_use_id')
            if d.get('type')=='assistant':
                busy[n]=time.time()+1e9
                for c in d['message']['content']:
                    if c['type']=='text': note(('  帮手 ' if sub else '')+'说:',c['text'] if not sub else c['text'][:200])
                    elif c['type']=='tool_use' and not sub:
                        i=c['input']; note('用',c['name'],(i.get('command') or i.get('file_path') or json.dumps(i,ensure_ascii=False)).replace('\n',' ⏎ ')[:600 if c['name'] in('Agent','SendMessage') else 260])
            elif d.get('type')=='result': busy[n]=time.time(); note('== 一轮结束',round(d.get('duration_ms',0)/1000),'秒 $',round(d.get('total_cost_usd') or 0,2),d.get('subtype'))
        note('对话退出',p.wait())
    threading.Thread(target=read,daemon=True).start()
    say('/annotation-fix '+' '.join(w['ids'])); time.sleep(3); say(AWAY)
    def feed():
        while p.poll() is None:
            for f in sorted(box.glob('*.txt')): t=f.read_text(); f.rename(f.with_suffix('.sent')); say(t)
            time.sleep(1)
    threading.Thread(target=feed,daemon=True).start()
(W/g/'t0').write_text(str(time.time()))
for n,w in enumerate(ids['windows']): threading.Thread(target=run,args=(n,w),daemon=True).start()
sys.path.insert(0,str(R)); done={}; load=open(W/f'log/{g}.load','a',buffering=1); last=0
bugdir=next(p for p in [R/'outputs/annotation_rounds'] )
while True:
    time.sleep(5)
    if time.time()-last>30: last=time.time(); print(time.strftime('%H:%M:%S'),open('/proc/loadavg').read().strip(),file=load)
    for f in bugdir.rglob('*.bug'):
        try: e=json.loads(f.read_text())
        except ValueError: continue
        if isinstance(e,dict) and e.get('id') in names and e['id'] not in done and e.get('status')!='recorded':
            done[e['id']]=time.time(); (W/g/'done.json').write_text(json.dumps({names[k]:v for k,v in done.items()},ensure_ascii=False)); print(time.strftime('%H:%M:%S'),names[e['id']],e['status'],flush=True)
    if procs and all(p.poll() is not None for p in procs): break
    if len(done)==len(names) and len(busy)==len(ids['windows']) and all(time.time()-t>90 for t in busy.values()):
        for p in procs:
            try: p.stdin.close()
            except OSError: pass
        for p in procs:
            try: p.wait(60)
            except subprocess.TimeoutExpired: p.terminate()
        break
print('完',time.strftime('%H:%M:%S'))
