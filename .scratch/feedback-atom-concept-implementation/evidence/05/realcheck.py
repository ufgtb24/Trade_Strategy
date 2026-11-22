"""票 05 真数据只读核对:在真标注(只经 read_annotations 读)上看按句核会要求哪些行、摘要怎么标行号、读法写得出什么句子。

只读:不写标注、不写 mapping、不写任何文件。在 worktree 根目录运行:
    uv run python .scratch/feedback-atom-concept-implementation/evidence/05/realcheck.py
结果随用户的标注会变。
"""
from path2_web.annotation import ledger as L
from path2_web.annotation import revision, round_checks as rc
from path2_web.annotation.store import read_annotations
from path2_web.config import load_config

state = read_annotations(load_config())["state"]
_, fbs = revision._pattern_objects(state, "new_step")
picked = {i: f for i, f in fbs.items() if f["source"] == "picked"}
needs = rc._note_line_needs(picked)
print(f"new_step 用户挑的反馈 {len(picked)} 条;多行 note 要逐行给去处的共 {len(needs)} 行:")
for tokens, why in needs:
    print(" ", tokens[0], "|", why)
print()
for fid in ("f-pc-108", "f-pc-113", "f-pc-104"):
    print("\n".join(revision._note_block(picked[fid])))
print()
print(L.reading_sentence("f-pc-108", 1, "「机构吸筹不足」是理由，不译成条件", picked))
try:
    L.reading_sentence("f-pc-108", 4, "x", picked)
except L.LedgerError as e:
    print("拒写:", e)
