#!/usr/bin/env bash
# 用法：bash 01-origin.sh '<一段原文>' [更多原文 ...]
# 对每段原文，列出在 annotation-round skill、会话侧代码、两个 agent 定义里
# 改变过它出现次数的提交（从早到晚），每条：短哈希 日期 说明前 160 字。
# 第一条 = 这段原文（现行字面）最早出现的提交。只读，不改任何文件。
cd /home/yu/PycharmProjects/Trade_Strategy || exit 1
for s in "$@"; do
  echo "### $s"
  git log --reverse -S"$s" --format='%h %ad %s' --date=short -- \
    .claude/skills/annotation-round path2_web/annotation .claude/agents/annotation-fact-check.md .claude/agents/annotation-unjudged-days.md \
    | cut -c1-200
done
