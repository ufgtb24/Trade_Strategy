"""一次性：只读打印标注里的 pattern 定义与特征定义（经 read_annotations）。"""
from path2_web.config import load_config
from path2_web.annotation.store import read_annotations

st = read_annotations(load_config())["state"]
for p in st["patterns"]:
    print("PATTERN", p.get("name"), "|", p.get("definition"))
for f in st["features"]:
    print("FEATURE", f["id"], f.get("name"), "|", f.get("definition"))
