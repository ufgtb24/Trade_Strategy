# 票 14 独立审查：Standards 轴

固定点 `654aabbe`，审到 `2b452c24`（4 个提交）。审查子代理对照项目 CLAUDE.md、`.claude/rules/ui-tip-bilingual.md`、用户级 `ui-text-style.md`、`color-vision.md`、`GLOSSARY-MAP.md`「命名规则」、拆分的共用执行边界与 Fowler 坏味道清单，看不到执行过程。下面是报告原文，处理写在末尾。

---

一共 2 处违反成文规范，6 处 smell 属于判断项。成文规范管到的其余地方都合规。

**违反成文规范**

1. `path2_web_ui/src/annotate/saidSamples.ts` 的 `saidTip`，加上 `render/annotateLanes.ts` 的 bracket 悬停，违反 `~/.claude/rules/ui-text-style.md` 第 1 条：用户原话属于业务内容，要用正常字体加浅灰底。这里 `「${esc(s.quote)}」` 被整段包进 `monoTip`，原话成了等宽字、没有浅灰底。仓库里有现成的正确写法：`render/feedbackStrip.ts:185` 的 note 用的是 `font-family:sans-serif;background:#f4f4f5`。
2. 同一样东西用了两个名字，违反 `GLOSSARY-MAP.md`「命名规则」第 2 条（一格只用一个名字；这条也管数据字段）。接口字段、前端类型和界面标签用 `said`（`said_samples`、`SaidSample`、`SAID_LABEL`），后端函数和数据字段的值却用 `dialog`（`dialog_samples`、`SAID_ORIGIN = "dialog"`）。

提醒（不算违规）：界面上新出现了 `said` 这个词，代码注释里新造了「对话样本」，两个都不在词表里。按执行边界第 7 条，它们要列进完成记录，给用户过目。

**smell（都是判断项）**

- 重复代码
  - `path2_web/annotation/ledger.py` 的 `_rule_one_sample`：前半段几乎照抄 `_rule_one`。
  - `saidSamples.ts` 的 `esc` 和 `render/feedbackStrip.ts:138` 一字不差。
  - `path2_web/api.py` 新写的 `page_samples = {...}`，就是在重写 `revision._pattern_objects` 取样本的那段循环。
  - 「页面样本并上对话样本、去掉被盖掉的」这条规则，前端写了两遍：`stores/compare.ts`（经 `saidOn` / `coveredIds`）和 `stores/feedback.ts` 的 `chartPosDays`（自己就地重写了 `saidOn` 的筛选）。
- 为用不到的需求加字段：`origin` 字段（`SAID_ORIGIN`、`SaidSample.origin`）全仓没有地方读。
- 同一种分支到处判断：`say()` 里两处、`_show`、`dialog_samples`、`place_key` 都靠 `key.startswith("sample ")` 或 `kind == "sample"` 来分种类；调用方还得自己把 `page_sample_values` 并进 `page` 再传给 `say`。

核过、不算违规的：注释和测试里写的「票 14」「spec §2.3、D13」（执行边界第 6 条只禁研究目录路径与编号，grep 为空）；改 `references/ledger.md` 与 `questions.md` 是 08、05 点名的；悬停中英两版齐全、中文版写 `sample` 合乎翻译规则 1、单元测试切 zh 断言；配色靠虚线和 `said` 标签与画淡；「后端是纯投影层」红线没破；测试只写临时目录。

---

## 处理

- 违规 1：改。原话改成正常字体加浅灰底，样式照 `feedbackStrip.ts` 的 note。
- 违规 2：改。后端函数 `dialog_samples` 改名 `said_samples`，去掉 `origin` 字段与 `SAID_ORIGIN`（同时消掉「用不到的字段」那条 smell）。`said` 与注释里的「对话样本」列进完成记录给 25 过目。
- `_rule_one_sample` 重复：改。抽出共用的「原话逐字落在他打的字里」那一段（`_quote_hits`），两处都调它。
- `esc` 重复：改。`feedbackStrip.ts` 导出它，`saidSamples.ts` 用同一个。
- 前端两处筛选：改。`saidOn` 收对话样本列表，compare 与反馈 store 都经它取。
- `api.py` 的样本字典：不改。理由：一行推导式，改成 import `revision._pattern_objects`（别的模块的私有函数、另一张票正在改那个文件）代价更大。
- 按种类分支：不改。理由：同 `days` 那一种现有的写法（`_rule_one`、`overruled`），每处只多一个分支；`page` 由调用方合并与 `answer`、`days` 的页面值同一个入口。
