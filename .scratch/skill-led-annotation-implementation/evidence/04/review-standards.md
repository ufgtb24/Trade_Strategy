# 票 04 Standards 审查（1410e985...HEAD）

## 硬违规

1. **证据里写了临时路径**：6 份 `slv7-*.brief.md` 的第 1、4、5 行写着已删的一次性 clone 和本票 worktree 的绝对路径。违反 implementation-tickets.md「Completion artifacts」的 "Temporary … Never cite it"。根子在代码：`replay.py:833-838` 报告开头原样打印 `a.a`、`a.b`、`source`，`--brief` 只裁差异一节，可 `:103-104` 却推荐用 `--brief` 出进 git 的证据。改法：在报告开头那段把路径换成占位符，不要去手改 6 份文件。
2. **证据里的代码身份找不回来**：`sl-v7-results.md:4-5` 记的 B 侧 6 个提交在仓库里查不到，clone 目录也已经不在。违反同一节的 "Evidence identifies the code it ran"。改法：照预登记表把 5 处改坏重做成 patch 存进 `evidence/04/`（提交号会变）；至少要在结果里写明 B 侧代码已无法取回。
3. **文档写了开发历史**：`replay.py:10`「01 之后的轮次」、`:30`「(01 之前的代码)」。违反 CLAUDE.md「不写开发历史」。改法：按能力来说，比如「round 文件带 code_version 的」。

## 判断项

- `:15-19` 点名了还没实现的改动（「账本只存现在的值」），`:293`「旧 4 轮都没记」（CLAUDE.md「不写未实现的设计」；freeze.py 已有先例）。
- 「轮次文件」（:10、:26、:38、:293）和「round 文件」混用，同目录只用后者（GLOSSARY-MAP 命名规则第 2 条）。
- `asof_batches` 加 `BATCH_RE` 重做了 `read_annotations(as_of)` 的截取（CLAUDE.md「读只经 read_annotations」；只用标准库的设计逼出来的，`_COPY_CHECK` 兜底核对）。
- `_report`、`_run`、`_overlay`、`_preflight`、`guard`、`discover_rounds` 缺 docstring（编码规范）。

## 坏味道

- **Duplicated Code**：`_install` 和 `_install_to` 同形；`{k: v for k, v in os.environ.items() if k not in ("VIRTUAL_ENV", "PYTHONPATH")}` 在 :333、:379 各写一份。
- **Mysterious Name**：`rc_, out = co.run(args)` 和 `rc: RoundCase` 共用 `rc`；`sa, sb` 是替换表，`sa_, sb_` 却是 StepResult；入口 `run(argv)` / `_run(a)` 跟同目录的 `main(argv)` / `run(a)` 含义相反。
- **Data Clumps**：`normalize(a.out, sa, today)` 里的 `(subs, today)` 一路一起传；`_report(a, source, rounds, specs, results, guard0, guard1, today, work, seconds)` 有 10 个参数。
- **Primitive Obsession**：比较结果用字符串判断（`if verdict == "跳过"`）；STEPS 的键只靠测试搜源码文本来和 `_run_round` 保持一致。
- **Speculative Generality**：票里没提 `--source`、`--tmp`、`--max-lines`，证据也没用到。

## 没问题

grep `skill-led-annotation`、`docs/research` 为空；`_Avoid_` 里的词命中的都是一般意思（「买点」:67 指 app 那一侧）；没有用户原话；没有超过 1 MB 的文件；19 个测试全部通过。
