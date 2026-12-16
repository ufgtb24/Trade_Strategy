# 票 01 独立审查：规范一轴（code-review，固定点 404a234c，审到 5c270888）

这次改动没有发现硬性违规，有一处成文规范的软违反，坏味道只有几条判断题。

**(a) 成文规范**

1. 【软违反】`path2_web/annotation/round_step.py`、`backlog.py`、`api.py` 和 `check.py` 的说明里写了「页头的流程面板读 / 流程导航」。但 `path2_web_ui/src` 里还没有任何代码读 `ordinal`、`numbers_round` 这几个字段（流程导航、流程面板是票 08 和 09 的事）。这违反 CLAUDE.md「文档只反映当前代码状态…不写未实现的设计」。考虑到本票是有意先做后端，算软违反。
2. 【文档漂移，小问题】`.claude/rules/ui-tip-bilingual.md` 里 `/progress` 的 `problems_bi` 括注仍只写「读不出的步记录、不止一轮开着」，没补上新增的「读不出的改了几处记录」。

以下几项核过，都合规：
- 记录存法：不以 `.json` 结尾、不进日期子目录、经 `_write` 先写临时文件再改名、只由会话侧写。
- 两个新的 `problems*` 属性都标了 `# check: verdict`。
- `problems` / `problems_bi` 成对给出，文字只写一处。
- 后端仍是只读投影。
- 改动文件里 grep `docs/research` 为空。

字段名是 spec 定的，不算本票的问题。

**(b) 坏味道（都是判断题）**

- **可能的 Mysterious Name**：`_count(v) -> bool` 做的是校验而不是计数，也没有说明。`Numbers` / `numbers()` 和 `backlog.py` 已有的 `Outcome.numbers` / `_numbers`（交还那几句里的数）同名、意思不同。
- **可能的 Duplicated Code**：
  - `changed_of` 的形状校验照抄了 `marks_of` 和 `opened` 里「位置对不上」「`at`、`machine` 不是字符串」两条。
  - 「不止一轮开着时取最后一轮」现在 `status` 和 `numbers` 各写了一份，和模块自己说的「认法只写一处」相悖。
  - `replay.py` 在两处列表里写死了字面量 `.changed.yaml`。
- **可能的 Divergent Change**：`round_step.py` 本来管「第几步」，这次又多管了交还结果的存储。
- **测试说明**：`test_annotation_round_step.py` 指向「票 01 的证据」，这批票归档后就指不到了。
