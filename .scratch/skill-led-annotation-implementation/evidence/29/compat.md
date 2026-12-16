# 票 29 兼容核对：旧代码读到等回话记号

做了什么：用本票分支的代码在临时轮次目录里记开轮、记等回话记号（`waiting.yaml`），再用分叉点提交 `6d00c32d`（本票改动之前）的代码读同一份目录，最后让旧代码的出口去掉开轮记号、再用新代码读。

说明什么：旧代码不认识 `waiting.yaml`，照旧读成第 2 步、该 skill（会话侧步名「出题中，该你」，GET /progress 没有 waiting 字段），开头判断那一行和 `mark_opened` 都照旧；旧代码的出口（`clear_opened`）只去掉开轮记号、留下等回话记号，新代码这时读成第 1 步，下一次开轮时那份旧记号也不作数（早于新的开轮记号），不会误显示该他。没有读错成别的步。

不说明什么：没在 upc 上真跑旧代码；页面一侧（旧前端拿到带 `waiting` 的新后端回应、新前端拿到不带它的旧后端回应）由前端单元测试 `TopBar.next.spec.ts`「旧后端没有这个字段按不在等算」与 TypeScript 的可缺省字段管，旧前端只读它认识的键。

## 怎么跑

```bash
SP=<临时目录>; WT=<本票 worktree>
git -C $WT archive 6d00c32d path2_web path2 path2_apps tests/path2_web tests/__init__.py configs .claude/skills/annotation-round/scripts | tar -x -C $SP/base29
cd $WT && .venv/bin/python compat29_write.py $SP/compat29/rounds                       # 新代码写
cd $SP/base29 && PYTHONPATH=$SP/base29 $WT/.venv/bin/python compat29_read_old.py $SP/compat29/rounds $SP/compat29/tmp   # 旧代码读
cd $WT && .venv/bin/python compat29_after_old_exit.py $SP/compat29/rounds              # 新代码再读
```

三个脚本在本目录。旧代码脚本开头断言导入的确是旧代码（没有 `WAITING_FILE`），打印出的模块路径在 base29 下。

## 输出（2026-12-16T07:04Z，新代码为本票分支 cbca9481 加工作区里 round_step.py 文件头一处未提交的改动）

```
=== 新代码（本票分支 cbca9481 + 工作区）写 ===
new code: /home/yu/PycharmProjects/Trade_Strategy-29-header-wait-for-tool-fix-ok/path2_web/annotation/round_step.py
new status p: Status(step=2, round=None, last=None, opened_at='2026-12-16T01:00:00Z', waiting='pc-20261216T010030.000Z', unreadable=None, several=()) ('出题中', '他回话(工具修改:回「好」或说哪条不要)')
--- opened.yaml
# 只经 annotation-round 的 round_step.py 写(path2_web/annotation/round_step.py)
schema: 1
pattern: p
at: '2026-12-16T01:00:00Z'
machine: pc
--- waiting.yaml
# 只经 annotation-round 的 tool_fixes.py brief 写,apply 与 round_step.py replied 去掉(path2_web/annotation/round_step.py)
schema: 1
pattern: p
brief: pc-20261216T010030.000Z
at: '2026-12-16T01:00:30Z'
machine: pc
=== 旧代码（分叉点 6d00c32d）读 ===
old code: /tmp/claude-1000/s/820398668513/scratchpad/base29/path2_web/annotation/round_step.py
old status p: Status(step=2, round=None, last=None, opened_at='2026-12-16T01:00:00Z', unreadable=None, several=())
old statuses: {'p': Status(step=2, round=None, last=None, opened_at='2026-12-16T01:00:00Z', unreadable=None, several=())}
old step words: ('出题中', '你')
old opening line: ['开轮已记(2026-12-16T01:00:00Z,pc),还没定格:这一轮已在第 2 步,合过的修改、记过的话不重做']
old mark_opened (已记过): None
old GET /progress: {"patterns": {"p": {"step": 2, "round": null, "last": null, "problems": [], "problems_bi": []}}}
old clear_opened: True ['waiting.yaml']
=== 新代码再读 ===
new status after old exit: Status(step=1, round=None, last=None, opened_at=None, waiting=None, unreadable=None, several=())
new status after reopening: Status(step=2, round=None, last=None, opened_at='2026-12-16T02:00:00Z', waiting=None, unreadable=None, several=())
```
