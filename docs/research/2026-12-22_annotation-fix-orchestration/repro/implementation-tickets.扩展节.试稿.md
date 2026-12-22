<!-- 放进 docs/agents/implementation-tickets.md 末尾（源标记那行之前）。执行者开工第 1 步、调度会话首轮都会读「项目扩展节」。 -->

## Project extension: annotation tool tickets

Applies to every ticket that changes the annotation tool (`.claude/skills/annotation-round/`,
`.claude/skills/annotation-fix/`, `path2_web/`, `path2_web_ui/`).

- **Drafting.** The user keeps annotating while the batch lands and may refresh after
  any single ticket, so each ticket merged alone must leave the tool fully usable: old
  annotations and rounds still read, and rules, scripts and pages agree with each other.
  Work that cannot be cut that way goes expand–contract on one integration branch that
  its last ticket merges back.
- **Merging while a round is open.** Anything outside `path2_web_ui/`, `.test-suite-e2e`
  and `.scratch/` merges back only while no annotation round is open. In the merge lock, next to the ancestor check, run
  `uv run python .claude/skills/annotation-round/scripts/round_step.py open`; exit code 1
  means a round is open. Then do not merge and do not wait in the lock: release it and
  stop as `暂停-等资源` with the marker reason `等这一轮标注交还` and
  `恢复：调度会话后台跑 round_step.py open --wait，返回后叫醒本票，从合回第 2 步接着做`.
- **Dispatcher.** For a ticket stopped that way, run that `--wait` command in the
  background like a job wait (hang it again if it times out) and wake the ticket when it
  returns; if its agent can no longer be woken (the dispatcher was reopened), hand the
  ticket to a new agent, which resumes from the marker. The user has nothing to do, so keep it out of the report.
- **No `Tool-Bug:` trailer.** The one `round_step.py open` asks for is for ordinary fixes;
  for tickets the problem list reads their `Status` and `Progress` instead.
