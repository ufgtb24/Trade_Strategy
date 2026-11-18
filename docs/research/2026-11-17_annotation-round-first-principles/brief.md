# 队员共用简报（lead 写；本 brief 中所有项目内路径均相对 repo root）

## 题目

见同目录 `原始问题.md`。审的是 `annotation-round` 这一整个循环（用户标样本、框、写定义、写反馈 → 会话翻成 app → 改版报告 → 用户再标），从第一性原理判断它能不能帮用户有效完善标注、最后得到用户心目中的 app。不是只查近期那几类错。

## 版本

以提交 `7259571`（当前 HEAD，工作区干净）为准。

## 已经做过的（这次要说明比它们多了什么，也要审它们）

- 2026-11-16 反思研究：`docs/research/2026-11-16_annotation-round-reflection/`（`final_report.md`），落成提交 `a20694d`「先怀疑切法」等四条规则。
- 决策票 17（同一次形状上没标的买点交用户逐天判）：`.scratch/annotation-path2/issues/17-unreviewed-same-shape-days.md`；实施票 19～22：`.scratch/annotation-path2-implementation/issues/19-*.md`～`22-*.md`。
- 2026-11-17 研究：`docs/research/2026-11-17_shift-check-vs-setback/`（平移判断与暂时利空）。
- 2026-11-17 提交 `7259571`：撤回会话替用户记的「还算」，形状本身的毛病默认按暂时利空，出局核对免检收窄，词表加 `upheld、cleared、unjudged`。同样是被审对象，不是定论。

## 材料

- skill：`.claude/skills/annotation-round/`（`SKILL.md`、`references/*.md`、`scripts/*.py`）。
- 后端判法与报告：`path2_web/annotation/`（`revision.py`、`match.py`、`store.py`、`changes.py`）、`path2_web/mapping.py`。
- 规格与说明书：`.scratch/annotation-path2/spec.md`（1.1「这个工具为了什么」、1.11～1.13、6.13、6.14、第 7 节验证契约）、`.scratch/annotation-path2/manual.md`（给用户看的说明书）。
- 词表：`path2/GLOSSARY.md`、`path2_web/GLOSSARY.md`、`GLOSSARY-MAP.md`。用 `grep -n` 定位只读那一段，引用时带 `文件:行号`。
- 真实历史（目前只有一个 pattern `new_step` 的两轮）：`outputs/annotation_rounds/new_step/`（`2026-11-16-1/2` 的 `.plan.md`、`.report.md`，`next-round-step-definition.md`）；会话账本 `path2_apps/new_step/mapping.yaml` 的 `session` 段；app `path2_apps/new_step/`。
- 用户原话：会话记录 `~/.claude/projects/-home-yu-PycharmProjects-Trade-Strategy/*.jsonl`（本次 lead 的会话是 `cfa5dfbd-b84d-4f8f-abf8-59942e5edccc.jsonl`；11-16 两轮所在会话自己 grep 找）。只取 `type: user` 的文字当用户原话。
- 当事会话自己的记录（不是中立证据，引用时注明）：`~/.claude/projects/-home-yu-PycharmProjects-Trade-Strategy/memory/project_new_step_round1_lessons.md`、`project_annotation_round_suspect_cut.md`。

## 规矩（层级：研究）

- 只在本目录 `docs/research/2026-11-17_annotation-round-first-principles/` 下写文件；一次性脚本放本目录 `repro/`。skill、spec、说明书、词表、代码、`mapping.yaml`、票一律不改；不提交。
- 标注只经 `path2_web/annotation/store.py` 的 `read_annotations` 读，不打开、不写 `annotations/` 下的文件。不调用会写东西的函数和脚本：`start_round`、`write_definition.py`，以及任何写 `outputs/annotation_rounds/` 的调用。`round_digest`、`revision_report`、`look.py`、`round_state.py` 只读，可以用。
- 行情只用 `datasets/pkls_until_20251231`，不读 `datasets/pkls`。
- 不运行 `scripts/path2/run_path2_web.py`，不杀端口上的进程；关进程只按自己记下的 PID。
- 不用 `git stash`、不切分支、不 checkout 旧版本到工作区（看旧版用 `git show <提交>:<路径>`）。
- 不碰代理：不改 Clash 的节点、分组、配置；需要换出口就停下报告 lead。
- rm 的路径里有变量时写 `"${VAR:?}"`。
- 不直接问用户：有要用户定的，发给 lead。
- 每条结论标明「真数据里发生过」还是「构造的情形」。证据只有一个 pattern 的两轮，要直说它说明什么、不说明什么。
- 提议过反对过度设计这一关：写明「不改的话，哪个真实情形会漏」；只防构造情形的，标出来，不和真实情形混排。
- 讲领域概念用词表里的规范词（先 grep 拿行号）；写中文。

## 团队

- `criteria`：先立标准，再拿标准审 skill，写 `criteria.md`、`assessment.md`。
- `evidence`：从真实历史里取证，写 `evidence.md`。
- `critic`：反驳与签字，写 `critique.md`，最后对 lead 的 `final_report.md` 写 `signoff.md`。
- lead：协调、最后写 `final_report.md` 与白话版。

队员之间用 SendMessage 按名字直接沟通（criteria / evidence / critic）；给 lead 发消息 `to` 写 `main`（报错就用 `team-lead`）。
