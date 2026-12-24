"""盲测:一个对话在停在修之前的克隆里,一件接一件只查不改,列出要动的文件。用法: blind.py <组名> <提交> <毛病,逗号分隔>"""
import json,os,subprocess,sys,time,uuid,re
W=os.environ['TRIAL_DIR']; HERE=os.path.dirname(os.path.abspath(__file__))
g,sha,ks=sys.argv[1:4]; bugs=json.load(open(HERE+'/bugs.json'))
def brief(b):
    s='他的原话:\n'+'\n'.join('- '+q.replace('\n','\n  ') for q in b['quotes'])
    if b['summary']: s+='\n\n记下时的概括:'+b['summary']
    if b['context']: s+='\n\n当时的情况:'+b['context'].replace('(mine)','')
    return s
ASK='''只查原因、定改法,**这次不改任何文件**(也不跑全量和页面测试)。读代码和规则,想清楚真要改会怎么改,然后交三样:

1. 原因(两三句)。
2. 打算怎么改(几句;有几种改法的,选你会用的那种)。
3. 真改起来要动的文件,一个 ```json 代码块,格式:
{"files":[{"path":"仓库里的相对路径","where":"哪个函数、组件或章节","kind":"src|rule|test|e2e|generated","new":false,"sure":"yes|maybe"}],"uses":["不改它、但改法依赖它现在的行为的文件"]}

清单会拿去和别人正在改的文件比,决定这件能不能同时开工,所以要列全:源文件、规则文字(.claude/ 下的)、单元测试、页面测试(path2_web_ui/e2e)、机器生成的清单,凡是真改时会动到的都算;拿不准动不动的列上、写 maybe。'''
HEAD='''这个仓库里有一套给股票走势做标注的工具(网页在 path2_web_ui/,后端在 path2_web/,标注流程的规则和脚本在 .claude/skills/annotation-round/)。用户用它时碰到下面的毛病,现在轮到你修。只在当前目录里看,别的目录都看不了。

'''
log=open(f'{W}/log/blind-{g}.jsonl','a'); sid=str(uuid.uuid4()); R=f'{W}/{g}/Trade_Strategy'
if not os.path.exists(R): subprocess.run([HERE+'/mkclone.sh',g,sha],check=True)
env=dict(os.environ,TRIAL_OWN=f'{W}/{g}')
for n,k in enumerate(ks.split(',')):
    p=(HEAD if n==0 else '下一件,和前面的无关,照同样的办法:\n\n')+brief(bugs[k])+'\n\n'+ASK
    a=['claude','-p',p,'--model','opus','--settings',f'{W}/{g}/settings.json','--output-format','json','--dangerously-skip-permissions','--strict-mcp-config','--disallowedTools','Agent,WebSearch,WebFetch,Edit,Write,NotebookEdit']
    a+=['--session-id',sid] if n==0 else ['--resume',sid]
    t=time.time(); r=subprocess.run(a,cwd=R,env=env,capture_output=True,text=True,stdin=subprocess.DEVNULL); dt=time.time()-t
    try: o=json.loads(r.stdout)
    except Exception: o={'result':r.stdout[-2000:]+r.stderr[-2000:],'is_error':True}
    if isinstance(o,list): o=o[-1]
    txt=o.get('result') or ''; m=re.findall(r'```json\s*(\{.*?\})\s*```',txt,re.S); lst=None
    if m:
        try: lst=json.loads(m[-1])
        except Exception as e: lst={'bad':str(e)}
    log.write(json.dumps({'group':g,'bug':k,'sha':sha,'sid':sid,'sec':round(dt),'cost':o.get('total_cost_usd'),'turns':o.get('num_turns'),'err':o.get('is_error'),'list':lst,'text':txt,'models':list((o.get('modelUsage') or {}).keys())},ensure_ascii=False)+'\n'); log.flush()
    print(g,k,round(dt),'秒',o.get('total_cost_usd'),'err' if o.get('is_error') else 'ok',flush=True)
d=subprocess.run(['git','status','--porcelain'],cwd=R,capture_output=True,text=True).stdout
print(g,'完,工作区改动:',repr(d[:200]),flush=True)
