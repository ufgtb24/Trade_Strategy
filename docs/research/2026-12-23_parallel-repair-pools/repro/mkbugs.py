"""生成 bugs.json:每件毛病的原话、当时记下的情况、修它的真提交。12-18 那几件当时没写情况,由记录里的原话补一句中性的(标 mine)。"""
import json,glob,subprocess
ROOT='/home/yu/PycharmProjects/Trade_Strategy'
rec={}
for f in glob.glob(ROOT+'/outputs/annotation_rounds/_tool_bugs/*.bug'):
    d=json.load(open(f)); rec[d['id']]=d
# 键: (编号, 真提交, 记录当时的概括(不是修好后改写的), 情况)
T={
'B1':('upc-20261218T154328.431Z',['af04f441'],None,'他答着标注会话里摆的题,会话停下来以后没说下一步轮到他做什么,他来问。(mine)'),
'B3':('upc-20261218T164514.309Z',['2d3d016a'],None,'会话把一轮做完、交还给他以后,他不知道接下来该做什么:是先答没答的题,还是看新一版,还是开下一轮。(mine)'),
'B4':('upc-20261218T164514.567Z',['f1338edb'],None,'他在页面的反馈面板里看 GOVX 那条反馈:原话有几行,每行框外有页面标的 1、2、3,框里他自己当初又打了「1.」「2.」「3.」,两个序号挨着。(mine)'),
'B5':('upc-20261218T164514.830Z',['14260fce'],None,'他在反馈面板看 GOVX 那条反馈的第二行:原话里写的日子,和这一行上面小条里 step 那一格显示的起止日期不一样;那格日期其实是 app 切出来的,不是他拨的。(mine)'),
'B6':('upc-20261218T164515.064Z',['8bc72a04'],None,'会话提出改「切法」、请他回「好」时,没说清效果是试过的还是推的,也没说他那条话里有几点这次不管。(mine)'),
'B7':('upc-20261219T053214.991Z',['6bf28919'],None,'最要紧的第一题没法答：题里只显示要加的三句、没显示原来那段正面定义，看着像拿三句排除条件当整个定义；三句不相干的话捆成一个好/不好；照抄了对会话说的话当定义。'),
'B9':('upc-20261222T030503.801Z',['76429d82'],None,None),
'B10':('upc-20261222T030504.133Z',['567d9178'],None,None),
'B8':('upc-20261222T030504.457Z',['6d5d3efb'],None,None),
'B11':('upc-20261220T152042.657Z',['e08e3475','e599dd03','bab69c8d'],'题干先说「这两条」、后面才列出是哪两条；题问到的反馈能不能改、改了之后题还要不要答，页面和说明里都没写',None),
'B12':('upc-20261220T153908.223Z',['e08e3475','dda3ab7f'],'答题页自动认出题问到的反馈在出题之后改过，在题上标出来（哪条、旧话和新话），不用他来对话里说',None),
'B13':('upc-20261222T030504.770Z',['36ba9a43','83d237d0'],None,None),
'B14':('upc-20261222T135853.744Z',['36e1a743','a8a2b313','4bb3d779','78c50421','3fba30d8','04349451'],None,None),
'B15':('upc-20261222T154828.394Z',['b11a5998','22df4a42','01eb594e','843c96a2','8ff4498f'],None,None),
'B16':('pc-20261223T075818.596Z',['4c86e47b'],None,None),
'B17':('pc-20261223T092330.118Z',['803fd4d2','6d554bd9'],'答题时的 note 换成和写反馈一样的原话框：能多行、打字时提示已有特征、选中几个字点 to feature 就新建特征',None),
'B18':('pc-20261223T092330.501Z',['9756ffd0','f29aa095'],None,None),
}
OUT={}
for k,(i,cs,summ,ctx) in T.items():
    d=rec[i]; q=[x['text'] for x in d['quotes'] if x['kind']=='words']
    s=summ or (d['summary'] if d.get('summary') and i>'upc-20261222' or i.startswith('pc-') else None)
    if k in('B9','B8','B10'): s=None          # 这几条的概括是修好以后改写的,会漏答案
    files={}
    for c in cs:
        for l in subprocess.run(['git','-C',ROOT,'-c','core.quotepath=off','diff','--numstat',c+'^1',c],capture_output=True,text=True).stdout.splitlines():
            a,b,p=l.split('\t'); files[p]=files.get(p,0)+int(a)+int(b)
    OUT[k]={'id':i,'commits':cs,'quotes':q,'summary':s,'context':ctx or d.get('context'),'files':files}
json.dump(OUT,open('bugs.json','w'),ensure_ascii=False,indent=1)
for k,v in OUT.items(): print(k,v['commits'],len(v['files']),'\n  Q',v['quotes'],'\n  S',v['summary'],'\n  C',(v['context'] or '')[:400])
