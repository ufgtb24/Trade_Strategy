# 票 02 测试记录

代码版本：`4e8495f` 起测，最后一次在 `<FINAL>` 上重跑（`impl/02-feature-definition-writer`，已合进调度分支 `annotation-path2` 到 `e557d2a`；`4e8495f` 之后只改了 skill 文字与证据文件）。工作区干净，测试在 worktree `Trade_Strategy-02-feature-definition-writer` 自己的 `.venv` 里跑。

## 单测

- `uv run pytest tests/path2_web/test_feature_write.py -q`：18 过。
- `uv run pytest tests/path2_web -q -p no:cacheprovider`：1241 过、2 跳过、1 失败。
  - 失败的是 `test_serialize_tbseg.py::test_serialize_tbseg_walked_from_container`：`FileNotFoundError: datasets/pkls/ACUT.pkl`，本机完整行情目录缺这只股票，和本票无关（票 01 记过同一条）。
- 改动行里 grep `docs/research`：代码、测试、skill、文档的改动行里没有命中（`git diff e557d2a...HEAD -- . ':!.scratch/feedback-atom-concept-implementation/evidence' | grep '^+' | grep -c docs/research` 为 0）。命中只在 `evidence/02` 的审查报告与本文件里，是这项检查本身的名字，不是引用。

## 真数据只读核一次接通

全程只预览、不带 `--write`。标注目录批次文件数前后都是 321 个。

- 草稿：照 spec 第 10 节派发的内容写了一份新特征「派发」的四段写法，出处引真实的位置：
  - 释义、都要有 1、辅证 1 引 `账本 new_step 2026-11-22「…」`，即 new_step 账本 2026-11-22 那条 `noted` 行里的用户原话；
  - 有一种就算 1 引 `f-pc-90「大幅冲高回落的机构盈利走势」`；
  - 有一种就算 2 引 `f-pc-107「08-01 后持续阴跌，且回吐比例太大，坐实派发」`；
  - 反证 1 引 `账本 new_step 2026-11-22「当天阳线，且 close 大于前一日，这些都是稳住的迹象」`。这句是用户的原话，但只记在决定票 `.scratch/feedback-atom-concept/issues/01-dist-reading-and-list.md` 里，账本里没有。
- 命令：`uv run python .claude/skills/annotation-round/scripts/write_feature_definition.py 派发 <草稿> --new`，按注册表找到了 new_step 的账本。
- 结果：
  - 格式、每条挂了出处、锁都通过。
  - 新挂的出处核了 6 条，5 条在所指处逐字找到。
  - 反证 1 那条报「在账本 new_step 2026-11-22 记下的用户原话里逐字找不到」，最后打印「没写：核对没过」。这条找不到在预期之内：它说明用户原话只在决定票里时，要先照 between-rounds.md 第 3 步记进账本再引。脚本没有为它放宽。
- 用户原话先记账再引：在临时副本上 `ledger.py new_step --mapping <副本> between --row 20 --quote "CAPR 12-05 也不算派发……当天阳线，且 close 大于前一日，这些都是稳住的迹象"`，那一行仍是 `noted`、句里没有「待下一轮实施」；之后 `write_feature_definition.py 派发 <草稿> --new --mapping new_step=<副本>` 六条出处全部找到、核对全过（只预览）。另试 `between --new --where dist.check --head noted --quote …` 新起的行是 `noted`；不加 `--head` 时缺省是 `pending`、带「待下一轮实施」，所以 skill 里写明加 `--head noted`。
- 账本那句话：用 `ledger.py new_step --mapping <scratch 里的副本> append --row 20 --text "已写进定义（特征 派发；加 有一种就算 3；删 有一种就算 1）"` 在 `path2_apps/new_step/mapping.yaml` 的临时副本上试写；`--where plateau.no_dump` 那种写法也试了一次。两次都写成了。真文件与 git 一致，没动。
