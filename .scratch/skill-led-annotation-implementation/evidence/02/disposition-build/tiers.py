import json,re,collections
d=json.load(open('hits.json'))
base='/home/yu/PycharmProjects/Trade_Strategy/.scratch/'
files={'AP2':base+'annotation-path2/spec.md','FAC':base+'feedback-atom-concept/spec.md','FU':base+'feature-unification/spec.md'}
L={k:open(v,encoding='utf-8').read().split('\n') for k,v in files.items()}
AG=re.compile(r'agent 默认|会话默认|合成补|cc 默认')
def tier(f,ln,lm):
    s=L[f][ln-1]
    if f=='AP2':
        if 12<=ln<=332: return '拍板层'
        return 'inline?' if lm else '否'
    lo,hi={'FAC':(129,441),'FU':(131,427)}[f]
    if f=='FAC' and 399<=ln<441: return '第16节'
    if lo<=ln<hi:
        return 'agent默认?' if AG.search(s) else '规格声明'
    if 12<=ln<lo: return '前述'
    return 'inline?' if lm else '否'
