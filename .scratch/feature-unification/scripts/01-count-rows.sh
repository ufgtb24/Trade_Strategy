#!/usr/bin/env bash
# 票 01：数结论文件各表的行数、按键分类的行数、按「统一后」取值的行数。只读。
# 用法（仓库根目录）：bash .scratch/feature-unification/scripts/01-count-rows.sh
F=.scratch/feature-unification/research/01-atom-vs-feature-keys-inventory.md
grep -E '^\| (PA|PF|B|S|C|R)-[0-9]+ \|' "$F" | awk -F'|' '
  { id=$2; gsub(/ /,"",id); sub(/-[0-9]+$/,"",id); n[id]++; total++
    key=$4; last=$6
    if (key ~ /原子的字|原子（每处）/) k["含 原子的字"]++
    if (key ~ /特征编号/) k["含 特征编号"]++
    if (key ~ /特征名字面/) k["含 特征名字面"]++
    if (key ~ /其他/) k["含 其他"]++
    if (key ~ /^ *无/) k["无键（只有说法）"]++
    if (key ~ /原子的字|原子（每处）/ && key !~ /特征编号|特征名字面/) k["只和原子有关（不含特征的两种键）"]++
    if (key ~ /特征编号|特征名字面/ && key !~ /原子的字|原子（每处）/) k["只和特征有关（不含原子的字）"]++
    if (key ~ /原子的字|原子（每处）/ && key ~ /特征编号|特征名字面/) k["一行里原子和特征的键都有"]++
    if (last ~ /键受影响/) l["键受影响"]++
    if (last ~ /认法受影响/) l["认法受影响"]++
    if (last ~ /键不动/) l["键不动"]++
    if (last ~ /只改说法/) l["只改说法"]++
    if (last ~ /键受影响/) a[id]++
  }
  END {
    print "总行数: " total
    print "-- 各表行数（PA 页面原子 / PF 页面特征 / B 后端 / S 存储 / C 会话脚本 / R 会话规则）"
    for (i in n) print "  " i ": " n[i] "  其中键受影响 " a[i]+0
    print "-- 按键（一行有两种键的两边都算）"
    for (i in k) print "  " i ": " k[i]
    print "-- 按「统一后」（一行写了两种的两边都算）"
    for (i in l) print "  " i ": " l[i]
  }' | tee .scratch/feature-unification/scripts/01-count-rows.out.txt
