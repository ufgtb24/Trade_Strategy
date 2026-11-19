"""一次性：只读当前标注里的特征词、定义与 pattern 定义（经 read_annotations），供 framework.md 引用。"""
from path2_web.config import load_config
from path2_web.annotation.store import read_annotations

st = read_annotations(load_config())["state"]
print("keys:", list(st.keys()))
for f in st["features"]:
    print("FEATURE", f)
for p in st["patterns"]:
    print("PATTERN", {k: v for k, v in p.items() if k != "samples"})
