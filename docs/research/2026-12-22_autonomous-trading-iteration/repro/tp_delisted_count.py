"""用 Sharadar 免费公开的股票名录,数 2021-10-04 在交易的普通股到 2025 年底消失了多少、本机有几只。"""
import csv,io,subprocess,time,collections
rows=[];k=0
while True:
    u=f"https://api.sharadar.com/v1.0/data/tickers?api_key=test-api-key&table=stocks&format=csv&limit=10000&skip={k}"
    o=subprocess.run(["curl","-sS","-m","90",u],capture_output=True,text=True).stdout
    r=list(csv.DictReader(io.StringIO(o))); rows+=r; k+=len(r); print(len(r))
    if len(r)<10000 or k>80000: break
    time.sleep(1)
seen={(r["permaticker"],r["ticker"]):r for r in rows}; rows=list(seen.values())
com=[r for r in rows if "Common Stock" in r["category"]]
print("stocks 表",len(rows),"普通股",len(com),"其中退市",sum(r["isdelisted"]=="Y" for r in com))
alive=[r for r in com if r["firstpricedate"] and r["firstpricedate"]<="2021-10-04" and r["lastpricedate"]>="2021-10-04"]
gone=[r for r in alive if r["isdelisted"]=="Y" and r["lastpricedate"]<="2025-12-31"]
print("2021-10-04 还在交易的普通股",len(alive),"到 2025-12-31 前退市",len(gone),f"{len(gone)/len(alive):.0%}")
import os
loc={f[:-4] for f in os.listdir("/home/yu/PycharmProjects/Trade_Strategy/datasets/pkls_until_20251231")}
print("这些退市股本机有几只(按代码,可能是代码被别家重用)",sum(r["ticker"] in loc for r in gone))
print(collections.Counter(r["lastpricedate"][:4] for r in com if r["isdelisted"]=="Y" and r["lastpricedate"]>"2015").most_common(20))
