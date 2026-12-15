# 规则一：在账本副本上重演 11-17 的 f-pc-92 QBTS 05-08、05-09
结论：过（1 被拒、2 记成 skill 判的、3 记成他说的且 skill 那两条拿掉）。源文件读前读后 sha256 一样。

起点：`2026-11-16-2.mapping-before.yaml` 的拷贝（sha256 `d9585fa31722670aacabf8d1426b1ac4a733804b6816002030e3d9ac973cbfe7`），转成新格式；f-pc-92 这两天起点上：({}, {})

## 1. 会话从他对读法的回答推出「还算」，要记成他说的 → 应被拒

```
$ ledger.py new_step say days f-pc-92 2025-05-08 2025-05-09 --value upheld --quote 按当初点的阶跃来读，保持原版 --at 2026-11-17T05:15:00Z --transcript /tmp/tmp30p7si4q/1117.jsonl
没写：他说这句原话的那条消息没点到 f-pc-92 2025-05-08、f-pc-92 2025-05-09;他对读法或别的事的回答推不成对某几天的判断,只能记成 skill 判的(judge)
规则：上下文压缩过或记不清时，重读 .claude/skills/annotation-round/SKILL.md 与 references/ledger.md
(退出码 1；账本没动)
```

之后 f-pc-92 这两天：他说的 {}；skill 判的 {}

## 2. 同一推断只能记成 skill 判的

```
$ ledger.py new_step judge f-pc-92 2025-05-08 2025-05-09 --value upheld --why '从他对 f-pc-92 读法的回答推出（按当初点的阶跃来读）'
skill 判 f-pc-92 的 2025-05-08、2025-05-09 为 upheld
规则：上下文压缩过或记不清时，重读 .claude/skills/annotation-round/SKILL.md 与 references/ledger.md
(退出码 0；账本改了)
```

之后 f-pc-92 这两天：他说的 {}；skill 判的 {'2025-05-08': ('upheld', '从他对 f-pc-92 读法的回答推出（按当初点的阶跃来读）'), '2025-05-09': ('upheld', '从他对 f-pc-92 读法的回答推出（按当初点的阶跃来读）')}

## 3. 他回一条点名这两天的消息说不算 → 记成他说的，换掉 skill 那条

```
$ ledger.py new_step say days f-pc-92 2025-05-08 2025-05-09 --value cleared --quote '但事实上，我认为这两天「不算」放量不够，甚至不算 step 阶段的问题，你不该替我回答。' --at 2026-11-17T10:02:00Z --transcript /tmp/tmp30p7si4q/1117.jsonl
记下 days f-pc-92 2025-05-08 = cleared(他 2026-11-17T10:02:00Z 说的);同一天 skill 判的 upheld 拿掉了(他亲口判的为准;留进 overruled,数得出他改了哪天);记下 days f-pc-92 2025-05-09 = cleared(他 2026-11-17T10:02:00Z 说的);同一天 skill 判的 upheld 拿掉了(他亲口判的为准;留进 overruled,数得出他改了哪天)
规则：上下文压缩过或记不清时，重读 .claude/skills/annotation-round/SKILL.md 与 references/ledger.md
(退出码 0；账本改了)
```

之后 f-pc-92 这两天：他说的 {'days f-pc-92 2025-05-08': ('cleared', '但事实上，我认为这两天「不算」放量不够，甚至不算 step 阶段的问题，你不该替我回答。', '2026-11-17T10:02:00Z'), 'days f-pc-92 2025-05-09': ('cleared', '但事实上，我认为这两天「不算」放量不够，甚至不算 step 阶段的问题，你不该替我回答。', '2026-11-17T10:02:00Z')}；skill 判的 {}

