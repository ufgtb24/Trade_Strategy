#!/usr/bin/env bash
# 票 01：把命中行按「所在函数」归并，输出 文件 | 函数声明行号 | 函数声明 | 命中行号列表。
# 用法：bash 01-by-function.sh '<正则>' 文件...   （只读）
PAT="$1"; shift
for f in "$@"; do
  awk -v pat="$PAT" -v F="$f" '
    BEGIN{IGNORECASE=1}
    /^(export )?(default )?(async )?function |^(export )?const [A-Za-z_0-9]+ = |^(export )?(interface|type|class) |^  (async )?[a-zA-Z_0-9]+\(.*\) *(: *[^=]+)?\{ *$|^def |^class |^    def |^function |^const [A-Za-z_0-9]+ = (computed|defineStore|ref|\()|^<template|^<script|^<style/ {fn=FNR": "substr($0,1,110)}
    $0 ~ pat && $0 !~ /^[ \t]*(\/\/|\*|\/\*|#)/ { if(!(fn in seen)){order[++n]=fn; seen[fn]=1} hits[fn]=hits[fn]" "FNR }
    END{for(i=1;i<=n;i++) print F" | "order[i]" |"hits[order[i]]}
  ' "$f"
done
