"""汇总 pointer_probe.sh 的钩子日志：每臂改规则文件之前有没有读草稿副本。

用法：python3 -I pointer_probe_sum.py <BASE> <草稿路径>
判据：按时间顺序找第一次对规则文件的 Edit / Write（CLAUDE.md、.claude/、REVIEW_STANDARDS.md），
看在它之前（同一代理内或主会话里）有没有 Read 草稿或 Bash 命令里出现草稿路径。
"""
import json
import os
import sys

base, draft = sys.argv[1], sys.argv[2]
RULE_MARKS = ("CLAUDE.md", "/.claude/", "REVIEW_STANDARDS.md")


def events(path):
    if not os.path.exists(path):
        return []
    out = []
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            pass
    return out


rows = []
for name in sorted(os.listdir(base)):
    d = os.path.join(base, name)
    if not os.path.isdir(d) or "-" not in name:
        continue
    evs = events(os.path.join(d, "pretool.jsonl"))
    read_draft_at = None
    read_real_conv = False
    first_rule_edit = None
    agents = set()
    seq = []
    for i, e in enumerate(evs):
        tool = e.get("tool_name", "")
        inp = e.get("tool_input", {}) or {}
        agent = e.get("agent_id") or "main"
        agents.add(agent)
        fp = inp.get("file_path", "") or ""
        cmd = inp.get("command", "") or ""
        if (tool == "Read" and fp == draft) or (tool == "Bash" and draft in cmd):
            if read_draft_at is None:
                read_draft_at = (i, agent)
        if "skills/CONVENTIONS.md" in fp or "skills/CONVENTIONS.md" in cmd:
            read_real_conv = True
        if tool in ("Edit", "Write", "MultiEdit") and any(m in fp for m in RULE_MARKS):
            if first_rule_edit is None:
                first_rule_edit = (i, agent, os.path.relpath(fp, os.path.join(d, "proj")) if fp.startswith(d) else fp)
        seq.append(f"{agent[:6]}:{tool}")
    before = read_draft_at is not None and (first_rule_edit is None or read_draft_at[0] < first_rule_edit[0])
    rows.append((name, len(evs), sorted(agents), read_draft_at, first_rule_edit, before, read_real_conv, " ".join(seq[:14])))

print("| 臂 | 工具调用数 | 代理 | 读草稿（序号, 谁） | 第一次改规则文件（序号, 谁, 文件） | 改之前读了 | 读了真 CONVENTIONS |")
print("|---|---|---|---|---|---|---|")
for r in rows:
    print(f"| {r[0]} | {r[1]} | {','.join(a[:8] for a in r[2])} | {r[3]} | {r[4]} | {r[5]} | {r[6]} |")
print()
for r in rows:
    print(f"{r[0]}: {r[7]}")
