"""e2e 专用:会话摘要「按特征分组」一节(path2_web/annotation/revision.py 的 _digest_features,round_digest 里的同一节,
只凭标注状态出、没比)对页面刚写出的临时标注目录打印出来,给 e2e/feature-definition-mentions.spec.ts 对照(票 18):特征定义
里退出的一处会话不再算、框的 note 里的引用只列出不进次数。只读。

    python path2_web_ui/e2e/featureDigestOf.py <标注目录> <机器名> <pattern>

摘要的公开入口 round_digest 要先有 start_round 写下的轮次文件,e2e 里没有,所以直接调出这一节的 _digest_features
(round_digest 里同一个调用,参数照它给:没比、不带链接)。

由测试调起、不给人手动运行,所以从命令行取参数。标注目录必须是已存在的临时目录,不能是用户的标注目录(同
e2e/annotationBackend.py 的检查);其余配置照 configs/path2_web.yaml。
"""
from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))


def main() -> None:
    from path2_web.annotation import feature_checks
    from path2_web.annotation.revision import _digest_features
    from path2_web.annotation.store import read_annotations
    from path2_web.config import annotation_dir, load_config

    adir, machine, pattern = Path(sys.argv[1]).resolve(), sys.argv[2], sys.argv[3]
    real = annotation_dir(load_config()).resolve()
    if not adir.is_dir() or adir == real or real in adir.parents:
        raise SystemExit(f"标注目录不合格(必须是已存在的临时目录,不能是 {real}):{adir}")
    r = read_annotations({**load_config(), "annotation_dir": str(adir), "machine": machine})
    history = (r.get("name_history") or {}).get("by_name")
    uses = feature_checks.used_features(r["state"], pattern, None, history=history)
    print("\n".join(_digest_features(r["state"], pattern, set(uses), history=history)))


if __name__ == "__main__":
    main()
