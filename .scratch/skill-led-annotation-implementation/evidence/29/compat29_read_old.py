"""用分叉点提交的旧代码读同一份轮次目录:status、statuses、开头判断的那一行、GET /progress、mark_opened、clear_opened。"""
import sys, json
from pathlib import Path
from path2_web.annotation import round_step as S
from path2_web.annotation import round_checks as RC
print("old code:", S.__file__)
assert not hasattr(S, "WAITING_FILE"), "导入的不是旧代码"
rounds = Path(sys.argv[1])
print("old status p:", S.status(rounds, "p"))
print("old statuses:", S.statuses(rounds))
print("old step words:", S.STEP_WORDS[S.status(rounds, "p").step])
print("old opening line:", RC._opened_lines(rounds, "p"))
print("old mark_opened (已记过):", S.mark_opened(rounds, "p", machine="pc"))
from fastapi.testclient import TestClient
from path2_web.app import create_app
from tests.path2_web.conftest import data_cfg
tmp = Path(sys.argv[2])
(tmp / "annotations").mkdir(parents=True, exist_ok=True)
cfg = {**data_cfg(tmp), "annotation_dir": str(tmp / "annotations"), "machine": "pc", "rounds_dir": str(rounds)}
client = TestClient(create_app(config_override=cfg, outputs_root=str(tmp / "outputs")))
print("old GET /progress:", json.dumps(client.get("/progress").json(), ensure_ascii=False))
print("old clear_opened:", S.clear_opened(rounds / "p"), sorted(p.name for p in (rounds / "p").iterdir()))
