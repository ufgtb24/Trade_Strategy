# 票 22 审查：规范轴（code-review，固定点 c94097b2，审的是 3ef1242e）

子代理原文（略作整理）：

结论：没有硬违规。有两处文档写法和代码对不上，属于中等问题；另外几处属于判断性的意见。

**一、两处文档和代码对不上（中等，规则依据是 CLAUDE.md「文档只反映当前代码状态」）**
1. **新增的读法没写进规定。** `store.batch_changes` 自己去重放批次文件（`_load_batches` 加 `_replay`），没有经过 `read_annotations`。长期保留的 `standardized.batches_between` 和 skill 里的 `scripts/ledger.py::_batch_records` 都走这条路。可项目 CLAUDE.md 的 `annotations/` 条目仍写「读只经 … `read_annotations`」，SKILL.md 红线 4 仍写「内部都走 `read_annotations`」。代码的本意没破：读还是在 store 里面，没有自己解析文件。建议把这两句改成「只经 store」，或者在里面列上 `batch_changes`。
2. **skill 的 description 没更新**（规则是项目 CLAUDE.md「创作 skill」节：功能扩展后必须回头改 description）。这次只改了 SKILL.md 红线 4 一行，用户说「把旧反馈换成新写法」触发不到这一步。因为这一步只用一次、之后要删，算判断题。

**二、软性问题**
- `path2_web/annotation/__init__.py` 的模块概述里没有 `standardized`。不过 `cut_check`、`feature_checks`、`feature_definition`、`feature_write` 本来就没列，属于沿袭已有缺口。
- 一次性脚本里 `_has_stored`、`_four`、`_line_text`、`_place`、`_show_body`、`_show_block`、`print_plan` 没有 docstring。脚本之后要删，影响很小。
- `standardized.py` 的模块说明里引了「agent 默认 D40」。硬规则只管 `docs/research/`，不算违规；只是 `.scratch` 归档后这条出处会失效。

**三、已经合规的**：长期代码不导入、不提脚本名；store 说明里提脚本名已在删除清单上；skill 脚本用 argparse 允许；注释中文；新增测试都在临时目录。

**四、代码异味（都是判断题）**
- 重复代码：「读定格时的标注 → 取两次定格之间那一批 → 换成标准化之后的样子」在 `revision_report`、`round_digest`、`escalations` 各拼了一遍，和「只有一个归一化点」不符；批次名的正则在 `ledger.py` 的 `_BATCH`、`_RE_STANDARDIZE` 写了两遍；`(after or before or {}).get("pattern") == pattern` 在 `_batch_records` 和 `change_items` 各一份。
- 用元组代替领域类型、名字不清楚：`renamed[x][0]`、`renamed[via][1]` 靠下标；`_answers` 返回三元组；`renamed` 和同文件 node 改名的 `renames` 易混；`before_seen` 传 `None` 表示「没有前一次定格」、传 `{}` 表示「从头算」，意思相反。
- 为不存在的需求预留：`change_items` 的 `kind`、`change` 两键，唯一使用方 `_digest_changes` 不读。
- 总一起出现的字段：`Batch` 重复带了 `Standardization` 的 date、batch、table。
- 一次性脚本从 `revision` 导入私有的 `_find_mapping`、`_registry`。

## 处理

见 `review-spec.md` 末尾「两份报告的处理」。
