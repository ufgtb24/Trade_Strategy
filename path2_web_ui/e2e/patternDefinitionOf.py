"""e2e 专用:会话那一头对页面刚写出的临时标注目录做两件事,给 e2e/pattern-definition-mentions.spec.ts 对照(票 17)。

- used:读标注(path2_web/annotation/store.py 的 read_annotations),打印这个 pattern 此刻用到的特征
  (path2_web/annotation/feature_checks.py 的 used_features,会话摘要「用到」与「还没对到 node 的特征」的同一个口径;
  不给 mapping,即还没有 app):{used: {特征编号: {来源: 几处}}, unmapped: {特征编号: 名字}}。只读。
- rewrite:用会话代写 pattern 定义的脚本(.claude/skills/annotation-round/scripts/write_definition.py,带 --write)把
  这个 pattern 的定义换成文本文件里的纯文字,打印脚本的输出;脚本经 append_batch 新写一个批次文件(和页面保存同一个
  校验),没动到的主动引用、退出原样带过去。脚本只照他点了「好」的起草题写,所以先照起草题的流程搭好:在临时标注目录
  旁边造一份对话记录(他今天把新定义逐行说过一遍)、摆一道起草题(出处就是这几句)、替他点「好」(tests/path2_web/
  draft_helpers.py),再带 --question 写。

    python path2_web_ui/e2e/patternDefinitionOf.py <标注目录> <机器名> used <pattern>
    python path2_web_ui/e2e/patternDefinitionOf.py <标注目录> <机器名> rewrite <pattern> <文本文件>

由测试调起、不给人手动运行,所以从命令行取参数。标注目录必须是已存在的临时目录,不能是用户的标注目录(同
e2e/annotationBackend.py 的检查);其余配置照 configs/path2_web.yaml。
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

WRITE_DEFINITION = REPO / ".claude/skills/annotation-round/scripts/write_definition.py"
DRAFT_HELPERS = REPO / "tests/path2_web/draft_helpers.py"


def main() -> None:
    from path2_web.annotation import feature_checks
    from path2_web.annotation.store import read_annotations
    from path2_web.config import annotation_dir, load_config

    adir, machine, cmd, pattern = Path(sys.argv[1]).resolve(), sys.argv[2], sys.argv[3], sys.argv[4]
    real = annotation_dir(load_config()).resolve()
    if not adir.is_dir() or adir == real or real in adir.parents:
        raise SystemExit(f"标注目录不合格(必须是已存在的临时目录,不能是 {real}):{adir}")
    cfg = {**load_config(), "annotation_dir": str(adir), "machine": machine}
    if cmd == "used":
        r = read_annotations(cfg)
        history = (r.get("name_history") or {}).get("by_name")
        print(json.dumps({"used": feature_checks.used_features(r["state"], pattern, None, history=history),
                          "unmapped": feature_checks.unmapped_features(r["state"], pattern, None, history=history)},
                         ensure_ascii=False))
    elif cmd == "rewrite":
        import datetime as dt

        spec = importlib.util.spec_from_file_location("e2e_draft_helpers", DRAFT_HELPERS)   # 按路径载入:别的包里
        H = importlib.util.module_from_spec(spec)                                            # 也有叫 tests 的
        spec.loader.exec_module(H)
        text = Path(sys.argv[5]).read_text(encoding="utf-8").rstrip("\n")
        lines = [t for t in text.split("\n") if t.strip()]
        today = dt.date.today().isoformat()
        talk = H.transcript(adir.parent / "talk.jsonl", [(today, t) for t in lines])
        rounds = adir.parent / "rounds"
        q = H.place(rounds, [H.part(cfg, "pattern", pattern, text, sources=[f"对话 {today}「{t}」" for t in lines])],
                    pattern=pattern, transcripts=[talk])
        H.answer(cfg, q)
        spec = importlib.util.spec_from_file_location("annotation_round_write_definition", WRITE_DEFINITION)
        script = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(script)
        raise SystemExit(script.main([pattern, sys.argv[5], "--question", q["id"], "--rounds-dir", str(rounds),
                                      "--transcript", str(talk), "--write"], cfg))
    else:
        raise SystemExit(f"不认识的命令:{cmd}")


if __name__ == "__main__":
    main()
