#!/bin/sh
# 下载本目录实验用的公开数据到临时目录。用法: sh qe_fetch.sh <临时目录>/dl
set -e; D=${1:?}; mkdir -p "$D"; cd "$D"
for s in SPY IWM RSP QQQ; do curl -s -A "Mozilla/5.0" "https://query1.finance.yahoo.com/v8/finance/chart/$s?period1=1069000000&period2=1767225600&interval=1d&events=div" -o $s.json; done
B=https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp
for f in Portfolios_Formed_on_ME 10_Portfolios_Prior_12_2 10_Portfolios_Prior_1_0 6_Portfolios_ME_Prior_12_2 6_Portfolios_ME_Prior_1_0 F-F_Research_Data_Factors F-F_Research_Data_Factors_daily; do
  mkdir -p kf_${f}_CSV; curl -s -A "Mozilla/5.0" $B/${f}_CSV.zip -o kf_${f}_CSV/x.zip; (cd kf_${f}_CSV && unzip -oq x.zip); done
W=http://web.archive.org/web; T=www.nasdaqtrader.com/dynamic/SymDir/nasdaqtraded.txt
curl -s --compressed $W/20220129042910id_/http://$T -o nt_20220129.txt
curl -s --compressed $W/20240616094427id_/https://nasdaqtrader.com/dynamic/SymDir/nasdaqtraded.txt -o nt_20240616.txt
curl -s --compressed $W/20251124014214id_/https://$T -o nt_20251124.txt
