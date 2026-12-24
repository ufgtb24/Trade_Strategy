"""纯风格策略（只买成交额/波动最大最小的）在四把尺子下各得多少。几秒。"""
from qe_exam import *
for nm_,f in (('成交额最大',lambda t:L.F['成交额'][t]),('波动最小',lambda t:-L.F['波动63'][t]),('波动最大',lambda t:L.F['波动63'][t]),('成交额最小',lambda t:-L.F['成交额'][t])):
    for K in (10,50):
        r=evaluate(f,10,K,False); print(nm_,K,'前段/后段  打分表 %.1f/%.1f  持仓减同类 %.1f/%.1f  随机替身 %.1f/%.1f  同类替身 %.1f/%.1f'%tuple(r[0,s,i] for i in range(4) for s in (0,1)))
