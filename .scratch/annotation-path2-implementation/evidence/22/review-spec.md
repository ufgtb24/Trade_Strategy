# 票 22 独立审查：Spec 轴

审的是票分支 `e4b6663`（固定点 `70e0a7b`，`git diff 70e0a7b...HEAD`），对照实施票 22、spec 6.13 记录字段与第 10 节相关几行、决策票 17 结论 5、6、10，由 mattpocock-skills:code-review 派出的独立子代理完成，它看不到执行过程。

**结论**：没有挡住写入的 Spec 问题。我在旧版 worktree 里把 `old_reference.py` 重跑了一遍，结果和入库的 `old_reference.json` 逐字相同。739a2cf 之后，`path2/` 只改了注释和词表；new_step 从 6534f68 起只改过 `mapping.yaml`。照抄过来的取法和当前 `app_buys` 比了 109 个 hit，全部相同。

**(a) 缺失或只做了一部分**
- 「用完只删链接」：旧版 worktree `Trade_Strategy-22-old-739a2cf` 还没删。
- 「脚本和输出存进 `evidence/22/`」：试写驱动脚本 `dryrun.sh` 只在 scratchpad，没进 `evidence/22/`。
- 真写能满足验收。「下一轮摘要不把它们列成『内容改过』」靠的是手抄的 note、nodes、issue 三项，代码里只有 `revision.py` 一处判「内容改过」，对得上，但它是手抄，不是直接引用。
  - 真写时 `--out-dir` 要另开目录，否则会盖掉 `dry-run/`。

**(b) 范围蔓延**：没有。`status` 多记的几栏和 `check_extraction` 都是只读取证，没碰产品代码。

**(c) 可能错的**
- spec 写「停下报告，不写这一条」，脚本是任一条不过就整批不写。这比 spec 严，和票里「核不过就停下报告、不写」一致；这 6 条都过了前提核对，不会触发。
- IZM、INDO 各存两段，起点相同、终点差一天，符合「去重…跨几次形状就几次都存」。人审闸上要告诉用户：这是同一次阶跃的两个前缀，不是两次形状。
