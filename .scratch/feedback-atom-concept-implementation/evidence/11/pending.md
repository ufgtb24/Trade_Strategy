# 票 11 合回前还没做的（停在 Q02 前）

停时的分支头：`impl/11-deny-add-seen-fallback` 44e51b2。代码、单测、e2e（本票 6 例）、旧 spec 与说明书、独立审查都已做完并提交；挡着合回的只有 Q02（补认怎么对回行首的块）。

## 一、按 Q02 的答案改

**定 A（按形状认）**，多做四样：

1. 块字段取法的纯函数（`path2_web_ui/src/annotate/lineHeads.ts` 的 `headBlock` / `blankBlock` 一带）加退路：这一处没存基准 event 起止（正样本、盲看标记、早先没存的旧反馈）时，块的 `ref` 退到这里基准 node 的事件起止，有几段取第一段，还取不到就不带；**只在这一处一段都没存时启用**，存了而某一组对不上的照旧不带（候选组按带不带 `ref` 排先后，退了会排乱）。例子文件 `tests/path2_web/fixtures/head_block_examples.json` 补例（存了 / 没存 × 有 / 没有基准 node 事件），前端单测跟上。
2. 会话摘要「逐行的行首」把一块对着的两份都列出：拨过 / 认可 / 否认的那份，加补认那份。现在 `path2_web/annotation/heads.py` 的 `block_cut` 只回一份（拨过的优先），`path2_web/annotation/revision.py` 照它写；改成两份都给，摘要两份都写，测试跟上。连带 annotation-round 的 SKILL.md 里「它对着的那份切法记录」的措辞（这个文件归票 20，已完成；改它前先看票 20 的完成记录有没有别的说法，改的话在完成记录里写明）。
3. 旧 spec `.scratch/annotation-path2/spec.md` 6.13「node 按钮」里「空白块的 ref」补上第 1 条的退路。
4. `heads.hit_user_spans`（摘要里现象时段落点的「按你的切法」）排除补认，和前端 `sameCut` 一致：补认说的是「另一次」，不是这个 hit 里这个 node 该怎么切；而且 `out.setdefault` 先到先得，补认排在前面会顶掉真正拨过的那份。补一例「带日期的补认与 hit 里这个 node 的事件相交」的测试。

**定 B（照字面按日期认）**：撤掉按形状认——前端 `headCuts.ts` 的 `sameAdd` / `blockHasCut` / `sameCut` 对补认的排除，store 里用它们的地方；后端 `heads.block_hits_cut` 的补认分支；空白块带 `ref`（例子文件两例 `neg`、`bo` 的答案改回不带）；对应单测与 e2e；旧 spec 6.13 与说明书「反馈」里写按形状认的几句。`hit_user_spans` 不动（按日期认时它现在的行为是一致的）。

## 二、改完以后的合回步骤

1. 把调度分支 `annotation-path2` 合进 worktree（期间合进来了票 20 等），跑 `python3 ~/.claude/skills/test-suite/scripts/run_suite.py run` 全量；结果补进 `test-runs.md`。重跑 `e2e/feedback-deny-add.spec.ts`、`e2e/feedback-lines.spec.ts`、`e2e/feedback-cuts.spec.ts`。
2. 端口改回：worktree 的 `configs/path2_web.yaml` 后端 8091 → 8001、前端 5191 → 5171，然后 `git update-index --no-skip-worktree configs/path2_web.yaml`，`git status` 应干净。
3. 照本票最后的写法核一遍 annotation-round skill 的 `line-heads.md` 第 7 节里否认、补认那几句（票 20 2026-11-30 转来：那一节只写补认怎么读，不写块怎么对上切法记录，Q02 哪条路线都不用改它；见到的段的退路在第 10 节，与本票 `seen_from` 的记法一致）。对不上的写进完成记录。
4. 只读查一遍主目录 `annotations/`（只经 `path2_web/annotation/store.py` 的 `read_annotations`）：有没有已存的买点 node（new_step 的 `today`）切法记录——本票起买点 node 不能拨，已有的会变成拨不动、也撤不掉的，有就写进完成记录。
5. 完成记录要列：
   - 旧 spec 6.13 改后的新文字、说明书「反馈」新文字（原文照抄）；
   - D5 新上的固定文字：`deny`、`add`、`old`、补认日期按钮，以及新加的英文悬停句（块的 `blockTitle` 三种来源、`BUY_HINT`、`DENY_HINT`、`ADD_DATES_HINT`、`addTitle`、`oldTitle`、否认时日期的悬停）；
   - 本票自定的：补认的日期点一下能重新拖；候选组先排 `ref` 取得到的，再按 D4；买点 node 连 `deny` / `add` 也不给；空白块带 `ref`（定 A 时随 Q02 成定论）；
   - 词表信号：界面状态 `old` 与「没成买点的候选」不在 `path2_web/GLOSSARY.md`，且「没成买点的候选」现在指两样（`look.py` 里是任意 node 上没进 hit 的事件；本票 `candidate_events` / `candidateShapes` 只指买点 node 所属、买点槽不空的复合事件）——提示用户要不要进词表，不直接改；
   - `docs/research`：本票新加的行里 0 处；旧 spec 原有 12 处，不是本票加的；
   - AF-V7、AF-V10 家在本票、未关（谁验照票面）；AF-V12 参与；
   - 改了的共享机制：`headCuts.ts` 的认法（补认）、`lineHeads.ts` 的退路（票 22 共用同一个函数与例子文件）、store 的等拖一段（票 12 往同一个等待层加现象时段）、`annotateGestures.ts` 的 `span` 手势；
   - 「未安排人审：否认、补认、退路用起来清不清楚……」一行（照票面）。
6. 拿 `--op merge` 锁合回，照 ticket-agent.md「合回并记完成」做。
