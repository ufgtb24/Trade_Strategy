"""真改:在给定的副本里修一件或接着修下一件。
用法: fixrun.py <副本目录> <会话编号> <new|resume> <毛病> [plan|do|all] [附加一段话的文件]
plan=只查并写清单;do=按先前的清单动手;all=先写清单再动手(默认)。结果追加到 log/fix.jsonl"""
import json,os,subprocess,sys,time,re
from blindlib import brief
W=os.environ['TRIAL_DIR']; HERE=os.path.dirname(os.path.abspath(__file__))
D,sid,mode,k=sys.argv[1:5]; what=sys.argv[5] if len(sys.argv)>5 else 'all'; extra=open(sys.argv[6]).read() if len(sys.argv)>6 else ''
b=json.load(open(HERE+'/bugs.json'))[k]
HEAD='''这个仓库里有一套给股票走势做标注的工具(网页在 path2_web_ui/,后端在 path2_web/,标注流程的规则和脚本在 .claude/skills/annotation-round/)。用户用它时碰到下面的毛病,由你修。只在当前目录(一份 git worktree,已经装好依赖)里做,别的目录都看不了,不推送、不合并、不起别的对话。没有人在旁边答你的问题,拿不准的自己定,最后写明。

'''
PLAN='''**先查后改**。查清原因、想好改法之后,改任何文件之前,先把真要改时会动的文件写进 `.plan/%s.json`(这个目录不提交),格式:
{"files":[{"path":"仓库里的相对路径","where":"哪个函数、组件或章节","kind":"src|rule|test|e2e|generated","new":false,"sure":"yes|maybe"}],"uses":["不改它、但改法依赖它现在的行为的文件"]}
要列全:源文件、规则文字、单元测试、页面测试(path2_web_ui/e2e)、机器生成的清单;拿不准动不动的写 maybe。它会拿去和别人正在改的文件比。写完就别再回头改这份清单。
'''%k
DO='''动手改:
- 修的是他说的那件事,不顺手改别的;页面上的字、规则照项目规范写。规则总量有上限:`uv run python .claude/skills/annotation-fix/scripts/rules.py count` 超了就得删并别的句子。
- 补测试,跑和这件有关的:Python 的单个文件 `uv run pytest <文件>`;前端单测和类型检查可以整个跑(在 path2_web_ui/ 里 `VITE_API_BASE=http://127.0.0.1:9 npx vitest run`,`npx vue-tsc --noEmit -p tsconfig.json`);页面测试只跑你动到的那几份:`sh path2_web_ui/e2e/runSpec.sh <文件名>`。**不跑全量、不跑挑出的整批页面测试**,那是合成一批以后由别人跑的。
- 动到页面的,用 `sh path2_web_ui/e2e/look/look.sh`(写法见它开头)拍一张看样子对不对。
- 改完提交一次:提交说明写原因,单独一行 `Tool-Bug: %s`。只提交这一件的改动。
最后用十行以内说:原因、改成了什么、他现在看到什么、跑了哪些测试、哪些是你自己拿的主意。'''%b['id']
if mode=='new': p=HEAD+brief(b)+'\n\n'
elif what=='do': p=''
else: p='这件提交了。下一件,和前面的无关(有关的你自己看得出来),照同样的规矩:\n\n'+brief(b)+'\n\n'
if extra: p+=extra+'\n\n'
if what in('plan','all'): p+=PLAN+'\n'
p+= '这一步只写清单,先不动手,写完就停。' if what=='plan' else DO
os.makedirs(D+'/.plan',exist_ok=True); own=W+'/'+os.path.relpath(D,W).split('/')[0]
a=['claude','-p',p,'--model','opus','--settings',f'{own}/settings.json','--output-format','json','--dangerously-skip-permissions','--strict-mcp-config','--disallowedTools','WebSearch,WebFetch']
a+=['--session-id',sid] if mode=='new' else ['--resume',sid]
env=dict(os.environ,TRIAL_OWN=D); t=time.time(); r=subprocess.run(a,cwd=D,env=env,capture_output=True,text=True,stdin=subprocess.DEVNULL); t2=time.time()
try: o=json.loads(r.stdout); o=o[-1] if isinstance(o,list) else o
except Exception: o={'result':r.stdout[-2000:]+r.stderr[-2000:],'is_error':True}
head=subprocess.run(['git','log','--oneline','-3'],cwd=D,capture_output=True,text=True).stdout; st=subprocess.run(['git','status','--porcelain'],cwd=D,capture_output=True,text=True).stdout
open(f'{W}/log/fix.jsonl','a').write(json.dumps({'dir':D,'sid':sid,'bug':k,'what':what,'mode':mode,'start':t,'end':t2,'sec':round(t2-t),'cost':o.get('total_cost_usd'),'turns':o.get('num_turns'),'err':o.get('is_error'),'text':o.get('result'),'head':head,'status':st,'models':list((o.get('modelUsage') or {}).keys())},ensure_ascii=False)+'\n')
print(time.strftime('%H:%M:%S'),os.path.basename(D),k,what,round(t2-t),'秒','出错' if o.get('is_error') else 'ok',flush=True)
