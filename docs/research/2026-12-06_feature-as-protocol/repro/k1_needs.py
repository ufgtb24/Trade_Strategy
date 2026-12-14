"""一次性:现在的标注里,处理清单「每一句都要有去处」(K1)要多少项,和框的现状。只读。
用法:.venv/bin/python docs/research/2026-12-06_feature-as-protocol/repro/k1_needs.py"""
from path2_web import config
from path2_web.annotation import revision, round_checks as rc
from path2_web.annotation.store import read_annotations

state = read_annotations(config.load_config())["state"]
samples, fbs = revision._pattern_objects(state, "new_step")
recs = rc._sentence_records(samples, fbs)
needs = rc._sentence_needs(recs)
atoms = sum(1 for n in needs if n.tokens[0].startswith("atom:"))
texts = sum(1 for n in needs if n.tokens[0].startswith("text:"))
print(f"K1 要逐句核的记录 {len(recs)} 条(反馈 {sum('source' in r for r in recs.values())}、正样本 "
      f"{sum('date' in r for r in recs.values())});逐句的去处 {len(needs)} 项:原子 {atoms}、原子之外的字 {texts}、其余 {len(needs) - atoms - texts}")
neg_lined = [s["id"] for s in samples.values() if s["judgment"] == "neg" and s.get("lines")]
print(f"负样本 {sum(s['judgment'] == 'neg' for s in samples.values())} 张,带行的 {len(neg_lined)} 张(K1 不核负样本)")
boxes = [b for c in state["charts"] for b in c["boxes"]]
print(f"框 {len(boxes)} 个:带 note 的 {sum(bool((b.get('note') or '').strip()) for b in boxes)} 个,"
      f"带属性的 {sum(bool(b.get('attrs')) for b in boxes)} 个,属性取值共 {sum(len(b.get('attrs') or {}) for b in boxes)} 个")
