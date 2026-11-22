"""一次性只读核对:真标注里每条用户自己挑的反馈(picked)和写了 note 的样本,把 note 按已有的换行拆成没有行首、
没有原子的 lines(空行给空 body),过一遍存储的 lines 形状校验,再比派生的 note 与原来逐字相同。
读只经 read_annotations,不写任何文件。用法:python -I <本文件> <worktree 根目录>"""
import sys
sys.path.insert(0, sys.argv[1])
from path2_web.config import load_config  # noqa: E402
from path2_web.annotation import store  # noqa: E402

st = store.read_annotations(load_config())["state"]
recs = [("feedback", f) for c in st["charts"] for f in c.get("feedback", []) if f["source"] == "picked"] \
    + [("sample", s) for c in st["charts"] for s in c["samples"] if s.get("note")]
bad, multi, cr = [], 0, 0
for kind, r in recs:
    note = r.get("note", "")
    cr += "\r" in note
    lines = [{"body": [t] if t else []} for t in note.split("\n")]
    multi += len(lines) > 1
    problems = []
    ok = store._lines_problems(lines, problems.append, allow_stretch=kind == "feedback", allow_issue=kind == "feedback")
    if not ok or problems or store.lines_note(lines) != note:
        bad.append((r["id"], problems))
print(f"记录 {len(recs)} 条(反馈 {sum(k == 'feedback' for k, _ in recs)}、样本 {sum(k == 'sample' for k, _ in recs)}),"
      f"多行的 {multi} 条,含 \\r 的 {cr} 条,拆不成合格 lines 或连回去不等的 {len(bad)} 条 {bad}")
