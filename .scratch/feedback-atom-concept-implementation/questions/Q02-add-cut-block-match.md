# 补认（`add`）怎么对回行首的块：按这次形状认，不按日期认

Status: drafting
Blocks: none
Raised: 2026-11-30 ticket-11
Recommended: 按形状认

## 在决定什么

补认（`path2_web/GLOSSARY.md:132`，「这里该有一个 / 还该有另一次」）存成一份见到的段为空的切法记录，可以不带日期，带日期时那段也常在 app 的事件之外。spec 第 3 节与 D18 只写了「块见到的段和记录的用户那段或见到的段相交时显示那一份」，这条对补认用不上：`none` 块（这一处没有这个 node 的事件）没有见到的段，不带日期的补认没有用户那段，「还该有另一次」的日期又不碰 app 的那一次。照字面，重开反馈时补认对不回任何一块，会话摘要还会把它写成「不挂反馈、不挂样本：从副图 band 上起的，或挂它的反馈已删」，把用户刚在行首说的话读错。

票 11 的初步做法（已在分支上，不挡票）：补认按形状认——同一个 node，且补认的 `ref`（这次形状的基准 event 起止）和块的 `ref` 共用 K 线（两边都没有 `ref` 也算）；没有事件的块的 `ref` 取这一处存下的第一段基准 event 起止。拨过、认可、否认那几种照旧按日期认。一块因此最多同时对着两份：一份拨过 / 认可 / 否认的、一份补认。前端与后端用同一条（`path2_web_ui/src/annotate/headCuts.ts` 的 `blockHasCut`、`path2_web/annotation/heads.py` 的 `block_hits_cut`，后者是票 19 摘要与变化求差读的那个）。

初步想法：选「按形状认」时要改 spec 第 3 节那句与 D18 的措辞，补一句补认怎么认；读切法记录的票 20 照这一条读。待问题 agent 写全路线与代价。

## 证据

- `impl/11-deny-add-seen-fallback:path2_web_ui/src/annotate/headCuts.ts`：`sameAdd`、`blockHasCut` 与模块说明「块和切法记录怎么对上」。
- `impl/11-deny-add-seen-fallback:path2_web/annotation/heads.py`：`block_hits_cut`（补认按 ref）、`block_cut`（拨过的优先）、`hit_user_spans` 照旧按日期。
- `impl/11-deny-add-seen-fallback:path2_web_ui/src/annotate/lineHeads.ts`：没有事件的块带 `ref`（例子文件 `tests/path2_web/fixtures/head_block_examples.json` 里 `seen` 为空的几例）。
- `impl/11-deny-add-seen-fallback:tests/path2_web/test_annotation_heads.py::test_add_matches_block_by_shape_not_by_dates`。

## Comments
