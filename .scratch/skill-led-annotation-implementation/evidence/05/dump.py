"""一次性核对:用当前 sys.path 上的 path2_web 读一个标注目录,把 read_annotations 的整个结果按 JSON 打印(或打印异常)。"""
import json, sys
from path2_web.config import load_config
from path2_web.annotation import store
cfg = {**load_config(), "annotation_dir": sys.argv[1], "machine": "pc", "view_dataset_dir": "/home/yu/PycharmProjects/Trade_Strategy/datasets/pkls_until_20251231"}
try:
    r = store.read_annotations(cfg)
    print(json.dumps(r, ensure_ascii=False, sort_keys=False))
except Exception as e:
    print(f"EXC {type(e).__name__}: {e}")
