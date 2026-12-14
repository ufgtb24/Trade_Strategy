# 票 08 证据索引

改前代码 = 认领提交 `4300c3ea`（与 annotation-path2 的分叉点）；改后代码 = 本票分支 `af97e178`（审查修完、调度分支合进来、收尾之后，也就是合回的那一份）。下面几项先在 `fe77fc10`（审查修完时）上跑过一遍，在 `af97e178` 上重跑结果一样；文件里存的是 `af97e178` 那一遍（`conversion.md` 与 `feedback-status.txt` 两遍逐字相同，没换）。

输入（只读拷贝，放在会话临时目录，不进 git；内容就是下面这几份文件当时的样子）：

| 文件 | sha256（读前 = 读后） |
|---|---|
| 真账本 `path2_apps/new_step/mapping.yaml` | `048f66517836344bc399702d82e5d610e86fee9627fb4afc3744aaa83965f41c` |
| `outputs/annotation_rounds/new_step/2026-11-16-1.mapping-before.yaml` | `efb6ab0e6f39ed3b509964bc3554b342c8d223ccda45548fe781e4f6d9fc3a63` |
| `…/2026-11-16-2.mapping-before.yaml` | `d9585fa31722670aacabf8d1426b1ac4a733804b6816002030e3d9ac973cbfe7` |
| `…/2026-11-19-1.mapping-before.yaml` | `54108d047debb6eb25f3cf52579205883cd49c329d149d289c279fe6d91630a4` |
| `…/2026-12-11-1.mapping-before.yaml` | `6ae5f35900003ac56ac55d7fa691f788435f33695265e6677e7dde7d8307bce3` |

主目录里的真账本与旧 4 轮文件在本票全程没被写过（开工时、收尾时 sha256 一样）。

| 文件 | 是什么 | 对应验收 |
|---|---|---|
| `baseline.py` | 留底脚本：用一份代码读各拷贝，存下会话段四块的值、每行条件的全部旧格式识别结果（开头词、固定句、引条目、读法、读哪一段、改名、切法记录、出自特征、标准化）；带 `--status` 时在拷贝的标注上跑一次反馈状态与 /mappings。先在 `4300c3ea` 上跑出留底，再在改后代码上跑一遍 | 2、3 |
| `check_conversion.py` → `conversion.md` | 改后代码读旧格式拷贝，和留底逐项比：快照、原因标签、逐天判断、每行条件（from、引条目、出自特征、切法记录、读哪一段）、待办、读法、升级题、不再作数；每行句数；待迁移那一组对着决策期逐句分类里住处为「定义」的 18 句；读前读后 sha256；转出的新形状在临时拷贝上整段写得进新格式。结论：全部对得上 | 2 |
| `feedback-status.txt` | 账本拷贝上的反馈状态：改前改后逐键一样（23 条）；/mappings 原有各键一样，多出的 `verdicts` 与旧会话段里的逐天判断一样 | 3 |
| `replay.brief.md` | 重放旧 4 轮（A = `4300c3ea`，B = `af97e178`）：76 步里 2 处不一样，都在 2026-11-16-1 的定格（那一轮定格前 mapping 没有会话段，改后第一次写出的是新格式：多一行 `format: 2`、样本数组写成一行、说明句子换了） | 4 |
| `review-standards.md`、`review-spec.md` | code-review 两个独立子代理的报告 | 收尾审查 |
| `tests.md` | 合回前（调度分支合进来之后）的全量与页面测试挑选：只有清单里登记过的已知失败 | 合回 |

单元测试：`tests/path2_web/test_annotation_ledger.py`（新格式：同一处写两次只剩后一次、取晚的两种先后、写到一半失败原文件不变等），`tests/path2_web/test_annotation_ledger_legacy.py`（旧格式的识别与写法）。
