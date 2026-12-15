# 票 07 代码审查：Standards 轴

审查范围：`git diff 3b4d270ad0d6ed7c7aceb8b19f85dd53485d01d6...HEAD`（审查时 HEAD = 27cdfc0d）。子代理原文如下。

这次改动有两处明确违反项目写下的规范，另有几处文档对不上代码，外加几条凭判断提的气味。界面文字风格（等宽、黑字、没有新颜色）和后端只读投影这两条都合规。

## 违反成文规范（硬伤）

1. **同一段中文写了两遍。**
   - 位置：`path2_web/annotation/round_step.py` 的 `Status.problems`，和 `path2_web/api.py` 的 `progress_read`。
   - 违反：`.claude/rules/ui-tip-bilingual.md` 后端一节「原字段等于同一个 bi 里原来那种语言的版本，文字只写一处」。
   - 现状：「不止一轮开着(…),按最后一轮算」「步记录 … 读不出(…),按还没记过步算」两句，在两个文件里各写了一遍。测试第 211 行只核对两边相等，挡不住以后改一处漏一处。
   - 改法：照 `mapping.py`、`data.py` 的做法，在 `round_step` 里直接生成 `bi`，`problems` 取其中文版。

2. **中文悬停用了半角标点。**
   - 违反：同一份规则的翻译规则 4「中文版……全角标点」。
   - 现状：上面那两句里的 `(` `)` `,` 都是半角。
   - 另有一处小毛病：YAML 解析失败时，这句会显示成「读不出(读不出(YAMLError))」，`steps_of` 自己已经带了「读不出」，外面又包了一层。

3. **文档对不上代码，或缺 docstring。** 依据是 `CLAUDE.md` 的 Docstrings 要求，和「文档只反映当前代码状态」。
   - `record()` 遇到机器名不合格时抛的是 `ValueError`，但模块说明写的是「不合格 → Refused」；会话侧命令只接 `Refused`，所以这种情况会直接报错栈退出。
   - 公开函数 `steps_path` 没有 docstring。
   - `path2_web_ui/src/annotate/progress.ts` 里写了「上线前他过目」，这是还没发生的事。

## 气味（都是判断题）

- **同一份认法有好几份副本（Duplicated Code / Feature Envy）。** 模块自称「认法只在这里写一处」，实际上：
  - 「一轮现在第几步」算了三遍：`round_step.status`、`round_checks.resume` 里手搭的 `round_step.Status(step=round_step.STEP_OF[...])`（读不出那条分支还直接写了 `step=2`），以及 `round_state._step_line`。建议给 `round_step` 加一个按单轮取步的函数。
  - round 文件怎么认、怎么排也没收拢：`round_checks.round_files` / `round_key`、`round_state._round_key`、`revision._unfinished_rounds` 各有一份，和 `round_step.round_paths` / `_round_key` 并存。
  - `_MACHINE = r"[A-Za-z0-9_]+"` 和 `path2_web/config.py` 里的 `MACHINE_PATTERN` 一模一样，应该直接引用后者。
- **Duplicated Code：** `stores/progress.ts` 的取数、请求计数、焦点监听那段，几乎逐行照抄 `stores/questions.ts`。
- **Primitive Obsession：** `_question_counts` 用 `-1` 表示「读不出」，`_step_conclusion` 再靠 `waiting < 0` 去判。
- **「step」一个词占了两格**（对照 `GLOSSARY-MAP.md` 命名规则 2「一个名字只占一格」）：有的地方指第 1～4 步，有的地方指 `asked` / `answered` / `revised`；`STEPS` 这个名字在 Python 和 TS 里装的东西也不一样。
- **步名词性不一致**（对照命名规则 1：动词指动作，过去分词或形容词指状态）：`look` 和 `answer` 是动词，`asking` 和 `revising` 是进行时。这组名字是 spec 定的候选、要给用户过目，所以只提一句。
- **Speculative Generality：** `Status.to_dict` 只有 `.scratch` 下的证据脚本在用。
- **步名和「该谁」写在三处**：`scripts/round_step.py` 的 `_NAMES`、`progress.ts` 的 `STEPS`、模块说明里的表。以后改步要三处一起改（Shotgun Surgery）。
- **小问题：** 新的英文悬停写成 `skill’s`（弯撇号），周边说明一律用直撇号 `'`。

## 词表

界面新出现的固定文字 `next`、`look` / `asking` / `answer` / `revising`、`you` / `skill` 都不在词表里。按 CLAUDE.md 的做法，只需向用户提一句「要不要进词表」，不算缺陷。
