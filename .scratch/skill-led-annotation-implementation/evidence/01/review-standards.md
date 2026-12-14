# 票 01 code-review：Standards 轴（固定点 42174f18，审的是 f680c0d8 及之前）

**结论**：成文规范只有一类问题，就是文档写了开发历史和还没实现的设计。其余都是判断题。

**硬违规**
1. `path2_web/annotation/revision.py` 模块说明新增的第 28-29 行，和 `path2_web/annotation/code_version.py` 模块说明里「旧的 round 文件没有这个键,读的地方用 .get」这句：「后加的可选键」写的是开发历史；全仓还没有任何地方读 code 键，「读的地方一律 .get」写的是不存在的读者。违反 CLAUDE.md「文档只反映当前代码状态，不写开发历史、不写未实现的设计」。
2. 同一条规则：`freeze.py` +11 行、`revision.py` +29 行、`code_version.py` 开头都有「重放据此取当时的代码」，写的是票 04 才做的重放工具。票 01 第 27 行要求写明参数给谁用，所以「给重放与修的运行用」可以留；越界的是机制描述。这一处偏轻，交调度定。

**已核无违规**：改动文件里 grep `skill-led-annotation` 和 `docs/research` 都为空；skill 脚本用 argparse 不受入口脚本限制；scan 文件那条规则不管 round 文件；没有超过 1 MB 的文件；没用到 `_Avoid_` 里的词。

**判断题（坏味道）**
- **Mysterious Name**：参数和键名 `code`。同一个包里 `store.py:764` 的 `code` 是拒写原因码，`freeze.py` 的 main 里 `code` 又是退出码。建议改成 `code_version`。
- **Mysterious Name**：「重放」在 `store.py` 指把批次重放出当前状态，这里指用旧代码再跑一轮。同包一词两义，两份词表都没收这个词。
- **Duplicated Code**：三个脚本各写一遍 `--annotation-dir` 的参数、帮助文字和说明段，拒写走了三种路径。
- **Duplicated Code（测试）**：`test_pattern_write.py` 里同一个列目录的表达式写了三遍，和新加的 `_listing`、已有的 `_files` 是同一个形状。
- **Primitive Obsession（轻）**：code 键下的每一部分是裸 dict，形状随成败变化，只有失败时才多一个 `error` 键。
