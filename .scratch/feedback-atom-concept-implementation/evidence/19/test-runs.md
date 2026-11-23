# 票 19 测试与核对记录

代码版本：`impl/19-round-summary-new-shapes` 的 0ed4cbf（审查修改、旧 spec 改动与收尾的三处小改之后）；下面的单测与摘要对照都在这一版上跑。

## 后端单测

`uv run pytest -q tests/path2_web/`（worktree 根目录，自己的 .venv）：1330 passed、2 skipped、1 failed。

失败的那个是 `tests/path2_web/test_serialize_tbseg.py::test_serialize_tbseg_walked_from_container`：它直接打开
`datasets/pkls/ACUT.pkl`，主目录共用的行情目录里没有这个文件（5766 个 pkl 里没有 ACUT），与本票无关；分叉点
1c0e6cf 上一样失败。

本票新加、改过的测试：

- `tests/path2_web/test_annotation_heads.py`（新）：范围、行首挂的 node 对切法记录、原子组、原话日期（两种写法、年份推法、认不出的写法照列）、两段关系、形状分组、现象时段落点、正样本冲突候选；
- `tests/path2_web/test_annotation_changes.py`：旧标注逐项不变；行首挂的 node 增删、换组、现象时段增删改；拨过、认可、否认、补认、切法记录删改；开口那一头分不开认可；转成现象时段只报一次、删掉那份指回这一行、别的股票同日期的不算；原话改字、标原子、原子改字、行的增删与挪位；共享的一行各处一起改了哪几处、只改这一处；旧写法转新写法、新标与删掉的带 lines 的反馈、样本逐行；
- `tests/path2_web/test_annotation_revision.py`：定格与改版报告重跑时只有切法记录的股票也跑、只有有行首或切法记录的股票带各 node 的事件；摘要新节（逐行的行首、原话日期对照、现象时段落点与按你的切法、切法记录一节含不挂反馈也不挂样本的、改之前那一版、账本切法行、每次形状的汇总与相接、按原子分组与样本里也写了、正样本冲突候选）；变化的新写法在摘要里的样子；旧标注不出新节；round 文件缺各 node 事件时写核不了；
- `tests/path2_web/test_annotation_ledger.py`：抽看把只有切法记录的股票算标过。

## 真数据只读核对：旧标注上的摘要逐字不变

把主目录 `outputs/annotation_rounds/new_step/` 的三轮 round 文件连同同名文件原样复制到 scratchpad（只读用），
在分叉点 1c0e6cf 上和在本票代码上各跑一次 `round_digest('new_step', <复制的 round 文件>)`（脚本 `digest_baseline.py`），
三份输出逐字节相同：

| 轮 | round 文件 sha256（主目录原件） | 摘要 sha256（两边相同） |
|---|---|---|
| 2026-11-16-1 | 826ce0452bb642fa7c9263ab686c809bbdb5d13c58fe66fec5f92500e51d000e | af6c7ba357bbb83db5f27ad320caf5f8dfb3e27b151138061d23e5e0de675b88 |
| 2026-11-16-2 | 49e9ebd13f465a64581893cfce265a604049f8b9b5acf366e0dfff441a6a36e0 | 896c7ff868bc02bc02813c33019bf4ab9ade134385ada65037f876c9ca9011a3 |
| 2026-11-19-1 | 8089f75ce4e06924a0c35c65f270f1113134c6838b44d0d77563d772455ea12a | 22e6e4de6e5ec83dc851af14871b4d0a380cf11fa2cc3710488fe6e74ec3d820 |

真标注里眼下没有带 lines 的记录，也没有切法记录（读出 0 条），所以这只核了「没有新写法时一字不变」。

## round 文件大小（D25）

真标注里还没有行首和切法记录，量的是上限：当前 new_step 有标注的 19 只股票全按「另存各 node 的事件」跑
（脚本 `round_size.py`，只读标注、只跑 app，不写项目文件）。

- 今天的 round 文件（2026-11-19-1）426,567 字节，其中买点部分约 383,172 字节；
- 19 只全存各 node 的事件时，买点部分 3,765,042 字节（约 10 倍）；不缩进写是 2,169,412 字节；
- 每只多出的：中位数 168,938 字节，最多 218,970，最少 63,519；
- 大头是没成买点的候选：一只股票上 plateau 1585 个、new_plat 1545 个、today 880 个事件，step 46、old_plat 40。
- 跑一遍的时间几乎不变（19 只 8.1 秒 → 8.2 秒）。

定法：照 spec 按股票收窄、不按 node 收窄，不另压缩。outputs/ 不入库，最坏一轮几 MB；只有真有行首或切法记录的股票才这样存。
