# 票 18 的测试与验收对应

## 验收项 → 证据

| 验收项 | 证据 |
|---|---|
| §5.2 的拦 / 放各例：拦的写不进，放的写进，deny / add 那例并成一条、带每处原话 | 放与并成一条：代理在夹具（`tests/path2_web/fixtures/transcript_deny_add_{a,b,c}.jsonl` 加 `transcript_excerpt*.jsonl`）上真跑三遍，`runA/`、`runA2/`、`runA3/` 的条目；拦：`runA/gate-refusals.txt`。说明见 `sl-v8-result.md`「夹具上的 §5.2 拦 / 放」 |
| SL-V8：漏掉的有代价条目不超过默认，空泛条目逐条列出并写明按类改了什么；两张表进 evidence/18/ | `sl-v8-truth.md`（跑之前定死，d4bc8ee3）、`sl-v8-result.md`（两张表）、`run1/`～`run3/`（条目与记分）、`run3b/`（补起重派不重记）、记分脚本 `sl_v8_score.py` |
| 无人审：SL-V8 可机检比对 | 同上，记分按位置（uuid）比 |

## 自动测试

- `tests/path2_web/test_annotation_transcript.py`（12 例）：他的字与凭据关同一尺度（标成「他」的每段照抄都过关、他打的字一段不漏）；注入、摘要、队友消息、会话的话不标成他；选择题作答分点选与打字；分叉只列一次；改写重发与回退重说；问到答隔多久、拒绝工具调用、报错只列头一行而 `--full` 列全文；会话的话截头；已记标记（按 uuid、按字）；命令行只读、`--full` 写错报读不出。
- 全量（a1772ed5，已含调度分支 13856ad9 合进来的改动）：`run_suite.py run` 退出 0，`collected=2658 ran=2658 complete=true`，`final: known=5 ok=205`；5 个已知失败都是清单里早登记的（共用数据缺 pkl、throwback_v4 期望值、path2 词表那一句）。审查修改前在 73cb5e1c 跑过一遍，结果相同。
- 页面测试挑选（73cb5e1c，`select_tests.py --manifest .test-suite-e2e --run`）：`changed=65 picked=0`；本票改动全是 `unseen`（代理定义、skill 脚本、测试与夹具），没有页面测试要跑。之后只改了代理定义与证据，挑选结果不变。
- 没有未跑的测试。
