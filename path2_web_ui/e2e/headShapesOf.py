"""e2e 专用:后端这一头对一只股票的每个 hit 取出的四样(起点日期、买点日、基准 event 起止、各 node 的事件起止),
给页面那一头对照行首挂的 node 的块字段。

e2e/feedback-lines.spec.ts 经页面挂上 node、存下一条一行一行写的反馈后,拿这四样喂给取块字段的纯函数
(path2_web_ui/src/annotate/lineHeads.ts 的 headBlock,跳过它的前端适配层 hitShapes),核对页面存下的块与它逐键相同:
页面的块是从单股预览的序列化结果换出来的,这里走后端 path2_web/app_run.py 的 app_buys(nodes=True),
两路对同一批 hit 给出的一样,才说明面板取到的和后端这一路取到的是同一组事件。

    python path2_web_ui/e2e/headShapesOf.py <app> <股票> <基准 node>

由测试调起、不给人手动运行,所以从命令行取参数。跑 app 的区间同反馈状态接口(全历史到训练段末日、label_horizon 20),
行情经 run_app 读训练段副本。打印 JSON:[{start, buys, refs, nodes}, …](按 res.hits 的先后;nodes 是 {node: [[起, 止], …]})。
不读也不写标注目录。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))


def main() -> None:
    from path2_web.annotation.revision import FIRST_DAY, LABEL_HORIZON
    from path2_web.app_run import app_buys, run_app
    from path2_web.config import load_config
    from path2_web.data import TRAIN_END
    from path2_web.discovery import PatternRegistry

    app, symbol, reference = sys.argv[1], sys.argv[2], sys.argv[3]
    mod = PatternRegistry().get(app)
    load = getattr(mod, "load_params", None)
    res, win, meta = run_app(mod, load_config(), symbol, FIRST_DAY, TRAIN_END, load() if callable(load) else None,
                              LABEL_HORIZON)
    buys = app_buys(res, win, meta["end_node"], reference=reference, nodes=True)
    print(json.dumps([{"start": buys.dates[h.start_idx], "buys": list(hb.buy_days), "refs": [list(sp) for sp in hb.spans],
                       "nodes": {k: [list(sp) for sp in v] for k, v in hb.nodes.items()}}
                      for h, hb in zip(res.hits, buys.hits)]))


if __name__ == "__main__":
    main()
