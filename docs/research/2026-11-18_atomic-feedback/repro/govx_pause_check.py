"""一次性：GOVX 2022-07 那次阶跃，在默认参数（停顿最多 1 根）和停顿最多 2 根下，PlateauDetector 各切出什么阶跃。
只跑识别器本身（不跑 where），列出 2022-07～08 起点的阶跃起止；只读。"""
import dataclasses
import pandas as pd
from path2_apps.new_step.params import load_params
from path2_apps.new_step.plateau import PlateauDetector

df = pd.read_pickle("datasets/pkls/GOVX.pkl")
df.columns = [c.lower() for c in df.columns]
df = df.loc[:"2022-12-31"]
base = load_params().plateau_kwargs()
for pause in (base["max_pause"], 2):
    kw = dict(base, max_pause=pause)
    steps = set()
    for ev in PlateauDetector(**kw).detect(df):
        st = ev.step
        a, b = df.index[st.start_idx].date(), df.index[st.end_idx].date()
        if str(a) >= "2022-07-01" and str(a) <= "2022-08-31":
            steps.add((str(a), str(b)))
    print(f"max_pause={pause}:", sorted(steps))
