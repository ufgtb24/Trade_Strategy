"""在一份克隆里摆好六件毛病和窗口登记。用法: setup.py <组名>;写出 <组>/ids.json:{windows: [{session, ids}...], names: {编号: 名}}"""
import json,sys,time,uuid
from pathlib import Path
W=Path('/home/yu/.cache/repair-two-ways'); g=sys.argv[1]; R=W/g/'Trade_Strategy'; sys.path.insert(0,str(R))
from path2_web.annotation import tool_bugs as tb, fix_window as F
assert Path(tb.__file__).is_relative_to(R)
bugs=json.load(open('/home/yu/PycharmProjects/Trade_Strategy/docs/research/2026-12-23_parallel-repair-pools/repro/bugs.json'))
b=lambda k: (bugs[k]['quotes'],bugs[k]['summary'],(bugs[k]['context'] or '').replace('(mine)',''))
ITEMS={
 '序号':(b('B4')[0],'反馈面板里他自己打了「1.」，框外又写一个 1，两个序号挨着',b('B4')[2]),
 '丢字':(['反馈面板里写了一半，点一下面板外面，字就没了。是不是只要点到面板外就会遇到'],'反馈面板、cut 面板里写了没存的，点一下面板外面就关了，字丢了',
        '他在 compare 里写反馈，写到一半去点图、点侧栏，面板关掉，再打开是空的。他定了：有没存的，点外面不关、字留着；换股票、换看法、换 pattern、打开另一条这些会换走它的，动手前先问一句，不要就什么都不动；Esc 和 cancel 才是不要了。'),
 '挂着':(['后端早就好了，存也存得进去，页头还一直写着 annotations unavailable'],'后端断过一次又好了以后，存得进去了，页头仍写 annotations unavailable',
        '标注目录有一阵不在，他存了一下被拒；后来目录回来了，再存就成了，页头那个小块还在，图上的画图工具也还是灰的，刷新页面才好。'),
 '新建':b('B18'),'拆段':b('B13'),
 '选项':(['没选的选项和题面都是灰的，分不开'],'选择题没选的选项和题面都是灰底，看不出哪块能点','他在答选择题：题面是浅灰底，选项也是浅灰底。')}
SPLIT={'agents':[['序号','新建','丢字','拆段','挂着','选项']],'one':[['序号','新建','丢字','拆段','挂着','选项']],'windows':[['序号','丢字','挂着'],['新建','拆段','选项']]}[g]
got={}
for n,(q,s,c) in ITEMS.items():
    got[n]=tb.record_said(tb.rounds_dir_of(R),rnd='new_step/2026-12-22-2',step='他答题、看图的时候',quotes=q,machine='pc',summary=s,context=c)['id']; time.sleep(1.1)
out={'windows':[],'names':{v:k for k,v in got.items()}}
for part in SPLIT:
    sid=str(uuid.uuid4()); F.register(R,sid,'弹出来的'); ids=[got[n] for n in part]
    for i in ids: tb.put(tb.rounds_dir_of(R),[i],window={'session':sid,'machine':'pc','at':tb._iso(tb._now(None))})
    out['windows'].append({'session':sid,'ids':ids,'names':part})
(W/g/'ids.json').write_text(json.dumps(out,ensure_ascii=False,indent=1)); print(json.dumps(out,ensure_ascii=False))
