"""一次性:在这一版(工作区里第 3 轮改过的 new_step)的默认参数下,把「停顿最多几根」从默认改成 2,
GOVX 2022-07 那次阶跃各切成什么。只跑识别器本身(不跑 where);只读训练段副本;不改任何文件。

    uv run python docs/research/2026-11-20_line-head-node-period/repro/round-side/govx_pause_now.py
"""
import pandas as pd
from path2_apps.new_step.params import load_params
from path2_apps.new_step.plateau import PlateauDetector

df = pd.read_pickle("datasets/pkls_until_20251231/GOVX.pkl")
df.columns = [c.lower() for c in df.columns]
df = df.loc[:"2022-12-31"]
base = load_params().plateau_kwargs()
print("这一版默认 max_pause =", base["max_pause"])
for pause in sorted({base["max_pause"], 2}):
    kw = dict(base, max_pause=pause)
    steps = set()
    for ev in PlateauDetector(**kw).detect(df):
        st = ev.step
        a, b = df.index[st.start_idx].date(), df.index[st.end_idx].date()
        if "2022-07-01" <= str(a) <= "2022-08-31":
            steps.add((str(a), str(b)))
    print(f"max_pause={pause}:", sorted(steps))
