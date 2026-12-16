# 票 25 规范审查

reviewer = standards sub-agent；diff `36c41bc6...00dbc8e2`

## 硬违反

1. **证据记的代码版本前后不一**：`evidence/25/migration/README.md` 写「代码是票分支 `d1838603`」，`migration/reconcile.md` 页眉写的是「代码：cc877216」（`migrate.py` 跑 report 时自动取的 HEAD）。两者之间改过 `configs/path2_web.yaml` 的 `drafted_legacy`，而 `store.read_annotations` 会读这一项。违反的规矩：`docs/agents/implementation-tickets.md`「Completion artifacts」的「Evidence identifies the code it ran」。README 说产物逐字节相同，所以影响小，但要把各步实际在哪个提交上跑的写一致。

## 判断题

- **`CLAUDE.md` 指代不一**：新写的 `annotations/` 条和边界红线里，用户写成没有前文的「他」（「他在页面上对起草题点了「好」」「新建一个他说过名字的特征」，原文是「用户」）；同一提交里的「修标注工具的运行例外」写的是「我回「好」」。
- **`CLAUDE.md` 塞了机制细节**：边界红线里加的「会话账本只存每处现在的值，和他在页面上点的改判取时间晚的」属于存储机制。`CLAUDE.md`「上下文入口」规定机制细节放代码 docstring（`api.py:319`、`ledger.py:79` 已经写了）。另外「annotation-fix 的 worktree 里 `annotations/` 是拷的副本」在 `annotations/` 条和「修工具的 worktree」条里各写了一遍（Duplicated Code）。三条说法都和代码对得上。
- **注释和配置里写了历史**：`progress.ts` 的 docstring 和 `configs/path2_web.yaml` 的注释都写了「用户 2026-12-15 定」，碰到「文档不写开发历史」。yaml 里说明 11-17 那批为什么不标，算代码看不出的事实，可以留；日期和「谁定的」可以删。
- **skill description 写进了流程细节**：`annotation-round/SKILL.md` 的 description 里有「判同一次形状上新挪出来的日子」「挪到下一轮、记下来交后台修」，按「创作 skill」，实现细节应留在正文。新加的触发词没问题，不过「现在该干啥」「这个 skill 有毛病」太宽，会误触发。
- **`FeedbackPanel.vue` 名字没跟着改**（Mysterious Name）：标签改成了 `you`，但 `lastSaid`、`SAID_TIP`、`undoSaid`、testid `feedback-said` 还用旧词，按 `GLOSSARY-MAP.md` 命名规则第 6 条，从页面找到代码会断。这个标签没有测试断言。
- **`QuestionList.vue` 的 `later` 悬停**：中文版把 `note` 译成「你附的话」，而同组的 `other`、`reject` 照第 2 条（界面标签两版照写）写的是「在 note 里」。
- **`migration/rehold_launch.py`**：取 `migrate.py` 的路径相对于当前目录，还直接调它的私有函数 `_plan`、`_hold`。这是证据脚本，问题不大。
- **`evidence/25/README.md`**：索引里没列 `migration/`。

## 检查过、没问题的

- 没改票文件和题文件；新增内容里没有绝对路径，也没有引用临时文件（`tell.md:421` 只说临时文件已删）。
- 改过的悬停两版都在，「待办」从界面上去掉了。
- 步名改成动词合 `GLOSSARY-MAP.md` 第 1 条和用户的决定。
- `drafted_legacy` 和 `store.py` 的说明一致。
