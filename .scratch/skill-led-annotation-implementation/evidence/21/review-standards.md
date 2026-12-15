# 票 21 独立审查：Standards 轴

code-review skill（mattpocock-skills 1.3.1），固定点 `git merge-base HEAD annotation-path2` = 0a87def5，审到 3370dd05。审查子代理看不到执行过程。下面是它交回的报告原文；每条怎么处理写在文末。

**硬违规**
1. `.claude/skills/annotation-round/SKILL.md:3`：description 仍写「处理清单」「出改版报告」「看完改版报告后说」，本票退掉了这两样却没改它。违反 CLAUDE.md「创作 skill」：功能变了要回头改 description。
2. 本票新写进去了开发历史：
   - `path2_web/annotation/backlog.py:82`：「随报告去掉；调度 2026-12-15 定」
   - `path2_web/annotation/version_diff.py:6`：「不再写改版报告」
   - `path2_web/annotation/round_checks.py:17`：「新流程里」

   违反 CLAUDE.md「文档只反映当前代码状态，不写开发历史」。按 implementation-tickets.md，票的历史应写进完成说明。
3. `path2_web/GLOSSARY.md` 第 85、95、99、111 行仍说改版报告、处理清单，同样违反上一条。词表归 /grill-with-docs 维护，改不改由调度定。
4. `path2_web_ui/e2e/factchecked.py:37` 按路径加载 `tests/path2_web/factcheck_helpers.py`，但 `.test-suite-e2e` 里那 5 个单元没盯这个文件，只改 helper 时一个也挑不中（CLAUDE.md 页面测试条）。
5. nit：`version_diff._mark`、`_sample_label` 和 `factchecked._value`、`_load` 没写 docstring（编码规范 Docstrings 条）。

**判断题**
- 可能是 Duplicated Code：
  - `backlog._tag_mismatch`（:838）重复了 `_red`（:437）的 `feedback_status` 调用。
  - 5 个 spec 各抄了一份 `checked()`。抽进共用 helper 会让改动挑中全部页面测试，要权衡。
  - `scripts/questions._place_held` 与 `scripts/remarks._post` 骨架相同。
- 可能是 Primitive Obsession：`scripts/remarks.py` 第 178、220 行靠「省掉」字符串前缀判断结果。
- 可能是 Shotgun Surgery：「type 缺省 buy」写了三处（`questions._entry`、`questions.py:281`、`factcheck_helpers.py:18`）。经 Python 接口写稿时不带 type，稿上的指纹就和摆题时核的对不上；命令行总带 type，碰不到。
- 可能是 Feature Envy：`version_diff.py:62` 从 revision 引了 23 个私有名。分叉点已有跨模块用私有名的先例，只算判断。
- 可能是 Mysterious Name：`Hold`、`vouch` 看不出是「稿」「核过」；指纹一处叫 `stamp`、一处叫 `line_mark`。

## 怎么处理的

- 1：不改。annotation-round 的 description 归票 25（§6.2，票 25 第 5 条），已在 25 的 Comments 写明它还提处理清单与改版报告。
- 2：改了（提交 8e79bcb2「照审查修」）：三处都改成只说现在的样子。
- 3：不改。词表归 `/grill-with-docs`，已在 22、25 的 Comments 写明那几行。
- 4：改了：`factchecked.py` 自己写稿、写核对结果，不再借测试辅助（只依赖 `path2_web/`，页面测试单元本来就盯着它）。
- 5：补了文档字符串。
- 判断题：`_tag_mismatch` 与 `_red` 改为共用 `_status`；「type 缺省 buy」收进 `questions.checked_content`，写稿、摆题、测试辅助都经它。其余不改：五个 spec 的 `checked()` 各自跟着各 spec 自己的 `run` 写法，抽出来要动共用的页面测试辅助；`_place_held` 与 `_post` 分属两个命令、各自的读取与拒法不同；「省掉」前缀是 remarks 原有的判法（write 的老路），本票只是沿用；version_diff 引 revision 的私有名，是因为摘要还在用同一批算法，挪出公共模块是另一张票的重构；`Hold` / `vouch` 在各自模块说明里写明是「稿」「替核对员写核过的结果」。
